"""The offline GitHub port the weekly watcher tests plan against."""

from __future__ import annotations

import copy
from typing import Any


class OfflineFakeGh:
    """Offline read-only FakeGh for real P1 repository_batch planning; forbids all writes."""

    def __init__(
        self,
        issues: list[dict[str, Any]] | None = None,
        comments: dict[int, list[dict[str, Any]]] | None = None,
    ):
        self.issues = copy.deepcopy(issues or [])
        self.comments = copy.deepcopy(comments or {})

    def list_issues(self, state: str, since: str | None = None, labels: str | None = None) -> list[dict[str, Any]]:
        wanted = set(filter(None, (labels or "").split(",")))
        out = []
        for issue in self.issues:
            if issue.get("state") != state:
                continue
            if since and str(issue.get("updated_at") or "") < since:
                continue
            issue_labels = {
                lbl["name"] if isinstance(lbl, dict) else lbl
                for lbl in issue.get("labels", [])
            }
            if wanted and not wanted <= issue_labels:
                continue
            out.append(copy.deepcopy(issue))
        return out

    def list_comments(self, number: int) -> list[dict[str, Any]]:
        return copy.deepcopy(self.comments.get(number, []))

    def child_state(self, number: int) -> str:
        return "unknown"

    def create_issue(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("OfflineFakeGh forbids create_issue")

    def edit_issue(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("OfflineFakeGh forbids edit_issue")

    def edit_labels(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("OfflineFakeGh forbids edit_labels")

    def comment(self, *args: Any, **kwargs: Any) -> Any:
        raise AssertionError("OfflineFakeGh forbids comment")
