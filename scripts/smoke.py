"""The smoke test: is this laptop ready for the workshop?

    python tasks.py smoke            # everything, including one tiny call to each real model
    python tasks.py smoke-mock       # tools and files only; calls no model

Every line is PASS, WARN or FAIL. A FAIL tells you what is wrong and how to fix it,
in plain words. WARN means "needed later in the week, not today".
Run it on the setup weekend, and again before each lab day.

It never prints your keys. It sends one short message ("Reply with the single
word OK") to each model, which costs a fraction of a cent.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import httpx

from aiw.config import (ConfigError, default_config_path, load_env, load_settings, load_specs,
                        placeholder_issues)
from aiw.providers import make_provider
from aiw.resilience import PermanentError, TransientError

counts = {"fail": 0, "warn": 0}


def ok(msg, fix=None):
    print(f"  PASS  {msg}")


def bad(msg, fix=None):
    counts["fail"] += 1
    print(f"  FAIL  {msg}")
    if fix:
        print(f"        fix: {fix}")


def warn(msg, fix=None):
    counts["warn"] += 1
    print(f"  WARN  {msg}")
    if fix:
        print(f"        fix: {fix}")


def section(title):
    print(f"\n{title}")


# ------------------------------------------------------------------ checks ---
def check_python():
    section("Python and packages")
    v = sys.version_info
    (ok if v >= (3, 11) else bad)(f"Python {v.major}.{v.minor}.{v.micro}" + ("" if v >= (3, 11) else " is too old"),
                                  None if v >= (3, 11) else "install Python 3.11 or newer (docs/troubleshooting.md)")
    in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
    (ok if in_venv else warn)("running inside the project's virtual environment" if in_venv else
                              "not running inside .venv", None if in_venv else "use `python tasks.py smoke` (it uses .venv for you)")
    for mod in ("openai", "pydantic", "yaml", "httpx", "langfuse", "pytest", "onnxruntime", "tokenizers", "numpy",
                "onnx", "mcp"):
        try:
            __import__(mod)
            ok(f"package '{mod}' is installed")
        except ImportError:
            bad(f"package '{mod}' is missing", "run `python tasks.py setup`")


def check_env(mock):
    section("Your .env file and keys")
    if not Path(".env").exists():
        bad(".env does not exist", "run `python tasks.py setup` (it creates it), then add your keys")
        return
    ok(".env exists")
    if mock:
        return
    for name in ("OPENAI_API_KEY",):
        v = os.environ.get(name, "")
        if not v:
            bad(f"{name} is empty", f"open .env and paste your team's key after {name}=  (no quotes, no spaces)")
        elif v != v.strip() or " " in v:
            bad(f"{name} has spaces in it", "remove spaces or quotes around the key in .env")
        elif not v.startswith("sk-"):
            warn(f"{name} does not start with sk- (is it the right key?)")
        else:
            ok(f"{name} is set ({len(v)} characters; value not shown)")


def models_hint(msg: str) -> str:
    m = msg.lower()
    if "401" in m or "incorrect api key" in m or "invalid_api_key" in m:
        return "the key was rejected: copy it again from your team's secret store; it must be YOUR TEAM's key"
    if "404" in m or "does not exist" in m or "not found" in m or "model_not_found" in m:
        return "this model is not enabled for your team's OpenAI project (ask the facilitator) or the id in config/models.yaml is wrong"
    if "temperature" in m:
        return "this model does not accept temperature: set `temperature: null` for it in config/models.yaml"
    if "reasoning" in m:
        return "this model does not accept a reasoning effort: set `reasoning: false` for it in config/models.yaml"
    if "budget" in m or "quota" in m:
        return "your team's budget is used up: tell the facilitator"
    if "403" in m:
        return "access denied: the model or the project is not enabled for your key (ask the facilitator)"
    return "see docs/troubleshooting.md"


def check_models(mock):
    section("Models" + (" (offline simulators)" if mock else ""))
    path = "config/models.mock.yaml" if mock else default_config_path()
    try:
        settings = load_settings()
        specs = load_specs(path, settings)
    except ConfigError as e:
        bad(str(e))
        return
    ok(f"{path} lists {len(specs)} models: {', '.join(s.name for s in specs)}")
    if len(specs) < 3:
        warn("the Day 1 lab needs three models")
    for s in specs:
        for issue in placeholder_issues(s):
            warn(f"{s.name}: {issue}", "edit config/models.yaml")
        if mock:
            continue
        try:
            c = make_provider(s).complete([{"role": "user", "content": "Reply with the single word OK."}],
                                          timeout=s.timeout_s)
            extra = f", {c.reasoning_tokens} thinking" if c.reasoning_tokens else ""
            if c.incomplete and not c.text:
                warn(f"{s.name} ({s.model}) answered but ran out of output tokens before replying{extra}",
                     "raise max_output_tokens for this model in config/models.yaml")
            else:
                ok(f"{s.name} ({s.model}) answered in {c.latency_s:.1f}s ({c.in_tokens} in / {c.out_tokens} out{extra})")
        except PermanentError as e:
            bad(f"{s.name}: {e}", models_hint(str(e)))
        except TransientError as e:
            bad(f"{s.name}: could not reach the API ({e})",
                "check your network, VPN and proxy; api.openai.com must be reachable (docs/troubleshooting.md)")
        except Exception as e:                                          # noqa: BLE001
            bad(f"{s.name}: {type(e).__name__}: {str(e)[:150]}", "see docs/troubleshooting.md")


def reach(host: str, required: bool, why: str):
    url = host if host.startswith("http") else f"https://{host}"
    name = re.sub(r"^https?://", "", url).split("/")[0]
    try:
        httpx.get(url, timeout=6, follow_redirects=False)
        ok(f"{name} is reachable ({why})")
    except httpx.ConnectError as e:
        text = str(e).lower()
        if "certificate" in text or "ssl" in text:
            (bad if required else warn)(f"{name}: certificate error ({why})",
                                        "a proxy is inspecting traffic: ask IT to install its root certificate, or exempt this domain")
        else:
            (bad if required else warn)(f"{name} is NOT reachable ({why})", "ask IT to allow this domain")
    except httpx.HTTPError as e:
        (bad if required else warn)(f"{name}: {type(e).__name__} ({why})", "check network/VPN; ask IT to allow this domain")


def check_network(mock):
    section("Network (the allow-list in the IT prerequisites)")
    reach("api.openai.com", not mock, "models, all five days")
    lf = os.environ.get("LANGFUSE_BASE_URL", "") or os.environ.get("LANGFUSE_HOST", "")
    if lf:
        reach(lf, False, "Langfuse tracing")
    else:
        warn("no Langfuse host set in .env: traces will be saved on your laptop only (runs/traces.jsonl)",
             "add LANGFUSE_* values from the keys IT sent you")
    reach("github.com", False, "code")
    reach("pypi.org", False, "Python packages: setup and fixes")
    reach("files.pythonhosted.org", False, "Python packages: downloads")
    reach("registry.npmjs.org", False, "Node packages: OpenCode and the MCP inspector")


def check_langfuse(mock):
    if mock:
        return
    pk, sk = os.environ.get("LANGFUSE_PUBLIC_KEY", ""), os.environ.get("LANGFUSE_SECRET_KEY", "")
    host = os.environ.get("LANGFUSE_BASE_URL", "") or os.environ.get("LANGFUSE_HOST", "")
    section("Langfuse tracing")
    if not (pk and sk and host):
        warn("Langfuse is not configured", "paste LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY and LANGFUSE_BASE_URL into .env")
        return
    try:
        from langfuse import Langfuse
        Langfuse(public_key=pk, secret_key=sk, base_url=host).auth_check()
        ok("Langfuse accepted your keys")
    except Exception as e:                                              # noqa: BLE001
        bad(f"Langfuse check failed ({type(e).__name__})", "keys or host are wrong, or the host is blocked. Re-copy all three values from IT")


def check_tools():
    section("Tools on your laptop")
    for cmd, args, needed, fix in [
        ("git", ["--version"], True, "install Git"),
        ("node", ["--version"], False, "ask IT: Node.js 22 or later (needed for OpenCode)"),
        ("soffice", ["--version"], False, "optional: LibreOffice only renders Day 5 decks to PDF; the deck checks run without it"),
    ]:
        if shutil.which(cmd) is None:
            (bad if needed else warn)(f"{cmd} not found", fix)
            continue
        out = subprocess.run([cmd, *args], capture_output=True, text=True).stdout.splitlines()
        ok(f"{cmd}: {out[0][:60] if out else 'installed'}")


def check_local_model():
    section("Day 2 local model (ships in the repo; nothing is downloaded)")
    from scripts.package_models import MODEL_DIR, check
    if not (MODEL_DIR / "manifest.json").exists():
        warn("the Day 2 model is not in models/all-MiniLM-L6-v2 yet", "needed from Day 2: tell the facilitator")
        return
    if check() != 0:
        bad("the Day 2 model files do not match their checksums", "re-clone the repository; never edit models/")
        return
    try:
        from labs.day2.embedder import LocalEmbedder
        v = LocalEmbedder().embed(["travel policy"])[0]
        ok(f"the Day 2 model runs offline ({len(v)} numbers per text)")
    except Exception as e:                                              # noqa: BLE001
        bad(f"the Day 2 model did not run ({type(e).__name__}: {str(e)[:100]})", "run python tasks.py setup again")


def check_repo():
    section("Repository hygiene")
    if Path(".git").exists():
        tracked = subprocess.run(["git", "ls-files", ".env"], capture_output=True, text=True).stdout.strip()
        (bad if tracked else ok)(".env is tracked by git!" if tracked else ".env is not tracked by git",
                                 "run `git rm --cached .env`, then tell the facilitator and rotate the key" if tracked else None)
        hook = Path(".git/hooks/pre-commit")
        (ok if hook.exists() else warn)("secret-check hook is installed" if hook.exists() else "secret-check hook is missing",
                                         None if hook.exists() else "run `python tasks.py hooks`")
    else:
        warn("this folder is not a git repository", "clone the repository with git instead of downloading a zip")
    req = Path("requirements.txt").read_text(encoding="utf-8") if Path("requirements.txt").exists() else ""
    (ok if "--hash=sha256:" in req else bad)("requirements.txt is hash-locked" if "--hash=sha256:" in req
                                             else "requirements.txt has no hashes")
    gi = Path(".gitignore").read_text(encoding="utf-8") if Path(".gitignore").exists() else ""
    (ok if re.search(r"(?m)^\.env$", gi) else bad)(".env is git-ignored" if re.search(r"(?m)^\.env$", gi)
                                                   else ".env is NOT git-ignored")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mock", action="store_true", help="do not call any real model; skip key checks")
    a = ap.parse_args(argv)
    load_env()
    print("SMOKE TEST" + (" (mock mode)" if a.mock else ""))
    check_python()
    check_env(a.mock)
    check_models(a.mock)
    check_network(a.mock)
    check_langfuse(a.mock)
    check_tools()
    check_local_model()
    check_repo()
    print(f"\n{'SMOKE TEST PASSED' if not counts['fail'] else 'SMOKE TEST FAILED'}: "
          f"{counts['fail']} failure(s), {counts['warn']} warning(s)")
    if counts["fail"]:
        print("Fix the FAIL lines (top to bottom) and run it again. Stuck? docs/troubleshooting.md, then ask the facilitator.")
    return 1 if counts["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
