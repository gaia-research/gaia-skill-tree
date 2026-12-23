import argparse

import pytest

from gaia_cli.commands.progression import FuseCommand
from gaia_cli.interactive import FuseCancelled


def test_fuse_cancelled_returns_zero(monkeypatch):
    def cancelled(args):
        raise FuseCancelled()

    monkeypatch.setattr("gaia_cli.main.fuse_command", cancelled)
    assert FuseCommand().execute(argparse.Namespace()) == 0


def test_other_fuse_errors_propagate(monkeypatch):
    def boom(args):
        raise RuntimeError("real failure")

    monkeypatch.setattr("gaia_cli.main.fuse_command", boom)
    with pytest.raises(RuntimeError):
        FuseCommand().execute(argparse.Namespace())
