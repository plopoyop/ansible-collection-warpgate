"""
GitOps sync for the Warpgate API (Warpgate >= 0.31)

``POST /gitops/sync`` applies the configured source (or the given YAML when
no source is configured) and returns the resulting ``ProviderSync`` row; a
failed sync is still a 200 with ``status: Failed``. ``POST /gitops/dry-run``
plans the same sync without applying it.
"""

from __future__ import annotations

from typing import Any

from .client import path_segment


def _body(force_prune: bool, yaml: str | None) -> dict[str, Any]:
    body: dict[str, Any] = {}
    if force_prune:
        body["force_prune"] = True
    if yaml:
        body["yaml"] = yaml
    return body


def sync_gitops(
    client, force_prune: bool = False, yaml: str | None = None
) -> dict[str, Any]:
    """Runs a sync and waits for its outcome (a ``ProviderSync``)."""
    return client._request("POST", "/gitops/sync", _body(force_prune, yaml))


def dry_run_gitops(
    client, force_prune: bool = False, yaml: str | None = None
) -> dict[str, Any]:
    """Plans a sync without applying it (a ``DryRun``)."""
    return client._request("POST", "/gitops/dry-run", _body(force_prune, yaml))


def get_gitops_sync_plan(client, sync_id: str) -> list[dict[str, Any]]:
    """The changes a past sync planned."""
    return client._request("GET", f"/gitops/history/{path_segment(sync_id)}/plan")


def get_gitops_latest(client) -> dict[str, Any]:
    """The latest sync and the latest successful one."""
    return client._request("GET", "/gitops/history/latest")
