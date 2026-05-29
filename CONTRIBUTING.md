# Contributing to ADVENT 2.0

Thank you for your interest in contributing! This document covers setup, standards, and how to submit changes.

## Table of contents

- [Code of conduct](#code-of-conduct)
- [How can I contribute?](#how-can-i-contribute)
- [Development setup](#development-setup)
- [Coding standards](#coding-standards)
- [Submitting changes](#submitting-changes)
- [Reporting bugs](#reporting-bugs)
- [Suggesting features](#suggesting-features)

## Code of conduct

Be respectful and constructive in all interactions.

## How can I contribute?

1. **Bug fixes** — Fix issues reported on GitHub
2. **New features** — Add automation modules or capabilities
3. **Documentation** — Improve README, FUNCTIONS.md, or comments
4. **Testing** — Manual or automated tests for existing features
5. **Optimization** — Performance or code quality improvements

## Development setup

### Prerequisites

- Windows 10/11
- Python 3.8+
- Node.js 18+
- Git
- Gemini API key for testing

### Setup steps

1. **Fork** the repository on GitHub

2. **Clone your fork**:

```bash
git clone https://github.com/YOUR_USERNAME/ADVENT-2.0.git
cd ADVENT-2.0
```

3. **Add upstream remote**:

```bash
git remote add upstream https://github.com/ORIGINAL_OWNER/ADVENT-2.0.git
```

4. **Create a virtual environment** (recommended):

```powershell
python -m venv venv
venv\Scripts\activate
```

5. **Run setup**:

```powershell
.\setup.ps1
```

6. **Configure `.env`** with your API keys

7. **Run ADVENT**:

```powershell
python main.py
```

## Coding standards

### Python

- Follow PEP 8 (4 spaces, ~100 char lines)
- Use descriptive names and docstrings on public functions/classes
- Match existing module layout and import style

### Code organization

| Directory | Purpose |
|-----------|---------|
| `automation/` | New automation modules |
| `brain/` | AI/ML and parsing |
| `voice/` | Speech I/O |
| `memory/` | Database and context |
| `widget/` | Electron UI |

### Naming

- Files: `lowercase_with_underscores.py`
- Classes: `PascalCase`
- Functions: `snake_case`
- Constants: `UPPER_CASE`

## Submitting changes

### Branch naming

- `feature/add-spotify-integration`
- `fix/whatsapp-message-bug`
- `docs/improve-setup-guide`

### Commit messages

Write clear messages focused on **why** the change was made:

```
Add Spotify playback control feature

- Implement play/pause/skip commands
- Update intents.json with new patterns
```

### Pull request process

1. Create a branch: `git checkout -b feature/your-feature-name`
2. Make changes and commit
3. Push to your fork: `git push origin feature/your-feature-name`
4. Open a Pull Request on GitHub with:
   - What changed and why
   - How to test
   - Screenshots for UI changes
   - Related issue numbers

## Reporting bugs

Check existing [Issues](https://github.com/YOUR_USERNAME/ADVENT-2.0/issues) first.

Include:

- Steps to reproduce
- Expected vs actual behavior
- OS, Python version, and ADVENT version
- Console output or `widget/advent_widget.log` if relevant

## Suggesting features

Describe the feature, use case, and proposed behavior. Mockups or examples help.

## Adding new automation modules

1. Create a file in `automation/`
2. Follow existing module patterns
3. Wire it up in `main.py`
4. Add intent patterns in `generate_intents.py`
5. Run `python generate_intents.py`
6. Update `FUNCTIONS.md`

## Adding new intents

1. Edit `generate_intents.py`
2. Run `python generate_intents.py`
3. Add a handler in `main.py` → `handle()`
4. Document in `FUNCTIONS.md`
5. Test with voice and widget chat

## Questions?

1. Read the README and FUNCTIONS.md
2. Search closed issues
3. Open a new issue or discussion on GitHub

Thank you for contributing to ADVENT 2.0!
