"""#2594: an in-place ``gaia dev evidence --index N`` refresh is not a duplicate."""

from gaia_cli.commands.dev.helpers import _preflight_duplicate_evidence_source

URL = "https://github.com/example/skill"


def _rows():
    return [
        {"type": "repo-own", "source": URL},
        {"type": "github-stars-own", "source": URL},
    ]


def test_in_place_index_refresh_does_not_warn(capsys):
    _preflight_duplicate_evidence_source("example/skill", _rows(), URL, "github-stars-own", 1)
    assert "Warning" not in capsys.readouterr().err


def test_new_row_at_same_type_and_url_still_warns(capsys):
    _preflight_duplicate_evidence_source("example/skill", _rows(), URL, "github-stars-own")
    assert "already has 1 evidence entry" in capsys.readouterr().err


def test_index_only_excludes_its_own_row(capsys):
    rows = _rows() + [{"type": "github-stars-own", "source": URL}]
    _preflight_duplicate_evidence_source("example/skill", rows, URL, "github-stars-own", 1)
    assert "already has 1 evidence entry" in capsys.readouterr().err
