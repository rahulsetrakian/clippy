# Clippy 📎

> **Your Local AI Assistant.**  
> Powered by Ollama, Piper TTS, and ChromaDB.

**Clippy v2.0.0** is a complete reimbursement of the classic assistant, built for the local-first era. It stays in your terminal, remembers your context, and talks back (if you want it to).

---

## ✨ Features

- **🧠 Local Intelligence**: Integrates with [Ollama](https://ollama.com/) (Llama 3, Mistral, etc.) for privacy-first AI.
- **🗣️ Voice Mode**: Real-time voice interaction using **Piper TTS** (high-quality local speech) and **Faster-Whisper** (speech recognition).
- **💾 Long-Term Memory**: Remembers facts and context across sessions using **ChromaDB**.
- **🛠️ Tools**: Can list files, read content, and execute shell commands (with permission).
- **⚙️ Configurable**: Dynamic configuration via CLI (`clippy config`).

---

## 🚀 Installation

### Prerequisites
1.  **Python 3.11+**
2.  **Ollama**: [Install Ollama](https://ollama.com/) and pull a model:
    ```bash
    ollama pull llama3.2:3b
    ```
3.  **Piper TTS** (Optional, for voice):
    *   Download the [Piper binary](https://github.com/rhasspy/piper/releases).
    *   Download a voice model (e.g., `amy.onnx`).

### Install Clippy

```bash
git clone https://github.com/rahulsetrakian/clippy.git
cd clippy
pip install -e .
```

---

## 💡 Usage

### First Run
Run `clippy` for the first time to launch the setup wizard:
```bash
clippy
```

### 💬 Chat Mode
Start a text-based session. Clippy remembers your previous conversations.
```bash
clippy chat
```
*Tip: Type `exit` to quit.*

### 🎙️ Voice Daemon
Run the background service for wake-word detection ("Hey Clippy") and voice interaction.
```bash
python -m clippy.daemon.service
```

### ⚙️ Configuration
Manage settings on the fly:

```bash
# View all settings
clippy config get

# Change the model
clippy config set model.name mistral

# Enable/Disable Voice
clippy config set voice.enabled true
```

### 🧠 Memory
Clippy automatically learns from your conversations. You can also teach it explicitly:

> **User**: "Remember that my API key is stored in .env.local"  
> **Clippy**: "I've noted that your API key is in .env.local."

Later:
> **User**: "Where is my API key?"  
> **Clippy**: "You mentioned it is stored in .env.local."

---

## 🛠️ Project Structure

- `src/clippy/core/`: Session, Context, Memory management.
- `src/clippy/inference/`: LLM integration (Ollama).
- `src/clippy/voice/`: STT (Whisper) and TTS (Piper).
- `src/clippy/tools/`: System tools (Files, Shell).
- `src/clippy/daemon/`: Background service runner.

---

## 📜 License

MIT
