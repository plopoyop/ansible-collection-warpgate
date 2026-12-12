"""
Global parameters management for the Warpgate API

This module provides functions to read and update the Warpgate global
parameters (singleton resource, Warpgate >= 0.24). The ``GET /parameters``
endpoint returns a ``ParameterValues`` object; ``PUT /parameters`` accepts a
``ParameterUpdate`` object with the same fields.

Warpgate 0.26 replaces the writable ``minimize_password_login`` boolean with
the ``password_login_mode`` enum and adds the login-protection (brute-force),
SSH banner, WebSSH and analytics parameters. ``minimize_password_login`` is
still returned by ``GET`` (deprecated, derived from ``password_login_mode``)
but is no longer accepted by ``PUT``.

Warpgate 0.27 renames ``ssh_banner`` to ``banner`` and ``web_ssh_enabled`` to
``web_clients_enabled`` (``web_ssh_enabled`` stays as a deprecated read-only
alias in ``GET``), and adds the ``ssh_host_key_verification`` mode, the web
reauthentication settings (``web_auth_max_age_seconds``,
``web_approval_grace_period_seconds``) and the session-recording parameters
(``recordings_enable`` and the ``recordings_storage`` disk/S3 config).

Warpgate 0.28 adds the ``open_targets_in_new_tab`` mode.

Warpgate 0.29 makes breaking API changes: the deprecated ``minimize_password_login``
and ``web_ssh_enabled`` fields are removed from the ``GET`` response (use
``password_login_mode`` and ``web_clients_enabled``). It adds the MFA enforcement
policy (``mfa_enforcement``, ``mfa_policy_exempt_sso_users``), the
``default_credential_policy``, ``record_desktop_keyboard_input`` and the session
approval settings (``admin_approval_timeout_seconds``,
``admin_approval_grace_period_seconds``).

Warpgate 0.30 adds the custom ``logo`` (a writable image data URL, ``null``
clears it). ``GET`` returns only ``logo_etag`` (lowercase hex sha256 of the
stored data URL), never the image itself, so callers compare
``sha256(logo)`` with ``logo_etag`` to stay idempotent.

Warpgate 0.31 moves the logo out of ``PUT /parameters`` to its own
``PUT /parameters/logo`` (set) and ``DELETE /parameters/logo`` (clear)
endpoints, and adds ``serve_through_warpgate`` to the S3 recordings storage.
The stored S3 ``secret_access_key`` is now returned blank instead of ``null``.
It also adds the GitOps settings (``gitops_*``). The Git password and the
webhook secret are write-only: ``GET`` blanks the inline password and only
reports ``gitops_git_password_set`` / ``gitops_webhook_secret_set``. A blank
password on update keeps the stored one while the URL is unchanged, and
``null`` clears a nullable setting.

Warpgate 0.32 adds the post-quantum policies (``post_quantum_only_*``,
``ssh_post_quantum_host_key_enabled``) and the pre-authentication connection
limits (``lp_preauth_*``).
"""

from __future__ import annotations

from typing import Any

# Fields accepted by the /parameters endpoint (ParameterUpdate schema).
PARAMETER_FIELDS = (
    "allow_own_credential_management",
    "rate_limit_bytes_per_second",
    "ssh_client_auth_publickey",
    "ssh_client_auth_password",
    "ssh_client_auth_keyboard_interactive",
    "ssh_host_key_verification",
    "password_login_mode",
    "mfa_enforcement",
    "mfa_policy_exempt_sso_users",
    "default_credential_policy",
    "ticket_self_service_enabled",
    "ticket_auto_approve_existing_access",
    "ticket_max_duration_seconds",
    "ticket_max_uses",
    "ticket_require_description",
    "ticket_request_show_all_targets",
    "target_click_action",
    "open_targets_in_new_tab",
    "show_session_menu",
    "password_policy",
    "max_api_token_duration_seconds",
    "record_scp",
    "record_desktop_keyboard_input",
    "login_protection_enabled",
    "login_protection_retention_seconds",
    "lp_ip_max_attempts",
    "lp_ip_time_window_seconds",
    "lp_ip_base_block_duration_seconds",
    "lp_ip_block_duration_multiplier",
    "lp_ip_max_block_duration_seconds",
    "lp_ip_cooldown_reset_seconds",
    "lp_user_max_attempts",
    "lp_user_time_window_seconds",
    "lp_user_auto_unlock",
    "lp_user_lockout_duration_seconds",
    "lp_user_exempt_admins",
    "lp_preauth_max_connections",
    "lp_preauth_max_connections_per_source",
    "lp_preauth_timeout_seconds",
    "ssh_post_quantum_host_key_enabled",
    "post_quantum_only_clients",
    "post_quantum_only_services",
    "post_quantum_only_targets",
    "banner",
    "web_clients_enabled",
    "web_auth_max_age_seconds",
    "web_approval_grace_period_seconds",
    "admin_approval_timeout_seconds",
    "admin_approval_grace_period_seconds",
    "analytics_consent",
    "analytics_normal",
    "recordings_enable",
    "recordings_storage",
)

# GitOps settings (Warpgate >= 0.31), sent only when explicitly changed.
GITOPS_FIELDS = (
    "gitops_source",
    "gitops_prune",
    "gitops_sync_on_startup",
    "gitops_sync_interval_seconds",
    "gitops_webhook_secret",
)

# Sub-fields of the password_policy object (PasswordPolicy schema).
PASSWORD_POLICY_FIELDS = (
    "min_length",
    "require_uppercase",
    "require_lowercase",
    "require_digits",
    "require_special",
)

TARGET_CLICK_ACTIONS = ("Connect", "ShowInstructions")

# open_targets_in_new_tab enum (Warpgate >= 0.28).
OPEN_TARGETS_IN_NEW_TAB_MODES = ("DefaultOn", "DefaultOff", "ForcedOn", "ForcedOff")

# password_login_mode enum (Warpgate >= 0.26).
PASSWORD_LOGIN_MODES = ("Enabled", "Minimized", "Disabled")

# analytics_consent enum (Warpgate >= 0.26).
ANALYTICS_CONSENT_VALUES = ("Undecided", "Off", "On")

# ssh_host_key_verification enum (Warpgate >= 0.27).
SSH_HOST_KEY_VERIFICATION_MODES = ("Prompt", "AutoAccept", "AutoReject", "Ignore")

# mfa_enforcement enum (Warpgate >= 0.29).
MFA_ENFORCEMENT_VALUES = ("Off", "Enroll", "Require")


def get_parameters(client) -> dict[str, Any]:
    """
    Retrieves the global parameters from the Warpgate API.

    Args:
        client: WarpgateClient instance

    Returns:
        Dict with the current ParameterValues
    """
    return client._request("GET", "/parameters")


def update_parameters(
    client, values: dict[str, Any], gitops: dict[str, Any] | None = None
) -> None:
    """
    Updates the global parameters in Warpgate.

    Every field of the ``ParameterUpdate`` schema is optional (Warpgate >= 0.26)
    and omitted ones keep their value, so callers pass only the fields to
    change: Warpgate >= 0.32 requires ``config_edit`` for the regular fields and
    ``gitops_manage`` for the ``gitops_*`` ones. Keys not in
    :data:`PARAMETER_FIELDS` (e.g. the deprecated ``minimize_password_login``)
    and ``None`` values are dropped from the request body.

    Args:
        client: WarpgateClient instance
        values: Parameters to change (unknown keys are dropped)
        gitops: GitOps fields to change, sent as is (``None`` clears them)
    """
    body = {k: v for k, v in values.items() if k in PARAMETER_FIELDS and v is not None}
    body.update({k: v for k, v in (gitops or {}).items() if k in GITOPS_FIELDS})
    client._request("PUT", "/parameters", body)


def set_logo(client, logo: str) -> None:
    """Replaces the custom logo (image data URL, Warpgate >= 0.31)."""
    client._request("PUT", "/parameters/logo", {"logo": logo})


def delete_logo(client) -> None:
    """Removes the custom logo (Warpgate >= 0.31)."""
    client._request("DELETE", "/parameters/logo")
