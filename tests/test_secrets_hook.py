import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("check_secrets", "scripts/check_secrets.py")
cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)


def test_flags_keys_and_env_files(tmp_path):
    fake = "sk-" + "a1B2c3D4e5F6g7H8i9J0k1L2"            # built by concatenation: not a real key
    f = tmp_path / "x.py"; f.write_text(f'KEY = "{fake}"\n')
    assert cs.scan(str(f))
    e = tmp_path / ".env"; e.write_text("A=1\n")
    assert cs.scan(str(e))


def test_clean_file_and_example_env_pass(tmp_path):
    f = tmp_path / "ok.py"; f.write_text("x = 1\n")
    ex = tmp_path / ".env.example"; ex.write_text("OPENAI_API_KEY=\n")
    assert not cs.scan(str(f)) and not cs.scan(str(ex))
