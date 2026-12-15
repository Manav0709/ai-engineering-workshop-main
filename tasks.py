"""Every command for the workshop, on Windows, macOS and Linux. No GNU Make and no admin rights needed.

Run from the repository folder:
    python tasks.py                  list the tasks
    python tasks.py setup            first: create .venv and install the pinned, hash-checked packages
    python tasks.py smoke            then: check keys, models, network and tools
    python tasks.py exercises DAY=2  options are written NAME=value, as in: MODEL=mini TASK=T007 STEP=1 ARGS="--runs 1"

You never need to activate the virtual environment: every task runs the .venv Python directly.
This file uses only the Python standard library, so it works before setup has run.
"""
from __future__ import annotations

import glob
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
 

# Add the external SSL bootstrap folder to Python's import path. 
ssl_cert_dir = Path(r"C:\Users\Manav.sharma\Documents\SSL Certificate") 

if str(ssl_cert_dir) not in sys.path: 
    sys.path.insert(0, str(ssl_cert_dir)) 


# On Windows, configure the provided bootstrap before creating AWS clients. 
# This setup is skipped on Linux (for example, in Docker). 
import platform 
if platform.system() == "Windows": 
    from ssl_bootstrap import bootstrap_ssl 
    bootstrap_ssl() 

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) 

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
MOCK_CONFIG = "config/models.mock.yaml"
TEST_FILTER = ("not exercise and not accept_day1 and not accept_day2 and not accept_day3 "
               "and not accept_day4 and not accept_day5")


def venv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def need_venv() -> str:
    py = venv_python()
    if not py.exists():
        print("No virtual environment yet. Run:  python tasks.py setup")
        raise SystemExit(1)
    return str(py)


def run(cmd: list[str], env_extra: dict | None = None) -> int:
    env = os.environ.copy()
    env.update(env_extra or {})
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUTF8", "1")   # Windows: read and write files as UTF-8, not cp1252
    return subprocess.call(cmd, cwd=ROOT, env=env)


def py_module(module: str, *args: str, mock: bool = False) -> int:
    return run([need_venv(), "-m", module, *args], {"MODELS_CONFIG": MOCK_CONFIG} if mock else None)


def pytest(*args: str) -> int:
    return py_module("pytest", "-q", *args)


# ------------------------------------------------------------------ options -----
def extra(opts: dict) -> list[str]:
    """ARGS="..." passes extra arguments through to the program."""
    return shlex.split(opts["ARGS"], posix=os.name != "nt") if opts.get("ARGS") else []


def step(opts: dict) -> list[str]:
    return ["--step"] if opts.get("STEP") else []


def model_only(opts: dict) -> list[str]:
    return ["--model", opts["MODEL"]] if opts.get("MODEL") else []


def model_task(opts: dict) -> list[str]:
    out = []
    if opts.get("MODEL"):
        out += ["--model", opts["MODEL"]]
    if opts.get("TASK"):
        out += ["--task", opts["TASK"]]
    return out


# ------------------------------------------------------------------- setup ------
def python_version_problem(version=None, allow_any: bool = False) -> str | None:
    """A plain-English reason this Python cannot run the workshop, or None if it can.

    The pinned packages (onnxruntime in particular) have Windows builds for Python 3.11 to 3.13, which is what the
    workshop was tested on. Newer Pythons fail halfway through the install with a confusing message."""
    v = tuple(version or sys.version_info[:3])
    shown = ".".join(str(n) for n in v[:3])
    if v < (3, 11):
        return f"Python {shown} is too old for this workshop. Install Python 3.12 (64-bit) from python.org."
    if v >= (3, 14) and not allow_any:
        return (f"Python {shown} is too new for this workshop: some packages (onnxruntime) have no build for it yet. "
                "Install Python 3.12 (64-bit) from python.org next to it, then run:  py -3.12 tasks.py setup")
    return None


def t_setup(opts):
    """FIRST: create .venv, install pinned hash-locked packages, create .env"""
    problem = python_version_problem(allow_any=os.environ.get("AIW_ALLOW_ANY_PYTHON") == "1")
    if problem:
        print(problem + "\nSee docs/troubleshooting.md (section: Python version).")
        return 1
    if not venv_python().exists():
        rc = run([sys.executable, "-m", "venv", str(VENV)])
        if rc:
            return rc
    py = str(venv_python())
    rc = run([py, "-m", "pip", "install", "--disable-pip-version-check", "--require-hashes",
              "-r", "requirements.txt"])
    if rc:
        print("Install failed. Copy the whole message and see docs/troubleshooting.md. Never bypass the hash check.")
        return rc
    if not (ROOT / ".env").exists():
        shutil.copy(ROOT / ".env.example", ROOT / ".env")
        print("Created .env : leave the keys empty until they are handed out on Monday.")
    if (ROOT / ".git").exists():
        run([py, "-m", "pre_commit", "install"])
        print("Secret-check hook installed.")
    else:
        print("Not a git repository: skipping the secret-check hook (it is installed when you clone with git).")
    print("Setup finished. Next:  python tasks.py models   then   python tasks.py smoke")
    return 0


def t_hooks(opts):
    """install the pre-commit check that blocks keys and .env files from git"""
    if not (ROOT / ".git").exists():
        print("This folder is not a git repository. Clone the repo with git first.")
        return 1
    return py_module("pre_commit", "install")


def t_lock(opts):
    """TRAINER/IT ONLY: regenerate requirements.txt (exact versions + sha256 hashes)"""
    uv = shutil.which("uv")
    if not uv:
        print("uv is not installed. Trainer machine only:  pip install uv   then run this again.")
        return 1
    return run([uv, "pip", "compile", "requirements.in", "--universal", "--python-version", "3.11",
                "--generate-hashes", "-o", "requirements.txt"])


def t_models(opts):
    """check the Day 2 embedding model that ships in the repo (files and checksums; no download)"""
    return py_module("scripts.package_models", "--check")


def t_package_models(opts):
    """TRAINER ONLY: download all-MiniLM-L6-v2 once, split it for GitHub, write models/manifest.json"""
    py = str(venv_python()) if venv_python().exists() else sys.executable   # the .venv has truststore
    return run([py, "-m", "scripts.package_models", *extra(opts)])


# ------------------------------------------------------------------- checks -----
def t_smoke(opts):
    """SECOND: does everything work? (keys, models, network, tools). Run before every lab day"""
    return py_module("scripts.smoke")


def t_smoke_mock(opts):
    """the smoke test without calling any real model (tools and files only)"""
    return py_module("scripts.smoke", "--mock")


def t_test(opts):
    """run the unit tests (offline, free, takes seconds)"""
    return pytest("-m", TEST_FILTER)


def t_exercises(opts):
    """tests for the exercises you must complete (they FAIL until you do). Use DAY=2 for one day"""
    target = [f"labs/day{opts['DAY']}"] if opts.get("DAY") else []
    return pytest("-m", "exercise", *target)


def _accept(day):
    def task(opts):
        return pytest("-m", f"accept_day{day}")
    task.__doc__ = f"Day {day}: are all the acceptance conditions met?"
    return task


# -------------------------------------------------------------------- day 1 -----
def t_try_one(opts):
    """Day 1: run ONE invoice through the real pipeline. Options: MODEL=mini TASK=T007"""
    return py_module("labs.day1.try_one", *model_task(opts))


def t_try_one_mock(opts):
    """Day 1: the same, offline with the simulator (no key, no cost)"""
    return py_module("labs.day1.try_one", *model_task(opts), mock=True)


def t_rehearse(opts):
    """Day 1: the whole benchmark offline with simulated models (no key, no cost)"""
    return py_module("labs.day1.benchmark", "--runs", "3", "--routed", mock=True)


def t_benchmark(opts):
    """Day 1: the REAL benchmark, 3 models x 3 runs, plus the routed gateway (costs money). ARGS="--max-spend-usd 5" """
    return py_module("labs.day1.benchmark", "--runs", "3", "--routed", *extra(opts))


def t_drill(opts):
    """Day 1: break the primary model on purpose; watch breaker and fallback (real fallback)"""
    return py_module("labs.day1.drill")


def t_drill_mock(opts):
    """Day 1: the same drill fully offline"""
    return py_module("labs.day1.drill", mock=True)


def t_cost(opts):
    """Day 1: cost per 1,000 tasks from the latest benchmark. ARGS="--fix-cost 0.50" """
    return py_module("labs.day1.cost", *extra(opts))


def t_cache_check(opts):
    """Day 1: prompt caching measured, stable prefix first vs last (a few cents). Default luna; MODEL=terra for the biggest saving"""
    return py_module("labs.day1.caching", *model_only(opts))


def t_cache_check_mock(opts):
    """Day 1: the same caching check offline with the simulator (no key, no cost)"""
    return py_module("labs.day1.caching", "--mock", *model_only(opts))


def t_cache_probe(opts):
    """For IT and the facilitator: does this key get prompt-cache hits, model by model? (about $0.02). ARGS="--models mini,luna,terra" """
    return py_module("scripts.cache_probe", *extra(opts))


def t_quantize(opts):
    """Day 1: make an 8-bit copy of the local model and compare size, speed and search results (offline)"""
    return py_module("labs.day1.quantize", *extra(opts))


def t_demo_tokens(opts):
    """Day 1 demo: guess the token count (offline). STEP=1 pauses between beats"""
    return py_module("demos.day1.tokens", *step(opts), *extra(opts))


def t_demo_cost(opts):
    """Day 1 demo: cost per correct task (offline). ARGS="--accuracy 0.9 --fix-cost 5" """
    return py_module("demos.day1.cost_per_correct", *step(opts), *extra(opts))


def t_demo_breaker(opts):
    """Day 1 demo: no breaker yet, then live-code one (offline). ARGS="--speed 3" """
    return py_module("demos.day1.breaker_starter", *extra(opts))


def t_demo_breaker_final(opts):
    """Day 1 demo: the finished breaker, the fallback if live coding goes wrong"""
    return py_module("demos.day1.breaker_final", *extra(opts))


def t_demo_contracts(opts):
    """Day 1 demo: schema, repair, fail safe on four dev-set invoices (real model, a few cents)"""
    return py_module("demos.day1.contracts", *step(opts), *extra(opts))


def t_demo_contracts_mock(opts):
    """Day 1 demo: the same, offline with the simulator"""
    return py_module("demos.day1.contracts", *step(opts), *extra(opts), mock=True)


def t_dataset(opts):
    """TRAINER ONLY: regenerate the Day 1 datasets (participants must not)"""
    return (py_module("scripts.make_dataset")
            or py_module("scripts.make_dataset", "777", "dev_tasks.jsonl"))


def t_clean_runs(opts):
    """delete logs and results from earlier runs (start the numbers afresh)"""
    removed = 0
    for pattern in ("runs/*.jsonl", "results/*.json", "results/*.md"):
        for f in glob.glob(str(ROOT / pattern)):
            os.remove(f)
            removed += 1
    print(f"Removed {removed} file(s) from runs/ and results/.")
    return 0


# -------------------------------------------------------------------- day 2 -----
def t_demo_metrics(opts):
    """Day 2 demo: recall@k, MRR and judge kappa (deck slides 25 to 28), offline"""
    return py_module("demos.day2.metrics")


def t_demo_fusion(opts):
    """Day 2 demo: keyword and meaning search merged with RRF (slides 11 to 13), offline"""
    return py_module("demos.day2.fusion")


def t_demo_permissions(opts):
    """Day 2 demo: why the permission filter sits inside the query (slides 20 to 21), offline"""
    return py_module("demos.day2.permissions")


def t_eval_day2(opts):
    """Day 2: run the golden set through your search, results/day2_eval.json. VARIANT=all compares four"""
    variant = ["--variant", opts["VARIANT"]] if opts.get("VARIANT") else []
    return py_module("labs.day2.run_eval", *variant, *extra(opts))


def t_ocr_day2(opts):
    """Day 2: read the two scanned items with gpt-4o-mini image input and add them to the corpus (a few cents)"""
    return py_module("labs.day2.ocr", *model_only(opts))


def t_ocr_day2_mock(opts):
    """Day 2: the same OCR step offline with the simulator (no key, no cost)"""
    return py_module("labs.day2.ocr", "--mock")


# -------------------------------------------------------------------- day 3 -----
def t_mcp_day3(opts):
    """Day 3: start your MCP server over stdio, list and call its tools, write results/mcp_check.md (offline)"""
    return py_module("labs.day3.mcp_check")


def t_mcp_server(opts):
    """Day 3: run the MCP server on stdio (for an MCP host or the inspector; Ctrl+C to stop)"""
    return py_module("labs.day3.mcp_server")


def t_demo_loop(opts):
    """Day 3 demo: an agent is a loop; budgets and loop detection (deck slides 4 to 6, 8), offline"""
    return py_module("demos.day3.loop", *extra(opts))


def t_demo_idempotency(opts):
    """Day 3 demo: a refund timeout, with and without an idempotency key (slides 22 to 23), offline"""
    return py_module("demos.day3.idempotency")


def t_demo_checkpoint(opts):
    """Day 3 demo: crash and resume without repeating a write (slides 20 and 23), offline"""
    return py_module("demos.day3.checkpoint")


def t_run_day3(opts):
    """Day 3: run the three scripted tasks through your tools and write results/day3_traces.jsonl"""
    return py_module("labs.day3.run_day3")


def t_sandbox(opts):
    """Day 3: run the sandbox probes in the restricted process and write results/sandbox_proof.md"""
    return py_module("labs.day3.sandbox.restricted_run", "--proof", *extra(opts))


# -------------------------------------------------------------------- day 4 -----
def t_demo_gates(opts):
    """Day 4 demo: quality thresholds and absolute safety gates (deck slides 9 and 10), offline"""
    return py_module("demos.day4.gates")


def t_demo_redaction(opts):
    """Day 4 demo: masking personal data before logs (deck slides 20 and 21), offline"""
    return py_module("demos.day4.redaction")


def t_demo_cascade(opts):
    """Day 4 demo: routing cascade cost (deck slides 29 and 30), offline"""
    return py_module("demos.day4.cascade")


def t_demo_trifecta(opts):
    """Day 4 demo: the lethal trifecta (deck slide 14), offline"""
    return py_module("demos.day4.trifecta")


def t_run_day4(opts):
    """Day 4: scenario suite, gates, and results/day4_eval.json (each run is added to day4_history.jsonl)"""
    return py_module("labs.day4.run_day4")


def t_drift_day4(opts):
    """Day 4: drift between runs, with an alert (exit code 1) beyond the thresholds. ARGS="--simulate" """
    return py_module("labs.day4.drift", *extra(opts))


# -------------------------------------------------------------------- day 5 -----
def t_demo_value(opts):
    """Day 5 demo: the value model and break-even (deck slides 6 and 7), offline"""
    return py_module("demos.day5.value_model")


def t_demo_defence_clock(opts):
    """Day 5 demo: the 12-minute defence and the two-room schedule (deck slide 17), offline"""
    return py_module("demos.day5.defence_clock", *extra(opts))


def t_demo_rubric(opts):
    """Day 5 demo: the 100-point rubric and its anchors (deck slide 19), offline"""
    return py_module("demos.day5.rubric")


def t_run_day5(opts):
    """Day 5: run the six production readiness drills, writes results/day5_drills.json"""
    return py_module("labs.day5.drills.run_drills")


def t_check_deck(opts):
    """Day 5 PowerPoint option: template, limits, grounding and brief check. ARGS="deck.pptx --brief b01" """
    return py_module("labs.day5.options.powerpoint_agent.checks", *extra(opts))


def t_render_deck(opts):
    """Day 5 PowerPoint option, optional: render a deck to PDF with LibreOffice, if installed. ARGS="deck.pptx" """
    return py_module("labs.day5.options.powerpoint_agent.render", *extra(opts))


def t_check_report(opts):
    """Day 5 market research option: check a report, or score answers. ARGS="report.md" or ARGS="--answers f.jsonl" """
    return py_module("labs.day5.options.market_research_agent.checks", *extra(opts))


SECTIONS = [
    ("Setup", [("setup", t_setup), ("models", t_models), ("hooks", t_hooks)]),
    ("Checks", [("smoke", t_smoke), ("smoke-mock", t_smoke_mock), ("test", t_test),
                ("exercises", t_exercises), ("clean-runs", t_clean_runs), ("cache-probe", t_cache_probe)]),
    ("Day 1", [("try-one", t_try_one), ("try-one-mock", t_try_one_mock), ("rehearse", t_rehearse),
               ("benchmark", t_benchmark), ("drill", t_drill), ("drill-mock", t_drill_mock), ("cost", t_cost),
               ("accept-day1", _accept(1)), ("demo-tokens", t_demo_tokens), ("demo-cost", t_demo_cost),
               ("demo-breaker", t_demo_breaker), ("demo-breaker-final", t_demo_breaker_final),
               ("demo-contracts", t_demo_contracts), ("demo-contracts-mock", t_demo_contracts_mock),
               ("cache-check", t_cache_check), ("cache-check-mock", t_cache_check_mock), ("quantize", t_quantize)]),
    ("Day 2", [("eval-day2", t_eval_day2), ("accept-day2", _accept(2)), ("ocr-day2", t_ocr_day2),
               ("ocr-day2-mock", t_ocr_day2_mock), ("demo-metrics", t_demo_metrics),
               ("demo-fusion", t_demo_fusion), ("demo-permissions", t_demo_permissions)]),
    ("Day 3", [("run-day3", t_run_day3), ("sandbox", t_sandbox), ("mcp-day3", t_mcp_day3),
               ("mcp-server", t_mcp_server), ("accept-day3", _accept(3)),
               ("demo-loop", t_demo_loop), ("demo-idempotency", t_demo_idempotency),
               ("demo-checkpoint", t_demo_checkpoint)]),
    ("Day 4", [("run-day4", t_run_day4), ("drift-day4", t_drift_day4), ("accept-day4", _accept(4)), ("demo-gates", t_demo_gates),
               ("demo-redaction", t_demo_redaction), ("demo-cascade", t_demo_cascade),
               ("demo-trifecta", t_demo_trifecta)]),
    ("Day 5", [("run-day5", t_run_day5), ("accept-day5", _accept(5)), ("demo-value", t_demo_value),
               ("demo-defence-clock", t_demo_defence_clock), ("demo-rubric", t_demo_rubric),
               ("check-deck", t_check_deck), ("render-deck", t_render_deck), ("check-report", t_check_report)]),
    ("Trainer and IT only", [("lock", t_lock), ("dataset", t_dataset), ("package-models", t_package_models)]),
]
TASKS = {name: fn for _, items in SECTIONS for name, fn in items}


def python_line(version=None) -> str:
    """One line for the top of the help: is this Python one the workshop supports?"""
    v = tuple(version or sys.version_info[:3])
    shown = ".".join(str(n) for n in v[:3])
    problem = python_version_problem(v)
    if problem:
        return "PYTHON CHECK: " + problem
    note = "" if v[:2] == (3, 12) else " (3.12 is the tested choice)"
    return f"PYTHON CHECK: Python {shown} is supported{note}. The workshop needs 3.11, 3.12 or 3.13, 64-bit."


def show_help() -> int:
    print(python_line() + "\n")
    print("Usage: python tasks.py <task> [NAME=value ...]\n")
    for title, items in SECTIONS:
        print(title)
        for name, fn in items:
            print(f"  python tasks.py {name:<20} {(fn.__doc__ or '').strip()}")
        print()
    return 0


def parse(argv: list[str]) -> tuple[str | None, dict]:
    name, opts = None, {}
    for a in argv:
        if "=" in a and a.split("=", 1)[0].isupper():
            k, v = a.split("=", 1)
            opts[k] = v
        elif name is None:
            name = a
        else:
            print(f"Unexpected argument {a!r}. Options are written NAME=value, for example DAY=2.")
            raise SystemExit(2)
    return name, opts


def main(argv: list[str] | None = None) -> int:
    name, opts = parse(sys.argv[1:] if argv is None else argv)
    if name in (None, "help", "-h", "--help"):
        return show_help()
    if name not in TASKS:
        print(f"Unknown task {name!r}. Run  python tasks.py  to see the list.")
        return 2
    return TASKS[name](opts) or 0


if __name__ == "__main__":
    raise SystemExit(main())
