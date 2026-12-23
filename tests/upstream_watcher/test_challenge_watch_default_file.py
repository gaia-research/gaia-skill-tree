"""A corrupt default challenge file is skipped with a warning, not silently."""
from __future__ import annotations

from scripts.upstream_watcher import challenge_watch


def test_corrupt_default_challenge_file_warns_and_is_skipped(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".gaia" / "challenges").mkdir(parents=True)
    (tmp_path / ".gaia" / "challenges" / "active.json").write_text("{not json", encoding="utf-8")
    challenge_watch.run_challenge_watch(
        ledger_path=tmp_path / "ledger.json",
        packets_dir=tmp_path / "packets",
    )
    assert "skipping unreadable challenge file" in capsys.readouterr().err
