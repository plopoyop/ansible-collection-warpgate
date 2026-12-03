"""Tests for the warpgate_gitops_sync and warpgate_gitops_info modules."""

from unittest.mock import MagicMock, patch

import pytest
import warpgate_gitops_info
import warpgate_gitops_sync
from warpgate_client.client import WarpgateAPIError
from warpgate_client.gitops import (
    dry_run_gitops,
    get_gitops_latest,
    get_gitops_sync_plan,
    sync_gitops,
)

SYNC = {
    "id": "s1",
    "provider": {"id": "00000000-0000-0000-0000-000000000000", "label": "GitOps"},
    "triggered_by": "Api",
    "status": "Applied",
    "started_at": "2026-12-02T10:00:00Z",
    "checked_at": "2026-12-02T10:00:00Z",
    "source": "https://git.example.com/infra/warpgate.git@main",
    "revision": "abc123",
    "stats": {
        "create": 1,
        "update": 0,
        "adopt": 0,
        "delete": 0,
        "collision": 0,
        "blocked": 0,
        "guarded": 0,
        "would_prune": 0,
    },
    "needs_force": False,
}

PLAN = [
    {"kind": "Target", "name": "web", "action": "create", "fields": []},
    {"kind": "Role", "name": "old", "action": "would_prune", "fields": []},
]


def _params(**overrides):
    params = dict(
        host="https://host/@warpgate/admin/api/",
        token="tok",
        api_username=None,
        api_password=None,
        force_prune=False,
        yaml=None,
        insecure=False,
        timeout=30,
    )
    params.update(overrides)
    return params


def _run(module, params, check_mode=False):
    name = module.__name__
    with patch(f"{name}.AnsibleModule") as mock_cls:
        mod = MagicMock()
        mod.params = params
        mod.check_mode = check_mode
        mock_cls.return_value = mod
        result = {}

        def capture(**kwargs):
            result.update(kwargs)
            raise SystemExit

        mod.exit_json = MagicMock(side_effect=capture)
        mod.fail_json = MagicMock(side_effect=capture)
        with patch(f"{name}.WarpgateClient") as mock_client_cls:
            try:
                module.main()
            except SystemExit:
                pass
        return result, mod, mock_client_cls.return_value


class TestGitopsClient:
    def test_sync_sends_only_set_fields(self, mock_client):
        sync_gitops(mock_client)
        mock_client._request.assert_called_once_with("POST", "/gitops/sync", {})

    def test_sync_with_force_prune_and_yaml(self, mock_client):
        sync_gitops(mock_client, True, "kind: Role")
        mock_client._request.assert_called_once_with(
            "POST", "/gitops/sync", {"force_prune": True, "yaml": "kind: Role"}
        )

    def test_dry_run(self, mock_client):
        dry_run_gitops(mock_client)
        mock_client._request.assert_called_once_with("POST", "/gitops/dry-run", {})

    def test_plan_escapes_id(self, mock_client):
        get_gitops_sync_plan(mock_client, "a/b")
        mock_client._request.assert_called_once_with(
            "GET", "/gitops/history/a%2Fb/plan"
        )

    def test_latest(self, mock_client):
        get_gitops_latest(mock_client)
        mock_client._request.assert_called_once_with("GET", "/gitops/history/latest")


class TestGitopsSync:
    def test_applied_sync_is_changed_with_plan(self):
        with (
            patch("warpgate_gitops_sync.sync_gitops", return_value=dict(SYNC)),
            patch("warpgate_gitops_sync.get_gitops_sync_plan", return_value=PLAN),
        ):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        assert result["changed"] is True
        assert result["plan"] == [PLAN[0]]
        assert result["sync"]["revision"] == "abc123"
        client.logout.assert_called_once()

    def test_repeated_sync_extending_applied_row_is_ok(self):
        """Warpgate extends the latest (Applied) row when nothing changed."""
        extended = dict(SYNC, checked_at="2026-12-02T11:00:00Z")
        with (
            patch("warpgate_gitops_sync.sync_gitops", return_value=extended),
            patch("warpgate_gitops_sync.get_gitops_sync_plan") as mock_plan,
        ):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        assert result["changed"] is False
        assert result["plan"] == []
        mock_plan.assert_not_called()

    def test_unchanged_sync_is_ok(self):
        with (
            patch(
                "warpgate_gitops_sync.sync_gitops",
                return_value=dict(SYNC, status="Unchanged"),
            ),
            patch("warpgate_gitops_sync.get_gitops_sync_plan") as mock_plan,
        ):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        assert result["changed"] is False
        assert result["plan"] == []
        mock_plan.assert_not_called()

    def test_plan_error_does_not_fail_an_applied_sync(self):
        with (
            patch("warpgate_gitops_sync.sync_gitops", return_value=dict(SYNC)),
            patch(
                "warpgate_gitops_sync.get_gitops_sync_plan",
                side_effect=WarpgateAPIError(404, ""),
            ),
        ):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        mod.fail_json.assert_not_called()
        assert result["changed"] is True
        assert result["plan"] == []

    def test_failed_sync_fails(self):
        failed = dict(SYNC, status="Failed", error="cannot fetch the repository")
        with patch("warpgate_gitops_sync.sync_gitops", return_value=failed):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        mod.fail_json.assert_called_once()
        assert result["msg"] == "GitOps sync failed: cannot fetch the repository"

    def test_mass_deletion_guard_fails_with_hint(self):
        guarded = dict(SYNC, status="Failed", needs_force=True)
        with patch("warpgate_gitops_sync.sync_gitops", return_value=guarded):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        assert "force_prune" in result["msg"]

    def test_force_prune_and_yaml_are_passed(self):
        with (
            patch(
                "warpgate_gitops_sync.sync_gitops",
                return_value=dict(SYNC, status="Unchanged"),
            ) as mock_sync,
        ):
            _run(warpgate_gitops_sync, _params(force_prune=True, yaml="kind: Role"))
        assert mock_sync.call_args[0][1:] == (True, "kind: Role")

    def test_api_error_is_reported(self):
        with patch(
            "warpgate_gitops_sync.sync_gitops",
            side_effect=WarpgateAPIError(
                400,
                '"no GitOps source is configured"',
                details="no GitOps source is configured",
            ),
        ):
            result, mod, client = _run(warpgate_gitops_sync, _params())
        assert "no GitOps source is configured" in result["msg"]
        assert result["status_code"] == 400

    @pytest.mark.parametrize("pending", [True, False])
    def test_check_mode_runs_a_dry_run(self, pending):
        dry_run = {
            "source": "s",
            "revision": "abc123",
            "plan": PLAN,
            "unchanged": 1,
            "pending": pending,
        }
        with (
            patch("warpgate_gitops_sync.dry_run_gitops", return_value=dry_run),
            patch("warpgate_gitops_sync.sync_gitops") as mock_sync,
        ):
            result, mod, client = _run(warpgate_gitops_sync, _params(), check_mode=True)
        mock_sync.assert_not_called()
        assert result["changed"] is pending
        assert result["plan"] == [PLAN[0]]
        assert result["revision"] == "abc123"
        assert result["source"] == "s"
        assert result["unchanged"] == 1

    def test_check_mode_dry_run_error_fails(self):
        dry_run = {"source": "s", "unchanged": 0, "pending": False, "error": "boom"}
        with patch("warpgate_gitops_sync.dry_run_gitops", return_value=dry_run):
            result, mod, client = _run(warpgate_gitops_sync, _params(), check_mode=True)
        assert result["msg"] == "GitOps dry run failed: boom"


class TestGitopsInfo:
    def test_returns_latest_syncs(self):
        failed = dict(SYNC, id="s2", status="Failed", error="boom")
        with patch(
            "warpgate_gitops_info.get_gitops_latest",
            return_value={"latest": failed, "latest_success": SYNC},
        ):
            result, mod, client = _run(warpgate_gitops_info, _params())
        assert result["changed"] is False
        assert result["latest"]["status"] == "Failed"
        assert result["latest_success"]["id"] == "s1"

    def test_no_sync_yet(self):
        with patch("warpgate_gitops_info.get_gitops_latest", return_value={}):
            result, mod, client = _run(warpgate_gitops_info, _params())
        assert result["latest"] is None
        assert result["latest_success"] is None
