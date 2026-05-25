# CLAUDE.md — leogallego.backstage

## Collection overview

- **Namespace:** `leogallego`
- **Name:** `backstage`
- **Purpose:** Manage Backstage / Red Hat Developer Hub via REST API

## Modules

| Module | API area |
|--------|----------|
| `catalog_entity` | Catalog entities (CRUD, refresh, validate) |
| `catalog_location` | Catalog locations (register/unregister Git repos) |
| `scaffolder_task` | Scaffolder (launch/monitor Software Templates) |
| `rbac_policy` | Permission policies (allow/deny on resources) |
| `rbac_role` | RBAC roles (create roles, assign members) |

## Shared code

- `plugins/module_utils/backstage_api.py` — HTTP client wrapping `fetch_url`
  with bearer token auth. All modules import `BackstageClient` and
  `BACKSTAGE_COMMON_ARGS` from here.

## Build and test

```bash
ansible-galaxy collection build
ansible-test sanity --docker
ansible-test units --docker
```

## Changelog

Uses `antsibull-changelog`. Add fragments to `changelogs/fragments/`, then:

```bash
antsibull-changelog release
```

## Conventions

- All modules use FQCNs in documentation examples
- All modules support check mode
- Python files use `from __future__ import absolute_import, division, print_function`
- Follow Red Hat CoP automation good practices (see global CLAUDE.md)
