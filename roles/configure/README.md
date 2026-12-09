# configure

Configure warpgate via API (roles, users, targets, groups)

## Table of contents

- [Requirements](#requirements)
- [Default Variables](#default-variables)
  - [warpgate_admin_password](#warpgate_admin_password)
  - [warpgate_admin_roles](#warpgate_admin_roles)
  - [warpgate_admin_username](#warpgate_admin_username)
  - [warpgate_api_host](#warpgate_api_host)
  - [warpgate_api_insecure](#warpgate_api_insecure)
  - [warpgate_api_token](#warpgate_api_token)
  - [warpgate_parameters](#warpgate_parameters)
  - [warpgate_roles](#warpgate_roles)
  - [warpgate_secret_backends](#warpgate_secret_backends)
  - [warpgate_ssh_client_keys](#warpgate_ssh_client_keys)
  - [warpgate_target_groups](#warpgate_target_groups)
  - [warpgate_targets](#warpgate_targets)
  - [warpgate_users](#warpgate_users)
- [Dependencies](#dependencies)
- [License](#license)
- [Author](#author)

---

## Requirements

- Minimum Ansible version: `2.1`

## Default Variables

### warpgate_admin_password

Warpgate admin password

**_Type:_** string<br />

### warpgate_admin_roles

Warpgate admin roles (v0.23+). Permissions default to false when omitted.

**_Type:_** list<br />

#### Default value

```YAML
warpgate_admin_roles: []
```

#### Example usage

```YAML
warpgate_admin_roles:
  - name: "auditor"
    description: "Read-only admin used by auditors"
    permissions:
      sessions_view: true
      recordings_view: true
```

### warpgate_admin_username

Warpgate admin username (for automatic API token via POST session)

**_Type:_** string<br />

#### Default value

```YAML
warpgate_admin_username: admin
```

### warpgate_api_host

Warpgate API host

**_Type:_** string<br />

#### Example usage

```YAML
warpgate_api_host: "https://localhost:8888/@warpgate/admin/api/"
```

### warpgate_api_insecure

Warpgate API insecure

**_Type:_** boolean<br />

#### Default value

```YAML
warpgate_api_insecure: false
```

### warpgate_api_token

Warpgate API token. If unset, the role will try to obtain one via user API
(POST /auth/login then POST /profile/api-tokens). You can also set it manually (Admin UI).

**_Type:_** string<br />

### warpgate_parameters

Warpgate global parameters (v0.24+). Only the keys you set are changed;
the other parameters keep their current server-side value.
See the warpgate_parameters module documentation for the full key list,
including the login-protection (v0.26), banner / web-client /
session-recording (v0.27), MFA / session-approval (v0.29), the custom
logo (v0.31+, an empty string removes it), the GitOps (gitops_*,
update_secrets, v0.31+) and the post-quantum / pre-authentication limit
(post_quantum_only_*, ssh_post_quantum_host_key_enabled, lp_preauth_*,
v0.32+) parameters.

**_Type:_** dict<br />

#### Default value

```YAML
warpgate_parameters: {}
```

#### Example usage

```YAML
warpgate_parameters:
  allow_own_credential_management: true
  show_session_menu: true
  target_click_action: "Connect"
  password_login_mode: "Minimized"
  ssh_host_key_verification: "AutoReject"
  login_protection_enabled: true
  web_clients_enabled: true
  banner: "Authorized access only."
  recordings_enable: true
  mfa_enforcement: "Require"
  default_credential_policy:
    ssh: ["PublicKey"]
    http: ["Password", "Totp"]
  password_policy:
    min_length: 12
    require_uppercase: true
    require_lowercase: true
    require_digits: true
    require_special: false
```

### warpgate_roles

Warpgate roles. Optional per-role field (v0.24+): is_default
(auto-assign the role to newly created users).

**_Type:_** list<br />

#### Default value

```YAML
warpgate_roles: []
```

#### Example usage

```YAML
warpgate_roles:
  - name: "developers"
    description: "Role for development team"
  - name: "ops"
    description: "Role for ops team"
  - name: "everyone"
    description: "Baseline access"
    is_default: true
```

### warpgate_secret_backends

Warpgate secret backends (Vault / OpenBao, v0.30+). Each item: name,
backend_type (vault|openbao), address, auth (method Token/AppRole/Kubernetes),
optional namespace, tls_skip_verify, allowed_paths, state.
See the warpgate_secret_backend module documentation for the full example.

**_Type:_** list<br />

#### Default value

```YAML
warpgate_secret_backends: []
```

### warpgate_ssh_client_keys

Warpgate outbound SSH client keys (v0.27+). Each item: label, and either
private_key (OpenSSH/PKCS#8 PEM, no passphrase) or reference
(secret://... , v0.30+); optional is_default and state. Keep private_key in a
vault. See the warpgate_ssh_client_key module documentation for examples.

**_Type:_** list<br />

#### Default value

```YAML
warpgate_ssh_client_keys: []
```

### warpgate_target_groups

Warpgate target groups

**_Type:_** list<br />

#### Default value

```YAML
warpgate_target_groups: []
```

#### Example usage

```YAML
warpgate_target_groups:
  - name: "production"
    description: "Production environment servers"
    color: "Danger"
```

### warpgate_targets

Warpgate targets. Optional v0.23+ fields: rate_limit_bytes_per_second,
default_database_name / idle_timeout on mysql_options / postgres_options,
iam_role on mysql/postgres options (mutually exclusive with password).
Optional v0.25+ fields: jump_host / iam_role on ssh_options,
iam_role on kubernetes_options, protocol_version on postgres_options.
Optional v0.31+ field: impersonation on kubernetes_options. Optional v0.32+
fields: crypto_level on ssh_options and on every tls block.

**_Type:_** list<br />

#### Default value

```YAML
warpgate_targets: []
```

#### Example usage

```YAML
warpgate_targets:
  - name: "test"
    description: "test"
    group: "production"
    rate_limit_bytes_per_second: 5242880
    ssh_options:
      host: "localhost"
      port: 22
      username: "test"
```

### warpgate_users

Warpgate users. Optional per-user fields (v0.23+):
rate_limit_bytes_per_second, allowed_ip_ranges, admin_roles.
Passwords are only set when the user has none, unless update_password is "always"
(which also lets an explicit empty password_credentials list remove them). Leaving out
sso_credentials or admin_roles keeps the existing ones: set [] to remove them.

**_Type:_** list<br />

#### Default value

```YAML
warpgate_users: []
```

#### Example usage

```YAML
warpgate_users:
  - name: "test"
    description: "test"
    roles:
      - "developers"
  - name: "test2"
    description: "test2"
    roles:
      - "ops"
    admin_roles:
      - "auditor"
    rate_limit_bytes_per_second: 1048576
    allowed_ip_ranges:
      - "10.0.0.0/8"
    password_credentials:
      - "test"
      - "test2"
    update_password: "always"
    public_key_credentials:
      - label: "Work Laptop"
        public_key: "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPybWSk9tjp8btUNrHjLbVxSLD+Wopno8cpbJyTp5wlr"
    sso_credentials:
      - provider: "microsoft"
        email: "test@example.com"
      - provider: "keycloak"
        subject: "f3b0c1d2-6a7e-4f1b-9c2d-0e1f2a3b4c5d"
```

## Dependencies

None.

## License

MPL2

## Author

Clément Hubert
