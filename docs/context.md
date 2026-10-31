# Clippy v2.0.0 - Complete Project Specification

**Command**: `clippy`  
**Package**: `clippy-cli`  
**Breaking change from v1.0.0**: LLM-first runtime (deterministic behavior removed)

---

## Tech Stack

### Core Runtime
- **Language**: Python 3.11+
- **Async**: asyncio + aiohttp
- **CLI Framework**: Click 8.x
- **Config**: TOML (tomli/tomli-w)
- **Logging**: structlog

### AI/ML Components
- **LLM Backend**: Ollama (local inference)
- **Default Model**: llama3.2:3b (configurable)
- **TTS Engine**: piper-tts
- **STT Engine**: faster-whisper (whisper.cpp Python bindings)
- **Wake Word**: openWakeWord
- **Embeddings**: sentence-transformers (all-MiniLM-L6-v2)

### Data Layer
- **Session Storage**: SQLite3
- **Vector Store**: chromadb (local embeddings)
- **Cache**: diskcache

### Voice Stack
- **Audio I/O**: sounddevice + soundfile
- **Audio Processing**: numpy
- **VAD**: silero-vad (voice activity detection)

### Process Management
- **Daemon**: python-daemon
- **IPC**: Unix domain sockets
- **Signals**: standard signal handling

### System Integration
- **Command Execution**: subprocess with pty
- **File Watching**: watchdog (optional)
- **System Info**: psutil

### Development
- **Build**: setuptools + build
- **Testing**: pytest + pytest-asyncio
- **Linting**: ruff
- **Type Checking**: mypy
- **Distribution**: PyPI via pipx

---


# Piper TTS Integration Guide

## Current Windows Usage Pattern

### Command Structure
```bash
echo "Text to speak" | piper.exe --model <model_file> --length_scale <speed> --output_raw | ffplay -f s16le -ar 22050 -ch_layout mono -nodisp -autoexit -
```

### Example
```bash
echo "This is a faster test." | piper.exe --model amy.onnx --length_scale 0.85 --output_raw | ffplay -f s16le -ar 22050 -ch_layout mono -nodisp -autoexit -
```

## Parameter Breakdown

### Piper Parameters
- `--model amy.onnx` - Voice model file
- `--length_scale 0.85` - Speech speed (lower = faster, default = 1.0)
- `--output_raw` - Output raw PCM audio instead of WAV

### FFplay Parameters
- `-f s16le` - Format: signed 16-bit little-endian PCM
- `-ar 22050` - Audio rate: 22.05kHz sample rate
- `-ch_layout mono` - Channel layout: mono audio
- `-nodisp` - No display window
- `-autoexit` - Auto-exit when playback finishes

## Performance Metrics (from log output)

```
Real-time factor: 0.059
- Inference time: 0.103 seconds
- Audio duration: 1.753 seconds
- Loading time: 0.349 seconds (first run)
```

**Real-time factor of 0.059 means**: Audio generated ~17x faster than real-time playback

## Required Files (Windows)

```
piper/
├── piper.exe                          # Main executable
├── amy.onnx                           # Voice model
├── amy.onnx.json                      # Model metadata
├── onnxruntime.dll                    # ONNX runtime
├── onnxruntime_providers_shared.dll   # ONNX providers
├── piper_phonemize.dll                # Phonemization library
├── espeak-ng.dll                      # eSpeak-ng dependency
├── libtashkeel_model.ort              # Tashkeel model
└── espeak-ng-data/                    # eSpeak phoneme data
```

## Linux Integration for Clippy v2.0.0

### Installation

**Option 1: Pre-built binary**
```bash
# Download from GitHub releases
wget https://github.com/rhasspy/piper/releases/download/v1.2.0/piper_linux_x86_64.tar.gz
tar -xzf piper_linux_x86_64.tar.gz
sudo mv piper /usr/local/bin/
```

**Option 2: Python package (recommended for clippy)**
```bash
pip install piper-tts --break-system-packages
```

### Python Integration

```python
from piper import PiperVoice
import sounddevice as sd
import numpy as np

class PiperTTS:
    def __init__(self, model_path: str, sample_rate: int = 22050):
        self.model_path = model_path
        self.sample_rate = sample_rate
        self.voice = None
        
    def load(self):
        """Load voice model (lazy loading)"""
        self.voice = PiperVoice.load(self.model_path)
        
    def synthesize(self, text: str, speed: float = 1.0) -> np.ndarray:
        """
        Synthesize text to audio
        
        Args:
            text: Text to speak
            speed: Speech speed (1.0 = normal, 0.85 = faster)
            
        Returns:
            numpy array of PCM audio samples
        """
        if not self.voice:
            self.load()
            
        # Generate audio
        audio_data = self.voice.synthesize(
            text,
            length_scale=1.0/speed  # Piper uses inverse scale
        )
        
        return audio_data
    
    def speak(self, text: str, speed: float = 1.0, blocking: bool = True):
        """
        Synthesize and play audio
        
        Args:
            text: Text to speak
            speed: Speech speed multiplier
            blocking: Wait for playback to finish
        """
        audio = self.synthesize(text, speed)
        
        # Play using sounddevice
        sd.play(audio, self.sample_rate)
        
        if blocking:
            sd.wait()
    
    def save(self, text: str, output_path: str, speed: float = 1.0):
        """Save audio to WAV file"""
        import soundfile as sf
        audio = self.synthesize(text, speed)
        sf.write(output_path, audio, self.sample_rate)
```

### Usage in Clippy

```python
# src/clippy/voice/tts.py

import numpy as np
from pathlib import Path
from piper import PiperVoice
import sounddevice as sd

class TTSEngine:
    def __init__(self, config):
        self.model_path = Path(config.voice.tts_model_path)
        self.speed = config.voice.tts_speed
        self.sample_rate = config.voice.sample_rate
        self.voice = None
        
    async def initialize(self):
        """Load TTS model"""
        loop = asyncio.get_event_loop()
        self.voice = await loop.run_in_executor(
            None, 
            PiperVoice.load, 
            str(self.model_path)
        )
        
    async def speak(self, text: str, blocking: bool = True):
        """Async text-to-speech"""
        if not self.voice:
            await self.initialize()
            
        # Synthesize in thread pool (CPU-bound)
        loop = asyncio.get_event_loop()
        audio = await loop.run_in_executor(
            None,
            self._synthesize_sync,
            text
        )
        
        # Play audio
        sd.play(audio, self.sample_rate)
        
        if blocking:
            await loop.run_in_executor(None, sd.wait)
    
    def _synthesize_sync(self, text: str) -> np.ndarray:
        """Synchronous synthesis (runs in thread pool)"""
        return self.voice.synthesize(
            text,
            length_scale=1.0/self.speed
        )
```

## Model Configuration

### Model Storage Location
```
~/.local/share/clippy/models/piper/
├── en_US-lessac-medium.onnx
├── en_US-lessac-medium.onnx.json
├── en_US-amy-medium.onnx          # Your current model
└── en_US-amy-medium.onnx.json
```

### Model Metadata (amy.onnx.json equivalent)
```json
{
  "audio": {
    "sample_rate": 22050
  },
  "inference": {
    "noise_scale": 0.667,
    "length_scale": 1.0,
    "noise_w": 0.8
  },
  "phoneme_type": "espeak",
  "espeak": {
    "voice": "en-us"
  },
  "key": "en_US-amy-medium",
  "language": {
    "code": "en_US",
    "family": "en",
    "region": "US",
    "name_native": "English",
    "name_english": "English",
    "country_english": "United States"
  }
}
```

## Configuration in Clippy

### config.toml
```toml
[voice]
enabled = true
tts_engine = "piper"
tts_model_path = "~/.local/share/clippy/models/piper/en_US-amy-medium.onnx"
tts_speed = 1.18                    # 0.85 inverse = 1.18x speed
sample_rate = 22050
blocking_playback = false           # Don't wait for audio to finish
```

### Speed Mapping
```
length_scale (Piper) → speed (user-facing)
1.0   → 1.0x (normal)
0.85  → 1.18x (faster - your example)
0.75  → 1.33x (much faster)
1.25  → 0.8x (slower)
```

## Platform Differences

### Windows (Current)
- Binary: `piper.exe`
- Audio: Piped to `ffplay`
- Dependencies: DLLs bundled
- Output: Raw PCM → FFplay decoder

### Linux (Target)
- Binary: `piper` or Python package
- Audio: Direct `sounddevice` playback
- Dependencies: System libraries (espeak-ng)
- Output: NumPy array → sounddevice

## Model Download (for Clippy setup)

```python
# src/clippy/models/manager.py

PIPER_MODELS = {
    "en_US-amy-medium": {
        "url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx",
        "config_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/amy/medium/en_US-amy-medium.onnx.json",
        "size_mb": 63,
        "quality": "medium"
    },
    "en_US-lessac-medium": {
        "url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
        "config_url": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
        "size_mb": 63,
        "quality": "medium"
    }
}

async def download_piper_model(model_name: str):
    """Download Piper TTS model"""
    model_info = PIPER_MODELS[model_name]
    model_dir = Path.home() / ".local/share/clippy/models/piper"
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # Download .onnx
    # Download .onnx.json
    # Verify checksums
```

## CLI Usage Pattern for Clippy

```bash
# Voice mode with Piper backend
clippy --voice "What files are in this directory?"

# Adjust speed
clippy --voice --speed 1.2 "List running processes"

# Test TTS
clippy voice test "This is a test of the text to speech system"

# Configure voice
clippy config set voice.tts_speed 1.18
clippy config set voice.tts_model en_US-amy-medium
```

## Performance Expectations

Based on your Windows metrics:
- **Model load time**: ~350ms (first run, then cached)
- **Inference**: ~100ms for ~1.75s of audio
- **Real-time factor**: 0.06 (17x faster than real-time)
- **Latency**: ~450ms total (load + infer) for cold start
- **Latency**: ~100ms for warm inference

**For Clippy voice mode**:
- User speaks → STT (500-1000ms)
- LLM inference (1000-3000ms)
- TTS synthesis (100ms)
- Total round-trip: **1.6-4.1 seconds**

This is acceptable for voice assistant UX.



## Project Structure

```
clippy-cli/
├── README.md
├── CHANGELOG.md
├── MIGRATION.md                 # v1 → v2 migration guide
├── LICENSE
├── pyproject.toml
├── setup.py
│
├── src/
│   └── clippy/
│       ├── __init__.py
│       ├── __main__.py          # Entry point
│       ├── version.py
│       │
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── main.py          # Click command groups
│       │   ├── chat.py          # Interactive chat mode
│       │   ├── voice.py         # Voice mode commands
│       │   ├── daemon.py        # Daemon control commands
│       │   ├── config.py        # Config management commands
│       │   └── utils.py         # CLI helpers
│       │
│       ├── core/
│       │   ├── __init__.py
│       │   ├── session.py       # Session management
│       │   ├── context.py       # Context window handling
│       │   ├── memory.py        # Long-term memory
│       │   └── state.py         # Application state
│       │
│       ├── inference/
│       │   ├── __init__.py
│       │   ├── engine.py        # Main inference orchestrator
│       │   ├── ollama_client.py # Ollama API wrapper
│       │   ├── prompts.py       # Prompt templates
│       │   ├── tools.py         # Tool/function definitions
│       │   └── structured.py    # Structured output handling
│       │
│       ├── voice/
│       │   ├── __init__.py
│       │   ├── stt.py           # Speech-to-text (faster-whisper)
│       │   ├── tts.py           # Text-to-speech (piper-tts)
│       │   ├── wakeword.py      # Wake word detection (openWakeWord)
│       │   ├── vad.py           # Voice activity detection
│       │   └── audio.py         # Audio I/O utilities
│       │
│       ├── daemon/
│       │   ├── __init__.py
│       │   ├── service.py       # Main daemon service
│       │   ├── server.py        # IPC server (Unix socket)
│       │   ├── client.py        # IPC client
│       │   └── health.py        # Health checks
│       │
│       ├── tools/
│       │   ├── __init__.py
│       │   ├── registry.py      # Tool registration system
│       │   ├── shell.py         # Shell command execution
│       │   ├── files.py         # File operations
│       │   ├── system.py        # System queries
│       │   ├── search.py        # Man page search
│       │   └── validation.py    # Safety validation
│       │
│       ├── safety/
│       │   ├── __init__.py
│       │   ├── validator.py     # Command validation
│       │   ├── sandbox.py       # Execution sandboxing
│       │   ├── patterns.py      # Destructive pattern detection
│       │   └── confirmation.py  # User confirmation UI
│       │
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── database.py      # SQLite session storage
│       │   ├── vector_store.py  # Chromadb wrapper
│       │   ├── cache.py         # Disk cache
│       │   └── schemas.py       # Database schemas
│       │
│       ├── config/
│       │   ├── __init__.py
│       │   ├── manager.py       # Config loading/saving
│       │   ├── defaults.py      # Default configuration
│       │   ├── validation.py    # Config validation
│       │   └── migrations.py    # Config version migrations
│       │
│       ├── models/
│       │   ├── __init__.py
│       │   ├── manager.py       # Model download/management
│       │   ├── registry.py      # Available models
│       │   └── verifier.py      # Model hash verification
│       │
│       └── utils/
│           ├── __init__.py
│           ├── logging.py       # Structured logging setup
│           ├── paths.py         # Path resolution
│           ├── tokens.py        # Token counting
│           ├── formatting.py    # Output formatting
│           └── system.py        # System utilities
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py              # Pytest fixtures
│   │
│   ├── unit/
│   │   ├── test_session.py
│   │   ├── test_context.py
│   │   ├── test_inference.py
│   │   ├── test_tools.py
│   │   ├── test_safety.py
│   │   └── test_config.py
│   │
│   ├── integration/
│   │   ├── test_cli_flow.py
│   │   ├── test_voice_flow.py
│   │   ├── test_daemon.py
│   │   └── test_memory.py
│   │
│   └── fixtures/
│       ├── sample_sessions.json
│       ├── test_prompts.toml
│       └── mock_responses.json
│
├── docs/
│   ├── index.md
│   ├── installation.md
│   ├── quickstart.md
│   ├── configuration.md
│   ├── modes.md                 # CLI / Chat / Voice / Daemon
│   ├── tools.md                 # Available tools
│   ├── safety.md                # Safety mechanisms
│   ├── voice-setup.md           # Voice stack setup
│   ├── daemon-setup.md          # Daemon configuration
│   ├── troubleshooting.md
│   ├── architecture.md
│   ├── development.md
│   └── migration-v1-to-v2.md
│
├── scripts/
│   ├── setup-models.sh          # Download required models
│   ├── setup-voice.sh           # Install voice dependencies
│   ├── benchmark.py             # Performance benchmarks
│   └── test-hardware.py         # Hardware capability check
│
├── resources/
│   ├── prompts/
│   │   ├── system.toml          # System prompts
│   │   ├── tools.toml           # Tool-specific prompts
│   │   └── voice.toml           # Voice interaction prompts
│   │
│   ├── models/
│   │   └── .gitkeep             # User models stored here
│   │
│   └── systemd/
│       └── clippy-daemon.service
│
└── examples/
    ├── basic_usage.sh
    ├── voice_session.sh
    ├── custom_tools.py
    └── config_examples/
        ├── minimal.toml
        ├── voice_enabled.toml
        └── performance.toml
```

---

## File System Layout (Runtime)

### User Data Directory Structure

```
~/.local/share/clippy/
├── config.toml                  # Main configuration
├── state.json                   # Application state
│
├── sessions/
│   ├── 2024-02/
│   │   ├── session_001.db       # SQLite per session
│   │   ├── session_002.db
│   │   └── session_003.db
│   └── 2024-03/
│       └── session_004.db
│
├── memory/
│   ├── chromadb/                # Vector database
│   │   ├── chroma.sqlite3
│   │   └── embeddings/
│   ├── facts.json               # Extracted facts
│   └── preferences.json         # User preferences learned
│
├── models/
│   ├── whisper/
│   │   └── base.en.bin          # Whisper model
│   ├── piper/
│   │   ├── en_US-lessac-medium.onnx
│   │   └── en_US-lessac-medium.onnx.json
│   └── wakeword/
│       └── hey_clippy.onnx
│
├── cache/
│   ├── embeddings/              # Cached embeddings
│   ├── responses/               # Response cache
│   └── tools/                   # Tool result cache
│
├── logs/
│   ├── clippy.log               # Main log
│   ├── daemon.log               # Daemon-specific
│   ├── inference.log            # LLM inference
│   └── voice.log                # Voice processing
│
├── history/
│   ├── commands.log             # Command history
│   └── conversations.jsonl      # Conversation archive
│
└── daemon/
    ├── clippy.pid               # PID file
    ├── clippy.sock              # Unix socket
    └── health.json              # Health status
```

### Config Directory Structure

```
~/.config/clippy/
├── config.toml                  # User config (overrides)
├── tools.toml                   # Custom tool definitions
├── prompts.toml                 # Custom prompts
└── aliases.toml                 # Command aliases
```

---

## Configuration Schema

### Main Config (`config.toml`)

```toml
[general]
name = "Clippy"
version = "2.0.0"
first_run = false
check_updates = true

[model]
provider = "ollama"
name = "llama3.2:3b"
base_url = "http://localhost:11434"
timeout_seconds = 30
keep_alive = "5m"

[inference]
max_tokens = 1024
temperature = 0.7
top_p = 0.9
context_window = 4096
stream = true

[modes]
default = "cli"                  # cli | chat | voice | daemon
color_output = true
emoji = true
show_thinking = false

[chat]
multiline_input = false
history_size = 100
save_on_exit = true

[voice]
enabled = true
stt_engine = "faster-whisper"
stt_model = "base.en"
stt_device = "cpu"
tts_engine = "piper"
tts_model = "en_US-lessac-medium"
tts_speed = 1.0
sample_rate = 16000
push_to_talk_key = "ctrl+space"
beep_on_listen = true

[wakeword]
enabled = false                  # Manual opt-in
model = "hey_clippy"
sensitivity = 0.5
refractory_period_ms = 2000
audio_buffer_seconds = 3.0

[daemon]
auto_start = false
socket_path = "~/.local/share/clippy/daemon/clippy.sock"
pid_file = "~/.local/share/clippy/daemon/clippy.pid"
health_check_interval = 60
idle_timeout_minutes = 60
max_memory_mb = 8192

[memory]
enable_sessions = true
enable_long_term = true
max_context_turns = 10
summarize_old_context = true
embedding_model = "all-MiniLM-L6-v2"
embedding_device = "cpu"

[tools]
allow_execution = true
require_confirmation = true
sandbox_mode = false
allowed_paths = ["~", "/tmp"]
blocked_commands = [
    "rm -rf /",
    "dd if=/dev/zero of=/dev/sda",
    "chmod -R 777 /",
    "mkfs.*",
]
timeout_seconds = 60

[safety]
validate_commands = true
show_preview = true
auto_confirm = false
dangerous_command_patterns = [
    "\\brm\\s+(-rf|-fr)\\s+/",
    "\\bdd\\s+.*of=/dev/",
    "\\bchmod\\s+-R\\s+777",
]

[storage]
sessions_directory = "~/.local/share/clippy/sessions"
memory_directory = "~/.local/share/clippy/memory"
cache_directory = "~/.local/share/clippy/cache"
log_directory = "~/.local/share/clippy/logs"
max_session_age_days = 90
max_cache_size_mb = 1024

[logging]
level = "INFO"
format = "json"                  # json | text
file = "~/.local/share/clippy/logs/clippy.log"
rotate = "daily"
retention_days = 30
log_inference = true
log_user_input = false           # Privacy
log_tool_results = true

[performance]
lazy_load_models = true
model_unload_timeout = 300
enable_cache = true
cache_ttl_seconds = 3600
parallel_tool_execution = false

[privacy]
telemetry = false
log_conversations = true
log_commands = false
anonymous_metrics = false
```

---

## Database Schemas

### Session Database (`session_XXX.db`)

```sql
-- Session metadata
CREATE TABLE session_meta (
    id TEXT PRIMARY KEY,
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ended_at DATETIME,
    mode TEXT,  -- cli | chat | voice | daemon
    model TEXT,
    total_interactions INTEGER DEFAULT 0,
    total_tokens INTEGER DEFAULT 0
);

-- Conversation interactions
CREATE TABLE interactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    role TEXT CHECK(role IN ('user', 'assistant', 'system', 'tool')),
    content TEXT NOT NULL,
    tokens INTEGER,
    metadata JSON,  -- model version, latency, etc.
    FOREIGN KEY (session_id) REFERENCES session_meta(id)
);

CREATE INDEX idx_interactions_session ON interactions(session_id);
CREATE INDEX idx_interactions_timestamp ON interactions(timestamp);

-- Tool executions
CREATE TABLE tool_executions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    interaction_id INTEGER,
    tool_name TEXT NOT NULL,
    arguments JSON NOT NULL,
    result TEXT,
    success BOOLEAN,
    error TEXT,
    execution_time_ms INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (interaction_id) REFERENCES interactions(id)
);

CREATE INDEX idx_tool_exec_interaction ON tool_executions(interaction_id);
CREATE INDEX idx_tool_exec_tool ON tool_executions(tool_name);

-- Context snapshots (for debugging/replay)
CREATE TABLE context_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    interaction_id INTEGER,
    context_json JSON,
    token_count INTEGER,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (interaction_id) REFERENCES interactions(id)
);
```

### Memory Database (`memory/facts.db`)

```sql
-- Extracted facts
CREATE TABLE facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    category TEXT,  -- preference | knowledge | context
    confidence REAL DEFAULT 1.0,
    source_session_id TEXT,
    source_interaction_id INTEGER,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_accessed DATETIME,
    access_count INTEGER DEFAULT 0
);

CREATE INDEX idx_facts_category ON facts(category);
CREATE INDEX idx_facts_created ON facts(created_at);

-- User preferences
CREATE TABLE preferences (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    learned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    confidence REAL DEFAULT 1.0,
    source TEXT  -- explicit | inferred
);

-- Conversation summaries
CREATE TABLE summaries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT UNIQUE,
    summary TEXT NOT NULL,
    topics JSON,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

---

## Context File Structure

### System Prompt Context

**File**: `resources/prompts/system.toml`

```toml
[system]
identity = """
You are Clippy, a local AI assistant running on the user's Linux machine.
You help with command-line tasks, system administration, and general questions.
You have access to tools to execute commands, read files, and interact with the system.
Always prioritize safety and ask for confirmation before destructive operations.
"""

capabilities = """
You can:
- Execute shell commands (with user confirmation)
- Read and write files
- Search man pages and documentation
- Explain errors and suggest fixes
- Remember context from previous conversations
- Learn user preferences over time
"""

constraints = """
You must:
- Always validate commands before execution
- Never run destructive commands without explicit confirmation
- Respect file system permissions
- Stay within allowed directories
- Timeout long-running operations
- Handle errors gracefully
"""

personality = """
- Be concise and technical
- Use plain language, avoid jargon unless appropriate
- Show confidence but admit uncertainty
- Be proactive in suggesting solutions
- Respect user expertise level
"""

[voice]
personality = """
- Be more conversational in voice mode
- Keep responses brief (voice is slower to consume)
- Use natural speech patterns
- Confirm understanding before acting
- Announce what you're doing
"""

[tool_usage]
guidelines = """
When using tools:
1. Explain what you're about to do
2. Show the command/action before executing
3. Wait for confirmation if destructive
4. Report results clearly
5. Suggest next steps
"""
```

### Tool Definitions Context

**File**: `resources/prompts/tools.toml`

```toml
[execute_shell]
description = "Execute a shell command"
parameters = """
{
  "command": "string (required) - The shell command to execute",
  "working_dir": "string (optional) - Working directory",
  "timeout": "integer (optional) - Timeout in seconds"
}
"""
safety_level = "high"
requires_confirmation = true

[read_file]
description = "Read contents of a file"
parameters = """
{
  "path": "string (required) - File path to read",
  "max_bytes": "integer (optional) - Maximum bytes to read"
}
"""
safety_level = "low"
requires_confirmation = false

[write_file]
description = "Write content to a file"
parameters = """
{
  "path": "string (required) - File path to write",
  "content": "string (required) - Content to write",
  "mode": "string (optional) - Write mode: 'write' or 'append'"
}
"""
safety_level = "medium"
requires_confirmation = true

[search_man]
description = "Search man pages for a command"
parameters = """
{
  "command": "string (required) - Command to look up",
  "section": "integer (optional) - Man page section"
}
"""
safety_level = "low"
requires_confirmation = false

[list_directory]
description = "List contents of a directory"
parameters = """
{
  "path": "string (required) - Directory path",
  "show_hidden": "boolean (optional) - Show hidden files",
  "recursive": "boolean (optional) - Recursive listing"
}
"""
safety_level = "low"
requires_confirmation = false
```

---

## Architecture Diagram (ASCII)

```
┌─────────────────────────────────────────────────────────────────┐
│                         USER INTERFACES                          │
├──────────────┬──────────────┬──────────────┬────────────────────┤
│  CLI Mode    │  Chat Mode   │  Voice Mode  │  Daemon Mode       │
│  (one-shot)  │ (interactive)│  (PTT/auto)  │  (wake word)       │
└──────┬───────┴──────┬───────┴──────┬───────┴──────┬─────────────┘
       │              │              │              │
       └──────────────┴──────────────┴──────────────┘
                      │
       ┌──────────────▼──────────────┐
       │     CLI Command Router       │
       │   (Click command groups)     │
       └──────────────┬──────────────┘
                      │
       ┌──────────────▼──────────────┐
       │      Session Manager         │
       │  - Session lifecycle         │
       │  - Context assembly          │
       │  - State persistence         │
       └──────────────┬──────────────┘
                      │
       ┌──────────────▼──────────────┐
       │    Inference Engine          │
       │  - Prompt construction       │
       │  - Ollama communication      │
       │  - Response streaming        │
       │  - Tool call orchestration   │
       └──────┬───────────────┬───────┘
              │               │
    ┌─────────▼─────┐   ┌────▼─────────┐
    │  Memory Layer │   │  Tool Layer  │
    │  - Sessions   │   │  - Registry  │
    │  - Facts      │   │  - Execution │
    │  - Embeddings │   │  - Validation│
    └─────────┬─────┘   └────┬─────────┘
              │               │
    ┌─────────▼───────────────▼─────────┐
    │        Storage Layer               │
    │  - SQLite (sessions)               │
    │  - ChromaDB (vectors)              │
    │  - DiskCache (responses)           │
    └────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                      VOICE PIPELINE (Optional)                   │
├──────────────┬──────────────┬──────────────┬────────────────────┤
│  Wake Word   │     STT      │     Core     │       TTS          │
│ Detection    │  (Whisper)   │  Processing  │     (Piper)        │
│(openWakeWord)│              │              │                    │
└──────┬───────┴──────┬───────┴──────┬───────┴──────┬─────────────┘
       │              │              │              │
   Audio Stream → Transcription → Inference → Speech Synthesis
       ▲                                            │
       └────────────────────────────────────────────┘
                   Audio Output

┌─────────────────────────────────────────────────────────────────┐
│                       DAEMON MODE (Optional)                     │
├─────────────────────────────────────────────────────────────────┤
│  Background Service                                              │
│  - Unix socket IPC                                               │
│  - Wake word monitoring                                          │
│  - Health checks                                                 │
│  - Resource management                                           │
│  - Auto-restart on failure                                       │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Flow Diagrams

### CLI Mode Flow

```
User Input
    │
    ▼
┌─────────────────┐
│ Parse Arguments │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Create Session  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Load Context    │
│ - Config        │
│ - History       │
│ - Memory        │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Build Prompt    │
│ - System prompt │
│ - Context       │
│ - User input    │
│ - Tool defs     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Ollama Inference│
└────────┬────────┘
         │
         ▼
    Tool Call? ──No──> Format & Display
         │
        Yes
         │
         ▼
┌─────────────────┐
│ Validate Tool   │
│ Request Confirm │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Execute Tool    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Tool Result     │
│ Back to LLM     │
└────────┬────────┘
         │
         ▼
    Final Response
         │
         ▼
┌─────────────────┐
│ Save to Session │
│ Update Memory   │
└────────┬────────┘
         │
         ▼
    Display & Exit
```

### Voice Mode Flow

```
User Activates (PTT or Wake Word)
         │
         ▼
┌─────────────────┐
│ Start Recording │
│ (with VAD)      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Detect Speech   │
│ End (silence)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Whisper STT     │
│ Audio → Text    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Process via     │
│ Normal Flow     │
│ (see above)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Text Response   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Piper TTS       │
│ Text → Audio    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Play Audio      │
└────────┬────────┘
         │
         ▼
    Return to Listening
```

### Daemon Mode Flow

```
Daemon Start
    │
    ▼
┌─────────────────┐
│ Initialize      │
│ - Load models   │
│ - Start socket  │
│ - Setup logging │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Main Loop       │
│ ┌─────────────┐ │
│ │Wake Word    │ │
│ │Detection    │ │
│ └──────┬──────┘ │
│        │        │
│        ▼        │
│ ┌─────────────┐ │
│ │Health Check │ │
│ └──────┬──────┘ │
│        │        │
│        ▼        │
│ ┌─────────────┐ │
│ │IPC Handler  │ │
│ └──────┬──────┘ │
│        │        │
│        ▼        │
│ ┌─────────────┐ │
│ │Resource Mon │ │
│ └─────────────┘ │
└────────┬────────┘
         │
    Wake Word Detected
         │
         ▼
┌─────────────────┐
│ Voice Pipeline  │
│ (as above)      │
└────────┬────────┘
         │
         ▼
    Back to Main Loop
```

---

## Key Dependencies (`pyproject.toml`)

```toml
[project]
name = "clippy-cli"
version = "2.0.0"
description = "Local AI assistant powered by Ollama"
requires-python = ">=3.11"

dependencies = [
    # Core
    "click>=8.1.0",
    "rich>=13.0.0",
    "aiohttp>=3.9.0",
    "asyncio>=3.4.3",
    
    # Config & Data
    "tomli>=2.0.0",
    "tomli-w>=1.0.0",
    "pydantic>=2.0.0",
    
    # LLM
    "ollama>=0.1.0",
    
    # Voice
    "faster-whisper>=0.10.0",
    "piper-tts>=1.2.0",
    "openwakeword>=0.5.0",
    "sounddevice>=0.4.6",
    "soundfile>=0.12.1",
    "numpy>=1.24.0",
    
    # Storage
    "chromadb>=0.4.0",
    "diskcache>=5.6.0",
    "sentence-transformers>=2.3.0",
    
    # System
    "psutil>=5.9.0",
    "python-daemon>=3.0.0",
    
    # Logging
    "structlog>=23.0.0",
    
    # Utils
    "python-dotenv>=1.0.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-asyncio>=0.21.0",
    "pytest-cov>=4.1.0",
    "mypy>=1.5.0",
    "ruff>=0.1.0",
]

[project.scripts]
clippy = "clippy.cli.main:cli"

[tool.setuptools]
packages = ["clippy"]
package-dir = {"" = "src"}
```

---

## Installation & Setup Flow

### First-Time Setup

```bash
# 1. Install via pipx
pipx install clippy-cli

# 2. First run triggers setup wizard
clippy
> Welcome to Clippy v2.0.0
> Checking dependencies...
> ❌ Ollama not found
> 
> Would you like to install Ollama? [Y/n]
> 
> Installing Ollama...
> ✓ Ollama installed
> 
> Downloading default model (llama3.2:3b)...
> ✓ Model ready
> 
> Setup complete! Try: clippy "list files in current directory"

# 3. Optional: Enable voice
clippy voice setup
> Downloading Whisper model (base.en)...
> Downloading Piper voice (en_US-lessac-medium)...
> ✓ Voice mode ready
> 
> Test with: clippy --voice

# 4. Optional: Enable daemon/wake word
clippy daemon setup
> Downloading wake word model...
> Setting up systemd service...
> ✓ Daemon ready
> 
> Start with: clippy daemon start
```

---

## Migration Path from v1.0.0

### Breaking Changes Document

**File**: `MIGRATION.md`

```markdown
# Migration Guide: v1.0.0 → v2.0.0

## Breaking Changes

### Architecture
- **Deterministic behavior removed**: All responses now powered by LLM
- **Latency increased**: ~1-3s response time (was <100ms)
- **Resource requirements**: Minimum 8GB RAM, 4GB disk
- **Network dependency**: Requires Ollama (local, not cloud)

### Command Interface
- Commands remain the same, but behavior is non-deterministic
- Output format may vary between runs
- Exit codes less reliable for scripting

### Configuration
- New config location: `~/.local/share/clippy/config.toml`
- Old config (`~/.config/clippy.toml`) auto-migrated on first run
- Many new configuration options

### Removed Features
- Pattern-based explanations (now LLM-generated)
- Offline deterministic mode (requires Ollama)
- Guaranteed reproducibility

### New Features
- Conversational memory
- Voice interface
- Wake word daemon mode
- Context-aware responses
- Learning user preferences

## Migration Steps

1. **Backup v1 config**: `cp ~/.config/clippy.toml ~/clippy.toml.backup`
2. **Uninstall v1**: `pipx uninstall clippy-cli`
3. **Install v2**: `pipx install clippy-cli`
4. **Run setup**: `clippy` (first run triggers wizard)
5. **Test basic command**: `clippy "what is this directory?"`

## Compatibility

### Scripts Using Clippy
❌ **Not compatible**: Output format varies, exit codes unreliable
✅ **Alternative**: Use v1.x in parallel or rewrite for v2 semantics

### Automation
❌ **Not recommended**: LLM latency and non-determinism break automation
✅ **Alternative**: Use traditional CLI tools or keep v1.x installed

## Rollback

To revert to v1.x:
```bash
pipx uninstall clippy-cli
pipx install clippy-cli==1.0.0
```
```

---

This is your complete specification for Clippy v2.0.0 as a local AI runtime. Everything you need to drop into development and start building.



echo "This is a faster test." | piper.exe --model amy.onnx --length_scale 0.85 --output_raw | ffplay -f s16le -ar 22050 -ch_layout mono -nodisp -autoexit -



# Do not forget to have Initial setup, like first time setup, first time I launch 

# setting which can changed later on and make it intuitive and easy to navigate and change, it should feel advance and simple at the same time and should work 

