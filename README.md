# Leogallego Backstage Collection

Ansible collection for managing [Backstage](https://backstage.io/) and
[Red Hat Developer Hub](https://developers.redhat.com/rhdh) via REST API.

Provides modules for catalog entity management, location registration,
scaffolder task execution, and RBAC policy/role configuration — enabling
a single-source-of-truth config-as-code approach for developer portals.

## Requirements

- Ansible >= 2.15.0
- Python >= 3.9
- A running Backstage or RHDH instance with API access
- A valid bearer token for authentication

## Installation

```bash
ansible-galaxy collection install leogallego.backstage
```

Or via `requirements.yml`:

```yaml
collections:
  - name: leogallego.backstage
```

## Included modules

| Module | Description |
|--------|-------------|
| `leogallego.backstage.catalog_entity` | Register, refresh, validate, or delete catalog entities |
| `leogallego.backstage.catalog_location` | Register or unregister catalog locations (Git repo URLs) |
| `leogallego.backstage.scaffolder_task` | Launch and monitor Software Template scaffolder tasks |
| `leogallego.backstage.rbac_policy` | Manage RBAC permission policies |
| `leogallego.backstage.rbac_role` | Manage RBAC roles and membership |

## Usage example

```yaml
- name: Configure Developer Hub
  hosts: localhost
  connection: local
  vars:
    backstage_url: "https://rhdh.example.com"
    backstage_token: "{{ lookup('env', 'BACKSTAGE_TOKEN') }}"
  tasks:
    - name: Register catalog location
      leogallego.backstage.catalog_location:
        server_url: "{{ backstage_url }}"
        token: "{{ backstage_token }}"
        state: present
        target: "https://github.com/myorg/myrepo/blob/main/catalog-info.yaml"

    - name: Launch a Software Template
      leogallego.backstage.scaffolder_task:
        server_url: "{{ backstage_url }}"
        token: "{{ backstage_token }}"
        template_ref: "template:default/new-service"
        values:
          project_name: my-service
          owner: team-platform

    - name: Grant catalog read access
      leogallego.backstage.rbac_policy:
        server_url: "{{ backstage_url }}"
        token: "{{ backstage_token }}"
        entity_ref: "group:default/developers"
        permission: catalog-entity
        policy: read
        effect: allow
```

## Authentication

All modules require a `server_url` and `token` parameter. The token is a
Backstage service-to-service bearer token or a RHDH static token configured
in the `app-config.yaml`.

For RHDH, see the
[authorization documentation](https://docs.redhat.com/en/documentation/red_hat_developer_hub/1.5/html/authorization_in_red_hat_developer_hub/managing-authorizations-by-using-the-rest-api).

## License

GNU General Public License v3.0 or later.

See [LICENSE](https://www.gnu.org/licenses/gpl-3.0.txt) for the full text.

## Author

Leonardo Gallego ([@leogallego](https://github.com/leogallego))
