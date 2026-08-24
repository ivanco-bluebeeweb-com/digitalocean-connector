"""Panel UI -- connections list/connect form for DigitalOcean Connector.

SIDEBAR CONTENT -- NO CARDS ANYWHERE, per ~/UI_INTERFACE_STANDARD.md's
"left sidebar, no decorated cards" rule (same convention as AWS/Azure/
GCP/OCI Connector's panels.py).

Every section (connections, connect form) is a plain ui.Stack, content
stacked vertically and left-aligned, sections separated by ui.Divider() --
no Card border/background/shadow anywhere in this slot. Disconnect lives
only in the "App settings" screen (panels_settings.py). The one secondary
"App settings" button is always the LAST element at the bottom of the
sidebar.

WHY JUST ONE REQUIRED FIELD (the Personal Access Token) PLUS AN OPTIONAL
COLLAPSED SPACES SECTION, THE SIMPLEST CONNECT FORM OF ALL FIVE
HYPERSCALER CONNECTORS.

DigitalOcean's core API needs only a Bearer token -- Spaces (Object
Storage) is a genuinely separate product with its own S3-compatible
auth, so its two extra fields are visually deprioritized as clearly
optional, not required alongside the token.

Per Vlad's standing rule: every input carries its own label (as a
ui.Text(variant="caption") directly above it -- ui.Input itself has no
`label` prop, only `param_name`/`placeholder`/`value`/`input_type`),
placeholders are contextually specific, and section stacks use
align="stretch" so inputs fill the left sidebar's width. The sidebar
carries NO instructions that duplicate the "How do I set this up?" modal.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
import handlers as h


def _settings_button() -> ui.UINode:
    """The one required secondary entry point into the settings screen --
    always the last element at the bottom of the sidebar."""
    return ui.Button(
        "App settings", variant="secondary", size="sm", full_width=True,
        icon="settings", on_click=ui.Call("__panel__digitalocean_settings"),
    )


def _field(label: str, node: ui.UINode) -> ui.UINode:
    return ui.Stack(direction="v", gap=1, align="stretch", children=[
        ui.Text(label, variant="caption"),
        node,
    ])


def _connection_row(c: dict) -> ui.UINode:
    label = c.get("title") or c.get("email") or "DigitalOcean account"
    return ui.Stack(direction="v", gap=1, align="start", children=[
        ui.Text(label, variant="body"),
        ui.Text(f"Email: {c.get('email', '')}", variant="caption"),
        ui.Button(
            "Open cloud overview", variant="primary", size="sm",
            on_click=ui.Call("get_cloud_overview", {"connection_id": c.get("id")}),
        ),
    ])


def _connections_section(connections: list[dict]) -> ui.UINode:
    if not connections:
        return ui.Text("No DigitalOcean accounts connected yet.", variant="caption")
    children: list[ui.UINode] = []
    for i, c in enumerate(connections):
        if i > 0:
            children.append(ui.Divider())
        children.append(_connection_row(c))
    return ui.Stack(direction="v", gap=2, children=children)


def _connect_section() -> ui.UINode:
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Text("Connect a DigitalOcean account", variant="heading"),
        ui.Form(
            action="connect_digitalocean",
            submit_label="Verify and connect",
            children=[
                _field("Personal Access Token", ui.Input(
                    param_name="token", input_type="password",
                    placeholder="dop_v1_...",
                )),
                _field("Spaces Access Key (optional)", ui.Input(
                    param_name="spaces_access_key",
                    placeholder="Only needed to browse Spaces buckets",
                )),
                _field("Spaces Secret Key (optional)", ui.Input(
                    param_name="spaces_secret_key", input_type="password",
                    placeholder="Only needed to browse Spaces buckets",
                )),
                _field("Spaces region (optional)", ui.Input(
                    param_name="spaces_region", placeholder="e.g. nyc3",
                )),
                _field("Label (optional)", ui.Input(
                    param_name="label", placeholder="e.g. Production account",
                )),
            ],
        ),
    ])


@ext.panel("digitalocean_sidebar", slot="left", title="DigitalOcean")
async def digitalocean_sidebar_panel(ctx, **kwargs) -> object:
    connections = await h._load_connections(ctx)
    content = ui.Stack(direction="v", gap=4, align="stretch", children=[
        _connections_section(connections),
        ui.Divider(),
        _connect_section(),
        ui.Divider(),
        _settings_button(),
    ])
    return content


@ext.panel("digitalocean_center", slot="center", title="DigitalOcean", center_overlay=True)
async def digitalocean_center_panel(ctx, **kwargs) -> object:
    return ui.Stack(direction="v", align="center", justify="center", children=[
        ui.Text("Nothing to show here", variant="body"),
    ])


@ext.panel("digitalocean_connect_help", slot="center", title="How do I set this up?", center_overlay=True)
async def digitalocean_connect_help(ctx, **kwargs) -> object:
    content = ui.Stack(direction="v", gap=3, children=[
        ui.Text("1. Sign in to your DigitalOcean Control Panel and open "
                "API > Tokens."),
        ui.Text("2. Click \"Generate New Token\", give it a name, and "
                "choose the Read-only scope -- this is enough to start "
                "exploring your account safely."),
        ui.Text("3. Copy the token immediately -- DigitalOcean only "
                "shows it once."),
        ui.Text("4. Paste it into the Personal Access Token field."),
        ui.Text("5. If you also use Spaces (Object Storage), create a "
                "separate Spaces key pair under API > Spaces access "
                "keys and paste both values in the optional Spaces "
                "fields."),
    ])
    return content
