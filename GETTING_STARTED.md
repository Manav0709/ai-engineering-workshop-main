# Getting started (for a first-time user)

> **Python version: use Python 3.12 (64-bit).** 3.11 and 3.13 also work. **3.14, 3.15 or newer will not install** (`onnxruntime` has no build for them yet), and 3.10 or older is too old.
> Check with `python --version`. If it shows 3.14 or newer, install Python 3.12 from python.org next to it and run setup as `py -3.12 tasks.py setup` (`py --list` shows what is installed). `python tasks.py` prints a PYTHON CHECK line at the top that says whether the Python you ran is supported.

This guide gets you from a workshop laptop to a passing **smoke test**. It assumes you have used a terminal a few times, nothing more. Allow about 30 minutes, most of it waiting for downloads.

**Do this on Sunday evening, before Day 1.** If a step fails, do not fight it for long: note the exact message, check [docs/troubleshooting.md](docs/troubleshooting.md), and come to the 10 AM setup clinic on Monday.

## What you will need

| Item | Where it comes from |
|---|---|
| A Windows 11 workshop laptop with Python 3.12 (3.11 and 3.13 also work; not 3.14 or newer), Git, Node.js 22+ and VS Code | IT installs these; you need no admin rights for anything else |
| LibreOffice (optional, Day 5 PowerPoint option only) | Not needed for the checks. If IT has not installed it, the trainer renders your deck |
| Access to the repository | Client IT sends the link |
| Your team's **OpenAI key** and **Langfuse** keys | Handed out on Monday morning. Leave `.env` empty until then |

You do **not** need Docker, GNU Make, WSL or a GPU. Not sure what runs where? Read [docs/what-runs-where.md](docs/what-runs-where.md).

## Step 1. Open PowerShell and check the basics

Open **PowerShell** (Start menu, type PowerShell). Type each line and press Enter. You should see version numbers, not an error.

```powershell
python --version     # 3.11, 3.12 or 3.13 (3.12 is best)
git --version
node --version       # 22 or higher
```

> **A terminal** is the text window where you type commands. On the workshop laptops it is **PowerShell**. A line in a guide is something you type; the text after `#` is a comment, not part of the command.

If it says 3.14, 3.15 or higher, that Python is too new for this workshop (the README section "Which Python version" explains why). Run `py --list`: if 3.12 (or 3.11 or 3.13) is listed, use `py -3.12 tasks.py setup` in Step 3 instead of `python tasks.py setup`. If none is listed, tell IT before Monday.

If `python` opens the Microsoft Store or says it is not found, try `py --version`. If that works, type `py` wherever this guide says `python`. Otherwise tell IT. More in [docs/platform-windows.md](docs/platform-windows.md).

## Step 2. Get the code

```powershell
cd $HOME\Documents
git clone <the repository link IT sent you>
cd ai-engineering-workshop
```

`git clone` copies the repository to your laptop. `cd` moves you into its folder. Stay in this folder for everything that follows. Keep it on your own drive, not inside OneDrive.

## Step 3. Run the one-time setup

```powershell
python tasks.py setup
```

This creates a private Python environment in a folder called `.venv`, installs the exact package versions the workshop uses (each is checked against a fingerprint, so nothing unexpected can slip in), creates your `.env` file, and installs a safety check that stops you committing keys by mistake. It takes a few minutes. It ends with `Setup finished.`

You never need to "activate" anything: every `python tasks.py` command uses `.venv` for you. Run `python tasks.py` on its own to see every command.

## Step 4. Check the Day 2 model

```powershell
python tasks.py models
```

The small embedding model used on Day 2 ships inside the repository, so nothing is downloaded. This checks every file against its checksum and should end with `PASS`.

## Step 5. Check the tools, with no key needed

```powershell
python tasks.py test
python tasks.py smoke-mock
```

The tests run offline in seconds. The smoke test checks your tools and files against **simulated** models, so it needs no key. Read the output. `PASS` is good. `WARN` is worth reading but may not matter yet. `FAIL` must be fixed; the line under it tells you how.

## Step 6. Add your keys (Monday morning)

Keys are handed out on Monday morning. Open `.env` in VS Code:

```powershell
code .env
```

Fill in these lines, with **no spaces and no quotes**:

```
OPENAI_API_KEY=sk-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_BASE_URL=https://...
```

Rules for keys:
- They live **only** in `.env`. Never paste a key into code, a chat, an email, a ticket or a screenshot.
- `.env` is already ignored by git. The safety check also blocks a commit that contains a key. If it ever blocks you, believe it and remove the key.
- If you think a key has leaked, tell your team lead straight away so it can be replaced. That is a normal, blameless event.
- A ChatGPT account does not give API access, and personal keys must not be used.

## Step 7. Run the real smoke test

```powershell
python tasks.py smoke
```

This makes one tiny real call to each of the three models, checks the network addresses on the allow-list, runs the Day 2 model once, and checks Langfuse. A call costs a fraction of a cent. The prices in `config/models.yaml` are already filled in and dated.

When it ends with `SMOKE TEST PASSED`, you are ready. Send a screenshot of the result to the facilitator if asked (it contains no keys).

## Step 8. Try the lab once (optional)

```powershell
python tasks.py try-one-mock       # one invoice, simulated model, free
python tasks.py try-one            # the same with a real model, about a cent
```

Then read [labs/day1/README.md](labs/day1/README.md).

## If something goes wrong

1. Read the message. Most are written to tell you what to do.
2. Search for it in [docs/troubleshooting.md](docs/troubleshooting.md).
3. Still stuck? Copy the **whole** message (never a key) to the facilitator, or come to the 10 AM Monday clinic. If your laptop cannot run setup at all, you will pair with a teammate's laptop until it is fixed.
