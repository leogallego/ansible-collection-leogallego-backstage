"""Shared HTTP client for Backstage / Red Hat Developer Hub REST API."""

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import json

from ansible.module_utils.basic import AnsibleModule
from ansible.module_utils.urls import fetch_url


BACKSTAGE_COMMON_ARGS = dict(
    server_url=dict(type="str", required=True),
    token=dict(type="str", required=True, no_log=True),
    validate_certs=dict(type="bool", default=True),
    timeout=dict(type="int", default=30),
)


class BackstageClient:
    """Thin wrapper around fetch_url for Backstage API calls."""

    def __init__(self, module):
        self.module = module
        self.server_url = module.params["server_url"].rstrip("/")
        self.token = module.params["token"]
        self.validate_certs = module.params["validate_certs"]
        self.timeout = module.params["timeout"]

    def _headers(self):
        return {
            "Authorization": "Bearer {0}".format(self.token),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def request(self, method, path, data=None, expected_status=None):
        url = "{0}{1}".format(self.server_url, path)
        body = json.dumps(data) if data else None

        resp, info = fetch_url(
            self.module,
            url,
            method=method,
            headers=self._headers(),
            data=body,
            validate_certs=self.validate_certs,
            timeout=self.timeout,
        )

        status = info.get("status", -1)
        response_body = ""
        if resp:
            response_body = resp.read()
            try:
                response_body = json.loads(response_body)
            except (ValueError, TypeError):
                pass

        if expected_status and status not in expected_status:
            self.module.fail_json(
                msg="Backstage API returned HTTP {0} for {1} {2}".format(
                    status, method, path
                ),
                status=status,
                body=response_body,
            )

        return status, response_body

    def get(self, path, expected_status=None):
        return self.request("GET", path, expected_status=expected_status)

    def post(self, path, data=None, expected_status=None):
        return self.request("POST", path, data=data, expected_status=expected_status)

    def put(self, path, data=None, expected_status=None):
        return self.request("PUT", path, data=data, expected_status=expected_status)

    def delete(self, path, expected_status=None):
        return self.request("DELETE", path, expected_status=expected_status)
