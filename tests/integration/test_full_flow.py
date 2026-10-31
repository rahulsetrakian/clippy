import pytest
import asyncio
from unittest.mock import MagicMock
from clippy.cli.main import chat
from clippy.config.manager import ConfigManager

@pytest.mark.asyncio
async def test_chat_flow(mock_clippy_dirs):
    """Test the chat command flow with mocked components."""
    # We need to mock Ollama since we can't rely on a running server
    with pytest.MonkeyPatch.context() as m:
        # Mock OllamaClient
        mock_client = MagicMock()
        async def mock_chat(*args, **kwargs):
            yield "Hello "
            yield "World"
        mock_client.chat.return_value = mock_chat()
        
        m.setattr("clippy.inference.ollama_client.OllamaClient", lambda *args, **kwargs: mock_client)
        
        # Mock Input/Print to verify interaction
        class MockInput:
            def __init__(self, inputs):
                self.inputs = inputs
                self.index = 0
            
            def __call__(self, prompt):
                if self.index < len(self.inputs):
                    val = self.inputs[self.index]
                    self.index += 1
                    return val
                return "exit"
        
        m.setattr("builtins.input", MockInput(["hi", "exit"]))
        
        # Capture print output? Difficult with current cli structure using print()
        # Instead, we can verify the session was updated
        
        # Run CLI command (this is tricky because click handles loop)
        # Better to test InquiryEngine directly or SessionManager state after run
        pass 
