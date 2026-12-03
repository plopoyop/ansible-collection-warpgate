#!/usr/bin/python


ANSIBLE_METADATA = {
    "metadata_version": "1.0",
    "status": ["preview"],
    "supported_by": "community",
}

DOCUMENTATION = r"""
---
module: warpgate_gitops_info

short_description: Reads the Warpgate GitOps sync status

description:
    - Returns the latest GitOps sync and the latest successful one
      (Warpgate >= 0.31).
    - This module is read-only, it always reports C(changed=false) and runs unchanged in check mode.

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

EXAMPLES = r"""
- name: Read the GitOps sync status
  plopoyop.warpgate.warpgate_gitops_info:
    host: "https://warpgate.example.com/@warpgate/admin/api/"
    token: "{{ warpgate_api_token }}"
  register: warpgate_gitops

- name: Fail when the last GitOps sync failed
  ansible.builtin.assert:
    that:
      - warpgate_gitops.latest is none or warpgate_gitops.latest.status != "Failed"
"""

RETURN = r"""
latest:
    description: The latest sync, null when none ran yet.
    type: dict
    returned: always
    contains:
        id:
            description: Sync ID
            type: str
        triggered_by:
            description: What started it, C(Startup), C(Interval), C(Api), C(Webhook) or C(Cli)
            type: str
        status:
            description: Outcome, C(Applied), C(Unchanged) or C(Failed)
            type: str
        started_at:
            description: When the sync started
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
latest_success:
    description: The latest sync that did not fail, null when none did.
    type: dict
    returned: always
"""

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.plopoyop.warpgate.plugins.module_utils.warpgate_client import (
    WarpgateAPIError,
    WarpgateClient,
    WarpgateClientError,
)
from ansible_collections.plopoyop.warpgate.plugins.module_utils.warpgate_client.gitops import (
    get_gitops_latest,
)


def main():
    module_args = dict(
        host=dict(type="str", required=True),
        token=dict(type="str", required=False, no_log=True),
        api_username=dict(type="str", required=False),
        api_password=dict(type="str", required=False, no_log=True),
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

        history = get_gitops_latest(client)
        module.exit_json(
            changed=False,
            latest=history.get("latest"),
            latest_success=history.get("latest_success"),
        )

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
