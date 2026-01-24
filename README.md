# clippy 🖇️

> A Linux-first CLI assistant that actually helps you get shit done.

**clippy** is a modular, terminal-native helper designed for Linux and security workflows.  
It prioritizes **deterministic logic first** (parsing, heuristics, local knowledge) and uses **AI only to fill the gaps** when needed.

This is **not** a chatbot wrapper.  
It is a real CLI tool that respects Unix philosophy.

---

## ✨ Philosophy

- 🐧 **Linux-first**
- 🧠 **Local logic > AI**
- 🔌 **AI is optional**
- 🧱 **Modular & extensible**
- 📎 **Pipe / stdin / redirection friendly**
- 🚫 No GUI, no fluff

If it breaks shell workflows, it doesn’t belong here.

---

## 📂 Project Structure

```
clippy/
├── clippy/
│   ├── __init__.py
│   ├── cli.py          # CLI entry point
│   ├── config.py       # ~/.config/clippy/config.yml
│   ├── core/           # Core subcommands
│   │   ├── explain.py  # Explain commands
│   │   ├── why.py      # Diagnose errors
│   │   ├── note.py     # Knowledge base / Obsidian
│   │   ├── lab.py      # Automation / lab setup
│   │   └── gen.py      # Payload / snippet generators
│   └── utils/          # Shared helpers
│       ├── shell.py
│       ├── parsing.py
│       └── fs.py
├── pyproject.toml
└── README.md
```

---

## 🚀 Installation (Dev)

```bash
git clone <repo>
cd clippy
pip install -e .
```

This installs `clippy` as a system-wide command.

---

## 🧠 Commands (Planned & In-Progress)

### `clippy explain`
Explain Linux commands and one-liners.

```bash
clippy explain "find / -perm -4000 2>/dev/null"
```

- Breaks down flags
- Explains intent
- Highlights security context
- Uses AI only if local parsing is insufficient

---

### `clippy why`
Diagnose errors (pipe-aware).

```bash
gcc test.c 2>&1 | clippy why
```

- Matches common Linux errors
- Suggests fixes
- AI fallback for unknown cases

---

### `clippy note`
Search and extend personal notes (Obsidian-friendly).

```bash
clippy note suid
```

---

### `clippy lab`
Automate lab environments.

```bash
clippy lab malware
```

Creates directories, launches tools, starts logging.

---

### `clippy gen`
Generate payloads, snippets, and templates.

```bash
clippy gen reverse-shell bash
```

---

## 🤖 AI Integration

AI is:
- **Disabled by default**
- **Configurable**
- **Never required**

Config lives at:

```
~/.config/clippy/config.yml
```

Clippy always tries:
1. Local heuristics
2. Known patterns
3. AI (only if enabled)

---

## 🛠️ Design Rules

- Each subcommand must work **standalone**
- No hidden network calls
- Clear exit codes
- Scriptable output
- Predictable behavior

---

## 📌 Status

🚧 **Early development**  
The foundation is being built carefully to avoid tech debt.

---

## 🧾 License

MIT (for now)

---

## 🖇️ Why “clippy”?

Because this one is finally useful.
