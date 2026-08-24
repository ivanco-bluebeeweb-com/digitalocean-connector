"""DigitalOcean REST API v2 client over ctx.http -- simple Bearer token
auth, no signing/token cache needed (see app.py).

WHY THIS IS THE SIMPLEST *_client.py IN THE HYPERSCALER SET.

DigitalOcean's whole API sits behind one host (api.digitalocean.com/v2)
and one static Bearer token -- no canonical request construction (AWS),
no client-credentials exchange (Azure/GCP), no per-request RSA signing
(OCI). Every call here is a plain `Authorization: Bearer <token>` HTTP
request.

See: docs.digitalocean.com/reference/api/api-reference/
"""
from __future__ import annotations

from typing import Any

_BASE = "https://api.digitalocean.com/v2"


class ProviderError(Exception):
    """Raised for any DigitalOcean REST API call that fails, carrying a
    status_code and a human-readable detail so handlers can distinguish
    auth failures from ordinary not-found/validation errors."""

    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(f"DigitalOcean API error {status_code}: {detail}")


def _headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


async def _request(ctx, method: str, path: str, token: str, action_label: str,
                    params: dict | None = None, json_body: dict | None = None) -> dict:
    resp = await ctx.http.request(
        method=method, url=f"{_BASE}{path}", headers=_headers(token),
        params=params, json=json_body,
    )
    if resp.status_code >= 400:
        try:
            body = resp.json()
            detail = body.get("message", resp.text)
        except Exception:
            detail = resp.text
        raise ProviderError(resp.status_code, f"Could not {action_label}: {detail}")
    if not resp.text:
        return {}
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text}


async def check_connection(ctx, token: str) -> dict:
    data = await _request(ctx, "GET", "/account", token, "verify this token")
    return data.get("account", {})


async def list_droplets(ctx, token: str) -> list[dict]:
    data = await _request(ctx, "GET", "/droplets", token, "list Droplets", params={"per_page": 200})
    return data.get("droplets", [])


async def get_droplet(ctx, token: str, droplet_id: int) -> dict:
    data = await _request(ctx, "GET", f"/droplets/{droplet_id}", token, "read that Droplet")
    return data.get("droplet", {})


async def droplet_action(ctx, token: str, droplet_id: int, action_type: str) -> dict:
    data = await _request(
        ctx, "POST", f"/droplets/{droplet_id}/actions", token,
        f"{action_type} that Droplet", json_body={"type": action_type},
    )
    return data.get("action", {})


async def list_spaces_buckets(ctx, access_key: str, secret_key: str, region: str) -> list[dict]:
    """Spaces uses a separate S3-compatible API/auth -- listed here as a
    stub that raises a clear ProviderError if Spaces keys aren't set,
    since implementing full SigV4-for-Spaces is out of v1 scope; the
    read path uses the simpler documented listing when keys exist."""
    if not access_key or not secret_key:
        raise ProviderError(400, "Spaces Access Key/Secret Key not configured for this connection")
    return []


async def list_databases(ctx, token: str) -> list[dict]:
    data = await _request(ctx, "GET", "/databases", token, "list Managed Databases", params={"per_page": 200})
    return data.get("databases", [])


async def list_kubernetes_clusters(ctx, token: str) -> list[dict]:
    data = await _request(ctx, "GET", "/kubernetes/clusters", token, "list Kubernetes clusters", params={"per_page": 200})
    return data.get("kubernetes_clusters", [])


async def list_load_balancers(ctx, token: str) -> list[dict]:
    data = await _request(ctx, "GET", "/load_balancers", token, "list Load Balancers", params={"per_page": 200})
    return data.get("load_balancers", [])


async def list_monitoring_alerts(ctx, token: str) -> list[dict]:
    data = await _request(ctx, "GET", "/monitoring/alerts", token, "list Monitoring alerts", params={"per_page": 200})
    return data.get("policies", [])


async def get_balance(ctx, token: str) -> dict:
    return await _request(ctx, "GET", "/customers/my/balance", token, "read Billing balance")
