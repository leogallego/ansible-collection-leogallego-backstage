#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Leonardo Gallego
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: catalog_location
short_description: Manage catalog locations in Backstage / RHDH
version_added: "1.0.0"
description:
  - Register or unregister catalog locations (Git repository URLs) that
    Backstage uses to discover and ingest catalog entity YAML files.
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
    description: Desired state of the catalog location.
    type: str
    choices: [present, absent]
    default: present
  target:
    description:
      - URL of the catalog location to register (e.g. a catalog-info.yaml URL).
      - Required when O(state=present).
    type: str
  location_type:
    description: Type of the catalog location.
    type: str
    default: url
  location_id:
    description:
      - ID of the location to remove.
      - Required when O(state=absent).
    type: str
  dry_run:
    description: If true, validates the location without persisting it.
    type: bool
    default: false
author:
  - Leonardo Gallego (@leogallego)
"""

EXAMPLES = r"""
- name: Register a catalog location from a Git repository
  leogallego.backstage.catalog_location:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: present
    target: "https://github.com/myorg/myrepo/blob/main/catalog-info.yaml"

- name: Validate a location without registering it
  leogallego.backstage.catalog_location:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: present
    target: "https://github.com/myorg/myrepo/blob/main/catalog-info.yaml"
    dry_run: true

- name: Unregister a catalog location
  leogallego.backstage.catalog_location:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: absent
    location_id: "abc123-def456"
"""

RETURN = r"""
location:
  description: The location object returned by the API.
  returned: when state is present
  type: dict
entities:
  description: List of entities discovered at the location.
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
        target=dict(type="str"),
        location_type=dict(type="str", default="url"),
        location_id=dict(type="str"),
        dry_run=dict(type="bool", default=False),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        required_if=[
            ("state", "present", ["target"]),
            ("state", "absent", ["location_id"]),
        ],
        supports_check_mode=True,
    )

    client = BackstageClient(module)
    state = module.params["state"]
    result = dict(changed=False)

    if state == "present":
        target = module.params["target"]
        dry_run = module.params["dry_run"]

        if module.check_mode or dry_run:
            status, body = client.post(
                "/api/catalog/locations?dryRun=true",
                data={
                    "type": module.params["location_type"],
                    "target": target,
                },
                expected_status=[200, 201],
            )
            result["status_code"] = status
            if isinstance(body, dict):
                result["location"] = body.get("location", {})
                result["entities"] = body.get("entities", [])
            if not dry_run:
                result["changed"] = True
            module.exit_json(**result)

        status, body = client.post(
            "/api/catalog/locations",
            data={
                "type": module.params["location_type"],
                "target": target,
            },
            expected_status=[200, 201],
        )
        result["changed"] = status == 201
        result["status_code"] = status
        if isinstance(body, dict):
            result["location"] = body.get("location", {})
            result["entities"] = body.get("entities", [])

    elif state == "absent":
        location_id = module.params["location_id"]

        if module.check_mode:
            result["changed"] = True
            module.exit_json(**result)

        status, body = client.delete(
            "/api/catalog/locations/{0}".format(location_id),
            expected_status=[200, 204, 404],
        )
        result["changed"] = status != 404
        result["status_code"] = status

    module.exit_json(**result)


def main():
    run_module()


if __name__ == "__main__":
    main()
