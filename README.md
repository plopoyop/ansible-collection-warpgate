# Ansible Collection - plopoyop.warpgate

Ansible collection to install and configure [Warpgate](https://github.com/warp-tech/warpgate), an open-source bastion host and smart proxy for SSH, HTTP, MySQL, PostgreSQL, and Kubernetes.

## Requirements

- Ansible >= 2.19.0
- Target platforms: Debian (trixie, bookworm), RHEL/EL (9, 10)

## Installation

```bash
ansible-galaxy collection install plopoyop.warpgate
```

Or add to your `requirements.yml`:

```yaml
collections:
  - name: plopoyop.warpgate
    version: ">=1.0.0"
```

## Roles

### `plopoyop.warpgate.install`

Installs Warpgate from the official release binary, configures the systemd service, and generates the initial configuration file.

```yaml
- hosts: bastions
  roles:
    - role: plopoyop.warpgate.install
      vars:
        warpgate_version: "0.32.0"
        warpgate_admin_password: "{{ vault_warpgate_admin_password }}"
        warpgate_http_port: 8888
        warpgate_ssh_enabled: true
        warpgate_ssh_port: 2222
        warpgate_external_host: "bastion.example.com"
```

Key variables:

| Variable | Default | Description |
|---|---|---|
| `warpgate_version` | `0.32.0` | Warpgate release version |
| `warpgate_admin_password` | *(required)* | Admin password |
| `warpgate_http_port` | `8888` | HTTPS listen port |
| `warpgate_ssh_enabled` | `false` | Enable SSH proxy |
| `warpgate_ssh_port` | `2222` | SSH listen port |
| `warpgate_mysql_enabled` | `false` | Enable MySQL proxy |
| `warpgate_postgres_enabled` | `false` | Enable PostgreSQL proxy |
| `warpgate_kubernetes_enabled` | `false` | Enable Kubernetes proxy |
| `warpgate_vnc_enabled` | `false` | Enable VNC proxy |
| `warpgate_rdp_enabled` | `false` | Enable RDP proxy |
| `warpgate_database_url` | `sqlite:/var/lib/warpgate/warpgate.db` | Database URL |
| `warpgate_external_host` | `localhost` | External hostname for TLS |
| `warpgate_record_sessions` | `true` | Record session recordings |
| `warpgate_sso_providers` | `[]` | SSO provider configuration |

See the [install role documentation](roles/install/README.md) and [roles/install/defaults/main.yml](roles/install/defaults/main.yml) for the full list.

The service account has no write access to the binary, the systemd unit or the configuration (all owned by root), and the service runs in a systemd sandbox that can only write to the data path, `<config dir>/data` and the paths listed in `warpgate_extra_read_write_paths`. The binary is checked against the sha256 digest GitHub publishes for the release, or against `warpgate_checksum` when set: the controller must reach `api.github.com` otherwise (set `warpgate_github_token` to avoid its rate limit).

> **Upgrading a host installed by an earlier release.** The service account used to own the binary, the unit and `/etc/warpgate`: the role replaces these files, never runs `unattended-setup` again on such a host, and fails if other entries owned by the service account remain in the config directory, listing them. The config file must now live in a dedicated directory named `warpgate*` (default `/etc/warpgate`) whose parent exists and is writable by root only, outside `warpgate_data_path` (itself in a parent writable by root only, a root-owned symlink being allowed), and a sqlite `warpgate_database_url` must be absolute. A directory planted in place of the config file is moved into a `quarantine.*` directory and reported the same way. Every run fails until these entries are reviewed and removed (or made `root`-owned). On a host whose service account may have been compromised, the account itself also needs a review (`crontab -l -u warpgate`, files it owns outside the data path) and the Warpgate secrets should be rotated. Such an account can still make the upgrade run fail before the hardening is applied (filling up a shared filesystem, mounting FUSE filesystems over its paths when `fusermount` is installed, racing the role on paths it owns): on a host you suspect, stop Warpgate, lock the account (`usermod --lock --expiredate 1 warpgate`) and kill its processes before running the role, then unlock it. Keep the data path on a filesystem the account cannot fill up for the system (separate filesystem or quota).

### `plopoyop.warpgate.configure`

Manages Warpgate resources (global parameters, roles, users, target groups, targets) via the admin API. Supports both API token and username/password authentication.

```yaml
- hosts: bastions
  roles:
    - role: plopoyop.warpgate.configure
      vars:
        warpgate_api_host: "https://bastion.example.com:8888/@warpgate/admin/api/"
        warpgate_admin_password: "{{ vault_warpgate_admin_password }}"

        warpgate_roles:
          - name: developers
            description: "Development team"
          - name: ops
            description: "Operations team"

        warpgate_users:
          - name: alice
            description: "Alice - Lead Developer"
            roles: [developers]
            credential_policy:
              ssh: [PublicKey]
              http: [Password, Totp]
            public_key_credentials:
              - label: "Work Laptop"
                public_key: "ssh-ed25519 AAAA..."

        warpgate_target_groups:
          - name: production
            description: "Production servers"
            color: Danger
          - name: staging
            description: "Staging servers"
            color: Warning

        warpgate_targets:
          - name: prod-web-01
            description: "Production web server"
            group: production
            roles: [developers, ops]
            ssh_options:
              host: 10.0.1.10
              port: 22
              username: deploy
              password_auth:
                password: "{{ vault_ssh_password }}"
```

Key variables:

| Variable | Default | Description |
|---|---|---|
| `warpgate_api_host` | *(required)* | Admin API URL |
| `warpgate_admin_username` | `admin` | Admin username |
| `warpgate_admin_password` | *(required)* | Admin password |
| `warpgate_api_token` | *(optional)* | API token (skips login if set) |
| `warpgate_api_insecure` | `false` | Disable TLS verification |
| `warpgate_parameters` | `{}` | Global parameters to enforce (Warpgate >= 0.24) |
| `warpgate_roles` | `[]` | Roles to manage |
| `warpgate_users` | `[]` | Users to manage |
| `warpgate_target_groups` | `[]` | Target groups to manage |
| `warpgate_targets` | `[]` | Targets to manage (SSH, HTTP, MySQL, PostgreSQL, Kubernetes) |

See the [configure role documentation](roles/configure/README.md) for details.

## Modules

All modules support `check_mode` and `diff` mode (`--diff`).

| Module | Description |
|---|---|
| `plopoyop.warpgate.warpgate_parameters` | Manage global parameters (singleton, Warpgate >= 0.24) |
| `plopoyop.warpgate.warpgate_role` | Manage Warpgate roles (incl. `is_default` auto-assignment, Warpgate >= 0.24) |
| `plopoyop.warpgate.warpgate_user` | Manage users, credential policies, passwords, SSH keys, and role assignments |
| `plopoyop.warpgate.warpgate_group` | Manage target groups |
| `plopoyop.warpgate.warpgate_target` | Manage targets (SSH, HTTP, MySQL, PostgreSQL, Kubernetes) with role assignments |
| `plopoyop.warpgate.warpgate_user_role` | Manage individual user-role associations |
| `plopoyop.warpgate.warpgate_password_credential` | Manage password credentials |
| `plopoyop.warpgate.warpgate_public_key_credential` | Manage SSH public key credentials |
| `plopoyop.warpgate.warpgate_ticket` | Manage temporary access tickets |
| `plopoyop.warpgate.warpgate_secret_backend` | Manage secret backends (Vault / OpenBao, Warpgate >= 0.30) |
| `plopoyop.warpgate.warpgate_ssh_client_key` | Manage outbound SSH client keys (Warpgate >= 0.27) |
| `plopoyop.warpgate.warpgate_gitops_sync` | Run a GitOps sync, or a dry run in check mode (Warpgate >= 0.31) |

### Info modules

Read-only modules that list the current server state. They never report a change and
run unmodified under `--check`. Use them to diff Warpgate against your playbook
variables — typically to remove entries that are no longer declared.

| Module | Returns |
|---|---|
| `plopoyop.warpgate.warpgate_user_info` | `users` |
| `plopoyop.warpgate.warpgate_role_info` | `roles` |
| `plopoyop.warpgate.warpgate_admin_role_info` | `admin_roles` |
| `plopoyop.warpgate.warpgate_group_info` | `target_groups` |
| `plopoyop.warpgate.warpgate_target_info` | `targets` |
| `plopoyop.warpgate.warpgate_gitops_info` | `latest`, `latest_success` (GitOps sync status, Warpgate >= 0.31) |

Except `warpgate_gitops_info`, each accepts an exact-match filter (`username` for users,
`name` for the others) or a partial `search` filter — the two are mutually exclusive. Without either one, the full
collection is returned.

```yaml
- name: List the users declared in Warpgate
  plopoyop.warpgate.warpgate_user_info:
    host: "https://bastion.example.com:8888/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
  register: warpgate_existing_users

- name: Remove users that are no longer declared
  plopoyop.warpgate.warpgate_user:
    host: "https://bastion.example.com:8888/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
    username: "{{ item }}"
    state: absent
  loop: "{{ warpgate_existing_users.users | map(attribute='username') | list }}"
  when: >-
    (item | lower) not in
    ((warpgate_users | map(attribute='name') | list) + ['admin']) | map('lower') | list
```

> Keep the account used for the API calls (and any SSO-provisioned user) out of the
> deletion loop, otherwise the next run will lock itself out.
> Warpgate usernames are case-insensitive: compare them in lower case, but pass the
> username as Warpgate returns it to the module, as above.

> `warpgate_target_info` masks target credentials (`password`, `token`, `private_key`),
> HTTP header values and URL userinfo as `********`; `secret://` references are kept as is.

> Ansible redacts the value of any `no_log` parameter from module output. If your
> `api_password` or `token` happens to be the exact name of a user, role or target,
> that name comes back as `VALUE_SPECIFIED_IN_NO_LOG_PARAMETER` and a prune loop
> would treat it as undeclared. Assert on the diff before acting on it.

### Module usage example

```yaml
- name: Create a role
  plopoyop.warpgate.warpgate_role:
    host: "https://bastion.example.com:8888/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
    name: developers
    description: "Development team"

- name: Create an SSH target
  plopoyop.warpgate.warpgate_target:
    host: "https://bastion.example.com:8888/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
    name: prod-web-01
    group: production
    roles: [developers]
    ssh_options:
      host: 10.0.1.10
      port: 22
      username: deploy
      password_auth:
        password: "{{ vault_ssh_password }}"

- name: Create a temporary access ticket
  plopoyop.warpgate.warpgate_ticket:
    host: "https://bastion.example.com:8888/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
    username: alice
    target_name: prod-web-01
    expiry: "2026-12-31T23:59:59Z"
    number_of_uses: 1
  register: ticket
  no_log: true  # the ticket secret is returned in clear text
```

> The `*_options` of `warpgate_target` are validated against their documented
> suboptions: unknown keys are rejected, and an unused protocol must be left out
> (or set to `omit`), not passed as `{}`; enable public key auth with
> `public_key_auth: {}`. Credentials inside them are `no_log`, except
> `http_options.headers` and credentials embedded in `http_options.url`, which are
> masked in the diff only: set `no_log` on the task when they carry secrets.
> `recordings_storage` of `warpgate_parameters` is validated the same way (`kind`,
> and `credentials.mode` when set, are required).

With ansible-core >= 2.12 it is possible to specify default parameters for all modules in this collection using [Module defaults groups](https://docs.ansible.com/ansible/latest/user_guide/playbooks_module_defaults.html#module-defaults-groups). Use it like this:

```yaml
- hosts: localhost

  module_defaults:
    group/plopoyop.warpgate.warpgate:
      host: "https://bastion.example.com:8888/@warpgate/admin/api/"
      api_username: admin
      api_password: "{{ warpgate_admin_password }}"

  tasks:
    - name: Create a role
      plopoyop.warpgate.warpgate_role:
        name: developers
        description: "Development team"

    - name: Create an SSH target
      plopoyop.warpgate.warpgate_target:
        name: prod-web-01
        group: production
        roles: [developers]
        ssh_options:
          host: 10.0.1.10
          port: 22
          username: deploy
          password_auth:
            password: "{{ vault_ssh_password }}"
```

## Authentication

The modules and the `configure` role support two authentication methods:

1. **API token** (recommended): set `warpgate_api_token` or the `token` module parameter
2. **Username/password**: set `warpgate_admin_username` + `warpgate_admin_password` (the modules handle login and session management automatically)

When both are provided, the API token takes priority.

With username/password, each task opens an HTTP session on Warpgate and logs
out when it finishes, so no session is left behind. Token authentication does
not open any session at all — prefer it when the `configure` role manages a
large number of resources.

The API is reached over HTTPS (a `host` without a scheme gets `https://`). A
plain `http://` host still works but triggers a warning, since the token or the
credentials then travel unencrypted. Redirects to another scheme, host or port
are refused so that they are never sent elsewhere. A `host` with another scheme,
credentials (`https://user:pass@...`), a query, a fragment, spaces or control
characters is refused. Give internationalized domain names in their ASCII
(`xn--`) form.

## Development

This project uses [devbox](https://www.jetify.com/devbox) for reproducible development environments:

```bash
devbox shell
task lint          # yamllint + ansible-lint + ruff
task test:modules  # pytest unit tests
task test:sanity   # ansible-test sanity (add `-- --docker default` for every target Python)
task test:role -- install    # molecule test for install role
task test:role -- configure  # molecule test for configure role
```

Podman storage is configured by `devbox.d/podman/storage.conf` (via `CONTAINERS_STORAGE_CONF`) so molecule runs rootless without any host configuration.

## License

MPL-2.0
