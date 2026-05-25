#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Leonardo Gallego
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: rbac_policy
short_description: Manage RBAC permission policies in Backstage / RHDH
version_added: "1.0.0"
description:
  - Create, update, or delete RBAC permission policies in a Red Hat Developer
    Hub or Backstage instance via the permission REST API.
  - Policies define what actions an entity (user or group) can perform on
    Backstage resources.
options:
  server_url:
    description: Base URL of the Backstage instance.
    type: str
    required: true
  token:
    description: Bearer token for Backstage API authentication.
    type: str
    required: true
    no_log: true
  validate_certs:
    description: Whether to validate TLS certificates.
    type: bool
    default: true
  timeout:
    description: HTTP request timeout in seconds.
    type: int
    default: 30
  state:
    description: Desired state of the RBAC policy.
    type: str
    choices: [present, absent]
    default: present
  entity_ref:
    description:
      - Entity reference the policy applies to (e.g. C(user:default/johndoe)
        or C(group:default/team-a)).
    type: str
    required: true
  permission:
    description: The permission being granted or denied (e.g. C(catalog-entity), C(scaffolder-template)).
    type: str
    required: true
  policy:
    description: The policy action (e.g. C(read), C(create), C(update), C(delete)).
    type: str
    required: true
  effect:
    description: Whether the policy allows or denies the action.
    type: str
    choices: [allow, deny]
    default: allow
author:
  - Leonardo Gallego (@leogallego)
"""

EXAMPLES = r"""
- name: Grant read access to the catalog for a group
  leogallego.backstage.rbac_policy:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: present
    entity_ref: "group:default/team-a"
    permission: catalog-entity
    policy: read
    effect: allow

- name: Remove a policy
  leogallego.backstage.rbac_policy:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: absent
    entity_ref: "group:default/team-a"
    permission: catalog-entity
    policy: read
"""

RETURN = r"""
policies:
  description: List of policies for the entity after the operation.
  returned: when state is present
  type: list
  elements: dict
status_code:
  description: HTTP status code from the API response.
  returned: always
  type: int
"""

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.leogallego.backstage.plugins.module_utils.backstage_api import (
    BACKSTAGE_COMMON_ARGS,
    BackstageClient,
)


def run_module():
    argument_spec = dict(
        **BACKSTAGE_COMMON_ARGS,
        state=dict(type="str", choices=["present", "absent"], default="present"),
        entity_ref=dict(type="str", required=True),
        permission=dict(type="str", required=True),
        policy=dict(type="str", required=True),
        effect=dict(type="str", choices=["allow", "deny"], default="allow"),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True,
    )

    client = BackstageClient(module)
    state = module.params["state"]
    entity_ref = module.params["entity_ref"]
    result = dict(changed=False)

    kind, _, rest = entity_ref.partition(":")
    namespace, _, name = rest.partition("/")
    if not name:
        name = namespace
        namespace = "default"
    entity_path = "{0}/{1}/{2}".format(kind, namespace, name)

    status, existing = client.get("/api/permission/policies/{0}".format(entity_path))
    existing_policies = existing if isinstance(existing, list) else []

    policy_entry = [
        module.params["entity_ref"],
        module.params["permission"],
        module.params["policy"],
        module.params["effect"],
    ]

    policy_exists = False
    for p in existing_policies:
        if isinstance(p, dict):
            if (
                p.get("permission") == module.params["permission"]
                and p.get("policy") == module.params["policy"]
                and p.get("effect") == module.params["effect"]
            ):
                policy_exists = True
                break
        elif isinstance(p, list) and p == policy_entry:
            policy_exists = True
            break

    if state == "present" and not policy_exists:
        if module.check_mode:
            result["changed"] = True
            module.exit_json(**result)

        status, body = client.post(
            "/api/permission/policies",
            data=[policy_entry],
            expected_status=[200, 201],
        )
        result["changed"] = True
        result["status_code"] = status
        result["policies"] = body if isinstance(body, list) else [body]

    elif state == "absent" and policy_exists:
        if module.check_mode:
            result["changed"] = True
            module.exit_json(**result)

        status, body = client.delete(
            "/api/permission/policies/{0}?permission={1}&policy={2}&effect={3}".format(
                entity_path,
                module.params["permission"],
                module.params["policy"],
                module.params["effect"],
            ),
            expected_status=[200, 204, 404],
        )
        result["changed"] = True
        result["status_code"] = status
    else:
        result["status_code"] = status

    module.exit_json(**result)


def main():
    run_module()


if __name__ == "__main__":
    main()
