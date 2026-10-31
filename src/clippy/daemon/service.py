from ..voice.listener import VoiceManager
from ..inference.engine import InferenceEngine
from ..core.session import SessionManager
from ..core.context import ContextManager
from ..inference.ollama_client import OllamaClient
from ..utils.paths import get_app_dir
from ..config.manager import ConfigManager
import clippy.tools # Register tools
import asyncio
from datetime import datetime

class DaemonService:
    def __init__(self):
        self.running = False
        self.config_manager = ConfigManager()
        
        # Initialize Core & Inference for Voice
        db_path = get_app_dir() / "sessions" / "daemon.db"
        self.session_manager = SessionManager(db_path)
        self.context_manager = ContextManager()
        
        # Initialize Memory
        from ..core.memory import MemoryManager
        self.memory_manager = MemoryManager()
        
        self.ollama_client = OllamaClient(base_url=self.config_manager.config.model.base_url)
        self.inference_engine = InferenceEngine(self.session_manager, self.context_manager, self.ollama_client, self.memory_manager)
        
        self.voice_manager = VoiceManager(self.inference_engine, self.config_manager.config)
        
    def _build_voice_prompt(self) -> str:
        """Build voice system prompt with tool guidance."""
        now = datetime.now().strftime("%A, %B %d, %Y at %I:%M %p")
        return (
            f"You are Clippy, a helpful voice assistant. You are speaking out loud. "
            f"The current date and time is: {now}. "
            "You have these tools available — USE THEM when relevant: "
            "- get_current_time: for any time/date questions. "
            "- get_weather(location): for weather in any city. "
            "- web_search(query): for news, facts, current events, or anything you're unsure about. "
            "- get_news_headlines(topic): for latest news. "
            "- do_math(expression): for any calculations. "
            "RULES: "
            "1. Keep responses to 1-3 SHORT sentences. "
            "2. NEVER output JSON, brackets, braces, or code. Only speak plain English. "
            "3. NEVER say the word 'Jarvis'. "
            "4. After a tool runs, describe the result conversationally. "
            "5. Speak naturally as if talking to a friend."
        )
        
    async def start(self):
        print("Starting Clippy Daemon...")
        self.running = True
        
        # Set voice-specific system prompt with current time
        self.inference_engine.system_prompt = self._build_voice_prompt()
        self.inference_engine.voice_mode = True
        
        # Start Session
        self.session_manager.start_session(mode="voice", model=self.config_manager.config.model.name)
        
        # Start Voice Loop
        if self.config_manager.config.voice.enabled:
            print("Voice mode enabled.")
            # Run voice loop (this is blocking in current implementation, need to run in executor if we want other tasks)
            # For now, we just run it directly as it has its own loop
            await self.voice_manager.start_loop()
        else:
            print("Voice mode disabled. Running idle loop.")
            while self.running:
                await asyncio.sleep(1)
            
    def stop(self):
        self.running = False

if __name__ == "__main__":
    service = DaemonService()
    try:
        asyncio.run(service.start())
    except KeyboardInterrupt:
        service.stop()

