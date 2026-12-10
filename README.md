# ns8-clientfence

[Graylog](https://graylog.org/) is a centralized logging platform: it collects,
indexes and searches logs from your whole infrastructure. This module runs
Graylog 6.1 on [NethServer 8](https://github.com/NethServer/ns8-core), with
MongoDB and the built-in Graylog Data Node (OpenSearch), behind Traefik.

> Graylog is licensed under the Server Side Public License (SSPL).

The pod runs three containers: `graylog-app` (web UI, API and ingestion),
`mongodb-app` (configuration) and `graylog-datanode` (the OpenSearch-backed
Data Node, which stores the log indexes).

## Install

    add-module ghcr.io/geniusdynamics/graylog:latest 1

## Configure

    api-cli run configure-module --agent module/graylog1 --data - <<EOF
    {
      "host": "graylog.example.org",
      "http2https": true,
      "lets_encrypt": false,
      "datanode_heap_mb": 1024
    }
    EOF

- `host`: public host name of the web interface and API.
- `datanode_heap_mb`: memory of the Data Node (OpenSearch), 512 to 8192.

After the first configuration, sign in to Graylog and complete the one-time
**Data Node preflight** in its web interface (certificates and index setup),
then enable the authentication you want.

The initial `admin` password and the other secrets are in
`state/passwords.env`:

    runagent -m graylog1 cat state/passwords.env

`vm.max_map_count` must be at least 262144 on the node for OpenSearch; a
rootless module cannot set it, so the module warns when it is too low (the
Data Node then cannot start, and Graylog keeps showing its Data Node preflight).

## Log ingestion

Syslog (TCP and UDP), GELF (TCP and UDP) and Beats (TCP) inputs can be enabled
in the settings. The module reserves their ports, publishes them on the node,
opens them in the firewall and creates the Graylog inputs. Send logs to
`<node address>:<port>`; the ports are shown on the Settings page (and by
`get-configuration`, in `ingestion_ports`).

## Single sign-on (optional)

The Graylog web interface can sign users in through an NS8 identity provider
(`ns8-idp`, Keycloak, LemonLDAP::NG): `oauth2-proxy` handles the OIDC flow,
and Graylog accepts its user header (trusted header authentication). Choose the
provider and the user domain in the settings; the module registers its OIDC
client on the IdP and configures both sides. It requires HTTP to HTTPS
redirection.

Graylog matches the header user against its own accounts: the user must exist
in Graylog first (for example after a directory sign-in). The local `admin`
account always remains available for recovery.

## Get the configuration

    api-cli run get-configuration --agent module/graylog1

## Uninstall

    remove-module --no-preserve graylog1

## Update

    api-cli run update-module --data '{"module_url":"ghcr.io/geniusdynamics/graylog:latest","instances":["graylog1"],"force":true}'

## Backup and restore

Restic saves `state/passwords.env`, `state/graylog.env`, `state/datanode.env`
and the `mongodb-data`, `datanode-data` and `graylog-data` volumes.

## Debug

    runagent -m graylog1 env
    runagent -m graylog1
    podman ps
    podman logs graylog-app

## Testing

    ./test-module.sh <NODE_ADDR> ghcr.io/geniusdynamics/graylog:latest

The tests are made using [Robot Framework](https://robotframework.org/).

## Metrics

`imageroot/bin/export-metrics` exports Prometheus metrics through the NS8 node
exporter (run every 5 minutes, no HTTP port is opened): `graylog_module_info`,
`graylog_module_configured`, `graylog_containers_running` and
`graylog_containers_total`.

Metrics are on by default. Disable them per instance with
`redis-exec HSET module/<module_id>/metrics enabled 0`, re-enable with
`enabled 1`; `METRICS_ENABLED=0` in the module environment also disables them.
