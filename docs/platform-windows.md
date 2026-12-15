# Windows (the workshop laptops)

Everything runs in **PowerShell** with the Windows Python that IT installed. There is no WSL2, no GNU Make and no Docker: every command is `python tasks.py <task>`.

## Check what IT installed

```powershell
python --version     # 3.11 or later
git --version
node --version       # 22 or later
code --version       # VS Code
```

## Common snags

| What you see | Fix |
|---|---|
| `python` opens the Microsoft Store, or is not found | Try `py --version`. If it works, use `py tasks.py ...` everywhere. Otherwise ask IT to add Python to PATH |
| `setup` says Python is "too new", or pip says `Could not find a version that satisfies the requirement onnxruntime` | Your default Python is newer than the workshop supports (3.14 or later). Install Python 3.12 (64-bit) from python.org next to it and run `py -3.12 tasks.py setup`. Delete a half-built `.venv` first |
| Several Pythons are installed | Pick one for setup: `py -3.12 tasks.py setup`. Later commands use `.venv` automatically |
| `running scripts is disabled on this system` | Only `.ps1` scripts are blocked, and you do not need them: `python tasks.py ...` never activates the environment. If you want to activate it anyway: `Set-ExecutionPolicy -Scope Process RemoteSigned`, then `.venv\Scripts\Activate.ps1` (that window only) |
| Very slow installs or odd file errors | Clone into `Documents`, not into a OneDrive-synced folder |
| Paths with spaces | Put the path in quotes: `cd "C:\Users\Your Name\Documents"` |
| Pasting | Right-click pastes in PowerShell; Ctrl+V also works in Windows Terminal |

Open the repository in VS Code with `code .` from the repository folder.

Then go back to Step 2 in [GETTING_STARTED.md](../GETTING_STARTED.md).
