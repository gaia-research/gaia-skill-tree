"""The HumanEval model runner must never go through a shell."""

import importlib.util
import subprocess
from pathlib import Path

_PATH = Path(__file__).resolve().parents[1] / "scripts" / "benchmarks" / "humaneval" / "run.py"
_SPEC = importlib.util.spec_from_file_location("humanevalRun", _PATH)
run = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(run)


def test_runner_is_split_and_not_shell(monkeypatch):
    seen = {}

    def fake(argv, **kwargs):
        seen["argv"] = argv
        seen["kwargs"] = kwargs
        return subprocess.CompletedProcess(argv, 0, stdout="ok", stderr="")

    monkeypatch.setattr(run.subprocess, "run", fake)
    assert run._runViaModel("model --flag 'two words'", "prompt") == "ok"
    assert seen["argv"] == ["model", "--flag", "two words"]
    assert seen["kwargs"].get("shell") is not True
    assert seen["kwargs"]["input"] == "prompt"


def test_bad_quoting_or_missing_command_yields_none(monkeypatch):
    assert run._runViaModel("model 'unterminated", "p") is None
    assert run._runViaModel("", "p") is None
    assert run._runViaModel("definitely-not-a-real-command-xyz", "p") is None


def test_stubbed_mode_unchanged(monkeypatch):
    monkeypatch.delenv("HUMANEVAL_MODEL_RUNNER", raising=False)
    problem = {"task_id": "t1", "canonical_solution": "    return 1\n", "prompt": "def f():\n", "test": "", "entry_point": "f"}
    a = run._runStubbed(problem, "hash")
    b = run._runStubbed(problem, "hash")
    assert a == b
