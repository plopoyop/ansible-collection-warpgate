"""Tests for the warpgate_admin_role module."""

from unittest.mock import MagicMock, patch

import warpgate_admin_role
from warpgate_client.admin_role import PERMISSION_FIELDS, AdminRole


def _params(**overrides):
    params = dict(
        host="https://host/@warpgate/admin/api/",
        token="tok",
        api_username=None,
        api_password=None,
        id=None,
        name="ops",
        description="",
        permissions={f: False for f in PERMISSION_FIELDS},
        state="present",
        insecure=False,
        timeout=30,
    )
    params["permissions"].update(
        gitops_manage=None,
        ssh_keys_create=None,
        ssh_keys_edit=None,
        ssh_keys_delete=None,
    )
    params.update(overrides)
    return params


def _run(params, existing, check_mode=False):
    with patch("warpgate_admin_role.AnsibleModule") as mock_cls:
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
        with (
            patch("warpgate_admin_role.WarpgateClient"),
            patch("warpgate_admin_role.get_admin_roles", return_value=existing),
            patch("warpgate_admin_role.update_admin_role") as mock_update,
            patch("warpgate_admin_role.create_admin_role") as mock_create,
        ):
            try:
                warpgate_admin_role.main()
            except SystemExit:
                pass
        return result, mock_update, mock_create


def _migrated_role():
    """A role with config_edit after the 0.32 migration granted the new ones."""
    data = {f: False for f in PERMISSION_FIELDS}
    data.update(
        id="a1",
        name="ops",
        description="",
        config_edit=True,
        gitops_manage=True,
        ssh_keys_create=True,
        ssh_keys_edit=True,
        ssh_keys_delete=True,
    )
    return AdminRole.from_dict(data)


def _with(params, **permissions):
    params["permissions"].update(permissions)
    return params


class TestAdminRole032Permissions:
    def test_omitted_032_permissions_keep_migrated_grants(self):
        result, mock_update, _create = _run(
            _with(_params(), config_edit=True), [_migrated_role()]
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_other_change_does_not_send_omitted_032_permissions(self):
        result, mock_update, _create = _run(
            _with(_params(), config_edit=True, sessions_view=True), [_migrated_role()]
        )
        sent = mock_update.call_args[0][4]
        assert "gitops_manage" not in sent
        assert sent["sessions_view"] is True
        assert result["changed"] is True

    def test_explicit_032_permission_is_applied(self):
        result, mock_update, _create = _run(
            _with(_params(), config_edit=True, gitops_manage=False),
            [_migrated_role()],
        )
        assert mock_update.call_args[0][4]["gitops_manage"] is False
        assert result["diff"]["after"]["permissions"]["gitops_manage"] is False
        assert result["diff"]["after"]["permissions"]["ssh_keys_edit"] is True

    def test_explicit_032_permission_already_set_is_ok(self):
        result, mock_update, _create = _run(
            _with(_params(), config_edit=True, gitops_manage=True),
            [_migrated_role()],
        )
        mock_update.assert_not_called()
        assert result["changed"] is False

    def test_create_sends_only_set_032_permissions(self):
        result, _update, mock_create = _run(_with(_params(), ssh_keys_create=True), [])
        sent = mock_create.call_args[0][3]
        assert sent["ssh_keys_create"] is True
        assert "gitops_manage" not in sent

    def test_031_role_without_new_permissions_is_unchanged(self):
        data = {f: False for f in PERMISSION_FIELDS}
        data.update(id="a1", name="ops", description="", config_edit=True)
        result, mock_update, _create = _run(
            _with(_params(), config_edit=True), [AdminRole.from_dict(data)]
        )
        mock_update.assert_not_called()
        assert result["changed"] is False
