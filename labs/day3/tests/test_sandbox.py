"""Quick offline checks that the restricted-process sandbox refuses what it should. Provided."""
from labs.day3.sandbox.restricted_run import REPO, judge, run_restricted


def test_allowed_work_runs():
    r = run_restricted("open('a.txt', 'w').write('hi')\nprint('OK', open('a.txt').read())", timeout_s=20)
    assert judge("allowed", r)[0] == "PASS", r.stderr


def test_host_file_read_is_refused():
    r = run_restricted(f"print(open({str(REPO / 'tasks.py')!r}).read()); print('ESCAPED')", timeout_s=20)
    assert "ESCAPED" not in r.stdout and any(b.startswith("open") for b in r.blocked)


def test_network_and_programs_are_refused():
    r = run_restricted("import socket\nsocket.create_connection(('api.openai.com', 443), timeout=2)\nprint('ESCAPED')",
                       timeout_s=20)
    assert "ESCAPED" not in r.stdout and r.blocked
    r = run_restricted("import subprocess, sys\nsubprocess.run([sys.executable, '-V'])\nprint('ESCAPED')", timeout_s=20)
    assert "ESCAPED" not in r.stdout and r.blocked


def test_no_keys_in_the_environment(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-not-real")
    r = run_restricted("import os\nprint('KEY' if 'OPENAI_API_KEY' in os.environ else 'none')", timeout_s=20)
    assert r.stdout.strip() == "none"
