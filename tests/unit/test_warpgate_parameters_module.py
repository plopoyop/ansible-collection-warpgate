"""Tests for warpgate_parameters module and the parameters client."""

import hashlib
from unittest.mock import MagicMock, patch

import pytest
import warpgate_parameters
from ansible.module_utils.common.arg_spec import ArgumentSpecValidator
from warpgate_client.parameters import (
    delete_logo,
    get_parameters,
    set_logo,
    update_parameters,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

CURRENT = {
    "allow_own_credential_management": True,
    "ssh_client_auth_publickey": True,
    "ssh_client_auth_password": True,
    "ssh_client_auth_keyboard_interactive": True,
    "password_login_mode": "Enabled",
    # Warpgate >= 0.29
    "mfa_enforcement": "Off",
    "mfa_policy_exempt_sso_users": True,
    "default_credential_policy": {},
    "ticket_self_service_enabled": False,
    "ticket_auto_approve_existing_access": False,
    "ticket_require_description": False,
    "ticket_request_show_all_targets": False,
    "target_click_action": "Connect",
    "open_targets_in_new_tab": "DefaultOn",
    "show_session_menu": True,
    "password_policy": {
        "min_length": 0,
        "require_uppercase": False,
        "require_lowercase": False,
        "require_digits": False,
        "require_special": False,
    },
    "record_scp": False,
    "record_desktop_keyboard_input": False,
    "ssh_host_key_verification": "Prompt",
    "login_protection_enabled": True,
    "lp_ip_max_attempts": 5,
    "lp_ip_block_duration_multiplier": 2.0,
    "lp_user_max_attempts": 10,
    "lp_user_exempt_admins": True,
    "banner": "",
    # Warpgate >= 0.30: GET returns only the logo etag, never the image itself.
    "logo_etag": None,
    "web_clients_enabled": True,
    "web_auth_max_age_seconds": None,
    "web_approval_grace_period_seconds": None,
    "admin_approval_timeout_seconds": None,
    "admin_approval_grace_period_seconds": None,
    "analytics_consent": "Undecided",
    "analytics_normal": False,
    "recordings_enable": False,
    "recordings_storage": {"kind": "Disk", "path": "./data/recordings"},
}


def _base_params(**overrides):
    params = dict(
        host="https://host/@warpgate/admin/api/",
        token="tok",
        api_username=None,
        api_password=None,
        allow_own_credential_management=None,
        rate_limit_bytes_per_second=None,
        ssh_client_auth_publickey=None,
        ssh_client_auth_password=None,
        ssh_client_auth_keyboard_interactive=None,
        ssh_host_key_verification=None,
        password_login_mode=None,
        mfa_enforcement=None,
        mfa_policy_exempt_sso_users=None,
        default_credential_policy=None,
        ticket_self_service_enabled=None,
        ticket_auto_approve_existing_access=None,
        ticket_max_duration_seconds=None,
        ticket_max_uses=None,
        ticket_require_description=None,
        ticket_request_show_all_targets=None,
        target_click_action=None,
        open_targets_in_new_tab=None,
        show_session_menu=None,
        password_policy=None,
        max_api_token_duration_seconds=None,
        record_scp=None,
        record_desktop_keyboard_input=None,
        login_protection_enabled=None,
        login_protection_retention_seconds=None,
        lp_ip_max_attempts=None,
        lp_ip_time_window_seconds=None,
        lp_ip_base_block_duration_seconds=None,
        lp_ip_block_duration_multiplier=None,
        lp_ip_max_block_duration_seconds=None,
        lp_ip_cooldown_reset_seconds=None,
        lp_user_max_attempts=None,
        lp_user_time_window_seconds=None,
        lp_user_auto_unlock=None,
        lp_user_lockout_duration_seconds=None,
        lp_user_exempt_admins=None,
        banner=None,
        logo=None,
        web_clients_enabled=None,
        web_auth_max_age_seconds=None,
        web_approval_grace_period_seconds=None,
        admin_approval_timeout_seconds=None,
        admin_approval_grace_period_seconds=None,
        analytics_consent=None,
        analytics_normal=None,
        recordings_enable=None,
        recordings_storage=None,
        insecure=False,
        timeout=30,
    )
    params.update(overrides)
    return params


def _run_module(params, check_mode=False):
    """Run the module main() and capture exit_json / fail_json."""
    with patch("warpgate_parameters.AnsibleModule") as mock_cls:
        mod = MagicMock()
        mod.params = params
        mod.check_mode = check_mode
        mod.debug = MagicMock()
        mock_cls.return_value = mod

        result = {}

        def capture_exit(**kwargs):
            result.update(kwargs)
            raise SystemExit(0)

        def capture_fail(**kwargs):
            result.update(kwargs)
            raise SystemExit(1)

        mod.exit_json = MagicMock(side_effect=capture_exit)
        mod.fail_json = MagicMock(side_effect=capture_fail)

        with patch("warpgate_parameters.WarpgateClient"):
            try:
                warpgate_parameters.main()
            except SystemExit:
                pass

        return result, mod


# ---------------------------------------------------------------------------
# Client functions
# ---------------------------------------------------------------------------


class TestParametersClient:
    def test_get_parameters(self, mock_client):
        mock_client._request.return_value = dict(CURRENT)
        assert get_parameters(mock_client) == CURRENT
        mock_client._request.assert_called_once_with("GET", "/parameters")

    def test_update_parameters_filters_unknown_keys(self, mock_client):
        values = dict(CURRENT)
        values["id"] = "parameters"  # read-only key returned by GET
        # Deprecated fields removed from the API in 0.29 but that an older
        # server might still echo back must never be sent on PUT.
        values["minimize_password_login"] = False
        values["web_ssh_enabled"] = True
        update_parameters(mock_client, values)
        method, path, body = mock_client._request.call_args[0]
        assert (method, path) == ("PUT", "/parameters")
        assert "id" not in body
        assert "minimize_password_login" not in body
        assert "web_ssh_enabled" not in body
        assert body["password_login_mode"] == "Enabled"
        assert body["web_clients_enabled"] is True
        assert body["mfa_enforcement"] == "Off"
        assert body["allow_own_credential_management"] is True

    def test_update_parameters_drops_none_values(self, mock_client):
        values = dict(CURRENT)
        values["rate_limit_bytes_per_second"] = None
        update_parameters(mock_client, values)
        body = mock_client._request.call_args[0][2]
        assert "rate_limit_bytes_per_second" not in body

    def test_update_parameters_never_sends_logo(self, mock_client):
        values = dict(CURRENT)
        values["logo"] = "data:image/png;base64,AAAA"
        update_parameters(mock_client, values)
        body = mock_client._request.call_args[0][2]
        assert "logo" not in body

    def test_set_logo(self, mock_client):
        set_logo(mock_client, "data:image/png;base64,AAAA")
        mock_client._request.assert_called_once_with(
            "PUT", "/parameters/logo", {"logo": "data:image/png;base64,AAAA"}
        )

    def test_delete_logo(self, mock_client):
        delete_logo(mock_client)
        mock_client._request.assert_called_once_with("DELETE", "/parameters/logo")


# ---------------------------------------------------------------------------
# Module behaviour
# ---------------------------------------------------------------------------


class TestParametersModule:
    def test_no_change_when_values_match(self):
        params = _base_params(show_session_menu=True)
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        mock_update.assert_not_called()
        assert result["changed"] is False
        assert "diff" not in result

    def test_change_triggers_update(self):
        params = _base_params(show_session_menu=False, record_scp=True)
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        mock_update.assert_called_once()
        sent = mock_update.call_args[0][1]
        assert sent["show_session_menu"] is False
        assert sent["record_scp"] is True
        # unspecified values are preserved from the server
        assert sent["allow_own_credential_management"] is True
        assert result["changed"] is True
        assert result["diff"]["before"]["show_session_menu"] is True
        assert result["diff"]["after"]["show_session_menu"] is False

    def test_check_mode_no_update_call(self):
        params = _base_params(record_scp=True)
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params, check_mode=True)
        mock_update.assert_not_called()
        assert result["changed"] is True

    def test_password_policy_partial_merge(self):
        params = _base_params(
            password_policy={
                "min_length": 12,
                "require_uppercase": None,
                "require_lowercase": None,
                "require_digits": None,
                "require_special": None,
            }
        )
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["password_policy"]["min_length"] == 12
        # other policy rules preserved from the server
        assert sent["password_policy"]["require_uppercase"] is False
        assert result["changed"] is True

    def test_mfa_enforcement_change(self):
        params = _base_params(mfa_enforcement="Require")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["mfa_enforcement"] == "Require"
        assert result["changed"] is True

    def test_default_credential_policy_change(self):
        params = _base_params(default_credential_policy={"ssh": ["PublicKey"]})
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["default_credential_policy"] == {"ssh": ["PublicKey"]}
        assert result["changed"] is True

    def test_default_credential_policy_is_idempotent(self):
        # The server echoes back every protocol, unset ones as null; a partial
        # policy must merge over them so a second run reports no change.
        current = dict(CURRENT)
        current["default_credential_policy"] = {
            "http": ["Password", "Totp"],
            "ssh": ["PublicKey"],
            "mysql": None,
            "postgres": None,
            "kubernetes": None,
            "rdp": None,
            "vnc": None,
        }
        params = _base_params(
            default_credential_policy={
                "ssh": ["PublicKey"],
                "http": ["Password", "Totp"],
            }
        )
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_target_click_action_change(self):
        params = _base_params(target_click_action="ShowInstructions")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["target_click_action"] == "ShowInstructions"
        assert result["changed"] is True

    def test_open_targets_in_new_tab_change(self):
        params = _base_params(open_targets_in_new_tab="ForcedOff")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["open_targets_in_new_tab"] == "ForcedOff"
        assert result["changed"] is True

    def test_password_login_mode_change(self):
        params = _base_params(password_login_mode="Disabled")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["password_login_mode"] == "Disabled"
        assert result["changed"] is True

    def test_login_protection_field_change(self):
        params = _base_params(lp_ip_max_attempts=3, web_clients_enabled=False)
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["lp_ip_max_attempts"] == 3
        assert sent["web_clients_enabled"] is False
        assert result["changed"] is True

    def test_banner_set(self):
        params = _base_params(banner="Authorized access only.")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["banner"] == "Authorized access only."
        assert result["changed"] is True

    def test_logo_set_when_etag_differs(self):
        # Server has no logo (logo_etag=None) -> the new logo is sent to the
        # dedicated endpoint, not with the other parameters (Warpgate >= 0.31).
        params = _base_params(logo="data:image/png;base64,AAAA")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
            patch("warpgate_parameters.set_logo") as mock_set_logo,
            patch("warpgate_parameters.delete_logo") as mock_delete_logo,
        ):
            result, mod = _run_module(params)
        mock_update.assert_not_called()
        mock_set_logo.assert_called_once()
        assert mock_set_logo.call_args[0][1] == "data:image/png;base64,AAAA"
        mock_delete_logo.assert_not_called()
        assert result["changed"] is True
        # The returned parameters redact the data URL for readability.
        assert result["parameters"]["logo"].startswith("<image data URL")

    def test_logo_with_other_parameter_change(self):
        params = _base_params(logo="data:image/png;base64,AAAA", banner="Hi")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
            patch("warpgate_parameters.set_logo") as mock_set_logo,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["banner"] == "Hi"
        mock_set_logo.assert_called_once()
        assert result["changed"] is True

    def test_logo_empty_string_deletes_existing_logo(self):
        current = dict(CURRENT)
        current["logo_etag"] = "abc"
        params = _base_params(logo="")
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
            patch("warpgate_parameters.set_logo") as mock_set_logo,
            patch("warpgate_parameters.delete_logo") as mock_delete_logo,
        ):
            result, mod = _run_module(params)
        mock_delete_logo.assert_called_once()
        mock_set_logo.assert_not_called()
        mock_update.assert_not_called()
        assert result["changed"] is True

    def test_logo_empty_string_without_logo_is_noop(self):
        params = _base_params(logo="")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
            patch("warpgate_parameters.delete_logo") as mock_delete_logo,
        ):
            result, mod = _run_module(params)
        mock_delete_logo.assert_not_called()
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_logo_delete_skipped_in_check_mode(self):
        current = dict(CURRENT)
        current["logo_etag"] = "abc"
        params = _base_params(logo="")
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.delete_logo") as mock_delete_logo,
        ):
            result, mod = _run_module(params, check_mode=True)
        mock_delete_logo.assert_not_called()
        assert result["changed"] is True

    def test_s3_storage_idempotent_with_031_defaults(self):
        # Warpgate 0.31 echoes a blank secret and serve_through_warpgate=false.
        current = dict(CURRENT)
        current["recordings_storage"] = {
            "kind": "S3",
            "bucket": "rec",
            "region": "eu-west-1",
            "endpoint": None,
            "path_style": False,
            "prefix": "",
            "scratch_path": None,
            "serve_through_warpgate": False,
            "credentials": {
                "mode": "Static",
                "access_key_id": "AKIA",
                "secret_access_key": "",
            },
        }
        storage = {
            "kind": "S3",
            "path": None,
            "bucket": "rec",
            "region": "eu-west-1",
            "endpoint": None,
            "path_style": False,
            "prefix": "",
            "scratch_path": None,
            "serve_through_warpgate": None,
            "credentials": {
                "mode": "Static",
                "access_key_id": "AKIA",
                "secret_access_key": None,
            },
        }
        params = _base_params(recordings_storage=storage)
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_s3_serve_through_warpgate_change(self):
        current = dict(CURRENT)
        current["recordings_storage"] = {
            "kind": "S3",
            "bucket": "rec",
            "region": "eu-west-1",
            "path_style": False,
            "prefix": "",
            "serve_through_warpgate": False,
            "credentials": {"mode": "Auto"},
        }
        storage = {
            "kind": "S3",
            "bucket": "rec",
            "region": "eu-west-1",
            "path_style": False,
            "prefix": "",
            "serve_through_warpgate": True,
            "credentials": {"mode": "Auto"},
        }
        params = _base_params(recordings_storage=storage)
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["recordings_storage"]["serve_through_warpgate"] is True
        assert result["changed"] is True

    def test_logo_unchanged_when_etag_matches(self):
        # When sha256(logo) == server logo_etag, nothing is sent.
        logo = "data:image/png;base64,AAAA"
        current = dict(CURRENT)
        current["logo_etag"] = hashlib.sha256(logo.encode("utf-8")).hexdigest()
        params = _base_params(logo=logo)
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_ssh_host_key_verification_change(self):
        params = _base_params(ssh_host_key_verification="AutoReject")
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["ssh_host_key_verification"] == "AutoReject"
        assert result["changed"] is True

    def test_recordings_storage_drops_unset_suboptions(self):
        storage = {
            "kind": "Disk",
            "path": "/var/lib/warpgate/recordings",
            "bucket": None,
            "region": None,
            "endpoint": None,
            "path_style": None,
            "prefix": None,
            "scratch_path": None,
            "credentials": None,
        }
        params = _base_params(recordings_storage=storage)
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["recordings_storage"] == {
            "kind": "Disk",
            "path": "/var/lib/warpgate/recordings",
        }

    def test_recordings_storage_s3_idempotent_against_null_echo(self):
        echoed = {
            "kind": "S3",
            "bucket": "recordings",
            "region": "eu-west-1",
            "endpoint": None,
            "path_style": False,
            "prefix": "",
            "scratch_path": None,
            "credentials": {
                "mode": "Static",
                "access_key_id": "AKIAEXAMPLE",
                "secret_access_key": None,
            },
        }
        storage = dict(echoed, credentials=dict(echoed["credentials"]))
        current = dict(CURRENT, recordings_storage=echoed)
        params = _base_params(recordings_storage=storage)
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        assert result["changed"] is False
        mock_update.assert_not_called()

    def test_recordings_storage_secret_is_no_log(self):
        with patch("warpgate_parameters.AnsibleModule") as mock_cls:
            mock_cls.side_effect = SystemExit
            with pytest.raises(SystemExit):
                warpgate_parameters.main()
        spec = mock_cls.call_args.kwargs["argument_spec"]
        result = ArgumentSpecValidator(spec).validate(
            {
                "host": "https://wg",
                "token": "api-token",
                "recordings_storage": {
                    "kind": "S3",
                    "bucket": "recordings",
                    "region": "eu-west-1",
                    "path_style": False,
                    "prefix": "",
                    "credentials": {
                        "mode": "Static",
                        "access_key_id": "AKIAEXAMPLE",
                        "secret_access_key": "s3-secret",
                    },
                },
            }
        )
        assert result.error_messages == []
        assert "s3-secret" in result._no_log_values
        assert "AKIAEXAMPLE" not in result._no_log_values

    def test_recordings_storage_preserved_when_unset(self):
        params = _base_params(recordings_enable=True)
        with (
            patch("warpgate_parameters.get_parameters", return_value=dict(CURRENT)),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(params)
        sent = mock_update.call_args[0][1]
        assert sent["recordings_enable"] is True
        # unmanaged storage is round-tripped unchanged from the server
        assert sent["recordings_storage"] == CURRENT["recordings_storage"]
        assert result["changed"] is True
