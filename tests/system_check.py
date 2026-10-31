
import asyncio
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from clippy.config.manager import ConfigManager
from clippy.core.session import SessionManager
from clippy.core.context import ContextManager
from clippy.inference.engine import InferenceEngine
from clippy.inference.ollama_client import OllamaClient
from clippy.tools.registry import ToolRegistry
from clippy.utils.paths import get_app_dir

async def check_system():
    print("=== System Health Check ===")
    
    # 1. Config
    try:
        cm = ConfigManager()
        print(f"[+] Config valid (Model: {cm.config.model.name})")
    except Exception as e:
        print(f"[-] Config FAILED: {e}")
        return

    # 2. Database & Session
    try:
        db_path = get_app_dir() / "sessions" / "test.db"
        sm = SessionManager(db_path)
        session = sm.start_session(mode="test")
        print(f"[+] Session created (ID: {session.id})")
    except Exception as e:
        print(f"[-] Session FAILED: {e}")
        return

    # 3. Tools
    try:
        registry = ToolRegistry()
        tools = registry.get_all_tools()
        print(f"[+] Tool Registry loaded ({len(tools)} tools: {[t['function']['name'] for t in tools]})")
    except Exception as e:
        print(f"[-] Tool Registry FAILED: {e}")

    # 4. Ollama & Inference
    try:
        client = OllamaClient(base_url=cm.config.model.base_url)
        # Simple list models check
        import aiohttp
        async with aiohttp.ClientSession() as sess:
            async with sess.get(f"{client.base_url}/api/tags") as resp:
                if resp.status == 200:
                    print("[+] Ollama reachable")
                else:
                    print(f"[-] Ollama unreachable (Status: {resp.status})")
    except Exception as e:
        print(f"[-] Ollama Check FAILED: {e}")

    print("=== Check Complete ===")

if __name__ == "__main__":
    asyncio.run(check_system())
