"""Tests for model classes: from_dict / to_dict round-trips and edge cases."""

from unittest.mock import MagicMock

from warpgate_client.admin_role import (
    OPTIONAL_PERMISSION_FIELDS,
    PERMISSION_FIELDS,
    AdminRole,
)
from warpgate_client.credential import (
    CertificateCredential,
    IssuedCertificateCredential,
    PasswordCredential,
    PublicKeyCredential,
    SsoCredential,
)
from warpgate_client.role import Role
from warpgate_client.target import TLS, Target, create_target, update_target
from warpgate_client.target_group import TargetGroup
from warpgate_client.ticket import Ticket, TicketAndSecret
from warpgate_client.user import User, UserRequireCredentialsPolicy

# ---------------------------------------------------------------------------
# UserRequireCredentialsPolicy
# ---------------------------------------------------------------------------


class TestCredentialPolicy:
    def test_to_dict_with_values(self):
        p = UserRequireCredentialsPolicy(
            http=["Password"], ssh=["PublicKey", "Password"]
        )
        assert p.to_dict() == {"http": ["Password"], "ssh": ["PublicKey", "Password"]}

    def test_to_dict_empty_when_no_policies(self):
        p = UserRequireCredentialsPolicy()
        assert p.to_dict() == {}

    def test_to_dict_empty_lists_are_excluded(self):
        """Empty lists are falsy — to_dict should return {}."""
        p = UserRequireCredentialsPolicy(http=[], ssh=[], mysql=[], postgres=[])
        assert p.to_dict() == {}

    def test_to_dict_partial(self):
        p = UserRequireCredentialsPolicy(ssh=["Password"])
        assert p.to_dict() == {"ssh": ["Password"]}

    def test_to_dict_none_fields_excluded(self):
        p = UserRequireCredentialsPolicy(http=None, ssh=["Totp"])
        assert p.to_dict() == {"ssh": ["Totp"]}

    def test_to_dict_with_kubernetes(self):
        p = UserRequireCredentialsPolicy(kubernetes=["Certificate", "Password"])
        assert p.to_dict() == {"kubernetes": ["Certificate", "Password"]}

    def test_to_dict_all_protocols(self):
        p = UserRequireCredentialsPolicy(
            http=["Password"],
            ssh=["PublicKey"],
            mysql=["Password"],
            postgres=["Password"],
            kubernetes=["Certificate"],
        )
        d = p.to_dict()
        assert d == {
            "http": ["Password"],
            "ssh": ["PublicKey"],
            "mysql": ["Password"],
            "postgres": ["Password"],
            "kubernetes": ["Certificate"],
        }


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------


class TestUser:
    def test_from_dict_minimal(self):
        u = User.from_dict({"id": "u1", "username": "alice"})
        assert u.id == "u1"
        assert u.username == "alice"
        assert u.description == ""
        assert u.credential_policy is None

    def test_from_dict_with_policy(self):
        data = {
            "id": "u1",
            "username": "alice",
            "description": "admin",
            "credential_policy": {"http": ["Password"], "ssh": ["PublicKey"]},
        }
        u = User.from_dict(data)
        assert u.credential_policy is not None
        assert u.credential_policy.http == ["Password"]
        assert u.credential_policy.ssh == ["PublicKey"]
        assert u.credential_policy.mysql is None
        assert u.credential_policy.kubernetes is None

    def test_from_dict_with_kubernetes_policy(self):
        data = {
            "id": "u1",
            "username": "alice",
            "credential_policy": {"kubernetes": ["Certificate"]},
        }
        u = User.from_dict(data)
        assert u.credential_policy is not None
        assert u.credential_policy.kubernetes == ["Certificate"]
        assert u.credential_policy.http is None

    def test_from_dict_null_policy(self):
        u = User.from_dict({"id": "u1", "username": "alice", "credential_policy": None})
        assert u.credential_policy is None

    def test_from_dict_empty_dict_policy(self):
        u = User.from_dict({"id": "u1", "username": "alice", "credential_policy": {}})
        assert u.credential_policy is None

    def test_to_dict_round_trip(self):
        data = {
            "id": "u1",
            "username": "alice",
            "description": "Alice",
            "credential_policy": {"ssh": ["PublicKey"]},
            "rate_limit_bytes_per_second": 1024,
            "ldap_server_id": "ldap1",
            "allowed_ip_ranges": ["10.0.0.0/8"],
        }
        assert User.from_dict(data).to_dict() == data

    def test_to_dict_without_policy(self):
        d = User.from_dict({"id": "u1", "username": "alice"}).to_dict()
        assert d["credential_policy"] == {}
        assert d["rate_limit_bytes_per_second"] is None
        assert d["allowed_ip_ranges"] == []


# ---------------------------------------------------------------------------
# Role
# ---------------------------------------------------------------------------


class TestRole:
    def test_from_dict(self):
        r = Role.from_dict(
            {"id": "r1", "name": "developers", "description": "Dev team"}
        )
        assert r.id == "r1"
        assert r.name == "developers"
        assert r.description == "Dev team"

    def test_from_dict_minimal(self):
        r = Role.from_dict({"id": "r1", "name": "ops"})
        assert r.description == ""

    def test_to_dict_round_trip(self):
        data = {
            "id": "r1",
            "name": "developers",
            "description": "Dev team",
            "is_default": True,
            "provider": None,
        }
        assert Role.from_dict(data).to_dict() == data

    def test_provider_label(self):
        role = Role.from_dict(
            {
                "id": "r1",
                "name": "developers",
                "provider": {
                    "id": "00000000-0000-0000-0000-000000000000",
                    "label": "GitOps",
                },
            }
        )
        assert role.provider == "GitOps"
        assert role.to_dict()["provider"] == "GitOps"


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------


class TestPasswordCredential:
    def test_from_dict(self):
        # The admin API's ExistingPasswordCredential only returns the id;
        # a ``password`` key in the payload is ignored by design.
        c = PasswordCredential.from_dict({"id": "c1", "password": "secret"})
        assert c.id == "c1"

    def test_from_dict_defaults(self):
        c = PasswordCredential.from_dict({})
        assert c.id == ""


class TestPublicKeyCredential:
    def test_from_dict(self):
        c = PublicKeyCredential.from_dict(
            {
                "id": "pk1",
                "label": "laptop",
                "openssh_public_key": "ssh-ed25519 AAAA...",
                "date_added": "2024-01-01",
                "last_used": "2024-06-01",
            }
        )
        assert c.label == "laptop"
        assert c.openssh_public_key == "ssh-ed25519 AAAA..."

    def test_from_dict_defaults(self):
        c = PublicKeyCredential.from_dict({})
        assert c.id == ""
        assert c.label == ""


class TestSsoCredential:
    def test_from_dict(self):
        c = SsoCredential.from_dict(
            {"id": "s1", "provider": "google", "email": "a@b.com"}
        )
        assert c.provider == "google"
        assert c.email == "a@b.com"


class TestCertificateCredential:
    def test_from_dict(self):
        c = CertificateCredential.from_dict(
            {
                "id": "cert1",
                "label": "laptop-cert",
                "date_added": "2026-01-15T10:00:00Z",
                "last_used": "2026-01-16T12:00:00Z",
                "fingerprint": "SHA256:abc123",
            }
        )
        assert c.id == "cert1"
        assert c.label == "laptop-cert"
        assert c.fingerprint == "SHA256:abc123"
        assert c.date_added == "2026-01-15T10:00:00Z"
        assert c.last_used == "2026-01-16T12:00:00Z"

    def test_from_dict_defaults(self):
        c = CertificateCredential.from_dict({})
        assert c.id == ""
        assert c.label == ""
        assert c.fingerprint == ""


class TestIssuedCertificateCredential:
    def test_from_dict(self):
        ic = IssuedCertificateCredential.from_dict(
            {
                "credential": {
                    "id": "cert1",
                    "label": "my-cert",
                    "fingerprint": "SHA256:xyz",
                },
                "certificate_pem": "-----BEGIN CERTIFICATE-----\nABC\n-----END CERTIFICATE-----",
            }
        )
        assert ic.credential.id == "cert1"
        assert ic.credential.label == "my-cert"
        assert ic.certificate_pem.startswith("-----BEGIN CERTIFICATE-----")

    def test_from_dict_defaults(self):
        ic = IssuedCertificateCredential.from_dict({})
        assert ic.credential.id == ""
        assert ic.certificate_pem == ""


# ---------------------------------------------------------------------------
# Target / TLS
# ---------------------------------------------------------------------------


class TestTLS:
    def test_to_dict(self):
        t = TLS(mode="Required", verify=True)
        assert t.to_dict() == {"mode": "Required", "verify": True}


class TestTarget:
    def test_from_dict(self):
        t = Target.from_dict(
            {
                "id": "t1",
                "name": "prod-ssh",
                "description": "Production",
                "group_id": "g1",
                "allow_roles": ["r1", "r2"],
                "options": {"kind": "Ssh", "host": "10.0.0.1"},
            }
        )
        assert t.id == "t1"
        assert t.allow_roles == ["r1", "r2"]
        assert t.options["kind"] == "Ssh"

    def test_from_dict_defaults(self):
        t = Target.from_dict({"id": "t1", "name": "web"})
        assert t.description == ""
        assert t.allow_roles == []
        assert t.options == {}

    def test_to_dict_round_trip(self):
        data = {
            "id": "t1",
            "name": "web",
            "description": "Web server",
            "group_id": "g1",
            "allow_roles": ["r1"],
            "options": {"kind": "Ssh"},
            "rate_limit_bytes_per_second": 2048,
            "provider": None,
        }
        assert Target.from_dict(data).to_dict() == data

    def test_provider_label(self):
        target = Target.from_dict(
            {"id": "t1", "name": "web", "provider": {"id": "p1", "label": "GitOps"}}
        )
        assert target.provider == "GitOps"

    def test_to_dict_redacts_credentials(self):
        target = Target(
            id="t1",
            name="k8s",
            options={
                "kind": "Kubernetes",
                "cluster_url": "https://k8s:6443",
                "auth": {
                    "kind": "Certificate",
                    "certificate": "CERT-PEM",
                    "private_key": "KEY-PEM",
                },
            },
        )
        auth = target.to_dict()["options"]["auth"]
        assert auth["private_key"] == "********"
        assert auth["certificate"] == "CERT-PEM"
        assert target.options["auth"]["private_key"] == "KEY-PEM"

    def test_to_dict_redacts_password_token_and_headers(self):
        ssh = Target(
            id="t1",
            name="ssh",
            options={"kind": "Ssh", "auth": {"kind": "Password", "password": "p"}},
        )
        k8s = Target(
            id="t2",
            name="k8s",
            options={"kind": "Kubernetes", "auth": {"kind": "Token", "token": "t"}},
        )
        http = Target(
            id="t3",
            name="http",
            options={"kind": "Http", "headers": {"Authorization": "Bearer x"}},
        )
        assert ssh.to_dict()["options"]["auth"]["password"] == "********"
        assert k8s.to_dict()["options"]["auth"]["token"] == "********"
        assert http.to_dict()["options"]["headers"] == {"Authorization": "********"}

    def test_to_dict_redacts_url_userinfo(self):
        target = Target(
            id="t1",
            name="http",
            options={"kind": "Http", "url": "https://user:pass@app.local/path"},
        )
        assert target.to_dict()["options"]["url"] == "https://********@app.local/path"

    def test_to_dict_keeps_secret_references(self):
        ref = "secret://vault/secret/db#password"
        target = Target(
            id="t1",
            name="db",
            options={"kind": "Postgres", "auth": {"kind": "Password", "password": ref}},
        )
        assert target.to_dict()["options"]["auth"]["password"] == ref


# ---------------------------------------------------------------------------
# TargetGroup
# ---------------------------------------------------------------------------


class TestTargetGroup:
    def test_from_dict(self):
        g = TargetGroup.from_dict(
            {"id": "g1", "name": "prod", "description": "Prod", "color": "Danger"}
        )
        assert g.color == "Danger"

    def test_from_dict_null_color(self):
        g = TargetGroup.from_dict({"id": "g1", "name": "dev", "color": None})
        assert g.color == ""

    def test_to_dict_round_trip(self):
        data = {
            "id": "g1",
            "name": "prod",
            "description": "Prod",
            "color": "Danger",
            "provider": None,
        }
        assert TargetGroup.from_dict(data).to_dict() == data

    def test_provider_without_label_falls_back_to_id(self):
        group = TargetGroup.from_dict(
            {"id": "g1", "name": "prod", "provider": {"id": "p1", "label": ""}}
        )
        assert group.provider == "p1"


# ---------------------------------------------------------------------------
# AdminRole
# ---------------------------------------------------------------------------


class TestAdminRole:
    def test_to_dict_exposes_every_permission(self):
        d = AdminRole.from_dict(
            {"id": "a1", "name": "auditor", "sessions_view": True}
        ).to_dict()
        assert d["id"] == "a1"
        assert d["name"] == "auditor"
        assert d["permissions"]["sessions_view"] is True
        assert set(d["permissions"]) == set(PERMISSION_FIELDS)
        assert all(
            v is False for k, v in d["permissions"].items() if k != "sessions_view"
        )

    def test_to_dict_is_a_copy(self):
        role = AdminRole.from_dict({"id": "a1", "name": "auditor"})
        role.to_dict()["permissions"]["config_edit"] = True
        assert role.permissions["config_edit"] is False

    def test_032_permissions_are_read_when_returned(self):
        role = AdminRole.from_dict(
            {"id": "a1", "name": "ops", "config_edit": True, "gitops_manage": True}
        )
        assert role.permissions["gitops_manage"] is True
        assert "ssh_keys_edit" not in role.permissions

    def test_request_body_omits_unset_032_permissions(self):
        body = AdminRole(
            name="ops", permissions={"config_edit": True}
        ).to_request_body()
        assert not set(OPTIONAL_PERMISSION_FIELDS) & set(body)
        body = AdminRole(
            name="ops", permissions={"gitops_manage": False}
        ).to_request_body()
        assert body["gitops_manage"] is False

    def test_permission_fields_include_approve_sessions(self):
        # Required boolean added to AdminRoleDataRequest in Warpgate 0.29.
        assert "approve_sessions" in PERMISSION_FIELDS


# ---------------------------------------------------------------------------
# Target create/update request body (Warpgate 0.29 required fields)
# ---------------------------------------------------------------------------


class TestTargetRequestBody:
    _APPROVAL_FIELDS = (
        "require_approval",
        "ticket_requests_disabled",
        "ticket_require_approval",
    )

    def _client(self):
        client = MagicMock()
        client._request.return_value = {"id": "t1", "name": "t"}
        return client

    def test_create_target_sends_required_approval_fields(self):
        client = self._client()
        create_target(client, "t", options={})
        body = client._request.call_args[0][2]
        for field in self._APPROVAL_FIELDS:
            assert body[field] is False

    def test_update_target_forwards_approval_flags(self):
        client = self._client()
        update_target(client, "t1", "t", require_approval=True)
        body = client._request.call_args[0][2]
        assert body["require_approval"] is True
        assert body["ticket_requests_disabled"] is False
        assert body["ticket_require_approval"] is False


# ---------------------------------------------------------------------------
# Ticket / TicketAndSecret
# ---------------------------------------------------------------------------


class TestTicket:
    def test_from_dict(self):
        t = Ticket.from_dict(
            {
                "id": "tk1",
                "username": "admin",
                "target": "web",
                "uses_left": "3",
                "expiry": "2099-12-31",
            }
        )
        assert t.id == "tk1"
        assert t.uses_left == "3"

    def test_from_dict_defaults(self):
        t = Ticket.from_dict({})
        assert t.id == ""


class TestTicketAndSecret:
    def test_from_dict(self):
        ts = TicketAndSecret.from_dict(
            {
                "ticket": {"id": "tk1", "username": "admin"},
                "secret": "s3cr3t",
            }
        )
        assert ts.secret == "s3cr3t"
        assert ts.ticket.id == "tk1"
