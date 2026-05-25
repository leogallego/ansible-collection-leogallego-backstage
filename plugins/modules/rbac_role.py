#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Leonardo Gallego
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: rbac_role
short_description: Manage RBAC roles in Backstage / RHDH
version_added: "1.0.0"
description:
  - Create, update, or delete RBAC roles in a Red Hat Developer Hub or
    Backstage instance via the permission REST API.
  - Roles group permission policies and can be assigned to users or groups.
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
    description: Desired state of the RBAC role.
    type: str
    choices: [present, absent]
    default: present
  name:
    description: Name of the role (e.g. C(role:default/my-role)).
    type: str
    required: true
  members:
    description:
      - List of entity references to assign to this role
        (e.g. C(user:default/johndoe), C(group:default/team-a)).
    type: list
    elements: str
    default: []
author:
  - Leonardo Gallego (@leogallego)
"""

EXAMPLES = r"""
- name: Create an RBAC role with members
  leogallego.backstage.rbac_role:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: present
    name: "role:default/platform-admin"
    members:
      - "group:default/platform-team"
      - "user:default/admin"

- name: Remove an RBAC role
  leogallego.backstage.rbac_role:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: absent
    name: "role:default/platform-admin"

- name: Update role membership
  leogallego.backstage.rbac_role:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: present
    name: "role:default/viewer"
    members:
      - "group:default/all-developers"
"""

RETURN = r"""
role:
  description: The role object as returned by the API.
  returned: when state is present
  type: dict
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
        name=dict(type="str", required=True),
        members=dict(type="list", elements="str", default=[]),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True,
    )

    client = BackstageClient(module)
    state = module.params["state"]
    role_name = module.params["name"]
    result = dict(changed=False)

    status, existing = client.get("/api/permission/roles/{0}".format(role_name))
    role_exists = status == 200

    if state == "present":
        role_data = {
            "memberReferences": module.params["members"],
            "name": role_name,
        }

        if not role_exists:
            if module.check_mode:
                result["changed"] = True
                module.exit_json(**result)

            status, body = client.post(
                "/api/permission/roles",
                data=role_data,
                expected_status=[200, 201],
            )
            result["changed"] = True
            result["role"] = body if isinstance(body, dict) else role_data
            result["status_code"] = status
        else:
            current_members = set()
            if isinstance(existing, dict):
                current_members = set(existing.get("memberReferences", []))
            elif isinstance(existing, list) and existing:
                current_members = set(existing[0].get("memberReferences", []))

            desired_members = set(module.params["members"])

            if current_members != desired_members:
                if module.check_mode:
                    result["changed"] = True
                    module.exit_json(**result)

                status, body = client.put(
                    "/api/permission/roles/{0}".format(role_name),
                    data=role_data,
                    expected_status=[200],
                )
                result["changed"] = True
                result["role"] = body if isinstance(body, dict) else role_data
                result["status_code"] = status
            else:
                result["role"] = existing if isinstance(existing, dict) else {}
                result["status_code"] = status

    elif state == "absent":
        if role_exists:
            if module.check_mode:
                result["changed"] = True
                module.exit_json(**result)

            status, body = client.delete(
                "/api/permission/roles/{0}".format(role_name),
                expected_status=[200, 204],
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
