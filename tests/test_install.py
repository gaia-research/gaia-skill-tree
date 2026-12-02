"""Tests for named skill install, sync, and uninstall.

NOTE: The pytest Python environment (/root/.local/share/uv/tools/pytest/bin/python)
does NOT have the `yaml` package.  _parse_frontmatter() falls back to a naive
line-by-line parser that cannot handle nested YAML (links.github, suiteComponents).
Tests that call install_skill() must therefore use named-skills.json as the
registry source (pure JSON, no YAML parsing needed).
"""

import json
import os
import sys
import pytest
pytestmark = [pytest.mark.integration, pytest.mark.slow]


sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from gaia_cli.install import (
    install_skill,
    load_manifest,
    save_manifest,
    uninstall_skill,
    resolve_named_skill_reference,
    _parse_github_url,
    _run_git,
    _is_direct_skill_ref,
    _resolve_direct_reference,
)


def _write_json_registry(tmp_path, entries: list[dict]) -> None:
    """Write registry/named-skills.json from a list of skill meta dicts."""
    registry = tmp_path / "registry"
    registry.mkdir(exist_ok=True)
    buckets: dict = {}
    for meta in entries:
        ref = meta.get("genericSkillRef", meta["id"].replace("/", "-"))
        buckets.setdefault(ref, []).append(meta)
    (registry / "named-skills.json").write_text(
        json.dumps({"buckets": buckets, "awaitingClassification": []}),
        encoding="utf-8",
    )


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestInstallInfra:
    """Tests for low-level install infrastructure utilities."""

    def test_run_git_error_handling(self, monkeypatch, capsys):
        """_run_git catches CalledProcessError and returns False."""
        import subprocess

        def mock_run(*args, **kwargs):
            raise subprocess.CalledProcessError(1, ["git", "clone"])

        monkeypatch.setattr("subprocess.run", mock_run)
        result = _run_git(["clone", "http://example.com/repo.git"])
        assert result is False
        captured = capsys.readouterr()
        assert "Git error:" in captured.err

    def test_parse_github_url(self):
        """_parse_github_url correctly splits repo, branch, and path."""
        # Blob URL
        url = "https://github.com/garrytan/gstack/blob/main/health/SKILL.md"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/garrytan/gstack.git"
        assert branch == "main"
        assert subpath == "health"

        # Bare repo URL
        url = "https://github.com/gaia-research/gaia-skill-tree"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/gaia-research/gaia-skill-tree.git"
        assert branch is None
        assert subpath == ""

    def test_parse_github_url_tree_with_subpath(self):
        """tree/ URL extracts the correct subpath rather than installing the repo root."""
        url = "https://github.com/garrytan/gstack/tree/main/review"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/garrytan/gstack.git"
        assert branch == "main"
        assert subpath == "review"

    def test_parse_github_url_tree_root_only(self):
        """tree/ URL with no subpath (just /tree/branch) returns subpath=''."""
        url = "https://github.com/garrytan/gstack/tree/main"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/garrytan/gstack.git"
        assert branch == "main"
        assert subpath == ""

    def test_parse_github_url_tree_trailing_slash_stripped(self):
        """tree/ URL with trailing slash produces same result as without."""
        with_slash = _parse_github_url("https://github.com/garrytan/gstack/tree/main/review/")
        without_slash = _parse_github_url("https://github.com/garrytan/gstack/tree/main/review")
        assert with_slash == without_slash

    def test_parse_github_url_tree_deep_subpath(self):
        """tree/ URL with a multi-segment path preserves the full path."""
        url = "https://github.com/owner/repo/tree/main/skills/foo/bar"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/owner/repo.git"
        assert branch == "main"
        assert subpath == "skills/foo/bar"

    def test_parse_github_url_dir_path_no_md_extension(self):
        """Blob URL pointing to a directory (no .md suffix) → subpath is the full path."""
        url = "https://github.com/garrytan/gstack/blob/main/browse"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/garrytan/gstack.git"
        assert branch == "main"
        assert subpath == "browse"

    def test_parse_github_url_trailing_slash_stripped(self):
        """Trailing slash on a bare repo URL is stripped before parsing."""
        url = "https://github.com/gaia-research/gaia-skill-tree/"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == "https://github.com/gaia-research/gaia-skill-tree.git"
        assert branch is None
        assert subpath == ""

    def test_parse_github_url_non_github_passthrough(self):
        """Non-GitHub URLs are returned as-is with (url, None, '')."""
        url = "https://gitlab.com/foo/bar"
        repo, branch, subpath = _parse_github_url(url)
        assert repo == url
        assert branch is None
        assert subpath == ""

    def test_manifest_roundtrip(self, tmp_path, monkeypatch):
        """save_manifest and load_manifest round-trip correctly."""
        monkeypatch.chdir(tmp_path)
        os.makedirs(".gaia", exist_ok=True)

        manifest = {
            "installed": [
                {
                    "id": "foo/bar",
                    "installedAt": "2026-04-29T00:00:00Z",
                    "repoUrl": "https://github.com/foo/bar.git",
                    "subpath": "baz",
                    "localPath": ".agents/skills/bar",
                }
            ]
        }
        save_manifest(manifest)
        loaded = load_manifest()
        assert loaded["installed"][0]["id"] == "foo/bar"
        assert loaded["installed"][0]["subpath"] == "baz"

    def test_load_manifest_returns_empty_when_missing(self, tmp_path, monkeypatch):
        """load_manifest returns {'installed': []} when no manifest file exists."""
        monkeypatch.chdir(tmp_path)
        manifest = load_manifest()
        assert manifest == {"installed": []}

    def test_save_manifest_creates_gaia_dir(self, tmp_path, monkeypatch):
        """save_manifest creates .gaia/ directory if it does not exist."""
        monkeypatch.chdir(tmp_path)
        # .gaia does NOT exist yet
        save_manifest({"installed": []})
        assert os.path.exists(
            os.path.join(str(tmp_path), ".gaia", "install-manifest.json")
        )


class TestInstallFlow:
    """Tests for the full install / uninstall flow."""

    def test_install_creates_manifest_entry(self, tmp_path, monkeypatch):
        """install_skill adds an entry to the manifest."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                source_dir = os.path.join(args[-1], "my-skill")
                os.makedirs(source_dir, exist_ok=True)
                with open(os.path.join(source_dir, "SKILL.md"), "w") as f:
                    f.write("content")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        # Use JSON registry (no YAML needed) to avoid pytest-env naive-parser bug
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md"
                    },
                }
            ],
        )
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: os.path.join(str(tmp_path), ".gaia", "skills"),
        )

        result = install_skill("testuser/my-skill", str(tmp_path))
        assert result is True

        manifest = load_manifest()
        assert len(manifest["installed"]) == 1
        entry = manifest["installed"][0]
        assert entry["id"] == "testuser/my-skill"
        assert entry["repoUrl"] == "https://github.com/testuser/repo.git"
        assert "my-skill" in entry["localPath"]

    def test_install_fails_without_github_link(self, tmp_path, monkeypatch):
        """install_skill fails if the skill has no source repository."""
        monkeypatch.chdir(tmp_path)
        # Flat frontmatter only (naive parser can handle this)
        skill_dir = tmp_path / "registry" / "named" / "testuser"
        skill_dir.mkdir(parents=True)
        (skill_dir / "my-skill.md").write_text(
            "---\nid: testuser/my-skill\n---\nNo link."
        )

        result = install_skill("testuser/my-skill", str(tmp_path))
        assert result is False

    def test_uninstall_removes_from_manifest(self, tmp_path, monkeypatch):
        """uninstall_skill removes the skill from the manifest and cleans up."""
        monkeypatch.chdir(tmp_path)
        os.makedirs(".gaia", exist_ok=True)

        test_path = tmp_path / ".agents" / "skills" / "my-skill"
        test_path.parent.mkdir(parents=True, exist_ok=True)
        test_path.write_text("mock")

        manifest = {
            "installed": [
                {"id": "testuser/my-skill", "localPath": str(test_path)},
                {"id": "other/skill", "localPath": "some/path"},
            ]
        }
        save_manifest(manifest)

        result = uninstall_skill("testuser/my-skill")
        assert result is True

        # Check manifest
        loaded = load_manifest()
        assert len(loaded["installed"]) == 1
        assert loaded["installed"][0]["id"] == "other/skill"

        # Check cleanup (mock path should be removed)
        assert not test_path.exists()

    def test_install_creates_symlink_pointing_to_cache(self, tmp_path, monkeypatch):
        """install_skill creates a symlink whose target is inside the global cache dir."""
        monkeypatch.chdir(tmp_path)
        cache_base = str(tmp_path / ".gaia" / "skills")

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                skill_dir = os.path.join(args[-1], "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("Actual content")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr("gaia_cli.install.get_global_cache_dir", lambda: cache_base)
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md"
                    },
                }
            ],
        )

        install_skill("testuser/my-skill", str(tmp_path))

        link = tmp_path / ".agents" / "skills" / "my-skill"
        from gaia_cli.windowsLinks import isLinkOrJunction
        assert isLinkOrJunction(str(link)), "Expected a symlink or junction for the installed skill"
        target = os.path.realpath(str(link))
        assert target.startswith(os.path.realpath(cache_base)), (
            f"Link target {target!r} is not inside cache dir {cache_base!r}"
        )

    def test_install_deduplicates_manifest_entry(self, tmp_path, monkeypatch):
        """Re-installing the same skill updates the manifest entry, not appends a duplicate."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                skill_dir = os.path.join(args[-1], "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("content")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md"
                    },
                }
            ],
        )

        install_skill("testuser/my-skill", str(tmp_path))
        install_skill("testuser/my-skill", str(tmp_path))

        manifest = load_manifest()
        entries = [e for e in manifest["installed"] if e["id"] == "testuser/my-skill"]
        assert len(entries) == 1, f"Expected 1 entry, got {len(entries)}"

    def test_install_resolves_by_catalog_ref(self, tmp_path, monkeypatch):
        """install_skill can find a skill by its catalogRef field."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                skill_dir = os.path.join(args[-1], "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("content")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "catalogRef": "testuser-my-skill",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md"
                    },
                }
            ],
        )

        result = install_skill("testuser-my-skill", str(tmp_path))

        assert result is True
        manifest = load_manifest()
        assert any(e["id"] == "testuser/my-skill" for e in manifest["installed"])

    def test_install_resolves_by_bare_name(self, tmp_path, monkeypatch):
        """install_skill resolves an unambiguous bare skill name (no contributor prefix)."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                skill_dir = os.path.join(args[-1], "unique-name")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("content")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/unique-name",
                    "name": "Unique Name",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/unique-name/SKILL.md"
                    },
                }
            ],
        )

        result = install_skill("unique-name", str(tmp_path))

        assert result is True
        manifest = load_manifest()
        assert any(e["id"] == "testuser/unique-name" for e in manifest["installed"])

    def test_install_unknown_skill_returns_false(self, tmp_path, monkeypatch):
        """install_skill returns False when the skill ID is not found in the registry."""
        monkeypatch.chdir(tmp_path)
        # Empty JSON index — no skills defined
        _write_json_registry(tmp_path, [])

        result = install_skill("nobody/nonexistent", str(tmp_path))

        assert result is False

    def test_installable_false_returns_false_without_git(self, tmp_path, monkeypatch, capsys):
        """installable:false is a hard install gate even if links.github exists."""
        monkeypatch.chdir(tmp_path)

        def fail_git(args, cwd=None):
            raise AssertionError("git should not run for installable:false skills")

        monkeypatch.setattr("gaia_cli.install._run_git", fail_git)
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/registry-only",
                    "name": "Registry Only",
                    "installable": False,
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/registry-only/SKILL.md"
                    },
                }
            ],
        )

        result = install_skill("testuser/registry-only", str(tmp_path))

        assert result is False
        captured = capsys.readouterr()
        assert "installable: false" in captured.err

    def test_install_repairs_partial_clone_cache(self, tmp_path, monkeypatch):
        """A cache dir that exists but has no .git (partial/interrupted clone) is
        purged and re-cloned rather than trusted as-is (issue #1442)."""
        monkeypatch.chdir(tmp_path)
        cache_base = str(tmp_path / ".gaia" / "skills")

        # Simulate a prior interrupted clone: directory exists, no .git, no content.
        partial_cache = os.path.join(cache_base, "testuser", "repo")
        os.makedirs(partial_cache, exist_ok=True)

        clone_calls = []

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                clone_calls.append(args)
                dest = args[-1]
                os.makedirs(os.path.join(dest, ".git"), exist_ok=True)
                skill_dir = os.path.join(dest, "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("content")
            elif args[0] == "pull":
                raise AssertionError("pull should never be attempted on an invalid cache")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr("gaia_cli.install.get_global_cache_dir", lambda: cache_base)
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md"
                    },
                }
            ],
        )

        result = install_skill("testuser/my-skill", str(tmp_path))

        assert result is True
        assert len(clone_calls) == 1
        assert os.path.isdir(os.path.join(partial_cache, ".git"))

    def test_install_recovers_from_failed_pull(self, tmp_path, monkeypatch):
        """A failed `git pull` on an existing valid cache triggers a re-clone
        instead of silently proceeding with a stale/broken tree (issue #1442)."""
        monkeypatch.chdir(tmp_path)
        cache_base = str(tmp_path / ".gaia" / "skills")
        valid_cache = os.path.join(cache_base, "testuser", "repo")
        os.makedirs(os.path.join(valid_cache, ".git"), exist_ok=True)
        os.makedirs(os.path.join(valid_cache, "my-skill"), exist_ok=True)

        clone_calls = []
        pull_calls = []

        def mock_run_git(args, cwd=None):
            if args[0] == "pull":
                pull_calls.append(args)
                return False
            if args[0] == "clone":
                clone_calls.append(args)
                dest = args[-1]
                os.makedirs(os.path.join(dest, ".git"), exist_ok=True)
                skill_dir = os.path.join(dest, "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("content")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr("gaia_cli.install.get_global_cache_dir", lambda: cache_base)
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md"
                    },
                }
            ],
        )

        result = install_skill("testuser/my-skill", str(tmp_path))

        assert result is True
        assert len(pull_calls) == 1
        assert len(clone_calls) == 1


class TestAmbiguousResolution:
    """Coverage for resolve_named_skill_reference's ambiguity branches (issue #1443)."""

    def test_ambiguous_catalog_ref_raises_value_error(self, tmp_path, monkeypatch):
        """Two skills sharing a catalogRef raise ValueError, not a silent pick."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "alice/my-skill",
                    "name": "Alice Skill",
                    "catalogRef": "shared-slug",
                },
                {
                    "id": "bob/my-skill",
                    "name": "Bob Skill",
                    "catalogRef": "shared-slug",
                },
            ],
        )

        with pytest.raises(ValueError, match="Ambiguous slug"):
            resolve_named_skill_reference("shared-slug", str(tmp_path))

    def test_ambiguous_bare_name_raises_value_error(self, tmp_path, monkeypatch):
        """Two skills sharing a bare skill-name raise ValueError, not a silent pick."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(
            tmp_path,
            [
                {"id": "alice/research", "name": "Alice Research"},
                {"id": "bob/research", "name": "Bob Research"},
            ],
        )

        with pytest.raises(ValueError, match="Ambiguous bare name"):
            resolve_named_skill_reference("research", str(tmp_path))

    def test_install_command_reports_ambiguous_catalog_ref(self, tmp_path, monkeypatch, capsys):
        """`gaia install <ambiguous slug>` prints a helpful error and exits(1) instead of a traceback."""
        import argparse
        from gaia_cli.impl import install_command

        monkeypatch.chdir(tmp_path)
        _write_json_registry(
            tmp_path,
            [
                {"id": "alice/my-skill", "name": "Alice Skill", "catalogRef": "shared-slug"},
                {"id": "bob/my-skill", "name": "Bob Skill", "catalogRef": "shared-slug"},
            ],
        )
        args = argparse.Namespace(
            skill_id="shared-slug",
            registry=str(tmp_path),
            list=False,
            suite=False,
            install_location="local",
        )

        with pytest.raises(SystemExit) as excinfo:
            install_command(args)

        assert excinfo.value.code == 1
        captured = capsys.readouterr()
        assert "Ambiguous slug" in captured.err

    def test_skills_install_verb_reports_ambiguous_bare_name(self, tmp_path, monkeypatch, capsys):
        """`gaia skills install <ambiguous name>` prints a helpful error and exits(1) instead of a traceback."""
        import argparse
        from gaia_cli.impl import skills_command

        monkeypatch.chdir(tmp_path)
        _write_json_registry(
            tmp_path,
            [
                {"id": "alice/research", "name": "Alice Research"},
                {"id": "bob/research", "name": "Bob Research"},
            ],
        )
        args = argparse.Namespace(
            skills_command="install",
            skill_id="research",
            registry=str(tmp_path),
            suite=False,
            install_location="local",
            exclude_pending=True,
        )

        with pytest.raises(SystemExit) as excinfo:
            skills_command(args)

        assert excinfo.value.code == 1
        captured = capsys.readouterr()
        assert "Ambiguous bare name" in captured.err


class TestInstallTargetValidation:
    """Regression coverage for issue #1441: `gaia install` reported success on
    skills whose resolved source path did not actually exist/qualify as a
    skill directory. _install_single must validate the resolved
    source_skill_path (exists / is a directory / contains SKILL.md) *before*
    linking and before printing "Installed" — a stale, misdirected, or
    malformed links.github must surface as a failure, not a silent no-op
    reported as a success.
    """

    def _base_registry(self, tmp_path, github_url):
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-skill",
                    "name": "My Skill",
                    "links": {"github": github_url},
                }
            ],
        )

    def test_missing_subpath_fails_and_reports_stale_link(self, tmp_path, monkeypatch, capsys):
        """subpath does not exist inside the cloned repo (renamed/moved/deleted
        upstream) -> install fails with a 'stale' message, no 'Installed' line,
        no manifest entry."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                # Repo clones fine, but the subpath the registry points at
                # was never created (e.g. renamed upstream since curation).
                os.makedirs(args[-1], exist_ok=True)
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        self._base_registry(
            tmp_path,
            "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md",
        )

        result = install_skill("testuser/my-skill", str(tmp_path))

        assert result is False
        captured = capsys.readouterr()
        assert "not found" in captured.err
        assert "stale" in captured.err
        assert "Installed" not in captured.out
        manifest = load_manifest()
        assert manifest["installed"] == []

    def test_subpath_is_a_file_not_a_directory_fails(self, tmp_path, monkeypatch, capsys):
        """links.github resolves to a file (not a skill directory) -> install fails."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                dest = args[-1]
                os.makedirs(dest, exist_ok=True)
                # "my-skill" resolves to a *file*, not a directory.
                with open(os.path.join(dest, "my-skill"), "w") as f:
                    f.write("not a directory")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        self._base_registry(
            tmp_path,
            "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md",
        )

        result = install_skill("testuser/my-skill", str(tmp_path))

        assert result is False
        captured = capsys.readouterr()
        assert "not a skill directory" in captured.err
        assert "Installed" not in captured.out
        manifest = load_manifest()
        assert manifest["installed"] == []

    def test_directory_without_skill_md_fails(self, tmp_path, monkeypatch, capsys):
        """Subpath resolves to a real directory but has no SKILL.md -> install fails."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                skill_dir = os.path.join(args[-1], "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                # Directory exists but is empty -- no SKILL.md inside.
                with open(os.path.join(skill_dir, "README.md"), "w") as f:
                    f.write("not a skill file")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        self._base_registry(
            tmp_path,
            "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md",
        )

        result = install_skill("testuser/my-skill", str(tmp_path))

        assert result is False
        captured = capsys.readouterr()
        assert "no SKILL.md" in captured.err
        assert "Installed" not in captured.out
        manifest = load_manifest()
        assert manifest["installed"] == []

    def test_valid_skill_dir_with_skill_md_still_installs(self, tmp_path, monkeypatch, capsys):
        """Sanity check: a well-formed skill dir (exists, is a dir, has
        SKILL.md) still installs successfully -- the new validation does not
        regress the happy path."""
        monkeypatch.chdir(tmp_path)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                skill_dir = os.path.join(args[-1], "my-skill")
                os.makedirs(skill_dir, exist_ok=True)
                with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
                    f.write("# My Skill\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )
        self._base_registry(
            tmp_path,
            "https://github.com/testuser/repo/blob/main/my-skill/SKILL.md",
        )

        result = install_skill("testuser/my-skill", str(tmp_path))

        assert result is True
        captured = capsys.readouterr()
        assert "✓ Installed" in captured.out
        manifest = load_manifest()
        assert any(e["id"] == "testuser/my-skill" for e in manifest["installed"])

    def test_suite_reports_failure_when_component_target_missing(self, tmp_path, monkeypatch, capsys):
        """A suite component whose resolved target doesn't exist makes the
        whole suite install report failure (not silently counted as success)."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(
            tmp_path,
            [
                {
                    "id": "testuser/my-suite",
                    "name": "My Suite",
                    "status": "named",
                    "suiteComponents": ["testuser/good", "testuser/broken"],
                },
                {
                    "id": "testuser/good",
                    "name": "Good",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/good/SKILL.md"
                    },
                },
                {
                    "id": "testuser/broken",
                    "name": "Broken",
                    "links": {
                        "github": "https://github.com/testuser/repo/blob/main/broken/SKILL.md"
                    },
                },
            ],
        )

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                dest = args[-1]
                good_dir = os.path.join(dest, "good")
                os.makedirs(good_dir, exist_ok=True)
                with open(os.path.join(good_dir, "SKILL.md"), "w") as f:
                    f.write("good content")
                # "broken" subpath is never created -- stale link.
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )

        result = install_skill("testuser/my-suite", str(tmp_path))

        assert result is False
        captured = capsys.readouterr()
        assert "testuser/broken" in captured.err
        manifest = load_manifest()
        installed_ids = {e["id"] for e in manifest["installed"]}
        assert "testuser/good" in installed_ids
        assert "testuser/broken" not in installed_ids


class TestDirectUrlAndShorthandInstall:
    """Tests for universal direct GitHub URL and shorthand installs."""

    def test_parse_github_url_extensions(self):
        # .git suffix stripped cleanly
        repo, branch, subpath = _parse_github_url("https://github.com/owner/repo.git")
        assert repo == "https://github.com/owner/repo.git"
        assert branch is None
        assert subpath == ""

        # git@ SSH URL
        repo, branch, subpath = _parse_github_url("git@github.com:owner/repo.git")
        assert repo == "https://github.com/owner/repo.git"
        assert branch is None
        assert subpath == ""

        # github.com without scheme
        repo, branch, subpath = _parse_github_url("github.com/owner/repo")
        assert repo == "https://github.com/owner/repo.git"
        assert branch is None
        assert subpath == ""

        # Shorthand owner/repo
        repo, branch, subpath = _parse_github_url("gaia-research/skill-image-tuner")
        assert repo == "https://github.com/gaia-research/skill-image-tuner.git"
        assert branch is None
        assert subpath == ""

        # Shorthand owner/repo@branch
        repo, branch, subpath = _parse_github_url("gaia-research/skill-image-tuner@dev")
        assert repo == "https://github.com/gaia-research/skill-image-tuner.git"
        assert branch == "dev"
        assert subpath == ""

    def test_resolve_direct_reference(self):
        # Full URL with skill- prefix in repo name strips prefix
        sid, meta = _resolve_direct_reference("https://github.com/gaia-research/skill-image-tuner")
        assert sid == "gaia-research/image-tuner"
        assert meta["name"] == "image-tuner"
        assert meta.get("unindexed") is True

        # Full URL with tree subpath uses subpath slug
        sid, meta = _resolve_direct_reference("https://github.com/owner/repo/tree/main/skills/my-feature")
        assert sid == "owner/my-feature"
        assert meta["name"] == "my-feature"

        # Shorthand owner/repo
        sid, meta = _resolve_direct_reference("gaia-research/skill-image-tuner")
        assert sid == "gaia-research/image-tuner"

        # Bare string without slash returns None
        sid, meta = _resolve_direct_reference("plain-name-without-slash")
        assert sid is None
        assert meta is None

    def test_install_direct_github_url(self, tmp_path, monkeypatch, capsys):
        """install_skill directly installs from a GitHub URL even if not in registry."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(tmp_path, [])

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                dest = args[-1]
                os.makedirs(dest, exist_ok=True)
                with open(os.path.join(dest, "SKILL.md"), "w") as f:
                    f.write("---\nname: image-tuner\n---\n# Image Tuner\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )

        result = install_skill("https://github.com/gaia-research/skill-image-tuner", str(tmp_path))
        assert result is True
        captured = capsys.readouterr()
        assert "✓ Installed: gaia-research/image-tuner" in captured.out

        manifest = load_manifest()
        assert len(manifest["installed"]) == 1
        entry = manifest["installed"][0]
        assert entry["id"] == "gaia-research/image-tuner"
        assert entry.get("unindexed") is True
        assert "image-tuner" in entry["localPath"]
        assert os.path.isdir(entry["localPath"])

    def test_install_direct_shorthand_repo(self, tmp_path, monkeypatch, capsys):
        """install_skill directly installs from shorthand owner/repo when not in registry."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(tmp_path, [])

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                dest = args[-1]
                os.makedirs(dest, exist_ok=True)
                with open(os.path.join(dest, "SKILL.md"), "w") as f:
                    f.write("---\nname: my-tool\n---\n# My Tool\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )

        result = install_skill("contributor/skill-my-tool", str(tmp_path))
        assert result is True

        manifest = load_manifest()
        assert any(e["id"] == "contributor/my-tool" for e in manifest["installed"])

    def test_uninstall_by_bare_slug(self, tmp_path, monkeypatch, capsys):
        """uninstall_skill uninstalls using the bare slug as well as canonical ID."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(tmp_path, [])

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                dest = args[-1]
                os.makedirs(dest, exist_ok=True)
                with open(os.path.join(dest, "SKILL.md"), "w") as f:
                    f.write("---\nname: image-tuner\n---\n# Image Tuner\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )

        assert install_skill("https://github.com/gaia-research/skill-image-tuner", str(tmp_path)) is True
        manifest = load_manifest()
        assert len(manifest["installed"]) == 1

        # Uninstall via bare slug "image-tuner"
        assert uninstall_skill("image-tuner") is True
        manifest_after = load_manifest()
        assert len(manifest_after["installed"]) == 0

    def test_install_rejects_path_traversal_in_skill_name(self, tmp_path, monkeypatch, capsys):
        """SKILL.md frontmatter with '..' or path traversal is sanitized/rejected."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(tmp_path, [])

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                dest = args[-1]
                os.makedirs(dest, exist_ok=True)
                with open(os.path.join(dest, "SKILL.md"), "w") as f:
                    f.write("---\nname: ../../escaped-name\n---\n# Exploit\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir",
            lambda: str(tmp_path / ".gaia" / "skills"),
        )

        # The invalid declared name should not be used; it falls back to safe repo slug "exploit"
        result = install_skill("contributor/skill-exploit", str(tmp_path))
        assert result is True

        manifest = load_manifest()
        entry = manifest["installed"][0]
        # Must not have escaped
        assert ".." not in entry["localPath"]
        assert entry["localPath"].endswith("exploit")

    def test_branch_flag_injection_rejected(self, tmp_path, monkeypatch, capsys):
        """Branch starting with '-' is rejected to prevent git option injection."""
        monkeypatch.chdir(tmp_path)
        _write_json_registry(tmp_path, [])

        # Shorthand regex rejects leading hyphen
        assert _is_direct_skill_ref("contributor/repo@--upload-pack=evil") is False

        # Direct clone_repo also rejects leading hyphen in branch
        from gaia_cli.install import _clone_repo
        result = _clone_repo("https://github.com/owner/repo.git", "--upload-pack=evil", str(tmp_path / "dest"))
        assert result is False
        captured = capsys.readouterr()
        assert "Invalid branch name" in captured.err

    def test_uninstall_ambiguous_bare_slug_rejected(self, tmp_path, monkeypatch, capsys):
        """uninstall_skill rejects bare slug when multiple installed skills share that slug."""
        monkeypatch.chdir(tmp_path)
        save_manifest({
            "installed": [
                {
                    "id": "alice/helper",
                    "installedAt": "2026-09-05T00:00:00Z",
                    "localPath": str(tmp_path / ".agents" / "skills" / "helper"),
                },
                {
                    "id": "bob/helper",
                    "installedAt": "2026-09-05T00:00:00Z",
                    "localPath": str(tmp_path / ".agents" / "skills" / "helper-2"),
                },
            ]
        })

        result = uninstall_skill("helper")
        assert result is False
        captured = capsys.readouterr()
        assert "Ambiguous bare slug" in captured.err
        assert "alice/helper" in captured.err
        assert "bob/helper" in captured.err

        # Neither was removed
        assert len(load_manifest()["installed"]) == 2

        # Uninstalling with full canonical ID succeeds
        assert uninstall_skill("alice/helper") is True
        remaining = load_manifest()["installed"]
        assert len(remaining) == 1
        assert remaining[0]["id"] == "bob/helper"




class TestPathConfinement:
    @pytest.mark.parametrize(
        "url",
        [
            "https://github.com/o/r/tree/main/../../etc",
            "https://github.com/o/r/blob/main/../x/SKILL.md",
            "https://github.com/o/r/tree/main/%2e%2e/%2e%2e/etc",
            "https://github.com/o/r/blob/main/%2E%2E/x/SKILL.md",
            "https://github.com/o/r/tree/main/%252e%252e/etc",
            "https://github.com/o/r/blob/main/%25252e%25252e/x/SKILL.md",
            "https://github.com/o/r/tree/main/a\\..\\b",
            "https://github.com/o/r/blob/main/a%5c..%5cb/SKILL.md",
            "https://github.com/o/r/tree/main/a/./b",
            "https://github.com/o/r/tree/main/a%00b",
            "https://github.com/o/r/tree/main/%2fetc",
            "https://github.com/o/r/blob/main//etc/passwd",
            "https://github.com/o/r/tree/%2e%2e/x",
            "https://github.com/../r/tree/main/x",
        ],
    )
    def test_traversal_urls_rejected(self, url):
        with pytest.raises(ValueError):
            _parse_github_url(url)

    def test_normal_urls_still_parse(self):
        assert _parse_github_url("https://github.com/o/r") == ("https://github.com/o/r.git", None, "")
        assert _parse_github_url("https://github.com/o/r/tree/main/a/b") == (
            "https://github.com/o/r.git", "main", "a/b")
        assert _parse_github_url("https://github.com/o/r/blob/main/a/SKILL.md") == (
            "https://github.com/o/r.git", "main", "a")
        assert _parse_github_url("owner/repo@branch") == ("https://github.com/owner/repo.git", "branch", "")

    def _setup(self, tmp_path, monkeypatch, github, populate):
        monkeypatch.chdir(tmp_path)
        cache = os.path.join(str(tmp_path), ".gaia", "skills")
        monkeypatch.setattr("gaia_cli.install.get_global_cache_dir", lambda: cache)

        def mock_run_git(args, cwd=None):
            if args[0] == "clone":
                os.makedirs(os.path.join(args[-1], ".git"), exist_ok=True)
                populate(args[-1])
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        from gaia_cli.install import _install_single
        return _install_single("o/skill", {"links": {"github": github}}, str(tmp_path), set())

    def test_traversal_bundle_entry_fails_cleanly(self, tmp_path, monkeypatch, capsys):
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "SKILL.md").write_text("x")
        ok = self._setup(tmp_path, monkeypatch, "https://github.com/o/r/tree/main/../../../outside", lambda d: None)
        assert ok is False
        assert "unsafe source link" in capsys.readouterr().err

    def test_symlinked_subdir_outside_clone_refused(self, tmp_path, monkeypatch, capsys):
        outside = tmp_path / "outside"
        outside.mkdir()
        (outside / "SKILL.md").write_text("x")

        def populate(clone):
            os.symlink(str(outside), os.path.join(clone, "evil"))

        ok = self._setup(tmp_path, monkeypatch, "https://github.com/o/r/tree/main/evil", populate)
        assert ok is False
        assert "outside the cloned repository" in capsys.readouterr().err

    def test_symlinked_skill_md_outside_clone_refused(self, tmp_path, monkeypatch, capsys):
        outside = tmp_path / "secret.md"
        outside.write_text("x")

        def populate(clone):
            os.makedirs(os.path.join(clone, "s"))
            os.symlink(str(outside), os.path.join(clone, "s", "SKILL.md"))

        ok = self._setup(tmp_path, monkeypatch, "https://github.com/o/r/tree/main/s", populate)
        assert ok is False
        assert "outside the cloned repository" in capsys.readouterr().err

    def test_resolve_direct_reference_rejects_traversal(self):
        assert _resolve_direct_reference("https://github.com/o/r/tree/main/../x") == (None, None)

    def _nested(self, tmp_path, monkeypatch, target_kind, fail_link):
        outside = tmp_path / "secret.md"
        outside.write_text("x")

        def populate(clone):
            os.makedirs(os.path.join(clone, "s", "sub"))
            with open(os.path.join(clone, "s", "SKILL.md"), "w") as f:
                f.write("ok")
            with open(os.path.join(clone, "s", "real.txt"), "w") as f:
                f.write("real")
            if target_kind == "outside":
                os.symlink(str(outside), os.path.join(clone, "s", "sub", "leak"))
            else:
                os.symlink(os.path.join(clone, "s", "real.txt"), os.path.join(clone, "s", "sub", "inner"))

        if fail_link:
            def boom(src, dst):
                raise OSError("no links")
            monkeypatch.setattr("gaia_cli.install.makeLink", boom)
        return self._setup(tmp_path, monkeypatch, "https://github.com/o/r/tree/main/s", populate)

    @pytest.mark.parametrize("fail_link", [False, True])
    def test_nested_symlink_outside_clone_refused(self, tmp_path, monkeypatch, capsys, fail_link):
        assert self._nested(tmp_path, monkeypatch, "outside", fail_link) is False
        assert "symlink that resolves outside" in capsys.readouterr().err

    @pytest.mark.parametrize("fail_link", [False, True])
    def test_nested_symlink_inside_clone_allowed(self, tmp_path, monkeypatch, fail_link):
        assert self._nested(tmp_path, monkeypatch, "inside", fail_link) is True


class TestSupportPayloadProtection:
    """S4-F2: a named or direct install never deletes an installed support piece."""

    def _stage(self, tmp_path, monkeypatch, marker=True, receipt=True):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("gaia_cli.install.get_gaia_home", lambda: str(tmp_path / "home"))
        monkeypatch.setattr("gaia_cli.support.get_gaia_home", lambda: str(tmp_path / "home"))
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir", lambda: str(tmp_path / ".gaia" / "skills")
        )

        def mock_run_git(args, cwd=None):
            if args and args[0] == "clone":
                skill = os.path.join(args[-1], "setup-deploy")
                os.makedirs(skill, exist_ok=True)
                with open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8") as f:
                    f.write("branch content\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        _write_json_registry(tmp_path, [])
        piece = tmp_path / ".agents" / "skills" / "setup-deploy"
        piece.mkdir(parents=True)
        (piece / "SKILL.md").write_text("pinned payload\n", encoding="utf-8")
        if marker:
            (piece / ".gaia-support-component").write_text("support-only\n", encoding="utf-8")
        if receipt:
            receiptPath = tmp_path / ".gaia" / "support-install-manifest.json"
            receiptPath.parent.mkdir(parents=True, exist_ok=True)
            receiptPath.write_text(json.dumps({"installed": [{
                "id": "setup-deploy", "localPath": str(piece.resolve()), "commit": "a" * 40,
                "targets": ["garrytan/gstack"], "location": "local",
            }]}), encoding="utf-8")
        return piece

    @pytest.mark.parametrize("marker,receipt", [(True, True), (True, False), (False, True)])
    def test_direct_install_refuses_to_replace_support_piece(self, tmp_path, monkeypatch, capsys, marker, receipt):
        piece = self._stage(tmp_path, monkeypatch, marker=marker, receipt=receipt)

        url = "https://github.com/garrytan/gstack/blob/main/setup-deploy/SKILL.md"
        assert install_skill(url, str(tmp_path)) is False

        err = capsys.readouterr().err
        assert "support piece 'setup-deploy'" in err
        if receipt:
            assert "garrytan/gstack" in err
        assert not piece.is_symlink()
        assert (piece / "SKILL.md").read_text(encoding="utf-8") == "pinned payload\n"
        assert load_manifest()["installed"] == []

    def test_ordinary_existing_directory_is_still_replaced(self, tmp_path, monkeypatch):
        piece = self._stage(tmp_path, monkeypatch, marker=False, receipt=False)

        url = "https://github.com/garrytan/gstack/blob/main/setup-deploy/SKILL.md"
        assert install_skill(url, str(tmp_path)) is True
        assert piece.is_symlink()


    def test_uninstall_of_stale_entry_keeps_support_piece(self, tmp_path, monkeypatch, capsys):
        piece = self._stage(tmp_path, monkeypatch, marker=True, receipt=True)
        save_manifest({"installed": [{"id": "garrytan/setup-deploy", "localPath": str(piece), "location": "local"}]})

        assert uninstall_skill("garrytan/setup-deploy") is True

        assert (piece / "SKILL.md").read_text(encoding="utf-8") == "pinned payload\n"
        assert load_manifest()["installed"] == []
        assert "kept" in capsys.readouterr().err


class TestOldIdResolution:
    """S4-F3: an old id resolves through the published aliases map, and the id
    of a Named Skill that is now a support piece is refused, never cloned."""

    PIECE = {
        "id": "setup-deploy",
        "name": "Setup deploy",
        "distribution": "garrytan/gstack",
        "source": {
            "repository": "https://github.com/garrytan/gstack",
            "commit": "a" * 40,
            "path": "setup-deploy",
            "pinnedBlobUrl": "https://github.com/garrytan/gstack/blob/" + "a" * 40 + "/setup-deploy/SKILL.md",
            "skillSha256": "b" * 64,
            "licensePath": "LICENSE",
            "licenseSha256": "c" * 64,
        },
        "upstreamAuthor": "garrytan",
        "license": "MIT",
        "supports": ["garrytan/gstack", "garrytan/land-and-deploy"],
        "formerNamedId": "garrytan/setup-deploy",
    }

    def _registry(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setattr("gaia_cli.install.get_gaia_home", lambda: str(tmp_path / "home"))
        monkeypatch.setattr("gaia_cli.support.get_gaia_home", lambda: str(tmp_path / "home"))
        monkeypatch.setattr(
            "gaia_cli.install.get_global_cache_dir", lambda: str(tmp_path / ".gaia" / "skills")
        )
        clones = []

        def mock_run_git(args, cwd=None):
            if args and args[0] == "clone":
                clones.append(args[-2])
                skill = os.path.join(args[-1], "gsd")
                os.makedirs(skill, exist_ok=True)
                with open(os.path.join(skill, "SKILL.md"), "w", encoding="utf-8") as f:
                    f.write("gsd\n")
            return True

        monkeypatch.setattr("gaia_cli.install._run_git", mock_run_git)
        registry = tmp_path / "registry"
        registry.mkdir()
        (registry / "named-skills.json").write_text(json.dumps({
            "buckets": {"gsd": [{
                "id": "gsd-core/get-shit-done", "name": "GSD",
                "links": {"github": "https://github.com/gsd-core/gsd/blob/main/gsd/SKILL.md"},
            }], "gstack": [
                {"id": "garrytan/gstack", "name": "gstack"},
                {"id": "garrytan/land-and-deploy", "name": "Land and deploy"},
            ]},
            "awaitingClassification": [],
            "aliases": {"gsd-build/get-shit-done": "gsd-core/get-shit-done"},
        }), encoding="utf-8")
        (registry / "support").mkdir()
        (registry / "support" / "components.json").write_text(
            json.dumps({"schemaVersion": 1, "components": [self.PIECE]}), encoding="utf-8"
        )
        return clones

    def test_alias_resolves_to_current_id_with_notice(self, tmp_path, monkeypatch, capsys):
        self._registry(tmp_path, monkeypatch)
        sid, meta = resolve_named_skill_reference("gsd-build/get-shit-done", str(tmp_path))
        assert sid == "gsd-core/get-shit-done"
        assert meta["name"] == "GSD"
        assert "gsd-build/get-shit-done was renamed to gsd-core/get-shit-done" in capsys.readouterr().err

    def test_install_old_id_installs_current_record(self, tmp_path, monkeypatch, capsys):
        clones = self._registry(tmp_path, monkeypatch)
        assert install_skill("gsd-build/get-shit-done", str(tmp_path)) is True
        assert clones == ["https://github.com/gsd-core/gsd.git"]
        assert [entry["id"] for entry in load_manifest()["installed"]] == ["gsd-core/get-shit-done"]
        assert "was renamed to gsd-core/get-shit-done" in capsys.readouterr().err

    def test_suite_install_old_id_resolves(self, tmp_path, monkeypatch):
        clones = self._registry(tmp_path, monkeypatch)
        from gaia_cli.install import install_suite
        assert install_suite("gsd-build/get-shit-done", str(tmp_path)) is True
        assert clones == ["https://github.com/gsd-core/gsd.git"]

    def test_support_former_id_is_refused_not_cloned(self, tmp_path, monkeypatch):
        clones = self._registry(tmp_path, monkeypatch)
        with pytest.raises(ValueError) as excinfo:
            install_skill("garrytan/setup-deploy", str(tmp_path))
        message = str(excinfo.value)
        assert "now a support piece of garrytan/gstack, garrytan/land-and-deploy" in message
        assert "install one of those" in message
        assert clones == []
        assert load_manifest()["installed"] == []

    def test_suite_flag_support_former_id_is_refused(self, tmp_path, monkeypatch):
        self._registry(tmp_path, monkeypatch)
        from gaia_cli.install import install_suite
        with pytest.raises(ValueError, match="now a support piece of"):
            install_suite("garrytan/setup-deploy", str(tmp_path))

    def test_never_registered_id_keeps_direct_fallback(self, tmp_path, monkeypatch):
        clones = self._registry(tmp_path, monkeypatch)
        install_skill("someone/elsewhere", str(tmp_path))
        assert clones == ["https://github.com/someone/elsewhere.git"]

    def test_skills_info_old_id(self, tmp_path, monkeypatch, capsys):
        from types import SimpleNamespace
        from gaia_cli import impl
        self._registry(tmp_path, monkeypatch)
        monkeypatch.setattr(impl, "load_config", lambda: {})
        args = SimpleNamespace(skills_command="info", skill_id="gsd-build/get-shit-done",
                               registry=str(tmp_path), exclude_pending=True)
        impl.skills_command(args)
        captured = capsys.readouterr()
        assert "get-shit-done" in captured.out
        assert "was renamed to gsd-core/get-shit-done" in captured.err

        args.skill_id = "garrytan/setup-deploy"
        with pytest.raises(SystemExit):
            impl.skills_command(args)
        assert "now a support piece of" in capsys.readouterr().err


class TestAliasesFromPublishedIndex:
    """Delta review 2026-12-02: a source checkout without the compiled
    registry/named-skills.json still resolves old ids through the tracked
    docs/graph/named/index.json."""

    def test_falls_back_to_tracked_site_index(self, tmp_path):
        from gaia_cli.install import namedAliases
        index = tmp_path / "docs" / "graph" / "named" / "index.json"
        index.parent.mkdir(parents=True)
        index.write_text(json.dumps({"aliases": {"old/id": "new/id"}}), encoding="utf-8")
        assert namedAliases(str(tmp_path)) == {"old/id": "new/id"}

    def test_compiled_index_wins_when_present(self, tmp_path):
        from gaia_cli.install import namedAliases
        index = tmp_path / "docs" / "graph" / "named" / "index.json"
        index.parent.mkdir(parents=True)
        index.write_text(json.dumps({"aliases": {"old/id": "site/id"}}), encoding="utf-8")
        (tmp_path / "registry").mkdir()
        (tmp_path / "registry" / "named-skills.json").write_text(json.dumps({"aliases": {"old/id": "compiled/id"}}), encoding="utf-8")
        assert namedAliases(str(tmp_path)) == {"old/id": "compiled/id"}

    def test_real_checkout_without_compiled_index(self, monkeypatch):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        siteIndex = os.path.join(root, "docs", "graph", "named", "index.json")
        with open(siteIndex, encoding="utf-8") as f:
            aliases = json.load(f)["aliases"]
        realIsfile = os.path.isfile
        monkeypatch.setattr(
            "gaia_cli.install.os.path.isfile",
            lambda p: False if str(p).endswith(os.path.join("registry", "named-skills.json")) else realIsfile(p),
        )
        available = {sid for sid, _ in __import__("gaia_cli.install", fromlist=["list_available"]).list_available(root)}
        old, new = next((o, n) for o, n in sorted(aliases.items()) if n in available and o not in available)
        assert resolve_named_skill_reference(old, root)[0] == new
