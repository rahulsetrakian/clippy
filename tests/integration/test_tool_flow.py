import pytest
from unittest.mock import MagicMock
from clippy.inference.engine import InferenceEngine
from clippy.tools.registry import registry

@pytest.mark.asyncio
async def test_tool_execution_flow(mock_clippy_dirs):
    """Test that the engine correctly calls tools and feeds back results."""
    
    # Mock Session & Context Managers
    session_manager = MagicMock()
    session_manager.current_session.model = "test-model"
    # When get_history is called, return a user message
    session_manager.get_history.return_value = [
        MagicMock(role="user", content="list files")
    ]
    
    context_manager = MagicMock()
    # prune_context should return system + user message
    context_manager.prune_context.return_value = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "list files"}
    ]
    
    # Mock Ollama Client
    ollama_client = MagicMock()
    
    async def mock_chat_generator(model, messages, tools=None, stream=True):
        # We need to distinguish between the first call (User asks) and second call (Tool result provided)
        # Check the last message role
        last_role = messages[-1]["role"]
        
        if last_role == "user":
             # First call: LLM calls tool
             yield {
                 "message": {
                     "role": "assistant",
                     "content": "",
                     "tool_calls": [{
                         "function": {
                             "name": "list_directory",
                             "arguments": '{"path": "."}'  # Pass as string to test parsing
                         }
                     }]
                 }
             }
        elif last_role == "tool":
            # Second call: LLM sees tool result and responds
            yield {
                "message": {
                    "role": "assistant",
                    "content": "I see the files."
                }
            }
        else:
            # Should not happen in this test flow
            pass
            
    ollama_client.chat.side_effect = mock_chat_generator
    
    # Initialize Engine
    engine = InferenceEngine(session_manager, context_manager, ollama_client)
    
    # Run chat
    responses = []
    async for chunk in engine.chat("list files"):
        responses.append(chunk)
        
    full_output = "".join(responses)
    
    # Verify
    assert "[Executing list_directory...]" in full_output
    assert "I see the files." in full_output

