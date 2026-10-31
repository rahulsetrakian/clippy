from typing import AsyncGenerator
from ..core.session import SessionManager

from ..core.context import ContextManager
from .ollama_client import OllamaClient
from ..tools.registry import registry
import json

class InferenceEngine:
    def __init__(self, session_manager: SessionManager, context_manager: ContextManager, ollama_client: OllamaClient, memory_manager = None):
        self.session_manager = session_manager
        self.context_manager = context_manager
        self.ollama = ollama_client
        self.memory_manager = memory_manager
        self.system_prompt = "You are Clippy, a helpful local AI assistant. You can use tools to help the user."
        self.voice_mode = False
        # Voice: short answers, small context for speed
        self.voice_options = {"num_predict": 80, "num_ctx": 2048, "temperature": 0.7}

    async def chat(self, user_input: str) -> AsyncGenerator[str, None]:
        # 1. Add user input to session
        self.session_manager.add_interaction("user", user_input)
        
        # 1.5 Retrieve relevant memories (facts)
        context_notes = ""
        if self.memory_manager:
            facts = self.memory_manager.query_memory(user_input, n_results=2)
            if facts:
                context_notes = "\nRelevant Facts:\n" + "\n".join([f"- {f}" for f in facts])
        
        # 2. Build context
        history = self.session_manager.get_history()
        # Inject facts into system prompt for this turn
        current_system_prompt = self.system_prompt + context_notes
        messages = self.context_manager.prune_context(history, current_system_prompt)
        
        # Get tool definitions — skip in voice mode (pre-processor handles tools directly,
        # and passing tools to Ollama disables streaming causing massive latency)
        tools = None if self.voice_mode else registry.get_definitions_for_llm()
        
        # Options for Ollama (speed limits for voice mode)
        options = self.voice_options if self.voice_mode else None
        
        # 3. Main Loop (for tool calls)
        current_session = self.session_manager.current_session
        model = current_session.model if current_session else "llama3.2:3b"

        while True:
            full_response = ""
            tool_calls = []
            
            # Call Ollama
            async for chunk in self.ollama.chat(model, messages, tools=tools, options=options):
                if "message" in chunk:
                    msg = chunk["message"]
                    if "content" in msg and msg["content"]:
                        content = msg["content"]
                        full_response += content
                        yield content
                    
                    if "tool_calls" in msg and msg["tool_calls"]:
                        tool_calls.extend(msg["tool_calls"])
            
            # Save assistant response (even if it's just a tool call request)
            if full_response:
                self.session_manager.add_interaction("assistant", full_response)
                messages.append({"role": "assistant", "content": full_response})
            
            # If no tool calls, we are done
            if not tool_calls:
                break
                
            # Process tool calls
            messages.append({"role": "assistant", "tool_calls": tool_calls, "content": ""})
            
            for tool_call in tool_calls:
                function_name = tool_call["function"]["name"]
                arguments = tool_call["function"]["arguments"]
                
                # Execute tool
                tool_def = registry.get_tool(function_name)
                result_content = ""
                
                if tool_def:
                    try:
                        print(f"  [Tool: {function_name}]")
                        # Convert arguments if they are strings (Ollama sometimes returns stringified JSON)
                        if isinstance(arguments, str):
                            arguments = json.loads(arguments)
                            
                        # Execute
                        output = tool_def.func(**arguments)
                        result_content = str(output)
                    except Exception as e:
                        result_content = f"Error executing {function_name}: {str(e)}"
                else:
                    result_content = f"Error: Tool {function_name} not found."
                
                # Append tool result to messages
                messages.append({
                    "role": "tool",
                    "content": result_content,
                    "name": function_name
                })

            # Loop continues to send tool results back to LLM
