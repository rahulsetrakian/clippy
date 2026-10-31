# Changelog

## [2.0.0] - 2026-02-14

### 💥 Breaking Changes
- **Architecture Rewrite**: Transitioned from deterministic CLI tool to **AI-first Agent**.
- **Backend**: Removed Azure AI; replaced with **Ollama** (local).
- **Storage**: Added **ChromaDB** for vector memory.

### ✨ Added
- **Voice Stack**: Integrated `faster-whisper` (STT) and `piper-tts` (TTS).
- **Daemon**: Introduced `clippy.daemon` for background wake-word listening.
- **Memory**: Implemented `MemoryManager` for persistent fact storage.
- **Tools**: Added `write_file`, `read_file`, `list_directory`, `remember`.
- **Config CLI**: Added `clippy config set/get` for dynamic settings.
- **Setup Wizard**: Interactive `clippy setup` for first-time users.

### 🐛 Fixed
- Improved context pruning logic.
- Fixed session persistence issues with SQLite.

---

## [1.0.0] - 2026-01-25
- Initial release (Legacy).
