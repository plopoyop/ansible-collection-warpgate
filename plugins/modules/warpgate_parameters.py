#!/usr/bin/python


ANSIBLE_METADATA = {
    "metadata_version": "1.0",
    "status": ["preview"],
    "supported_by": "community",
}

DOCUMENTATION = """
---
module: warpgate_parameters

short_description: Manages Warpgate global parameters

description:
    - This module configures the global parameters of a Warpgate instance
      (singleton resource, Warpgate >= 0.24).
    - Only the options you set are changed; every other parameter keeps its
      current server-side value.
    - With Warpgate >= 0.32, changing the C(gitops_*) options needs the
      C(gitops_manage) admin permission, and the other options C(config_edit).
    - Options marked for a newer Warpgate version are ignored by older servers,
      so setting them there reports a change on every run.

version_added: "1.2.0"

options:
    host:
        description:
            - Base URL of the Warpgate instance (e.g., https://warpgate.example.com)
        type: str
        required: true
    token:
        description:
            - Warpgate API authentication token. If provided, takes priority over api_username/api_password.
        type: str
        required: false
    api_username:
        description:
            - Warpgate admin username. Use with api_password to obtain a token automatically.
        type: str
        required: false
    api_password:
        description:
            - Warpgate admin password. Use with api_username instead of token.
        type: str
        required: false
    allow_own_credential_management:
        description:
            - Allow users to manage their own credentials.
        type: bool
    rate_limit_bytes_per_second:
        description:
            - Global bandwidth limit in bytes per second.
        type: int
    ssh_client_auth_publickey:
        description:
            - Enable SSH public key authentication for clients.
        type: bool
    ssh_client_auth_password:
        description:
            - Enable SSH password authentication for clients.
        type: bool
    ssh_client_auth_keyboard_interactive:
        description:
            - Enable SSH keyboard-interactive authentication for clients.
        type: bool
    password_login_mode:
        description:
            - How the password login form is presented on the gateway login page
              (Warpgate >= 0.26).
            - V(Enabled) shows the password form alongside other methods,
              V(Minimized) hides it behind a link, V(Disabled) removes password
              login entirely (SSO only).
        type: str
        choices: ["Enabled", "Minimized", "Disabled"]
    mfa_enforcement:
        description:
            - Global multi-factor authentication enforcement policy
              (Warpgate >= 0.29).
            - V(Off) does not enforce MFA, V(Enroll) prompts users to enrol a
              second factor, V(Require) blocks access until MFA is enrolled.
        type: str
        choices: ["Off", "Enroll", "Require"]
    mfa_policy_exempt_sso_users:
        description:
            - Exempt SSO-authenticated users from the MFA enforcement policy
              (Warpgate >= 0.29).
        type: bool
    default_credential_policy:
        description:
            - Credential policy applied by default to new users (Warpgate >= 0.29).
            - A mapping of protocol to the list of required credential kinds.
              Valid protocols are C(http), C(ssh), C(mysql), C(postgres) and
              C(kubernetes); see the EXAMPLES section for the structure.
        type: dict
    ticket_self_service_enabled:
        description:
            - Enable the ticket self-service request system.
        type: bool
    ticket_auto_approve_existing_access:
        description:
            - Automatically approve ticket requests when the requester already has access.
        type: bool
    ticket_max_duration_seconds:
        description:
            - Maximum ticket duration in seconds.
        type: int
    ticket_max_uses:
        description:
            - Maximum number of uses for tickets.
        type: int
    ticket_require_description:
        description:
            - Require a description for ticket requests.
        type: bool
    ticket_request_show_all_targets:
        description:
            - Display all targets when requesting tickets.
        type: bool
    target_click_action:
        description:
            - Action performed when clicking a target in the UI.
        type: str
        choices: ["Connect", "ShowInstructions"]
    open_targets_in_new_tab:
        description:
            - Whether HTTP targets open in a new browser tab (Warpgate >= 0.28).
            - V(DefaultOn) and V(DefaultOff) set the default that users can
              toggle; V(ForcedOn) and V(ForcedOff) enforce it without a toggle.
        type: str
        choices: ["DefaultOn", "DefaultOff", "ForcedOn", "ForcedOff"]
    show_session_menu:
        description:
            - Inject a session menu into HTTP sessions, allowing users to log
              out or return to the home page.
        type: bool
    password_policy:
        description:
            - Rules that user passwords must satisfy (Warpgate >= 0.25).
        type: dict
        suboptions:
            min_length:
                description: Minimum number of characters (0 = no requirement).
                type: int
            require_uppercase:
                description: Require at least one uppercase character.
                type: bool
            require_lowercase:
                description: Require at least one lowercase character.
                type: bool
            require_digits:
                description: Require at least one digit.
                type: bool
            require_special:
                description: Require at least one special character.
                type: bool
    max_api_token_duration_seconds:
        description:
            - Maximum API token duration in seconds.
        type: int
    record_scp:
        description:
            - Record SCP sessions.
        type: bool
    record_desktop_keyboard_input:
        description:
            - Record keyboard input in desktop (RDP/VNC) session recordings
              (Warpgate >= 0.29).
        type: bool
    login_protection_enabled:
        description:
            - Enable brute-force protection (IP blocking and user lockout,
              Warpgate >= 0.26).
        type: bool
    login_protection_retention_seconds:
        description:
            - How long failed-login records are retained, in seconds.
        type: int
    lp_ip_max_attempts:
        description:
            - Number of failed attempts from an IP before it is blocked.
        type: int
    lp_ip_time_window_seconds:
        description:
            - Sliding window (seconds) over which per-IP failed attempts are counted.
        type: int
    lp_ip_base_block_duration_seconds:
        description:
            - Initial block duration (seconds) applied to an IP.
        type: int
    lp_ip_block_duration_multiplier:
        description:
            - Multiplier applied to the block duration on repeated offences.
        type: float
    lp_ip_max_block_duration_seconds:
        description:
            - Maximum block duration (seconds) for an IP.
        type: int
    lp_ip_cooldown_reset_seconds:
        description:
            - Time without offences (seconds) after which an IP's escalation resets.
        type: int
    lp_user_max_attempts:
        description:
            - Number of failed attempts against a user before it is locked out.
        type: int
    lp_user_time_window_seconds:
        description:
            - Sliding window (seconds) over which per-user failed attempts are counted.
        type: int
    lp_user_auto_unlock:
        description:
            - Automatically unlock a locked user after the lockout duration.
        type: bool
    lp_user_lockout_duration_seconds:
        description:
            - How long a user stays locked out, in seconds.
        type: int
    lp_user_exempt_admins:
        description:
            - Exempt administrators from user lockout.
        type: bool
    lp_preauth_max_connections:
        description:
            - Maximum number of connections that have not authenticated yet,
              across all sources (Warpgate >= 0.32).
        type: int
    lp_preauth_max_connections_per_source:
        description:
            - Maximum number of connections that have not authenticated yet,
              per source IP (Warpgate >= 0.32).
        type: int
    lp_preauth_timeout_seconds:
        description:
            - How long (seconds) a connection may stay unauthenticated (Warpgate >= 0.32).
        type: int
    ssh_post_quantum_host_key_enabled:
        description:
            - Offer a post-quantum SSH host key to clients (Warpgate >= 0.32).
        type: bool
    post_quantum_only_clients:
        description:
            - Protocols whose clients must use a post-quantum key exchange
              (Warpgate >= 0.32). An empty list removes the requirement.
            - Warpgate refuses to add V(Http) unless the module's own connection
              uses a post-quantum key exchange, which it then always needs.
        type: list
        elements: str
        choices: ["Http", "Ssh", "MySql", "Postgres", "Kubernetes", "Vnc", "Rdp"]
    post_quantum_only_services:
        description:
            - Services that Warpgate must reach with a post-quantum key exchange
              (Warpgate >= 0.32). An empty list removes the requirement.
        type: list
        elements: str
        choices: ["Ldap", "Sso", "SecretBackends", "RecordingStorage", "Aws", "Gitops", "Analytics"]
    post_quantum_only_targets:
        description:
            - Protocols whose targets must be reached with a post-quantum key
              exchange (Warpgate >= 0.32). An empty list removes the requirement.
        type: list
        elements: str
        choices: ["Http", "Ssh", "MySql", "Postgres", "Kubernetes", "Rdp"]
    banner:
        description:
            - Custom banner displayed to clients on connection (Warpgate >= 0.27).
              Set to an empty string to disable.
        type: str
    logo:
        description:
            - Custom logo shown on the login page, as an image data URL
              (e.g. V(data:image/png;base64,...)), Warpgate >= 0.30.
            - The module compares C(sha256(logo)) against the server's
              C(logo_etag) and only sends the image when it differs, so an
              unchanged logo is idempotent.
            - Set to an empty string to remove the custom logo
              (Warpgate >= 0.31).
            - Warpgate >= 0.31 is required; the logo is sent to the dedicated
              C(/parameters/logo) endpoint.
        type: str
    web_clients_enabled:
        description:
            - Enable the in-browser clients (WebSSH terminal and web target
              clients, Warpgate >= 0.27).
        type: bool
    ssh_host_key_verification:
        description:
            - How Warpgate verifies upstream SSH host keys (Warpgate >= 0.27).
            - V(Prompt) asks the user to trust the key then remembers it,
              V(AutoAccept) trusts and remembers without asking, V(AutoReject)
              refuses unknown hosts, V(Ignore) disables host key checking.
        type: str
        choices: ["Prompt", "AutoAccept", "AutoReject", "Ignore"]
    web_auth_max_age_seconds:
        description:
            - Maximum age (seconds) of a web authentication before
              reauthentication is required on critical endpoints
              (Warpgate >= 0.27).
        type: int
    web_approval_grace_period_seconds:
        description:
            - Grace period (seconds) during which a cached web approval is reused
              instead of prompting again (Warpgate >= 0.27).
        type: int
    admin_approval_timeout_seconds:
        description:
            - How long (seconds) a session waits for admin approval before it is
              rejected, for targets that require session approval (Warpgate >= 0.29).
        type: int
    admin_approval_grace_period_seconds:
        description:
            - Grace period (seconds) during which a granted session approval is
              reused without prompting an admin again (Warpgate >= 0.29).
        type: int
    analytics_consent:
        description:
            - Anonymous usage analytics reporting mode (Warpgate >= 0.26).
            - V(Undecided) triggers the one-time admin opt-in prompt and reports
              nothing until a choice is made.
        type: str
        choices: ["Undecided", "Off", "On"]
    analytics_normal:
        description:
            - Report the richer ("normal") analytics payload instead of the
              minimal one (Warpgate >= 0.26).
        type: bool
    recordings_enable:
        description:
            - Enable session recordings (Warpgate >= 0.27).
        type: bool
    recordings_storage:
        description:
            - Where session recordings are stored (Warpgate >= 0.27). A tagged
              object whose C(kind) discriminator is C(Disk) (with a C(path)),
              C(S3) (with the bucket configuration) or C(Azure) (Azure Blob
              Storage, Warpgate >= 0.31).
            - C(Disk) requires C(path). C(S3) requires C(bucket), C(region),
              C(path_style), C(prefix) and C(credentials). C(Azure) requires
              C(account), C(container), C(prefix) and C(credentials). Options
              of another kind or credential mode are rejected.
            - The server never returns the stored S3 C(secret_access_key) or
              Azure C(client_secret), so passing one makes the task report
              C(changed) on every run; omit it to keep the stored one. Warpgate
              requires it again when the bucket, container, endpoint or
              credentials change.
        type: dict
        suboptions:
            kind:
                description: Storage backend.
                type: str
                required: true
                choices: ["Disk", "S3", "Azure"]
            path:
                description: Recordings directory (C(Disk) only).
                type: str
            account:
                description:
                    - Azure storage account name, 3 to 24 lowercase letters and
                      digits (C(Azure) only).
                type: str
            container:
                description:
                    - Azure blob container, 3 to 63 lowercase letters, digits
                      and hyphens (C(Azure) only).
                type: str
            bucket:
                description: S3 bucket name.
                type: str
            region:
                description: S3 region.
                type: str
            endpoint:
                description:
                    - Custom endpoint for S3-compatible services (e.g. MinIO), or
                      the Azure service endpoint of a sovereign cloud.
                type: str
            path_style:
                description: Use path-style addressing, required by most S3-compatible services.
                type: bool
            prefix:
                description: Key (or blob name) prefix prepended to every object path.
                type: str
            scratch_path:
                description: Local directory buffering recordings before upload.
                type: str
            serve_through_warpgate:
                description:
                    - Stream recordings through Warpgate instead of redirecting
                      the browser to a presigned (S3) or SAS (Azure) URL
                      (Warpgate >= 0.31).
                    - Needed when the browser cannot reach the bucket.
                type: bool
            credentials:
                description: S3 or Azure credentials.
                type: dict
                suboptions:
                    mode:
                        description:
                            - For S3, C(Auto) uses the ambient AWS credential
                              chain and C(Static) the keys below.
                            - For Azure, C(ManagedIdentity) (optional
                              C(client_id) of a user-assigned identity),
                              C(WorkloadIdentity), C(ServicePrincipal)
                              (C(tenant_id), C(client_id), C(client_secret)) or
                              C(DeveloperTools) (Azure CLI).
                        type: str
                        required: true
                        choices: ["Auto", "Static", "ManagedIdentity", "WorkloadIdentity", "ServicePrincipal", "DeveloperTools"]
                    access_key_id:
                        description: S3 access key ID (C(Static) only).
                        type: str
                    secret_access_key:
                        description: S3 secret access key (C(Static) only).
                        type: str
                    tenant_id:
                        description: Azure directory (tenant) ID (C(ServicePrincipal) only).
                        type: str
                    client_id:
                        description: Azure application or managed identity client ID.
                        type: str
                    client_secret:
                        description: Azure client secret (C(ServicePrincipal) only).
                        type: str
    gitops_source:
        description:
            - Where the GitOps provider reads its resource files from
              (Warpgate >= 0.31).
            - V(Git) reads a repository, V(Directory) a local directory, and
              V(Disabled) removes the source.
        type: dict
        suboptions:
            kind:
                description: Source type.
                type: str
                required: true
                choices: ["Git", "Directory", "Disabled"]
            url:
                description: C(https://) repository URL without credentials (V(Git) only).
                type: str
            reference:
                description: Branch, tag, full ref name or commit (V(Git) only).
                type: str
            username:
                description:
                    - Repository user (V(Git) only). Without it a password or
                      token is sent as user C(git).
                type: str
            password:
                description:
                    - Repository password or access token, inline or a
                      C(secret://) reference (V(Git) only).
                    - An inline value is never returned by the server, see
                      O(update_secrets). Omit it to keep the stored one while
                      the URL is unchanged.
                    - The stored password cannot be removed while the URL stays
                      the same; set O(gitops_source.kind=Disabled) first, then
                      the source again without it.
                type: str
            path:
                description:
                    - Directory holding the files. For V(Git), relative to the
                      repository root (the root when omitted); for
                      V(Directory), a path on the Warpgate host.
                type: str
    gitops_prune:
        description:
            - Delete GitOps-managed resources that are no longer in the source
              (Warpgate >= 0.31).
        type: bool
    gitops_sync_on_startup:
        description:
            - Sync the GitOps source when Warpgate starts (Warpgate >= 0.31).
        type: bool
    gitops_sync_interval_seconds:
        description:
            - Periodic GitOps sync interval in seconds (Warpgate >= 0.31).
            - V(0) disables periodic syncs (startup and on-demand syncs only).
        type: int
    gitops_webhook_secret:
        description:
            - Secret authenticating pushes to the C(/@warpgate/api/gitops/webhook)
              endpoint, 16 to 255 characters (Warpgate >= 0.31).
            - An empty string turns the webhook off. The server never returns
              the secret, see O(update_secrets).
        type: str
    update_secrets:
        description:
            - When to send the write-only GitOps secrets (O(gitops_webhook_secret)
              and an inline O(gitops_source.password)).
            - V(on_create) sends them only when the server has none stored (or,
              for the password, when the repository URL changes), so the task
              stays idempotent. V(always) sends them on every run and always
              reports a change.
        type: str
        choices: ["on_create", "always"]
        default: "on_create"
    insecure:
        description:
            - Disables SSL certificate verification
        type: bool
        default: false
    timeout:
        description:
            - Request timeout in seconds
        type: int
        default: 30

author:
    - Clément Hubert (@plopoyop)
"""

EXAMPLES = """
- name: Configure Warpgate global parameters
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    allow_own_credential_management: true
    show_session_menu: true
    target_click_action: "Connect"

- name: Enforce MFA and a default credential policy (Warpgate 0.29)
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    mfa_enforcement: "Require"
    mfa_policy_exempt_sso_users: true
    default_credential_policy:
      ssh: ["PublicKey"]
      http: ["Password", "Totp"]

- name: Enforce a password policy and ticket limits
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    ticket_self_service_enabled: true
    ticket_max_duration_seconds: 86400
    ticket_max_uses: 5
    password_policy:
      min_length: 12
      require_uppercase: true
      require_lowercase: true
      require_digits: true
      require_special: false

- name: Harden a Warpgate 0.27 instance (SSO-only, brute-force protection)
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    password_login_mode: "Disabled"
    web_clients_enabled: false
    banner: "Authorized access only."
    ssh_host_key_verification: "AutoReject"
    login_protection_enabled: true
    lp_ip_max_attempts: 5
    lp_user_max_attempts: 10

- name: Enable session recordings on S3 (Warpgate 0.27)
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    recordings_enable: true
    recordings_storage:
      kind: "S3"
      bucket: "warpgate-recordings"
      region: "eu-west-1"

- name: Store recordings in Azure Blob Storage (Warpgate 0.31)
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    recordings_enable: true
    recordings_storage:
      kind: "Azure"
      account: "mywarpgatestorage"
      container: "recordings"
      prefix: ""
      credentials:
        mode: "ManagedIdentity"

- name: Sync resources from a Git repository with GitOps (Warpgate 0.31)
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    gitops_source:
      kind: "Git"
      url: "https://git.example.com/infra/warpgate.git"
      reference: "main"
      path: "resources"
      password: "{{ git_token }}"
    gitops_sync_interval_seconds: 300
    gitops_webhook_secret: "{{ gitops_webhook_secret }}"

- name: Remove the custom logo (Warpgate 0.31)
  plopoyop.warpgate.warpgate_parameters:
    host: "https://warpgate.example.com"
    token: "{{ warpgate_api_token }}"
    logo: ""
"""

RETURN = """
parameters:
    description: The resulting global parameters
    type: dict
    returned: always
"""

import hashlib
import re

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.plopoyop.warpgate.plugins.module_utils.warpgate_client import (
    WarpgateAPIError,
    WarpgateClient,
    WarpgateClientError,
)
from ansible_collections.plopoyop.warpgate.plugins.module_utils.warpgate_client.parameters import (
    PARAMETER_FIELDS,
    PASSWORD_POLICY_FIELDS,
    delete_logo,
    get_parameters,
    set_logo,
    update_parameters,
)


def _logo_etag(data_url):
    """Mirror Warpgate's ``logo_etag`` (lowercase hex sha256 of the data URL)."""
    return hashlib.sha256(data_url.encode("utf-8")).hexdigest()


def _sanitize_params(params):
    """Return a copy of a parameters dict with the (potentially huge) ``logo``
    data URL replaced by a short descriptor, for readable diff/return output."""
    if not params or params.get("logo") is None:
        return params
    sanitized = dict(params)
    logo = sanitized["logo"]
    sanitized["logo"] = (
        f"<image data URL, {len(logo)} chars, sha256={_logo_etag(logo)}>"
    )
    return sanitized


def _drop_none(value):
    if isinstance(value, dict):
        return {k: _drop_none(v) for k, v in value.items() if v is not None}
    return value


# (required, optional) fields of each recordings_storage kind and credential mode.
STORAGE_KINDS = {
    "Disk": (("path",), ()),
    "S3": (
        ("bucket", "region", "path_style", "prefix", "credentials"),
        ("endpoint", "scratch_path", "serve_through_warpgate"),
    ),
    "Azure": (
        ("account", "container", "prefix", "credentials"),
        ("endpoint", "scratch_path", "serve_through_warpgate"),
    ),
}
STORAGE_CREDENTIAL_MODES = {
    "S3": {
        "Auto": ((), ()),
        "Static": (("access_key_id",), ("secret_access_key",)),
    },
    "Azure": {
        "ManagedIdentity": ((), ("client_id",)),
        "WorkloadIdentity": ((), ()),
        "ServicePrincipal": (("tenant_id", "client_id"), ("client_secret",)),
        "DeveloperTools": ((), ()),
    },
}


def _check_fields(module, where, value, required, optional):
    missing = [f for f in required if value.get(f) is None]
    unexpected = sorted(set(value) - set(required) - set(optional) - {"kind", "mode"})
    if missing:
        module.fail_json(msg=f"{where} requires {', '.join(missing)}")
    if unexpected:
        module.fail_json(msg=f"{where} does not support {', '.join(unexpected)}")


def validate_recordings_storage(module, storage):
    """``storage`` has its unset options dropped. Warpgate silently ignores
    unknown fields, which would otherwise report a change on every run."""
    kind = storage["kind"]
    _check_fields(
        module, f"recordings_storage kind {kind}", storage, *STORAGE_KINDS[kind]
    )
    if kind == "Disk":
        return
    credentials = storage["credentials"]
    modes = STORAGE_CREDENTIAL_MODES[kind]
    mode = credentials["mode"]
    if mode not in modes:
        module.fail_json(
            msg=f"recordings_storage kind {kind} supports the credential modes "
            f"{', '.join(modes)}"
        )
    _check_fields(
        module, f"recordings_storage credentials mode {mode}", credentials, *modes[mode]
    )


def _storage_comparable(storage):
    """Drop the values Warpgate 0.31 echoes for unset fields: the blanked
    S3 / Azure secrets and the default ``serve_through_warpgate: false``."""
    storage = _drop_none(storage)
    if not isinstance(storage, dict):
        return storage
    if storage.get("serve_through_warpgate") is False:
        del storage["serve_through_warpgate"]
    credentials = storage.get("credentials")
    if isinstance(credentials, dict):
        storage["credentials"] = {
            k: v
            for k, v in credentials.items()
            if not (k in ("secret_access_key", "client_secret") and v == "")
        }
    return storage


MASK = "********"

POST_QUANTUM_LIST_FIELDS = (
    "post_quantum_only_clients",
    "post_quantum_only_services",
    "post_quantum_only_targets",
)


def _git_password_is_inline(password):
    return bool(password) and not password.startswith("secret://")


def _source_comparable(source):
    source = _drop_none(source) or {}
    password = source.get("password")
    if password and not _git_password_is_inline(password):
        return source
    return {k: v for k, v in source.items() if k != "password"}


GITOPS_OPTIONS = (
    "gitops_source",
    "gitops_prune",
    "gitops_sync_on_startup",
    "gitops_sync_interval_seconds",
    "gitops_webhook_secret",
)


def validate_gitops(module, current):
    """Reject what Warpgate would refuse (or, before 0.31, silently ignore)."""
    if all(module.params.get(o) is None for o in GITOPS_OPTIONS):
        return
    if "gitops_prune" not in current:
        module.fail_json(msg="The gitops_* options require Warpgate >= 0.31")
    interval = module.params.get("gitops_sync_interval_seconds")
    if interval is not None and interval < 0:
        module.fail_json(msg="gitops_sync_interval_seconds must be >= 0")
    secret = module.params.get("gitops_webhook_secret")
    if secret and not 16 <= len(secret) <= 255:
        module.fail_json(msg="gitops_webhook_secret must be 16 to 255 characters")
    source = module.params.get("gitops_source")
    if not source:
        return
    kind = source["kind"]
    extra = [
        k
        for k in ("url", "reference", "username", "password", "path")
        if source.get(k) is not None
        and not (kind == "Git" or (kind == "Directory" and k == "path"))
    ]
    if extra:
        module.fail_json(
            msg=f"gitops_source: {', '.join(extra)} not supported with kind {kind}"
        )
    if kind != "Git":
        return
    if not re.match(r"^(https|file)://[^@/]*(/.*)?$", source["url"]):
        module.fail_json(
            msg="gitops_source.url must be an https:// URL without credentials"
        )
    path = source.get("path")
    if path is not None and not re.match(r"^[^/\\.][^/\\]*(/[^/\\.][^/\\]*)*$", path):
        module.fail_json(
            msg="gitops_source.path must be relative to the repository root, "
            "without segments starting with a dot"
        )
    if source.get("username") == "":
        module.fail_json(msg="gitops_source.username must not be empty")


def build_gitops_update(module, current):
    """GitOps fields to send (Warpgate >= 0.31), ``None`` values clearing them.

    The inline Git password and the webhook secret are write-only, so with
    ``update_secrets=on_create`` they are only sent when nothing is stored yet
    (or, for the password, when the repository URL changes).
    """
    always = module.params.get("update_secrets") == "always"
    update = {}

    for field in ("gitops_prune", "gitops_sync_on_startup"):
        value = module.params.get(field)
        if value is not None and value != current.get(field):
            update[field] = value

    interval = module.params.get("gitops_sync_interval_seconds")
    if interval is not None:
        interval = interval or None
        if interval != current.get("gitops_sync_interval_seconds"):
            update["gitops_sync_interval_seconds"] = interval

    secret = module.params.get("gitops_webhook_secret")
    if secret == "":
        if current.get("gitops_webhook_secret_set"):
            update["gitops_webhook_secret"] = None
    elif secret is not None and (
        always or not current.get("gitops_webhook_secret_set")
    ):
        update["gitops_webhook_secret"] = secret

    source = module.params.get("gitops_source")
    if source is not None:
        current_source = current.get("gitops_source")
        if source["kind"] == "Disabled":
            if current_source is not None:
                update["gitops_source"] = None
        else:
            fields = ("url", "reference", "username", "password", "path")
            if source["kind"] == "Directory":
                fields = ("path",)
            desired = {"kind": source["kind"]}
            desired.update({k: source[k] for k in fields if source.get(k) is not None})
            password = desired.get("password")
            same_url = (current_source or {}).get("url") == desired.get("url")
            send_password = _git_password_is_inline(password) and (
                always or not current.get("gitops_git_password_set") or not same_url
            )
            if not send_password and _git_password_is_inline(password):
                desired["password"] = ""
            compared_current = _source_comparable(current_source)
            if not password and same_url:
                # An omitted password keeps the stored one, reference included.
                compared_current.pop("password", None)
            if send_password or _source_comparable(desired) != compared_current:
                update["gitops_source"] = desired
    return update


def _masked_gitops(update):
    masked = dict(update)
    if masked.get("gitops_webhook_secret"):
        masked["gitops_webhook_secret"] = MASK
    source = masked.get("gitops_source")
    if source and _git_password_is_inline(source.get("password")):
        masked["gitops_source"] = dict(source, password=MASK)
    return masked


# Warpgate < 0.26 requires allow_own_credential_management and < 0.29 resets
# an omitted rate_limit_bytes_per_second, so both go with any regular change.
ALWAYS_SENT_FIELDS = ("allow_own_credential_management", "rate_limit_bytes_per_second")


def _parameters_to_update(desired, current):
    """Only the changed fields: on Warpgate >= 0.32 each needs its own admin
    permission (config_edit, or gitops_manage for the gitops_* ones)."""
    changes = {
        field: desired[field]
        for field in PARAMETER_FIELDS
        if field in desired and desired[field] != current.get(field)
    }
    if changes:
        for field in ALWAYS_SENT_FIELDS:
            if desired.get(field) is not None:
                changes.setdefault(field, desired[field])
    return changes


def build_desired_parameters(module, current):
    """Merges module parameters over the current server values.

    Returns the merged dict. Options left to ``None`` keep the current
    server-side value; ``password_policy`` and ``default_credential_policy``
    are merged key by key so a partial value does not reset the other keys
    (the server echoes every protocol back, including the unset ones as
    ``null``, so a plain overlay would never be idempotent). ``logo`` is only
    set when its sha256 differs from the server's ``logo_etag`` so an unchanged
    logo does not report a change; an empty ``logo`` clears ``logo_etag``.
    """
    desired = dict(current)
    for field in PARAMETER_FIELDS:
        value = module.params.get(field)
        if value is None:
            continue
        if field == "password_policy":
            merged_policy = dict(current.get("password_policy") or {})
            for policy_field in PASSWORD_POLICY_FIELDS:
                policy_value = value.get(policy_field)
                if policy_value is not None:
                    merged_policy[policy_field] = policy_value
            desired[field] = merged_policy
        elif field == "default_credential_policy":
            merged_policy = dict(current.get("default_credential_policy") or {})
            merged_policy.update(value)
            desired[field] = merged_policy
        elif field in POST_QUANTUM_LIST_FIELDS:
            if sorted(set(value)) != sorted(set(current.get(field) or [])):
                desired[field] = sorted(set(value))
        elif field == "recordings_storage":
            value = _drop_none(value)
            validate_recordings_storage(module, value)
            credentials = value.get("credentials") or {}
            if credentials.get("mode") == "ServicePrincipal":
                # Required on the wire; blank keeps the stored secret.
                credentials.setdefault("client_secret", "")
            if _storage_comparable(value) != _storage_comparable(current.get(field)):
                desired[field] = value
        else:
            desired[field] = value

    logo = module.params.get("logo")
    if logo == "":
        desired["logo_etag"] = None
    elif logo is not None and _logo_etag(logo) != current.get("logo_etag"):
        desired["logo"] = logo
        desired["logo_etag"] = _logo_etag(logo)
    return desired


def main():
    module_args = dict(
        host=dict(type="str", required=True),
        token=dict(type="str", required=False, no_log=True),
        api_username=dict(type="str", required=False),
        api_password=dict(type="str", required=False, no_log=True),
        allow_own_credential_management=dict(type="bool", required=False),
        rate_limit_bytes_per_second=dict(type="int", required=False),
        ssh_client_auth_publickey=dict(type="bool", required=False),
        ssh_client_auth_password=dict(type="bool", required=False, no_log=False),
        ssh_client_auth_keyboard_interactive=dict(type="bool", required=False),
        ssh_host_key_verification=dict(
            type="str",
            required=False,
            choices=["Prompt", "AutoAccept", "AutoReject", "Ignore"],
        ),
        password_login_mode=dict(
            type="str",
            required=False,
            no_log=False,
            choices=["Enabled", "Minimized", "Disabled"],
        ),
        mfa_enforcement=dict(
            type="str", required=False, choices=["Off", "Enroll", "Require"]
        ),
        mfa_policy_exempt_sso_users=dict(type="bool", required=False),
        default_credential_policy=dict(type="dict", required=False, no_log=False),
        ticket_self_service_enabled=dict(type="bool", required=False),
        ticket_auto_approve_existing_access=dict(type="bool", required=False),
        ticket_max_duration_seconds=dict(type="int", required=False),
        ticket_max_uses=dict(type="int", required=False),
        ticket_require_description=dict(type="bool", required=False),
        ticket_request_show_all_targets=dict(type="bool", required=False),
        target_click_action=dict(
            type="str", required=False, choices=["Connect", "ShowInstructions"]
        ),
        open_targets_in_new_tab=dict(
            type="str",
            required=False,
            choices=["DefaultOn", "DefaultOff", "ForcedOn", "ForcedOff"],
        ),
        show_session_menu=dict(type="bool", required=False),
        password_policy=dict(
            type="dict",
            required=False,
            no_log=False,
            options=dict(
                min_length=dict(type="int", required=False),
                require_uppercase=dict(type="bool", required=False),
                require_lowercase=dict(type="bool", required=False),
                require_digits=dict(type="bool", required=False),
                require_special=dict(type="bool", required=False),
            ),
        ),
        max_api_token_duration_seconds=dict(type="int", required=False, no_log=False),
        record_scp=dict(type="bool", required=False),
        record_desktop_keyboard_input=dict(type="bool", required=False),
        login_protection_enabled=dict(type="bool", required=False),
        login_protection_retention_seconds=dict(type="int", required=False),
        lp_ip_max_attempts=dict(type="int", required=False),
        lp_ip_time_window_seconds=dict(type="int", required=False),
        lp_ip_base_block_duration_seconds=dict(type="int", required=False),
        lp_ip_block_duration_multiplier=dict(type="float", required=False),
        lp_ip_max_block_duration_seconds=dict(type="int", required=False),
        lp_ip_cooldown_reset_seconds=dict(type="int", required=False),
        lp_user_max_attempts=dict(type="int", required=False),
        lp_user_time_window_seconds=dict(type="int", required=False),
        lp_user_auto_unlock=dict(type="bool", required=False),
        lp_user_lockout_duration_seconds=dict(type="int", required=False),
        lp_user_exempt_admins=dict(type="bool", required=False),
        lp_preauth_max_connections=dict(type="int", required=False),
        lp_preauth_max_connections_per_source=dict(type="int", required=False),
        lp_preauth_timeout_seconds=dict(type="int", required=False),
        ssh_post_quantum_host_key_enabled=dict(type="bool", required=False),
        post_quantum_only_clients=dict(
            type="list",
            elements="str",
            required=False,
            choices=["Http", "Ssh", "MySql", "Postgres", "Kubernetes", "Vnc", "Rdp"],
        ),
        post_quantum_only_services=dict(
            type="list",
            elements="str",
            required=False,
            choices=[
                "Ldap",
                "Sso",
                "SecretBackends",
                "RecordingStorage",
                "Aws",
                "Gitops",
                "Analytics",
            ],
        ),
        post_quantum_only_targets=dict(
            type="list",
            elements="str",
            required=False,
            choices=["Http", "Ssh", "MySql", "Postgres", "Kubernetes", "Rdp"],
        ),
        banner=dict(type="str", required=False),
        logo=dict(type="str", required=False),
        web_clients_enabled=dict(type="bool", required=False),
        web_auth_max_age_seconds=dict(type="int", required=False),
        web_approval_grace_period_seconds=dict(type="int", required=False),
        admin_approval_timeout_seconds=dict(type="int", required=False),
        admin_approval_grace_period_seconds=dict(type="int", required=False),
        analytics_consent=dict(
            type="str", required=False, choices=["Undecided", "Off", "On"]
        ),
        analytics_normal=dict(type="bool", required=False),
        recordings_enable=dict(type="bool", required=False),
        recordings_storage=dict(
            type="dict",
            required=False,
            options=dict(
                kind=dict(type="str", required=True, choices=["Disk", "S3", "Azure"]),
                path=dict(type="str"),
                account=dict(type="str"),
                container=dict(type="str"),
                bucket=dict(type="str"),
                region=dict(type="str"),
                endpoint=dict(type="str"),
                path_style=dict(type="bool"),
                prefix=dict(type="str"),
                scratch_path=dict(type="str"),
                serve_through_warpgate=dict(type="bool"),
                credentials=dict(
                    type="dict",
                    options=dict(
                        mode=dict(
                            type="str",
                            required=True,
                            choices=[
                                "Auto",
                                "Static",
                                "ManagedIdentity",
                                "WorkloadIdentity",
                                "ServicePrincipal",
                                "DeveloperTools",
                            ],
                        ),
                        access_key_id=dict(type="str"),
                        secret_access_key=dict(type="str", no_log=True),
                        tenant_id=dict(type="str"),
                        client_id=dict(type="str"),
                        client_secret=dict(type="str", no_log=True),
                    ),
                ),
            ),
        ),
        gitops_source=dict(
            type="dict",
            required=False,
            options=dict(
                kind=dict(
                    type="str", required=True, choices=["Git", "Directory", "Disabled"]
                ),
                url=dict(type="str"),
                reference=dict(type="str"),
                username=dict(type="str"),
                password=dict(type="str", no_log=True),
                path=dict(type="str"),
            ),
            required_if=[
                ("kind", "Git", ("url", "reference")),
                ("kind", "Directory", ("path",)),
            ],
        ),
        gitops_prune=dict(type="bool", required=False),
        gitops_sync_on_startup=dict(type="bool", required=False),
        gitops_sync_interval_seconds=dict(type="int", required=False),
        gitops_webhook_secret=dict(type="str", required=False, no_log=True),
        update_secrets=dict(
            type="str", default="on_create", choices=["on_create", "always"]
        ),
        insecure=dict(type="bool", default=False),
        timeout=dict(type="int", default=30),
    )

    module = AnsibleModule(
        argument_spec=module_args,
        supports_check_mode=True,
    )

    host = module.params["host"]
    token = (module.params.get("token") or "").strip() or None
    api_username = module.params.get("api_username") or None
    api_password = module.params.get("api_password") or None

    if not token and not (api_username and api_password):
        module.fail_json(
            msg="Provide either token or both api_username and api_password"
        )

    insecure = module.params["insecure"]
    timeout = module.params["timeout"]

    result = {"changed": False, "parameters": {}}

    client = None

    try:
        client = WarpgateClient(
            host,
            token=token,
            username=api_username,
            password=api_password,
            timeout=timeout,
            insecure=insecure,
        )

        current = get_parameters(client)
        desired = build_desired_parameters(module, current)
        validate_gitops(module, current)
        gitops = build_gitops_update(module, current)
        shown = dict(_sanitize_params(desired), **_masked_gitops(gitops))

        if desired != current or gitops:
            result["changed"] = True
            result["diff"] = {
                "before": _sanitize_params(current),
                "after": shown,
            }
            if not module.check_mode:
                changes = _parameters_to_update(desired, current)
                if changes or gitops:
                    update_parameters(client, changes, gitops)
                if "logo" in desired:
                    set_logo(client, desired["logo"])
                elif current.get("logo_etag") and desired.get("logo_etag") is None:
                    delete_logo(client)
        result["parameters"] = shown

        module.exit_json(**result)

    except WarpgateAPIError as e:
        module.fail_json(
            msg=f"Warpgate API error: {e.message}", status_code=e.status_code
        )
    except WarpgateClientError as e:
        module.fail_json(msg=f"Warpgate client error: {e!s}")
    except Exception as e:
        module.fail_json(msg=f"Unexpected error: {e!s}")
    finally:
        if client is not None:
            client.logout()


if __name__ == "__main__":
    main()
