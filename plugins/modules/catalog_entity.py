#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Leonardo Gallego
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: catalog_entity
short_description: Manage entities in the Backstage / RHDH software catalog
version_added: "1.0.0"
description:
  - Register, refresh, validate, or delete entities in a Backstage or
    Red Hat Developer Hub software catalog via the Catalog REST API.
  - Supports all entity kinds (Component, API, System, Domain, Resource,
    Template, Group, User, Location).
options:
  server_url:
    description: Base URL of the Backstage instance (e.g. C(https://rhdh.example.com)).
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
    description: Desired state of the entity.
    type: str
    choices: [present, absent, refreshed]
    default: present
  entity_ref:
    description:
      - Entity reference in the format C(kind:namespace/name).
      - Required when O(state=absent) or O(state=refreshed).
    type: str
  entity:
    description:
      - Full entity definition as a dict matching the Backstage entity descriptor format.
      - Required when O(state=present) and the entity does not already exist.
    type: dict
  namespace:
    description: Namespace for entity lookups. Defaults to C(default).
    type: str
    default: default
author:
  - Leonardo Gallego (@leogallego)
"""

EXAMPLES = r"""
- name: Register a component entity
  leogallego.backstage.catalog_entity:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: present
    entity:
      apiVersion: backstage.io/v1alpha1
      kind: Component
      metadata:
        name: my-service
        description: My backend service
      spec:
        type: service
        lifecycle: production
        owner: team-a

- name: Refresh an entity from its source location
  leogallego.backstage.catalog_entity:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: refreshed
    entity_ref: "component:default/my-service"

- name: Delete an orphaned entity
  leogallego.backstage.catalog_entity:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    state: absent
    entity_ref: "component:default/my-service"
"""

RETURN = r"""
entity:
  description: The entity object as returned by the Backstage API.
  returned: when state is present or refreshed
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


def parse_entity_ref(entity_ref):
    """Parse kind:namespace/name into components."""
    kind, _, rest = entity_ref.partition(":")
    namespace, _, name = rest.partition("/")
    if not name:
        name = namespace
        namespace = "default"
    return kind, namespace, name


def run_module():
    argument_spec = dict(
        **BACKSTAGE_COMMON_ARGS,
        state=dict(type="str", choices=["present", "absent", "refreshed"], default="present"),
        entity_ref=dict(type="str"),
        entity=dict(type="dict"),
        namespace=dict(type="str", default="default"),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        required_if=[
            ("state", "absent", ["entity_ref"]),
            ("state", "refreshed", ["entity_ref"]),
        ],
        supports_check_mode=True,
    )

    client = BackstageClient(module)
    state = module.params["state"]
    result = dict(changed=False)

    if state == "present":
        entity = module.params["entity"]
        if not entity:
            module.fail_json(msg="'entity' is required when state=present")

        kind = entity.get("kind", "").lower()
        name = entity.get("metadata", {}).get("name", "")
        namespace = entity.get("metadata", {}).get("namespace", module.params["namespace"])

        status, existing = client.get(
            "/api/catalog/entities/by-name/{0}/{1}/{2}".format(kind, namespace, name)
        )

        if status == 200:
            result["entity"] = existing
            result["status_code"] = status
        else:
            if module.check_mode:
                result["changed"] = True
                module.exit_json(**result)

            status, body = client.post(
                "/api/catalog/entities",
                data=entity,
                expected_status=[200, 201],
            )
            result["changed"] = True
            result["entity"] = body
            result["status_code"] = status

    elif state == "absent":
        entity_ref = module.params["entity_ref"]
        kind, namespace, name = parse_entity_ref(entity_ref)

        status, existing = client.get(
            "/api/catalog/entities/by-name/{0}/{1}/{2}".format(kind, namespace, name)
        )

        if status == 200:
            if module.check_mode:
                result["changed"] = True
                module.exit_json(**result)

            uid = existing.get("metadata", {}).get("uid", "")
            status, body = client.delete(
                "/api/catalog/entities/by-uid/{0}".format(uid),
                expected_status=[200, 204],
            )
            result["changed"] = True
            result["status_code"] = status
        else:
            result["status_code"] = status

    elif state == "refreshed":
        entity_ref = module.params["entity_ref"]
        if module.check_mode:
            result["changed"] = True
            module.exit_json(**result)

        status, body = client.post(
            "/api/catalog/refresh",
            data={"entityRef": entity_ref},
            expected_status=[200],
        )
        result["changed"] = True
        result["status_code"] = status

    module.exit_json(**result)


def main():
    run_module()


if __name__ == "__main__":
    main()
