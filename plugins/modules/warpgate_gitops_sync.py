#!/usr/bin/python


ANSIBLE_METADATA = {
    "metadata_version": "1.0",
    "status": ["preview"],
    "supported_by": "community",
}

DOCUMENTATION = r"""
---
module: warpgate_gitops_sync

short_description: Runs a Warpgate GitOps sync

description:
    - Syncs the targets, target groups, roles, role assignments and SSH client
      keys declared in the GitOps source now, and waits for the outcome
      (Warpgate >= 0.31).
    - The source is configured with M(plopoyop.warpgate.warpgate_parameters)
      (O(plopoyop.warpgate.warpgate_parameters#module:gitops_source)).
      Without a source, O(yaml) supplies the resource documents instead.
    - Reports C(changed) when the sync applied changes. In check mode, it runs
      a dry run and reports whether a sync would change anything.
    - Fails when the sync fails, including when the mass-deletion guard
      refuses to prune most managed resources (see O(force_prune)).
    - Since Warpgate 0.32 the API user needs the C(gitops_manage) admin
      permission (C(config_edit) before).

version_added: "3.1.0"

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
    force_prune:
        description:
            - Prune even when that deletes most of the managed resources.
            - Has no effect while pruning is off
              (O(plopoyop.warpgate.warpgate_parameters#module:gitops_prune)).
        type: bool
        default: false
    yaml:
        description:
            - Resource documents to apply as the full desired state, instead of
              the configured source.
            - Warpgate refuses them for a sync while a GitOps source is
              configured, but accepts them for a dry run, so check mode does
              not catch that error.
        type: str
    insecure:
        description:
            - Disables SSL certificate verification
        type: bool
        default: false
    timeout:
        description:
            - Request timeout in seconds.
            - The sync waits for any sync already running, and fetching the
              source can take up to 10 minutes. A sync that outlives the
              timeout still completes on the server.
        type: int
        default: 600

author:
    - Clément Hubert (@plopoyop)
"""

EXAMPLES = r"""
- name: Sync Warpgate with its GitOps repository
  plopoyop.warpgate.warpgate_gitops_sync:
    host: "https://warpgate.example.com/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
  register: warpgate_sync

- name: Show what a sync would change
  plopoyop.warpgate.warpgate_gitops_sync:
    host: "https://warpgate.example.com/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
  check_mode: true
  register: warpgate_plan

- name: Apply resource files shipped with the playbook (no source configured)
  plopoyop.warpgate.warpgate_gitops_sync:
    host: "https://warpgate.example.com/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
    yaml: "{{ lookup('ansible.builtin.file', 'warpgate/resources.yaml') }}"
"""

RETURN = r"""
sync:
    description: The sync that ran (not returned in check mode).
    type: dict
    returned: when not in check mode
    contains:
        id:
            description: Sync ID
            type: str
        provider:
            description: The provider that ran the sync, with its C(id) and C(label)
            type: dict
        triggered_by:
            description: What started it, C(Startup), C(Interval), C(Api), C(Webhook) or C(Cli)
            type: str
        status:
            description:
                - Outcome, C(Applied), C(Unchanged) or C(Failed).
                - A sync that applies nothing and reaches the same revision as
                  the latest one extends that row, so it can report the
                  earlier C(Applied) status.
            type: str
        started_at:
            description: When the sync (or the row it extends) started
            type: str
        checked_at:
            description: When the source was last checked
            type: str
        revision:
            description: The commit, or a hash of the files
            type: str
        source:
            description: Where the files were read from
            type: str
        stats:
            description: Number of created, updated, adopted, deleted, colliding, blocked, guarded and would-be-pruned resources
            type: dict
        needs_force:
            description: Whether the mass-deletion guard refused the sync
            type: bool
        error:
            description: Why the sync failed
            type: str
plan:
    description:
        - The planned changes, each with its resource C(kind), C(name),
          C(action) and changed C(fields). Credential values are never included.
        - Only the changes that write something (C(create), C(update),
          C(adopt) and C(delete)), in check mode or when the sync applied
          changes.
    type: list
    elements: dict
    returned: always
revision:
    description: The commit, or a hash of the files, the plan was made from.
    type: str
    returned: in check mode
source:
    description: Where the files were read from.
    type: str
    returned: in check mode
unchanged:
    description: Number of resources the sync would leave unchanged.
    type: int
    returned: in check mode
"""

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.plopoyop.warpgate.plugins.module_utils.warpgate_client import (
    WarpgateAPIError,
    WarpgateClient,
    WarpgateClientError,
)
from ansible_collections.plopoyop.warpgate.plugins.module_utils.warpgate_client.gitops import (
    dry_run_gitops,
    get_gitops_sync_plan,
    sync_gitops,
)

PENDING_ACTIONS = ("create", "update", "adopt", "delete")


def _changes(plan):
    return [c for c in plan or [] if c.get("action") in PENDING_ACTIONS]


def main():
    module_args = dict(
        host=dict(type="str", required=True),
        token=dict(type="str", required=False, no_log=True),
        api_username=dict(type="str", required=False),
        api_password=dict(type="str", required=False, no_log=True),
        force_prune=dict(type="bool", default=False),
        yaml=dict(type="str", required=False),
        insecure=dict(type="bool", default=False),
        timeout=dict(type="int", default=600),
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

    force_prune = module.params["force_prune"]
    yaml = module.params.get("yaml") or None

    client = None

    try:
        client = WarpgateClient(
            host,
            token=token,
            username=api_username,
            password=api_password,
            timeout=module.params["timeout"],
            insecure=module.params["insecure"],
        )

        if module.check_mode:
            dry_run = dry_run_gitops(client, force_prune, yaml)
            plan = _changes(dry_run.get("plan"))
            if dry_run.get("error"):
                module.fail_json(
                    msg=f"GitOps dry run failed: {dry_run['error']}", plan=plan
                )
            module.exit_json(
                changed=bool(dry_run.get("pending")),
                plan=plan,
                revision=dry_run.get("revision"),
                source=dry_run.get("source"),
                unchanged=dry_run.get("unchanged"),
            )

        sync = sync_gitops(client, force_prune, yaml)
        if sync.get("needs_force"):
            module.fail_json(
                msg="GitOps sync refused by the mass-deletion guard; "
                "set force_prune to prune anyway",
                sync=sync,
            )
        if sync.get("status") == "Failed":
            module.fail_json(
                msg=f"GitOps sync failed: {sync.get('error') or 'unknown error'}",
                sync=sync,
            )

        # An unchanged sync extends the latest row, possibly an Applied one;
        # only a new row has checked_at == started_at.
        changed = sync.get("status") == "Applied" and sync.get(
            "checked_at"
        ) == sync.get("started_at")
        plan = []
        if changed:
            try:
                plan = _changes(get_gitops_sync_plan(client, sync["id"]))
            except WarpgateAPIError:
                plan = []
        module.exit_json(changed=changed, sync=sync, plan=plan)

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
