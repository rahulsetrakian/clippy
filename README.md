# clippy 📎

> A Linux-first CLI assistant that actually helps you get shit done.

**clippy** is a modular, terminal-native helper designed for Linux and security workflows. It prioritizes **deterministic logic first** (parsing, heuristics, local knowledge) and uses **AI only to fill the gaps** when needed.

This is **not** a chatbot wrapper. It is a real CLI tool that respects Unix philosophy.

---

## Philosophy

- **Linux-first**
- **Local logic > AI**
- **AI is optional and explicit**
- **Modular & extensible**
- **Pipe / stdin / redirection friendly**
- **No GUI, no fluff**

If it breaks shell workflows, it doesn’t belong here.

---

## Project Structure

```
clippy/
├── clippy/
│   ├── __init__.py
│   ├── cli.py          # CLI entry point
│   ├── config.py       # ~/.config/clippy/config.yml
│   ├── core/           # Core subcommands
│   │   ├── explain.py  # Explain commands (hybrid logic + AI)
│   │   ├── why.py      # Diagnose errors
│   │   ├── note.py     # Knowledge base / Obsidian
│   │   ├── lab.py      # Automation / lab setup
│   │   └── gen.py      # Payload / snippet generators
│   └── utils/          # Shared helpers
│       ├── shell.py
│       ├── parsing.py
│       ├── fs.py
│       └── ai.py       # Gemini AI interface
├── pyproject.toml
└── README.md
```

---

## Installation (Development)

```bash
git clone <repo>
cd clippy
pip install -e .
```

---

## Commands

### `clippy explain`
Explain Linux commands and one-liners.

```bash
clippy explain "find / -perm -4000 2>/dev/null"
```

- Deterministic parsing first
- Shell-aware explanations
- Security context
- Gemini AI only if needed

---

### `clippy why`
Diagnose errors (pipe-aware).

```bash
gcc test.c 2>&1 | clippy why
```

---

### `clippy note`
Search and extend personal notes.

```bash
clippy note suid
```

---

### `clippy lab`
Automate lab environments.

```bash
clippy lab malware
```

---

### `clippy gen`
Generate payloads and snippets.

```bash
clippy gen reverse-shell bash
```

---

## AI Integration (Azure AI Inference / GitHub Models)

- Disabled by default (deterministic first)
- Uses `GITHUB_TOKEN` environment variable
- Powered by `microsoft/Phi-4` via GitHub Models

### API Key

**Linux / macOS**
```bash
export GITHUB_TOKEN="your_token_here"
```

**Windows (PowerShell)**
```powershell
$env:GITHUB_TOKEN="your_token_here"
```

### Configuration
Requires `~/.config/clippy/config.yml` to explicitly enable AI.

```yaml
ai:
  enabled: true
```

The file will be created automatically with `enabled: false` on first run.

Authentication uses `GITHUB_TOKEN` in `.env` or environment variables.

---

## Design Rules

- Standalone subcommands
- No hidden network calls
- Predictable output
- Script-friendly
- Safe failures

---

## Status

🚧 Early development

---

## License

MIT

---

## Why “clippy”?

Because this one is finally useful.
