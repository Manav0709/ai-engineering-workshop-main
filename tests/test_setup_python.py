"""The setup task refuses a Python that the pinned packages cannot install on, with a plain-English reason."""
from tasks import python_version_problem


def test_supported_pythons_pass():
    for v in [(3, 11, 9), (3, 12, 8), (3, 13, 1)]:
        assert python_version_problem(v) is None


def test_too_old_is_refused_with_a_fix():
    assert "too old" in python_version_problem((3, 10, 14)) and "3.12" in python_version_problem((3, 10, 14))


def test_too_new_is_refused_with_the_py_launcher_command():
    msg = python_version_problem((3, 15, 3))
    assert "too new" in msg and "py -3.12 tasks.py setup" in msg


def test_override_allows_a_newer_python():
    assert python_version_problem((3, 15, 3), allow_any=True) is None


def test_help_line_flags_a_python_that_is_too_new():
    import tasks
    line = tasks.python_line((3, 15, 0))
    assert line.startswith("PYTHON CHECK:") and "too new" in line and "py -3.12" in line


def test_help_line_accepts_the_tested_python():
    import tasks
    assert "is supported." in tasks.python_line((3, 12, 8))
