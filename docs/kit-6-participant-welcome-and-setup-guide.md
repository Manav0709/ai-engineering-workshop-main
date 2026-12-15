# Participant Welcome and Setup Guide

**GenAI & Agentic AI Five-Day Workshop**
ENTERPRISE ENGINEERING PROGRAM | DELIVERY KIT

Ravi Parwan, Founder & Principal Consultant, Circlewise Consulting | circlewise.in
In association with Yung Minds

Edition: December 2026 (13 December 2026)

---

## Welcome

In five days you will build a working, measured and defended AI system for a fictional retailer. You will build things, break them on purpose, and prove what works with numbers. No machine-learning background is needed. You will write Python every day, use Git and call web APIs, and you will work in a team of five.

### What you will leave with

- A resilient model gateway and a model decision record backed by a three-model benchmark.
- A permission-aware knowledge search, measured on a golden question set and attacked.
- A tool-using agent with approvals, safe retries, crash recovery and a sandbox.
- An evaluation suite, a red-team report and a go or no-go release decision.
- A capstone you have built and defended to an assessor.

### The five days

| Day | Date | Theme | You build |
|---|---|---|---|
| 1 | Mon 14 Dec | Model intelligence, context engineering and AI system decisions | An extraction service behind a resilient gateway, with a three-model benchmark |
| 2 | Tue 15 Dec | Enterprise retrieval, knowledge systems and multimodal data | A permission-aware knowledge search, measured and attacked |
| 3 | Wed 16 Dec | Agent engineering, tool protocols and reliable execution | An operations agent with approvals, an idempotent refund and a sandbox |
| 4 | Thu 17 Dec | Production AI: security, evaluation and governance | An evaluation suite, a red-team report and a go or no-go decision |
| 5 | Fri 18 Dec | Capstone: build, test and defend | An end-to-end application for one of six business use cases, defended to an assessor |

All labs use the same fictional retailer and synthetic data. The models are three OpenAI models (gpt-6.1-terra, gpt-4o-mini and gpt-6-luna), reached through your team's own gateway.

The six capstone use cases are a service desk resolution agent, a software delivery agent, a quality engineering agent, a policy and knowledge agent, a PowerPoint agent that builds a client deck from a template and source documents, and a market research agent that writes a cited report on a company.

### A typical day (11 AM to 6 PM)

| Time | What happens |
|---|---|
| 11:00 to 11:15 AM | Warm-up: five recap questions and your questions from yesterday |
| 11:15 AM to 1:30 PM | Concepts and live demos, each segment ending in a check question; tea at 12:00 |
| 1:30 to 2:15 PM | Lunch |
| 2:15 to 5:35 PM | Team lab, with tea at 4:00 and a built-in debug buffer |
| 5:35 to 5:45 PM | Review: team results on screen |
| 5:45 to 6:00 PM | Reflection and the exit ticket: a short online form, linked in the Teams chat (paper is fine in the room) |

Day 1 is different: the morning starts with introductions and team formation, the concepts run until 3:05 PM (lunch at 1:30), and the lab runs 3:10 to 5:30 PM. Day 5 keeps the same hours and breaks but runs the capstone: two build sprints, failure drills, then 12-minute team defences to an assessor.

### Remote participants

Half of the cohort joins remotely. Everyone, in the room or remote, is in the workshop's Microsoft Teams meeting all week: the trainer's screen is shared there, questions and lab help go in the meeting chat or through Raise hand, and teams use the chat (and breakout rooms when asked) to work together. An IT colleague from Gemini Solutions is on the call all week for laptops, keys and network, and reads out remote questions.

---

## Your team and your role

You work in a team of five from Day 1. Teams are formed in the room on Monday morning, with a mix of experience and of in-room and remote participants. On Day 1 each team picks its capstone use case from the six and posts its choice in the Teams chat by 6 PM. Everyone writes code; each person also owns one part of the evidence and speaks about it in the defence.

| Role | What you own |
|---|---|
| Engineering | Gateway, agent and tools |
| Data or retrieval | Ingestion, search and the golden question set |
| Quality | Evaluation, drills and thresholds |
| Security or operations | Keys, permissions, sandbox, tracing and the runbook |
| Product or domain | The business problem, the metric and the value case |

### Ground rules

- Measure, do not just demonstrate: every lab ends with numbers.
- Review every line the coding agent writes. You are responsible for it.
- Keep keys in a .env file. Never share them or commit them.
- Use the synthetic data in the repository only. Never real customer records.
- Ask early: raise a hand or post in the Teams chat. Use the parking lot for off-topic questions.
- Be constructive: name what works, then the next improvement.

---

## Before Day 1

| Done | When | Task |
|---|---|---|
| ☐ | By 10:30 AM Monday 14 Dec | Complete the Readiness Assessment (Kit 7) at the online form link you received: on your own, from memory, about 60 minutes. Use your work email: you use the same one for the post-course assessment on Day 5 |
| ☐ | Sunday 13 Dec | Check your software (below). If anything is missing, IT installs it: do not work around it |
| ☐ | Sunday 13 Dec | Open the repository link from IT |
| ☐ | Sunday evening, or before 10 AM Monday | Run the setup checklist below (about 30 minutes) |
| ☐ | Optional | Read the two items under Pre-reading |
| ☐ | Monday 14 Dec | Bring your laptop and charger, with the repository set up, and join the Teams meeting by 11 AM |

If setup gets stuck, a setup clinic runs at 10 AM on Monday, before the workshop starts. Remote participants join the same Teams meeting as the workshop.

### Software you need

IT has installed these four on every workshop laptop. Nothing else in the workshop needs administrator rights.

| Software | Version | How to check (in PowerShell) | Who installs it |
|---|---|---|---|
| Python | 3.12, 64-bit (3.11 and 3.13 also work; 3.14 or later is too new) | `python --version` | IT |
| Git | Any recent version | `git --version` | IT |
| Visual Studio Code | Any recent version | Opens normally | IT |
| Node.js | 22 or later (v26 is fine) | `node --version` | IT |
| LibreOffice (optional) | Any recent version | `soffice --version` | Not needed for any check. IT may install it for the Day 5 PowerPoint option |

**Why not the newest Python?** One of the workshop's packages (`onnxruntime`, which runs the local embedding model) has no build for Python 3.14 or later yet, so setup stops on those versions and tells you what to do.

**LibreOffice is optional.** It only turns a PowerPoint deck into a PDF so you can look at it; the Day 5 deck checks run in Python without it. If your laptop does not have it, the trainer renders your deck for you on Friday.

You do not need Docker, GNU Make, WSL or a GPU. Every lab runs on Windows through Python, and the Day 3 sandbox runs as a restricted process. A laptop with 16 GB of RAM is recommended.

### Setup checklist

Open PowerShell in the folder where you keep your code, then run these steps in order. `GETTING_STARTED.md` in the repository walks through the same steps in more detail. Tick each step as you finish it.

| Done | Step | Command | You should see |
|---|---|---|---|
| ☐ | Clone the repository from the link IT sent | `git clone <link from IT>`, then `cd ai-engineering-workshop` | A folder containing `README.md`, `tasks.py` and `requirements.txt` |
| ☐ | Check your Python | `python tasks.py` | The first line reads `PYTHON CHECK: ... supported` |
| ☐ | Set up: builds the private environment (`.venv`), installs the pinned, hash-checked packages, creates your `.env` file and installs the check that stops keys being committed | `python tasks.py setup` | `Setup finished` |
| ☐ | Check the local embedding model that ships in the repository | `python tasks.py models` | `PASS`, with checksums matching |
| ☐ | Run the core tests | `python tasks.py test` | `127 passed` |
| ☐ | Run the offline smoke test (no key needed) | `python tasks.py smoke-mock` | `SMOKE TEST PASSED` (warnings are fine) |

If the PYTHON CHECK line or setup says your Python is too new, your laptop has more than one Python installed. Run `py -3.12 tasks.py setup` instead (or `py -3.11` or `py -3.13`, whichever `py --list` shows), then carry on with the checklist. If none of those is listed, come to the 10 AM clinic.

You do not need to activate the environment: every `python tasks.py` command uses the repository's own `.venv`. Leave the key in `.env` empty until Monday. Run `python tasks.py` on its own at any time to list every task.

### Good to know

- Your lab handbook (Kit 1: each day's steps, worksheet and acceptance list) and the templates behind each hand-in (Kit 3) are in the repository: `docs/kit-1-participant-lab-handbook.md` and `docs/kit-3-templates.md`.
- Everything in the repository runs offline with a fake provider, so you can practise before you have a key.
- The embedding model is inside the repository, so nothing is downloaded from Hugging Face.
- The exercise tests fail until you write the functions they test: that is expected.
- Versions are pinned. Do not upgrade packages unless the trainer says so.
- API keys are handed out on Monday morning by Gemini Solutions IT. Never paste a key into code, a prompt or a chat.
- Each evening there may be an optional stretch exercise; results go in a short form linked in the Teams chat. It is never graded.

### Pre-reading (optional, about an hour)

- [Structured model outputs](https://developers.openai.com/api/docs/guides/structured-outputs) (OpenAI API guide): how to get responses that follow a JSON schema, using Pydantic. The Day 1 lab starts here.
- [A practical guide to building agents](https://cdn.openai.com/business-guides-and-resources/a-practical-guide-to-building-agents.pdf) (OpenAI): when an agent is worth building, how to design one, and how guardrails and human review keep it safe. It previews Days 3 and 4.

---

## How you will be assessed

| Component | Weight | What counts |
|---|---|---|
| Daily knowledge checks | 10% | Warm-up and check questions, exit tickets |
| Daily lab deliverables | 30% | The lab hand-ins and acceptance checks, Days 1 to 4 |
| Individual contribution | 15% | Your role ownership in labs and capstone, commit history, trainer and teammate observation |
| Capstone system | 35% | A working application with evidence, scored out of 100 by an assessor |
| Capstone defence | 10% | Your presentation and answers to the three fixed questions |

The Readiness Assessment before Day 1 and a 20-question post-course assessment on Day 5 (an online form, about 20 minutes) measure what you learned during the week. They help us improve the course and are not part of your score.

### Certification levels

| Level | What it takes |
|---|---|
| Participant | Attend all sessions and complete the guided labs. |
| Practitioner | At least 70%, a contribution to a working capstone, and a pass on the individual evaluation. |
| Advanced Practitioner | At least 85%, lead a major capstone component, and show production, security and evaluation capability. |
| Internal AI Champion | Apply the learning to a real use case, document value and risk, and mentor a later cohort. |

### The non-negotiable rule

A team does not pass if its solution fails an essential security or approval requirement, however impressive the demonstration.

### After the five days

- Within 30 days you start a two to four week application sprint on an approved internal use case, with a mentor.
- Adoption, quality, time saved and error reduction are tracked up to 90 days.
- Your repository, evaluation sets and tools are a starting toolkit for your team.

---

## Frequently asked questions

| Question | Answer |
|---|---|
| Will I need to pay for API calls? | No. Team keys are provided on Monday. Please do not use personal keys, and note that a ChatGPT account does not give API access. |
| My laptop has no Docker. Is that a problem? | No. Docker is not used in this workshop. Every team runs the Day 3 sandbox as a restricted process (`python tasks.py sandbox`); containers and microVMs are explained in the Day 3 session as the production route. |
| Do I need GNU Make? | No. Every task runs as `python tasks.py <task>` on Windows. |
| Setup says my Python is too new. | Run `py -3.12 tasks.py setup`. If Python 3.11, 3.12 or 3.13 is not installed, come to the 10 AM clinic on Monday. |
| My commit was refused. | The check installed by setup stops any commit that contains a key or the `.env` file. Remove the key and commit again; never switch the check off. |
| I cannot install something without admin rights. | Tell IT; they install it for you. Do not work around the restriction. |
| Can I use my own company data? | No. The labs use the synthetic data in the repository only. |
| I have not done the Readiness Assessment yet. | Do it before 10:30 AM on Monday, or at the 10 AM clinic. It helps the trainer balance the teams at 11. |
| Setup failed on Sunday night. What now? | Come to the 10 AM setup clinic on Monday. Note the step and the error message. |
