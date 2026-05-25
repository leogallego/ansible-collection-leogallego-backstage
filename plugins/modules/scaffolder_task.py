#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Leonardo Gallego
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: scaffolder_task
short_description: Launch and monitor Backstage / RHDH scaffolder tasks
version_added: "1.0.0"
description:
  - Trigger a Backstage Software Template via the Scaffolder REST API
    (POST /api/scaffolder/v2/tasks).
  - Optionally wait for the task to complete and return its output.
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
  template_ref:
    description:
      - Entity reference of the Software Template to execute
        (e.g. C(template:default/my-template)).
    type: str
    required: true
  values:
    description:
      - Dictionary of input parameter values to pass to the template.
    type: dict
    default: {}
  wait:
    description: Whether to wait for the scaffolder task to complete.
    type: bool
    default: true
  wait_timeout:
    description: Maximum seconds to wait for task completion.
    type: int
    default: 300
  poll_interval:
    description: Seconds between status polls when waiting.
    type: int
    default: 5
author:
  - Leonardo Gallego (@leogallego)
"""

EXAMPLES = r"""
- name: Launch a Software Template
  leogallego.backstage.scaffolder_task:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    template_ref: "template:default/create-ansible-project"
    values:
      project_name: my-new-project
      owner: team-platform

- name: Launch a template without waiting
  leogallego.backstage.scaffolder_task:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    template_ref: "template:default/provision-infra"
    values:
      environment: staging
    wait: false
  register: scaffolder_result

- name: Launch with custom timeout
  leogallego.backstage.scaffolder_task:
    server_url: "https://rhdh.example.com"
    token: "{{ backstage_token }}"
    template_ref: "template:default/heavy-workflow"
    values:
      size: large
    wait_timeout: 600
    poll_interval: 10
"""

RETURN = r"""
task_id:
  description: The ID of the created scaffolder task.
  returned: always
  type: str
task_status:
  description: Final status of the task (processing, completed, failed).
  returned: when wait is true
  type: str
task_output:
  description: Output from the completed scaffolder task.
  returned: when wait is true and task completes
  type: dict
status_code:
  description: HTTP status code from the initial task creation.
  returned: always
  type: int
"""

import time

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.leogallego.backstage.plugins.module_utils.backstage_api import (
    BACKSTAGE_COMMON_ARGS,
    BackstageClient,
)


def run_module():
    argument_spec = dict(
        **BACKSTAGE_COMMON_ARGS,
        template_ref=dict(type="str", required=True),
        values=dict(type="dict", default={}),
        wait=dict(type="bool", default=True),
        wait_timeout=dict(type="int", default=300),
        poll_interval=dict(type="int", default=5),
    )

    module = AnsibleModule(
        argument_spec=argument_spec,
        supports_check_mode=True,
    )

    client = BackstageClient(module)
    result = dict(changed=False)

    if module.check_mode:
        result["changed"] = True
        module.exit_json(**result)

    status, body = client.post(
        "/api/scaffolder/v2/tasks",
        data={
            "templateRef": module.params["template_ref"],
            "values": module.params["values"],
        },
        expected_status=[200, 201],
    )

    task_id = body.get("id", "") if isinstance(body, dict) else ""
    result["changed"] = True
    result["task_id"] = task_id
    result["status_code"] = status

    if module.params["wait"] and task_id:
        wait_timeout = module.params["wait_timeout"]
        poll_interval = module.params["poll_interval"]
        start = time.time()

        while time.time() - start < wait_timeout:
            poll_status, poll_body = client.get(
                "/api/scaffolder/v2/tasks/{0}".format(task_id),
                expected_status=[200],
            )
            task_status = poll_body.get("status", "unknown") if isinstance(poll_body, dict) else "unknown"

            if task_status in ("completed", "failed", "cancelled"):
                result["task_status"] = task_status
                result["task_output"] = poll_body
                if task_status == "failed":
                    module.fail_json(
                        msg="Scaffolder task {0} failed".format(task_id),
                        **result,
                    )
                break

            time.sleep(poll_interval)
        else:
            module.fail_json(
                msg="Timed out waiting for scaffolder task {0}".format(task_id),
                **result,
            )

    module.exit_json(**result)


def main():
    run_module()


if __name__ == "__main__":
    main()
