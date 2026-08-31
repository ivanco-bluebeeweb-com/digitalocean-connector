"""Chat functions for DigitalOcean Connector: connection management,
Droplets, Spaces, Managed Databases, Kubernetes (read-only), Load
Balancers, Monitoring, Billing, and a cloud overview (Tier 3
value-add). Built on do_client.py / schemas.py, following the same
shape as AWS/Azure/GCP/OCI Connector's handlers.py.
"""
from __future__ import annotations

import json
import uuid

from imperal_sdk import ActionResult

import do_client as do
from app import ext, chat
from schemas import (
    NoParams,
    ConnectDigitalOceanParams, ProviderConnection, ProviderConnectionList,
    DisconnectDigitalOceanParams, DeleteResult, ConnectionIdParams,
    GetCloudOverviewParams, CloudOverview,
    ListDropletsParams, Droplet, DropletList,
    DropletResourceParams, DropletActionResult,
    ListSpacesParams, SpacesBucket, SpacesBucketList,
    ListDatabasesParams, ManagedDatabase, ManagedDatabaseList,
    ListKubernetesParams, KubernetesCluster, KubernetesClusterList,
    ListLoadBalancersParams, LoadBalancer, LoadBalancerList,
    ListMonitoringAlertsParams, MonitoringAlert, MonitoringAlertList,
    GetBillingParams, BillingBalance,
)

_SECRET_NAME = "digitalocean_connections"


async def _load_connections(ctx) -> list[dict]:
    raw = await ctx.secrets.get(_SECRET_NAME)
    if not raw:
        return []
    try:
        return json.loads(raw)
    except Exception:
        return []


async def _save_connections(ctx, connections: list[dict]) -> None:
    await ctx.secrets.set(_SECRET_NAME, json.dumps(connections))


async def _find_connection(ctx, connection_id: str) -> dict | None:
    connections = await _load_connections(ctx)
    if not connection_id and len(connections) == 1:
        return connections[0]
    for c in connections:
        if c.get("id") == connection_id:
            return c
    return None


async def _resolve(ctx, connection_id: str) -> dict | None:
    return await _find_connection(ctx, connection_id)


def _no_connection() -> ActionResult:
    return ActionResult.error(
        "No DigitalOcean account is connected yet. Connect one first.",
        code="DO_NO_CONNECTION",
    )


def _err(prefix: str, e: "do.ProviderError") -> ActionResult:
    return ActionResult.error(f"{prefix}: {e.detail}", code=f"DO_HTTP_{e.status_code}")


@chat.function(
    "connect_digitalocean",
    "Connect your own DigitalOcean account by saving a Personal Access Token (optionally plus Spaces Access/Secret Key for Object Storage), after checking it actually works via a harmless account read.",
    action_type="write",
    chain_callable=True,
    data_model=ProviderConnection,
    event="digitalocean-connector.connect_digitalocean",
    effects=["digitalocean.provider.connected"],
)
async def connect_digitalocean(ctx, params: ConnectDigitalOceanParams) -> ActionResult:
    """Connect a DigitalOcean account after verifying the token actually works."""
    token = params.token.strip()
    try:
        account = await do.check_connection(ctx, token)
    except do.ProviderError as e:
        return _err("Couldn't verify that Personal Access Token", e)

    connections = await _load_connections(ctx)
    conn_id = str(uuid.uuid4())
    record = {
        "id": conn_id,
        "title": params.label.strip() or account.get("email", "DigitalOcean account"),
        "token": token,
        "spaces_access_key": params.spaces_access_key.strip(),
        "spaces_secret_key": params.spaces_secret_key.strip(),
        "spaces_region": params.spaces_region.strip(),
        "email": account.get("email", ""),
        "droplet_limit": account.get("droplet_limit", 0),
    }
    connections.append(record)
    await _save_connections(ctx, connections)
    return ActionResult.success(ProviderConnection(
        id=conn_id, title=record["title"], connected=True, detail="",
        email=record["email"], droplet_limit=record["droplet_limit"],
    ), summary="Digitalocean connected.")


@chat.function(
    "disconnect_digitalocean",
    "Disconnect a DigitalOcean account: deletes the saved Personal Access Token. Nothing in DigitalOcean itself is changed.",
    action_type="write",
    chain_callable=True,
    data_model=DeleteResult,
    event="digitalocean-connector.disconnect_digitalocean",
    effects=["digitalocean.provider.disconnected"],
)
async def disconnect_digitalocean(ctx, params: DisconnectDigitalOceanParams) -> ActionResult:
    """Disconnect a DigitalOcean account: deletes the saved token."""
    connections = await _load_connections(ctx)
    remaining = [c for c in connections if c.get("id") != params.connection_id]
    if len(remaining) == len(connections):
        return ActionResult.error("No connection found with that id.", code="DO_NO_CONNECTION")
    await _save_connections(ctx, remaining)
    return ActionResult.success(DeleteResult(deleted=True, id=params.connection_id), summary="Digitalocean disconnected.")


@chat.function(
    "list_connections",
    "List the connected DigitalOcean accounts.",
    action_type="read",
    chain_callable=True,
    data_model=ProviderConnectionList,
)
async def list_connections(ctx, params: NoParams) -> ActionResult:
    """List the connected DigitalOcean accounts."""
    connections = await _load_connections(ctx)
    items = [
        ProviderConnection(
            id=c.get("id", ""), title=c.get("title", ""), connected=True,
            detail="", email=c.get("email", ""), droplet_limit=c.get("droplet_limit", 0),
        )
        for c in connections
    ]
    return ActionResult.success(ProviderConnectionList(connections=items), summary="Connections listed.")


# ──────────────────────────────────────────────────────────────────────────
# Cloud Overview
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "get_cloud_overview",
    "Value-add report: one-glance DigitalOcean account health snapshot -- Droplet counts by status, Managed Database/Kubernetes/Load Balancer counts, and current month-to-date balance.",
    action_type="read",
    chain_callable=True,
    data_model=CloudOverview,
)
async def get_cloud_overview(ctx, params: GetCloudOverviewParams) -> ActionResult:
    """One-glance DigitalOcean account health snapshot."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    token = conn.get("token", "")
    try:
        droplets = await do.list_droplets(ctx, token)
        databases = await do.list_databases(ctx, token)
        clusters = await do.list_kubernetes_clusters(ctx, token)
        lbs = await do.list_load_balancers(ctx, token)
        balance = await do.get_balance(ctx, token)
    except do.ProviderError as e:
        return _err("Couldn't build the cloud overview", e)
    running = sum(1 for d in droplets if d.get("status") == "active")
    off = sum(1 for d in droplets if d.get("status") != "active")
    return ActionResult.success(CloudOverview(
        droplets_running=running, droplets_off=off,
        databases_count=len(databases), kubernetes_clusters_count=len(clusters),
        load_balancers_count=len(lbs),
        month_to_date_balance=str(balance.get("month_to_date_balance", "")),
    ), summary="Cloud overview retrieved.")


# ──────────────────────────────────────────────────────────────────────────
# Droplets
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "list_virtual_machines",
    "List Droplets in the connected DigitalOcean account.",
    action_type="read",
    chain_callable=True,
    data_model=DropletList,
)
async def list_virtual_machines(ctx, params: ListDropletsParams) -> ActionResult:
    """List Droplets in the connected account."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        items = await do.list_droplets(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't list Droplets", e)
    out = [
        Droplet(
            id=d.get("id", 0), name=d.get("name", ""), status=d.get("status", ""),
            size_slug=d.get("size_slug", ""), region=(d.get("region") or {}).get("slug", ""),
            image=(d.get("image") or {}).get("slug", ""), vcpus=d.get("vcpus", 0),
            memory=d.get("memory", 0), disk=d.get("disk", 0), created_at=d.get("created_at", ""),
        )
        for d in items
    ]
    return ActionResult.success(DropletList(droplets=out), summary="Virtual machines listed.")


@chat.function(
    "get_virtual_machine",
    "Read one Droplet in full.",
    action_type="read",
    chain_callable=True,
    data_model=Droplet,
)
async def get_virtual_machine(ctx, params: DropletResourceParams) -> ActionResult:
    """Read one Droplet in full."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        d = await do.get_droplet(ctx, conn.get("token", ""), params.droplet_id)
    except do.ProviderError as e:
        return _err("Couldn't read that Droplet", e)
    return ActionResult.success(Droplet(
        id=d.get("id", 0), name=d.get("name", ""), status=d.get("status", ""),
        size_slug=d.get("size_slug", ""), region=(d.get("region") or {}).get("slug", ""),
        image=(d.get("image") or {}).get("slug", ""), vcpus=d.get("vcpus", 0),
        memory=d.get("memory", 0), disk=d.get("disk", 0), created_at=d.get("created_at", ""),
    ), summary="Virtual machine retrieved.")


@chat.function(
    "start_virtual_machine",
    "Power on a stopped Droplet.",
    action_type="write",
    chain_callable=True,
    data_model=DropletActionResult,
    event="digitalocean-connector.power_on_droplet",
    effects=["digitalocean.droplet.started"],
)
async def start_virtual_machine(ctx, params: DropletResourceParams) -> ActionResult:
    """Power on a stopped Droplet."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        await do.droplet_action(ctx, conn.get("token", ""), params.droplet_id, "power_on")
    except do.ProviderError as e:
        return _err("Couldn't power on that Droplet", e)
    return ActionResult.success(DropletActionResult(droplet_id=params.droplet_id, action="power_on_requested"), summary="Virtual machine start requested.")


@chat.function(
    "stop_virtual_machine",
    "Power off a running Droplet.",
    action_type="write",
    chain_callable=True,
    data_model=DropletActionResult,
    event="digitalocean-connector.power_off_droplet",
    effects=["digitalocean.droplet.stopped"],
)
async def stop_virtual_machine(ctx, params: DropletResourceParams) -> ActionResult:
    """Power off a running Droplet."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        await do.droplet_action(ctx, conn.get("token", ""), params.droplet_id, "power_off")
    except do.ProviderError as e:
        return _err("Couldn't power off that Droplet", e)
    return ActionResult.success(DropletActionResult(droplet_id=params.droplet_id, action="power_off_requested"), summary="Virtual machine stop requested.")


@chat.function(
    "restart_virtual_machine",
    "Reboot a Droplet, restarting its operating system.",
    action_type="write",
    chain_callable=True,
    data_model=DropletActionResult,
    event="digitalocean-connector.reboot_droplet",
    effects=["digitalocean.droplet.restarted"],
)
async def restart_virtual_machine(ctx, params: DropletResourceParams) -> ActionResult:
    """Reboot a Droplet."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        await do.droplet_action(ctx, conn.get("token", ""), params.droplet_id, "reboot")
    except do.ProviderError as e:
        return _err("Couldn't reboot that Droplet", e)
    return ActionResult.success(DropletActionResult(droplet_id=params.droplet_id, action="reboot_requested"), summary="Virtual machine restart requested.")


# ──────────────────────────────────────────────────────────────────────────
# Spaces (Object Storage)
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "list_storage_accounts",
    "List Spaces (Object Storage) buckets registered on the connected DigitalOcean account.",
    action_type="read",
    chain_callable=True,
    data_model=SpacesBucketList,
)
async def list_storage_accounts(ctx, params: ListSpacesParams) -> ActionResult:
    """List Spaces buckets registered on the connected account."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        items = await do.list_spaces(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't list Spaces buckets", e)
    out = [
        SpacesBucket(name=b.get("name", ""), region=b.get("region", ""), created_at=b.get("created_at", ""))
        for b in items
    ]
    return ActionResult.success(SpacesBucketList(buckets=out), summary="Storage accounts listed.")


# ──────────────────────────────────────────────────────────────────────────
# Managed Databases
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "list_sql_databases",
    "List Managed Database clusters on the connected DigitalOcean account.",
    action_type="read",
    chain_callable=True,
    data_model=ManagedDatabaseList,
)
async def list_sql_databases(ctx, params: ListDatabasesParams) -> ActionResult:
    """List Managed Database clusters on the connected account."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        items = await do.list_databases(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't list Managed Database clusters", e)
    out = [
        ManagedDatabase(
            id=d.get("id", ""), name=d.get("name", ""), engine=d.get("engine", ""),
            version=d.get("version", ""), status=d.get("status", ""),
            size=d.get("size", ""), region=d.get("region", ""), num_nodes=d.get("num_nodes", 0),
        )
        for d in items
    ]
    return ActionResult.success(ManagedDatabaseList(databases=out), summary="Sql databases listed.")


# ──────────────────────────────────────────────────────────────────────────
# Kubernetes (read-only)
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "list_kubernetes_clusters",
    "List DigitalOcean Kubernetes (DOKS) clusters on the connected account (read-only).",
    action_type="read",
    chain_callable=True,
    data_model=KubernetesClusterList,
)
async def list_kubernetes_clusters(ctx, params: ListKubernetesParams) -> ActionResult:
    """List DOKS clusters on the connected account."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        items = await do.list_kubernetes_clusters(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't list Kubernetes clusters", e)
    out = [
        KubernetesCluster(
            id=c.get("id", ""), name=c.get("name", ""), region=c.get("region", ""),
            version=c.get("version", ""), status=(c.get("status") or {}).get("state", ""),
            node_pools_count=len(c.get("node_pools", [])),
        )
        for c in items
    ]
    return ActionResult.success(KubernetesClusterList(clusters=out), summary="Kubernetes clusters listed.")


# ──────────────────────────────────────────────────────────────────────────
# Load Balancers
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "list_load_balancers",
    "List Load Balancers configured on the connected DigitalOcean account.",
    action_type="read",
    chain_callable=True,
    data_model=LoadBalancerList,
)
async def list_load_balancers(ctx, params: ListLoadBalancersParams) -> ActionResult:
    """List Load Balancers on the connected account."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        items = await do.list_load_balancers(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't list Load Balancers", e)
    out = [
        LoadBalancer(
            id=lb.get("id", ""), name=lb.get("name", ""), status=lb.get("status", ""),
            ip=lb.get("ip", ""), region=(lb.get("region") or {}).get("slug", ""),
            droplet_ids_count=len(lb.get("droplet_ids", [])),
        )
        for lb in items
    ]
    return ActionResult.success(LoadBalancerList(load_balancers=out), summary="Load balancers listed.")


# ──────────────────────────────────────────────────────────────────────────
# Monitoring
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "list_metric_alerts",
    "List Monitoring alert policies configured on the connected DigitalOcean account.",
    action_type="read",
    chain_callable=True,
    data_model=MonitoringAlertList,
)
async def list_metric_alerts(ctx, params: ListMonitoringAlertsParams) -> ActionResult:
    """List Monitoring alert policies on the connected account."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        items = await do.list_alert_policies(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't list Monitoring alert policies", e)
    out = [
        MonitoringAlert(
            uuid=a.get("uuid", ""), description=a.get("description", ""),
            type=a.get("type", ""), enabled=a.get("enabled", False),
        )
        for a in items
    ]
    return ActionResult.success(MonitoringAlertList(alerts=out), summary="Metric alerts listed.")


# ──────────────────────────────────────────────────────────────────────────
# Billing
# ──────────────────────────────────────────────────────────────────────────


@chat.function(
    "query_costs",
    "Read the connected DigitalOcean account's current balance and month-to-date usage.",
    action_type="read",
    chain_callable=True,
    data_model=BillingBalance,
)
async def query_costs(ctx, params: GetBillingParams) -> ActionResult:
    """Read the connected account's current balance and month-to-date usage."""
    conn = await _resolve(ctx, params.connection_id)
    if not conn:
        return _no_connection()
    try:
        b = await do.get_balance(ctx, conn.get("token", ""))
    except do.ProviderError as e:
        return _err("Couldn't read billing balance", e)
    return ActionResult.success(BillingBalance(
        month_to_date_balance=str(b.get("month_to_date_balance", "")),
        account_balance=str(b.get("account_balance", "")),
        month_to_date_usage=str(b.get("month_to_date_usage", "")),
        generated_at=b.get("generated_at", ""),
    ), summary="Query costs done.")
