"""Config files: defaults, mistakes in plain English, and the shipped files themselves."""
import re
from pathlib import Path

import pytest

from aiw.config import ConfigError, load_env, load_settings, load_specs, placeholder_issues, spec_by_name


def write(tmp_path, text):
    p = tmp_path / "m.yaml"
    p.write_text(text)
    return str(p)


def test_shipped_files_load_and_match():
    real = load_specs("config/models.yaml")
    mock = load_specs("config/models.mock.yaml")
    assert sorted(s.name for s in real) == sorted(s.name for s in mock) == ["luna", "mini", "terra"]
    s = load_settings()
    assert spec_by_name(real, s["routing"]["small_model"]).role == "small"
    assert spec_by_name(real, s["routing"]["strong_model"]).role == "strong"


def test_reasoning_effort_default_comes_from_settings():
    real = {s.name: s for s in load_specs("config/models.yaml")}
    assert real["luna"].reasoning and real["luna"].reasoning_effort == load_settings()["defaults"]["reasoning_effort"]
    assert real["mini"].reasoning_effort is None
    assert real["luna"].temperature is None and real["mini"].temperature == 0.0     # explicit null vs 0.0


def test_default_cost_cap_exists():
    b = load_settings()["budgets"]
    assert b["max_cost_per_task_usd"] and b["max_calls_per_task"]


def test_unknown_key_gets_a_helpful_message(tmp_path):
    path = write(tmp_path, "models:\n  - {name: a, kind: mock, model: m, tempreture: 0}\n")
    with pytest.raises(ConfigError, match="tempreture"):
        load_specs(path)


def test_duplicate_names_and_missing_keys(tmp_path):
    with pytest.raises(ConfigError, match="unique"):
        load_specs(write(tmp_path, "models:\n  - {name: a, kind: mock, model: m}\n  - {name: a, kind: mock, model: m}\n"))
    with pytest.raises(ConfigError, match="missing 'model'"):
        load_specs(write(tmp_path, "models:\n  - {name: a, kind: mock}\n"))


def test_real_models_have_dated_prices_and_blanks_are_flagged(tmp_path):
    real = load_specs("config/models.yaml")
    assert all(placeholder_issues(s) == [] for s in real), "prices and price_checked_on are filled in"
    assert all(placeholder_issues(s) == [] for s in load_specs("config/models.mock.yaml"))
    blank = Path("config/models.yaml").read_text(encoding="utf-8")
    blank = re.sub(r"price_per_million: \{[^}]*\}", "price_per_million: {input: 0, output: 0}", blank)
    blank = re.sub(r'price_checked_on: "[^"]*"', 'price_checked_on: ""', blank)
    (tmp_path / "models.yaml").write_text(blank, encoding="utf-8")
    flagged = load_specs(str(tmp_path / "models.yaml"))
    assert all(any("prices" in i for i in placeholder_issues(s)) for s in flagged)


def test_load_env_does_not_override_and_strips_comments(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text("A_TEST_VAR=from_file # comment\nB_TEST_VAR='quoted'\n")
    monkeypatch.setenv("B_TEST_VAR", "from_shell")
    monkeypatch.delenv("A_TEST_VAR", raising=False)
    load_env(str(f))
    import os
    assert os.environ["A_TEST_VAR"] == "from_file" and os.environ["B_TEST_VAR"] == "from_shell"
