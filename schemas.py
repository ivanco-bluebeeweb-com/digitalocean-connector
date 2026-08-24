"""Pydantic params models + SDL entity contracts for DigitalOcean
Connector.

All params models are module-scope (V17 federal invariant, same rule as
AWS/Azure/GCP/OCI Connector's schemas.py).
"""
from __future__ import annotations

from pydantic import BaseModel, Field
from imperal_sdk import sdl


class NoParams(BaseModel):
    """Explicit empty params model -- V17 disallows untyped handlers."""
    pass


# ──────────────────────────────────────────────────────────────────────────
# Connection
# ──────────────────────────────────────────────────────────────────────────


class ConnectDigitalOceanParams(BaseModel):
    token: str = Field(..., description="Your DigitalOcean Personal Access Token, e.g. dop_v1_...")
    spaces_access_key: str = Field("", description="Optional Spaces (Object Storage) Access Key.")
    spaces_secret_key: str = Field("", description="Optional Spaces (Object Storage) Secret Key.")
    spaces_region: str = Field("", description="Optional Spaces region, e.g. nyc3.")
    label: str = Field("", description="Optional friendly name for this DigitalOcean account connection.")


class ProviderConnection(sdl.Entity):
    id: str = ""
    title: str = ""
    connected: bool = False
    detail: str = ""
    email: str = ""
    droplet_limit: int = 0


class ProviderConnectionList(sdl.Entity):
    connections: list[ProviderConnection] = []


class DisconnectDigitalOceanParams(BaseModel):
    connection_id: str = Field(..., description="The connection id to disconnect, from list_connections.")


class DeleteResult(sdl.Entity):
    deleted: bool = False
    id: str = ""


class ConnectionIdParams(BaseModel):
    connection_id: str = Field("", description="Which connection to use; omit if only one is connected.")


# ──────────────────────────────────────────────────────────────────────────
# Cloud Overview
# ──────────────────────────────────────────────────────────────────────────


class GetCloudOverviewParams(ConnectionIdParams):
    pass


class CloudOverview(sdl.Entity):
    droplets_running: int = 0
    droplets_off: int = 0
    databases_count: int = 0
    kubernetes_clusters_count: int = 0
    load_balancers_count: int = 0
    month_to_date_balance: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Droplets
# ──────────────────────────────────────────────────────────────────────────


class ListDropletsParams(ConnectionIdParams):
    pass


class Droplet(sdl.Entity):
    id: int = 0
    name: str = ""
    status: str = ""
    size_slug: str = ""
    region: str = ""
    image: str = ""
    vcpus: int = 0
    memory: int = 0
    disk: int = 0
    created_at: str = ""


class DropletList(sdl.Entity):
    droplets: list[Droplet] = []


class DropletResourceParams(ConnectionIdParams):
    droplet_id: int = Field(..., description="The Droplet id, from list_droplets.")


class DropletActionResult(sdl.Entity):
    droplet_id: int = 0
    action: str = ""


# ──────────────────────────────────────────────────────────────────────────
# Spaces (Object Storage)
# ──────────────────────────────────────────────────────────────────────────


class ListSpacesParams(ConnectionIdParams):
    pass


class SpacesBucket(sdl.Entity):
    name: str = ""
    region: str = ""
    created_at: str = ""


class SpacesBucketList(sdl.Entity):
    buckets: list[SpacesBucket] = []


# ──────────────────────────────────────────────────────────────────────────
# Managed Databases
# ──────────────────────────────────────────────────────────────────────────


class ListDatabasesParams(ConnectionIdParams):
    pass


class ManagedDatabase(sdl.Entity):
    id: str = ""
    name: str = ""
    engine: str = ""
    version: str = ""
    status: str = ""
    region: str = ""
    num_nodes: int = 0


class ManagedDatabaseList(sdl.Entity):
    databases: list[ManagedDatabase] = []


# ──────────────────────────────────────────────────────────────────────────
# Kubernetes
# ──────────────────────────────────────────────────────────────────────────


class ListKubernetesParams(ConnectionIdParams):
    pass


class KubernetesCluster(sdl.Entity):
    id: str = ""
    name: str = ""
    version: str = ""
    status: str = ""
    region: str = ""
    node_pool_count: int = 0


class KubernetesClusterList(sdl.Entity):
    clusters: list[KubernetesCluster] = []


# ──────────────────────────────────────────────────────────────────────────
# Load Balancers
# ──────────────────────────────────────────────────────────────────────────


class ListLoadBalancersParams(ConnectionIdParams):
    pass


class LoadBalancer(sdl.Entity):
    id: str = ""
    name: str = ""
    status: str = ""
    ip: str = ""
    forwarding_rules_count: int = 0


class LoadBalancerList(sdl.Entity):
    load_balancers: list[LoadBalancer] = []


# ──────────────────────────────────────────────────────────────────────────
# Monitoring
# ──────────────────────────────────────────────────────────────────────────


class ListMonitoringAlertsParams(ConnectionIdParams):
    pass


class MonitoringAlert(sdl.Entity):
    uuid: str = ""
    type: str = ""
    description: str = ""
    enabled: bool = False


class MonitoringAlertList(sdl.Entity):
    alerts: list[MonitoringAlert] = []


# ──────────────────────────────────────────────────────────────────────────
# Billing
# ──────────────────────────────────────────────────────────────────────────


class GetBillingParams(ConnectionIdParams):
    pass


class BillingBalance(sdl.Entity):
    month_to_date_balance: str = ""
    account_balance: str = ""
    month_to_date_usage: str = ""
    generated_at: str = ""
