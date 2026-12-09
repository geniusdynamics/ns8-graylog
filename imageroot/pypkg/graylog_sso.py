#
# Copyright (C) 2026 Nethesis S.r.l.
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""Single sign-on for Graylog through an NS8 identity provider.

Graylog Open has no native OIDC: oauth2-proxy signs users in against the
IdP, then Graylog accepts its X-Forwarded-User header (trusted header
authentication). This module registers the OIDC client on the IdP (the
standard register-client action) and keeps the settings in state/oidc.env
(0600, backed up).
"""

import json
import os
import re
import sys

import agent

IDP_MODULES = re.compile(r"(?:idp|keycloak|lemonldapng)[0-9]+")
ENV_FILE = "oidc.env"


def load():
    path = ENV_FILE
    if not os.path.exists(path):
        return {}
    return agent.read_envfile(path)


def save(values):
    agent.write_envfile(ENV_FILE, values)


def providers():
    """The NS8 identity providers that serve a user domain (the oidc service)."""
    from urllib.parse import urlsplit

    from agent.ldapproxy import Ldapproxy

    rdb = agent.redis_connect(use_replica=True)
    records = agent.list_service_providers(rdb, "oidc", "http", sortby="module_seq_asc")
    if not records:
        return []
    domains = sorted(Ldapproxy().get_domains_list())
    result = []
    for record in records:
        module = record.get("module_id", "")
        uuid = record.get("module_uuid")
        prefix = record.get("issuer_url_prefix", "")
        host = record.get("host", "")
        if not uuid or not IDP_MODULES.fullmatch(module):
            continue
        try:
            if not host or urlsplit(prefix).netloc != host or not prefix.startswith(f"https://{host}/") or not prefix.endswith("/"):
                continue
        except ValueError:
            continue
        served = [domain for domain in domains if not record.get("domain") or domain == record["domain"]]
        if served:
            result.append({"id": uuid, "module": module, "label": record.get("ui_name") or module,
                           "prefix": prefix, "domains": served})
    return result


def invalid(field, error):
    agent.set_status("validation-failed")
    json.dump([{"field": field, "parameter": field, "error": error}], sys.stdout)
    sys.exit(3)


def resolve(request, apply=False):
    """Validate (and, with apply, register the client); return the settings."""
    previous = load()
    if not request.get("enabled"):
        return {**previous, "enabled": False}

    host = os.environ.get("TRAEFIK_HOST", "")
    if os.environ.get("TRAEFIK_HTTP2HTTPS", "True") != "True":
        invalid("sso", "sso_https_required")
    endpoint = next((p for p in providers() if p["id"] == request.get("provider")), None)
    domain = request.get("domain", "")
    issuer = endpoint["prefix"] + domain if endpoint else ""
    if (previous.get("ISSUER_URL") == issuer and previous.get("DOMAIN") == domain
            and previous.get("HOST") == host and previous.get("CLIENT_SECRET")):
        return {**previous, "enabled": True}
    if not endpoint:
        invalid("sso_provider", "sso_provider_unavailable")
    if domain not in endpoint["domains"]:
        invalid("sso_domain", "sso_domain_unavailable")

    result = {"PROVIDER": endpoint["id"], "PROVIDER_MODULE": endpoint["module"],
              "DOMAIN": domain, "ISSUER_URL": issuer, "HOST": host,
              "COOKIE_SECRET": previous.get("COOKIE_SECRET", "")}
    if not result["COOKIE_SECRET"]:
        import secrets
        result["COOKIE_SECRET"] = secrets.token_urlsafe(32)
    if not apply:
        return {**result, "enabled": True}

    rdb = agent.redis_connect()
    bound = agent.get_bound_domain_list(rdb)
    added = domain not in bound
    if added and not agent.bind_user_domains([*bound, domain]):
        invalid("sso_domain", "sso_registration_failed")
    try:
        response = agent.tasks.run(
            f"module/{endpoint['module']}", "register-client",
            data={"domain": domain, "redirect_uris": [f"https://{host}/oauth2/callback"],
                  "post_logout_redirect_uris": []},
            extra={"isNotificationHidden": True},
        )
    except Exception as ex:
        print(agent.SD_ERR + f"register-client failed: {ex}", file=sys.stderr)
        response = {}
    output = response.get("output") or {}
    if (response.get("exit_code") != 0 or not output.get("client_id")
            or not isinstance(output.get("client_secret"), str) or not output["client_secret"]):
        if added:
            agent.bind_user_domains(bound)
        invalid("sso_provider", "sso_registration_failed")
    result["CLIENT_ID"] = output["client_id"]
    result["CLIENT_SECRET"] = output["client_secret"]
    result["ISSUER_URL"] = output.get("issuer") or issuer
    return {**result, "enabled": True}


def public():
    """What the UI reads: never the client or cookie secrets."""
    saved = load()
    return {
        "enabled": os.environ.get("SSO_ENABLED") == "true",
        "provider": saved.get("PROVIDER", ""),
        "domain": saved.get("DOMAIN", ""),
        "issuer": saved.get("ISSUER_URL", ""),
        "name": saved.get("PROVIDER_MODULE", ""),
    }
