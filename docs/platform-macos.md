# macOS (trainer and spare laptops only; the workshop laptops are Windows)

1. Open **Terminal**.
2. Install Apple's command-line tools (gives you `git`): `xcode-select --install`
3. Install Python 3.12 (Homebrew: `brew install python@3.12`, or python.org). 3.11 and 3.13 also work; 3.14 or newer does not.
4. Check: `python3 --version`, `git --version`.
5. Run every command as `python3 tasks.py <task>`, for example `python3 tasks.py setup`. If several Pythons are installed, use the one you want for setup: `python3.12 tasks.py setup`.

No Docker or Make is needed. Then go back to Step 2 in [GETTING_STARTED.md](../GETTING_STARTED.md).
