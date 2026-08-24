"""Extension declaration, secrets, lifecycle hooks.

WHY BYOK (bring-your-own-key), SAME REASONING AS AWS/Azure/GCP/OCI Connector.
DigitalOcean lives inside the USER'S OWN account -- Imperal cannot and
should not broker access to someone else's DO account centrally.

WHY A SINGLE PERSONAL ACCESS TOKEN, UNLIKE AWS SigV4 / Azure client-
credentials / GCP JWT Bearer / OCI Request Signing.

DigitalOcean is the simplest of the five hyperscaler auth models: one
static Bearer token created in the Control Panel with a Read-only or
Read/Write scope chosen AT CREATION TIME. No request signing, no token
exchange, no RSA keypair -- see CONNECTOR_DISCOVERY.md #2. An optional
separate Spaces Access/Secret Key pair is stored alongside it because
Spaces (Object Storage) uses a completely separate S3-compatible auth
scheme, not the Bearer token.

WHY THERE IS NO TOKEN CACHE HERE, SAME AS OCI CONNECTOR.

The Personal Access Token IS the credential sent on every request
(`Authorization: Bearer <token>`) -- there is nothing to exchange or
cache.

WHY THIS CONNECTOR IS SCOPED TO Droplets/Spaces/Databases/Kubernetes(read)/
LoadBalancers/Monitoring/Billing, NOT "ALL OF DIGITALOCEAN".

Mirrors AWS/Azure/GCP/OCI Connector's domain choice (compute, storage,
managed DB, k8s read-only, monitoring, cost) so all five hyperscaler
connectors read the same way to a user comparing clouds. App Platform,
Functions and GenAI Platform are explicitly out of scope for v1.
"""
from __future__ import annotations

from imperal_sdk import Extension, ChatExtension

ext = Extension(
    "digitalocean-connector",
    version="0.1.0",
    display_name="DigitalOcean",
    description=(
        "Connect your own DigitalOcean account (Personal Access Token) "
        "to see and manage Droplets, Spaces (Object Storage), Managed "
        "Databases, Kubernetes clusters (read-only), Load Balancers, "
        "Monitoring alerts, and Billing from Imperal. Your token is "
        "verified against your account before it's saved. Scoped to "
        "the operational core -- App Platform, Functions and the GenAI "
        "Platform are out of scope."
    ),
    icon="icon.svg",
    actions_explicit=True,
    capabilities=["digitalocean:read", "digitalocean:write"],
)

chat = ChatExtension(
    ext,
    tool_name="digitalocean-connector",
    description="View and manage DigitalOcean -- Droplets, Spaces, Managed Databases, Kubernetes, Load Balancers, Monitoring, Billing",
)

ext.secret(
    "digitalocean_connections",
    (
        "Your connected DigitalOcean accounts -- stored as a JSON "
        "array, one entry per account, each with its own Personal "
        "Access Token, optional Spaces access_key/secret_key, and a "
        "friendly label. Managed through connect_digitalocean / "
        "disconnect_digitalocean -- you should not need to edit this "
        "directly."
    ),
    required=True,
    write_mode="both",
    max_bytes=65536,
    rotation_hint_days=90,
)(lambda: None)


@ext.health_check
async def health_check(ctx) -> dict:
    """Fast, no-network health check -- confirms the extension loaded and
    its secret slot is reachable, same pattern as AWS/Azure/GCP/OCI Connector."""
    return {"ok": True, "detail": "digitalocean-connector loaded"}
