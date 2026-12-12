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
        gitops_source=None,
        gitops_prune=None,
        gitops_sync_on_startup=None,
        gitops_sync_interval_seconds=None,
        gitops_webhook_secret=None,
        update_secrets="on_create",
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

    def test_update_parameters_sends_gitops_nulls(self, mock_client):
        update_parameters(
            mock_client,
            dict(CURRENT),
            {"gitops_source": None, "gitops_sync_interval_seconds": None},
        )
        body = mock_client._request.call_args[0][2]
        assert body["gitops_source"] is None
        assert body["gitops_sync_interval_seconds"] is None

    def test_update_parameters_never_round_trips_gitops(self, mock_client):
        values = dict(CURRENT)
        values["gitops_source"] = {"kind": "Directory", "path": "/srv"}
        update_parameters(mock_client, values)
        assert "gitops_source" not in mock_client._request.call_args[0][2]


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
        # unspecified values are not sent: the server keeps them, and each
        # field needs its own admin permission on Warpgate >= 0.32
        assert sent == {
            "show_session_menu": False,
            "record_scp": True,
            "allow_own_credential_management": True,
        }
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
        # unmanaged storage is left to the server
        assert "recordings_storage" not in sent
        assert result["changed"] is True


AZURE_CURRENT = {
    "kind": "Azure",
    "account": "mywarpgatestorage",
    "container": "recordings",
    "endpoint": None,
    "prefix": "",
    "scratch_path": None,
    "serve_through_warpgate": False,
    "credentials": {
        "mode": "ServicePrincipal",
        "tenant_id": "tenant",
        "client_id": "client",
        "client_secret": "",
    },
}


def _azure_param(**overrides):
    storage = {
        "kind": "Azure",
        "path": None,
        "account": "mywarpgatestorage",
        "container": "recordings",
        "bucket": None,
        "region": None,
        "endpoint": None,
        "path_style": None,
        "prefix": "",
        "scratch_path": None,
        "serve_through_warpgate": None,
        "credentials": {
            "mode": "ServicePrincipal",
            "access_key_id": None,
            "secret_access_key": None,
            "tenant_id": "tenant",
            "client_id": "client",
            "client_secret": None,
        },
    }
    storage.update(overrides)
    return storage


class TestAzureRecordingsStorage:
    def _run(self, storage, current_storage=None):
        current = dict(
            CURRENT, recordings_storage=dict(current_storage or AZURE_CURRENT)
        )
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(_base_params(recordings_storage=storage))
        return result, mock_update

    def test_unchanged_azure_storage_is_idempotent(self):
        result, mock_update = self._run(_azure_param())
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_container_change_is_sent(self):
        result, mock_update = self._run(_azure_param(container="other"))
        sent = mock_update.call_args[0][1]["recordings_storage"]
        assert sent["container"] == "other"
        assert sent["credentials"]["mode"] == "ServicePrincipal"
        assert "access_key_id" not in sent["credentials"]
        assert result["changed"] is True

    def test_client_secret_reports_change(self):
        credentials = dict(_azure_param()["credentials"], client_secret="s3cr3t")
        result, mock_update = self._run(_azure_param(credentials=credentials))
        sent = mock_update.call_args[0][1]["recordings_storage"]
        assert sent["credentials"]["client_secret"] == "s3cr3t"
        assert result["changed"] is True

    def test_change_without_secret_sends_blank_secret(self):
        result, mock_update = self._run(_azure_param(prefix="wg/"))
        sent = mock_update.call_args[0][1]["recordings_storage"]
        assert sent["credentials"]["client_secret"] == ""
        assert sent["prefix"] == "wg/"

    @pytest.mark.parametrize(
        ("credentials", "current_credentials"),
        [
            (
                {"mode": "ManagedIdentity", "client_id": None},
                {"mode": "ManagedIdentity", "client_id": None},
            ),
            (
                {"mode": "ManagedIdentity", "client_id": "uami"},
                {"mode": "ManagedIdentity", "client_id": "uami"},
            ),
            ({"mode": "WorkloadIdentity"}, {"mode": "WorkloadIdentity"}),
            ({"mode": "DeveloperTools"}, {"mode": "DeveloperTools"}),
        ],
    )
    def test_other_credential_modes_are_idempotent(
        self, credentials, current_credentials
    ):
        result, mock_update = self._run(
            _azure_param(credentials=credentials),
            current_storage=dict(AZURE_CURRENT, credentials=current_credentials),
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    @pytest.mark.parametrize(
        ("storage", "message"),
        [
            (_azure_param(prefix=None), "requires prefix"),
            (_azure_param(bucket="b"), "does not support bucket"),
            (
                _azure_param(credentials={"mode": "Static", "access_key_id": "k"}),
                "supports the credential modes",
            ),
            (
                _azure_param(
                    credentials={"mode": "WorkloadIdentity", "client_id": "c"}
                ),
                "does not support client_id",
            ),
            (
                _azure_param(
                    credentials={"mode": "ServicePrincipal", "client_id": "c"}
                ),
                "requires tenant_id",
            ),
            (
                {
                    "kind": "S3",
                    "bucket": "b",
                    "region": "r",
                    "path_style": False,
                    "prefix": "",
                    "credentials": {"mode": "Static", "client_id": "c"},
                },
                "requires access_key_id",
            ),
            ({"kind": "Disk", "path": "/r", "bucket": "b"}, "does not support bucket"),
        ],
    )
    def test_invalid_storage_fails_before_api(self, storage, message):
        result, mock_update = self._run(storage)
        mock_update.assert_not_called()
        assert message in result["msg"]

    def test_argument_spec_accepts_azure(self):
        captured = {}

        def fake_module(argument_spec, **kwargs):
            captured.update(argument_spec)
            raise SystemExit

        with (
            patch("warpgate_parameters.AnsibleModule", side_effect=fake_module),
            pytest.raises(SystemExit),
        ):
            warpgate_parameters.main()
        storage = {
            "kind": "Azure",
            "account": "a",
            "container": "c",
            "prefix": "",
            "credentials": {
                "mode": "ServicePrincipal",
                "tenant_id": "t",
                "client_id": "c",
                "client_secret": "azure_DISTINCT_SECRET",
            },
        }
        result = ArgumentSpecValidator(captured).validate(
            {"host": "https://h", "token": "t", "recordings_storage": storage}
        )
        assert not result.error_messages
        assert "azure_DISTINCT_SECRET" in result._no_log_values


GIT_SOURCE = {
    "kind": "Git",
    "url": "https://git.example.com/infra/warpgate.git",
    "reference": "main",
    "username": None,
    "password": "",
    "path": "resources",
}


def _gitops_current(**overrides):
    current = dict(CURRENT)
    current.update(
        gitops_source=dict(GIT_SOURCE),
        gitops_prune=False,
        gitops_sync_on_startup=True,
        gitops_sync_interval_seconds=300,
        gitops_webhook_secret_set=True,
        gitops_git_password_set=True,
    )
    current.update(overrides)
    return current


def _git_param(**overrides):
    source = {
        "kind": "Git",
        "url": "https://git.example.com/infra/warpgate.git",
        "reference": "main",
        "username": None,
        "password": "ghp_DISTINCT_TOKEN_123",
        "path": "resources",
    }
    source.update(overrides)
    return source


class TestGitopsParameters:
    def _run(self, current, check_mode=False, **params):
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(_base_params(**params), check_mode=check_mode)
        gitops = mock_update.call_args[0][2] if mock_update.called else None
        return result, mock_update, gitops

    def test_unchanged_with_stored_secrets_is_idempotent(self):
        result, mock_update, _gitops = self._run(
            _gitops_current(),
            gitops_source=_git_param(),
            gitops_webhook_secret="a-webhook-secret-16",
            gitops_sync_interval_seconds=300,
            gitops_sync_on_startup=True,
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_source_without_password_is_idempotent(self):
        result, mock_update, _gitops = self._run(
            _gitops_current(), gitops_source=_git_param(password=None)
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_reference_change_keeps_stored_password(self):
        result, _update, gitops = self._run(
            _gitops_current(), gitops_source=_git_param(reference="v2")
        )
        assert gitops["gitops_source"]["reference"] == "v2"
        assert gitops["gitops_source"]["password"] == ""
        assert result["changed"] is True

    def test_url_change_sends_password(self):
        result, _update, gitops = self._run(
            _gitops_current(),
            gitops_source=_git_param(url="https://git.example.com/other.git"),
        )
        assert gitops["gitops_source"]["password"] == "ghp_DISTINCT_TOKEN_123"
        assert result["diff"]["after"]["gitops_source"]["password"] == "********"

    def test_password_sent_when_none_stored(self):
        _result, _update, gitops = self._run(
            _gitops_current(gitops_git_password_set=False),
            gitops_source=_git_param(),
        )
        assert gitops["gitops_source"]["password"] == "ghp_DISTINCT_TOKEN_123"

    def test_update_secrets_always(self):
        result, _update, gitops = self._run(
            _gitops_current(),
            gitops_source=_git_param(),
            gitops_webhook_secret="a-webhook-secret-16",
            update_secrets="always",
        )
        assert gitops["gitops_source"]["password"] == "ghp_DISTINCT_TOKEN_123"
        assert gitops["gitops_webhook_secret"] == "a-webhook-secret-16"
        assert result["parameters"]["gitops_webhook_secret"] == "********"
        assert "a-webhook-secret-16" not in str(result)
        assert "ghp_DISTINCT_TOKEN_123" not in str(result)

    def test_secret_reference_password_is_compared(self):
        current = _gitops_current(
            gitops_source=dict(GIT_SOURCE, password="secret://vault/kv/git#token")
        )
        result, mock_update, _gitops = self._run(
            current, gitops_source=_git_param(password="secret://vault/kv/git#token")
        )
        mock_update.assert_not_called()
        result, _update, gitops = self._run(
            current, gitops_source=_git_param(password="secret://vault/kv/git#other")
        )
        assert gitops["gitops_source"]["password"] == "secret://vault/kv/git#other"

    def test_directory_source(self):
        _result, _update, gitops = self._run(
            _gitops_current(),
            gitops_source={
                "kind": "Directory",
                "url": None,
                "reference": None,
                "username": None,
                "password": None,
                "path": "/srv/warpgate",
            },
        )
        assert gitops["gitops_source"] == {"kind": "Directory", "path": "/srv/warpgate"}

    def test_disable_source_webhook_and_interval(self):
        result, _update, gitops = self._run(
            _gitops_current(),
            gitops_source={"kind": "Disabled"},
            gitops_webhook_secret="",
            gitops_sync_interval_seconds=0,
        )
        assert gitops == {
            "gitops_source": None,
            "gitops_webhook_secret": None,
            "gitops_sync_interval_seconds": None,
        }
        assert result["changed"] is True

    def test_disable_already_disabled_is_noop(self):
        current = _gitops_current(
            gitops_source=None,
            gitops_webhook_secret_set=False,
            gitops_sync_interval_seconds=None,
        )
        result, mock_update, _gitops = self._run(
            current,
            gitops_source={"kind": "Disabled"},
            gitops_webhook_secret="",
            gitops_sync_interval_seconds=0,
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_check_mode_sends_nothing(self):
        result, mock_update, _gitops = self._run(
            _gitops_current(), check_mode=True, gitops_prune=True
        )
        mock_update.assert_not_called()
        assert result["changed"] is True

    def test_omitted_password_keeps_secret_reference(self):
        current = _gitops_current(
            gitops_source=dict(GIT_SOURCE, password="secret://vault/kv/git#token")
        )
        result, mock_update, _gitops = self._run(
            current, gitops_source=_git_param(password=None)
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_url_change_without_password_sends_none(self):
        _result, _update, gitops = self._run(
            _gitops_current(),
            gitops_source=_git_param(
                url="https://git.example.com/o.git", password=None
            ),
        )
        assert "password" not in gitops["gitops_source"]

    def test_webhook_secret_sent_when_none_stored(self):
        _result, _update, gitops = self._run(
            _gitops_current(gitops_webhook_secret_set=False),
            gitops_webhook_secret="a-webhook-secret-16",
        )
        assert gitops == {"gitops_webhook_secret": "a-webhook-secret-16"}

    def test_prune_and_startup_changes(self):
        result, _update, gitops = self._run(
            _gitops_current(), gitops_prune=True, gitops_sync_on_startup=False
        )
        assert gitops == {"gitops_prune": True, "gitops_sync_on_startup": False}
        assert result["diff"]["before"]["gitops_prune"] is False
        assert result["diff"]["after"]["gitops_prune"] is True

    def test_directory_to_git_sends_password(self):
        current = _gitops_current(
            gitops_source={"kind": "Directory", "path": "/srv"},
            gitops_git_password_set=False,
        )
        _result, _update, gitops = self._run(current, gitops_source=_git_param())
        assert gitops["gitops_source"]["password"] == "ghp_DISTINCT_TOKEN_123"

    def test_warpgate_030_fails(self):
        result, mock_update, _gitops = self._run(dict(CURRENT), gitops_prune=True)
        mock_update.assert_not_called()
        assert result["msg"] == "The gitops_* options require Warpgate >= 0.31"

    @pytest.mark.parametrize(
        ("params", "message"),
        [
            ({"gitops_sync_interval_seconds": -1}, "must be >= 0"),
            ({"gitops_webhook_secret": "short"}, "16 to 255"),
            (
                {"gitops_source": _git_param(url="https://u:p@git.example.com/a")},
                "without credentials",
            ),
            ({"gitops_source": _git_param(url="http://git.example.com/a")}, "https://"),
            ({"gitops_source": _git_param(path="/etc")}, "relative"),
            ({"gitops_source": _git_param(path="a/.git")}, "relative"),
            ({"gitops_source": _git_param(username="")}, "username"),
            (
                {
                    "gitops_source": {
                        "kind": "Directory",
                        "url": "https://git.example.com/a",
                        "path": "/srv",
                    }
                },
                "url not supported with kind Directory",
            ),
        ],
    )
    def test_invalid_input_fails_before_api(self, params, message):
        result, mock_update, _gitops = self._run(_gitops_current(), **params)
        mock_update.assert_not_called()
        assert message in result["msg"]


class TestGitopsArgumentSpec:
    def test_spec_validates_kind_and_masks_password(self):
        captured = {}

        def fake_module(argument_spec, **kwargs):
            captured.update(argument_spec)
            raise SystemExit

        with (
            patch("warpgate_parameters.AnsibleModule", side_effect=fake_module),
            pytest.raises(SystemExit),
        ):
            warpgate_parameters.main()
        validator = ArgumentSpecValidator(captured)
        base = {"host": "https://h", "token": "t"}
        missing = validator.validate(
            dict(base, gitops_source={"kind": "Git", "url": "https://g/a"})
        )
        assert missing.error_messages
        ok = validator.validate(
            dict(
                base,
                gitops_source={
                    "kind": "Git",
                    "url": "https://g/a",
                    "reference": "main",
                    "password": "ghp_DISTINCT_TOKEN_123",
                },
            )
        )
        assert not ok.error_messages
        assert "ghp_DISTINCT_TOKEN_123" in ok._no_log_values


class TestPostQuantumParameters:
    def _run(self, current, **params):
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            result, mod = _run_module(_base_params(**params))
        sent = mock_update.call_args[0][1] if mock_update.called else None
        return result, sent

    def _current(self, **overrides):
        current = dict(CURRENT)
        current.update(
            post_quantum_only_clients=["Ssh", "Http"],
            post_quantum_only_services=[],
            post_quantum_only_targets=[],
            ssh_post_quantum_host_key_enabled=False,
            lp_preauth_max_connections=1000,
            lp_preauth_max_connections_per_source=20,
            lp_preauth_timeout_seconds=30,
        )
        current.update(overrides)
        return current

    def test_same_list_in_another_order_is_idempotent(self):
        result, sent = self._run(
            self._current(), post_quantum_only_clients=["Http", "Ssh", "Ssh"]
        )
        assert sent is None
        assert result["changed"] is False

    def test_list_change_is_sent_deduplicated(self):
        result, sent = self._run(
            self._current(), post_quantum_only_targets=["Ssh", "Http", "Ssh"]
        )
        assert sent["post_quantum_only_targets"] == ["Http", "Ssh"]
        assert result["changed"] is True

    def test_empty_list_clears_requirement(self):
        result, sent = self._run(self._current(), post_quantum_only_clients=[])
        assert sent["post_quantum_only_clients"] == []

    def test_scalar_032_parameters(self):
        result, sent = self._run(
            self._current(),
            ssh_post_quantum_host_key_enabled=True,
            lp_preauth_timeout_seconds=10,
        )
        assert sent == {
            "ssh_post_quantum_host_key_enabled": True,
            "lp_preauth_timeout_seconds": 10,
            "allow_own_credential_management": True,
        }

    def test_rate_limit_sent_with_any_regular_change(self):
        """Warpgate < 0.29 resets an omitted rate limit."""
        result, sent = self._run(
            self._current(rate_limit_bytes_per_second=2048), record_scp=True
        )
        assert sent["rate_limit_bytes_per_second"] == 2048

    def test_gitops_only_change_sends_no_regular_field(self):
        """Warpgate 0.32 needs config_edit for regular fields: a GitOps-only
        change must not send them."""
        current = dict(
            self._current(),
            gitops_source=None,
            gitops_prune=False,
            gitops_sync_on_startup=True,
            gitops_sync_interval_seconds=None,
            gitops_webhook_secret_set=False,
            gitops_git_password_set=False,
        )
        with (
            patch("warpgate_parameters.get_parameters", return_value=current),
            patch("warpgate_parameters.update_parameters") as mock_update,
        ):
            _run_module(_base_params(gitops_prune=True))
        assert mock_update.call_args[0][1] == {}
        assert mock_update.call_args[0][2] == {"gitops_prune": True}

    def test_user_rate_limit_change_is_kept(self):
        result, sent = self._run(
            self._current(rate_limit_bytes_per_second=2048),
            rate_limit_bytes_per_second=4096,
        )
        assert sent == {
            "rate_limit_bytes_per_second": 4096,
            "allow_own_credential_management": True,
        }
