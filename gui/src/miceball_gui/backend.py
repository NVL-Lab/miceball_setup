"""Browser connection binding; all framework work remains behind external NATS."""

import argparse
import asyncio
import json
import math
import re
import socket
import sqlite3
from dataclasses import replace
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from aiohttp import web, WSMsgType
from lab_sync_acquisition import (ExternalControllerRequest, ExternalSessionLaunchRequest,
    NatsCommunicationBoundary, NatsExternalSessionLaunchClient)
from lab_sync_acquisition.communication import SERVICE_RECOVERY_COMMAND_TYPES
from .catalog_store import CatalogStore, CatalogConflict
from .protocol_progression import protocol_progression, prepare_protocol_action

READS = {"estimate_experiment_storage", "read_controller_state", "read_operation_outcome", "read_session_configuration", "get_node_inventory", "read_service_status", "read_synchronization_status", "list_artifact_destinations", "read_storage_sessions", "read_storage_session"}
READS.add("read_application_progression")
READS.add("browse_scientific_inputs")
OPERATIONS = READS | {"register_native_artifact", "delete_original_artifacts", "submit_application_progression", "update_device_configuration", "take_browser_control", "view_only", "launch_session", "start_launched_session",
    "start_launched_experiment", "stop_launched_experiment", "reconcile_launched_experiment_expiry",
    "normal_stop_session", "release_session", "kill_session", "stop_service", "kill_service", "cancel_service", "shutdown_framework",
    "register_artifact_destination", "update_artifact_destination", "collect_saved_session_artifacts_remote"} | SERVICE_RECOVERY_COMMAND_TYPES


def _storage_browser_result(result):
    """Keep owner-only filesystem identities out of read-only browser diagnostics."""
    storage_operations = {"read_storage_sessions", "read_storage_session", "delete_original_artifacts",
                          "collect_saved_session_artifacts_remote"}
    def project(value):
        if isinstance(value, dict):
            deletion_file = {"artifact_manifest", "original_path", "status", "error", "file_identity"} <= value.keys()
            return {key: project(item) for key, item in value.items()
                    if not (deletion_file and key == "file_identity")}
        if isinstance(value, list):
            return [project(item) for item in value]
        return value
    if result.get("operation") in storage_operations:
        return project(result)
    if result.get("operation") == "read_operation_outcome":
        details = result.get("outcome", {}).get("details", {})
        if isinstance(details.get("result"), dict):
            details["result"] = _storage_browser_result(details["result"])
    return result


class _ConnectedShell(HTMLParser):
    """Retain shared presenters and mark their single connected execution mode."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "html":
            values["data-runtime"] = "connected"
            self.parts.append("<html " + " ".join(f'{k}="{escape(v or "", quote=True)}"' for k, v in values.items()) + ">")
        else:
            self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        if tag == "body":
            self.parts.append('<script type="module" src="connected.js"></script>')
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_decl(self, decl):
        self.parts.append(f"<!{decl}>")

    def handle_entityref(self, name):
        self.handle_data(f"&{name};")

    def handle_charref(self, name):
        self.handle_data(f"&#{name};")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")


def create_gui_app(*, servers, controller_id, client_id, origin, timeout_s, catalog_path=None, max_request_bytes=1048576, **nats_auth):
    """Serve the existing shell and connection-bound commands via one NATS client."""
    if (not servers or not controller_id or not client_id or type(timeout_s) not in (float, int)
            or not math.isfinite(timeout_s) or timeout_s <= 0
            or type(max_request_bytes) is not int or max_request_bytes <= 0):
        raise ValueError("Explicit connection identities and positive bounds are required")
    url = urlsplit(origin)
    if url.scheme not in {"http", "https"} or not url.netloc or url.path or url.query or url.fragment:
        raise ValueError("An exact public HTTP(S) origin without path is required")
    boundary = NatsCommunicationBoundary("client", client_id, tuple(servers), **nats_auth)
    client = NatsExternalSessionLaunchClient(boundary)
    sockets = set()
    browser_contexts = {}
    connection = None
    change_subscription = None
    progression_lock = asyncio.Lock()

    async def transport_restored():
        for socket in tuple(sockets):
            if not socket.closed:
                try:
                    await socket.send_json({"type": "transport_reconnected"})
                except (ConnectionError, RuntimeError):
                    pass
    boundary._connection_restored = transport_restored

    async def controller_change(message):
        try:
            notice = json.loads(message.data)
            if (not isinstance(notice, dict) or notice.get("controller_id") != controller_id or notice.get("kind") not in {"state", "control", "operation", "warning"}
                    or not isinstance(notice.get("instance_id"), str) or not notice["instance_id"]
                    or type(notice.get("generation")) is not int or notice["generation"] < 0
                    or (notice.get("holder") is not None and (
                        not isinstance(notice["holder"], list) or len(notice["holder"]) != 2
                        or any(not isinstance(value, str) for value in notice["holder"])) )):
                return
            for socket, context in tuple(browser_contexts.items()):
                if socket.closed:
                    continue
                control = {"instance_id": notice["instance_id"], "generation": notice["generation"],
                    "browser_id": context["browser_id"], "controlling": notice.get("holder") == [client_id, context["browser_id"]],
                    "holder": notice.get("holder")}
                if context["instance_id"] == notice["instance_id"]:
                    context["generation"] = max(context["generation"], notice["generation"])
                await socket.send_json({"type": "controller_change", "notice": {
                    key: notice[key] for key in ("controller_id", "instance_id", "session_id", "kind", "request_id", "operation") if key in notice},
                    "control": control})
        except (ValueError, TypeError, KeyError, ConnectionError, RuntimeError):
            # A transient presentation notice cannot alter authoritative outcomes.
            return
    # Legacy programmatic callers can serve without catalogs; the operator CLI
    # requires an explicit durable location. Never fall back to browser persistence.
    catalog = CatalogStore(catalog_path) if catalog_path is not None else None

    async def transport():
        nonlocal connection, change_subscription
        if not boundary.connected and (connection is None or (connection.done() and (connection.cancelled() or connection.exception() is not None))):
            connection = asyncio.create_task(boundary.connect())
            connection.add_done_callback(lambda task: task.exception() if not task.cancelled() else None)
        if not boundary.connected:
            done, _ = await asyncio.wait([connection], timeout=timeout_s)
            if not done:
                raise ConnectionError("NATS initial connection remains unconfirmed")
            await asyncio.shield(connection)
        if change_subscription is None or (change_subscription.done() and (
                change_subscription.cancelled() or change_subscription.exception() is not None)):
            async def subscribe_changes():
                subscription = await boundary._require_client().subscribe(
                    f"controller_updates.{controller_id}.{client_id}", cb=controller_change)
                try:
                    await boundary.flush()
                except BaseException:
                    await subscription.unsubscribe()
                    raise
                return subscription
            change_subscription = asyncio.create_task(subscribe_changes())
        await asyncio.shield(change_subscription)

    @web.middleware
    async def same_origin(request, handler):
        if request.host != url.netloc:
            raise web.HTTPForbidden(text="Unexpected Host")
        if (request.path == "/ws" or request.method not in {"GET", "HEAD", "OPTIONS"}) and request.headers.get("Origin") != origin:
            raise web.HTTPForbidden(text="Same-origin browser connection required")
        response = await handler(request)
        if request.path != "/ws":
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Content-Security-Policy"] = "frame-ancestors 'none'; base-uri 'self'; object-src 'none'"
        return response

    app = web.Application(middlewares=[same_origin], client_max_size=max_request_bytes)

    async def startup(app):
        # Serving the page does not require a live broker; requests verify transport.
        return None

    async def cleanup(app):
        if change_subscription is not None:
            subscription = await asyncio.gather(change_subscription, return_exceptions=True)
            if not isinstance(subscription[0], BaseException):
                await subscription[0].unsubscribe()
        for socket in tuple(sockets):
            await socket.close(code=1001, message=b"Backend shutting down")
        if connection is not None and not connection.done():
            connection.cancel()
            await asyncio.gather(connection, return_exceptions=True)
        await boundary.close()

    async def connect(request):
        socket = web.WebSocketResponse(max_msg_size=max_request_bytes, heartbeat=20)
        await socket.prepare(request)
        sockets.add(socket)
        browser_id = uuid4().hex
        context = {"browser_id": browser_id, "instance_id": None, "generation": 0}
        browser_contexts[socket] = context
        await socket.send_json({"type": "connected", "browser_id": browser_id})

        async def submit(operation, parameters, session_id, identifier, *, prepared=False):
            if operation == "start_launched_experiment":
                name = parameters.get("experiment_id")
                if (not isinstance(name, str) or not name.strip() or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
                        or name.endswith((".", " "))
                        or re.fullmatch(r'(?:\.{1,2}|CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?', name, re.IGNORECASE)):
                    raise ValueError("Experiment name must be a safe single filename component")
            if operation == "launch_session" and catalog is None:
                raise ValueError("Persistent synchronization settings are not configured")
            await transport()
            if operation in {"start_launched_experiment", "submit_application_progression"} and not prepared:
                async with progression_lock:
                    state_result = await submit("read_controller_state", {}, None, uuid4().hex)
                    if state_result.status != "succeeded":
                        raise RuntimeError("Current Protocol state is unconfirmed")
                    snapshot = state_result.outcome["details"]
                    if snapshot["status"]["session_id"] != session_id or snapshot.get("configuration") is None:
                        raise ValueError("Protocol action belongs to another Session")
                    if snapshot["configuration"].get("protocol_reference") is not None:
                        if (snapshot["status"]["session_state"] != "running"
                                or snapshot["status"].get("active_experiment_id") is not None
                                or any(item["session_id"] == session_id and item["operation"] in {
                                    "start_launched_experiment", "stop_launched_experiment", "submit_application_progression"}
                                    for item in snapshot.get("pending_operations", []))):
                            raise ValueError("Protocol progression requires confirmed completion of the current operation")
                        retained = await submit("read_application_progression",
                            {} if operation == "start_launched_experiment" else {"decision": parameters["decision"]}, session_id, uuid4().hex)
                        if retained.status == "rejected":
                            raise ValueError(retained.error or "Application progression lookup rejected")
                        if retained.status != "succeeded":
                            raise RuntimeError(retained.error or "Current Protocol progression is unconfirmed")
                        if not retained.outcome["details"].get("previously_accepted", False):
                            parameters = prepare_protocol_action(snapshot, retained.outcome["details"]["decisions"],
                                                                 operation, parameters)
                    return await submit(operation, parameters, session_id, identifier, prepared=True)
            envelope = dict(controller_id=controller_id, client_id=client_id, request_id=identifier,
                            browser_context=dict(context))
            if operation == "launch_session":
                parameters = {**parameters, "config_parameters": {**parameters["config_parameters"],
                    "synchronization_configuration": catalog.read()["synchronization_configuration"]}}
                model = ExternalSessionLaunchRequest(**envelope, **parameters)
                return await client.request_launch(model, timeout_s=timeout_s)
            model = ExternalControllerRequest(**envelope, operation=operation, session_id=session_id,
                                              parameters=parameters)
            result = await client.request_operation(model, timeout_s=timeout_s)
            # Repeating read-only requests can never dispatch a lifecycle command.
            deadline = asyncio.get_running_loop().time() + timeout_s
            while operation in READS and result.status == "pending" and asyncio.get_running_loop().time() < deadline:
                await asyncio.sleep(.05)
                result = await client.request_operation(model, timeout_s=timeout_s)
            if operation == "read_controller_state" and result.status == "succeeded":
                state = result.outcome["details"]
                if state["browser_control_required"] is not True:
                    raise ValueError("Controller must configure browser_control_required=true for this GUI client")
                if context["instance_id"] != state["instance_id"] or state["control"]["generation"] >= context["generation"]:
                    context.update(instance_id=state["instance_id"], generation=state["control"]["generation"])
            if operation == "read_application_progression" and result.status == "succeeded":
                snapshot = await submit("read_controller_state", {}, None, uuid4().hex)
                if snapshot.status != "succeeded" or snapshot.outcome["details"]["status"]["session_id"] != session_id:
                    raise RuntimeError("Protocol projection context is unconfirmed")
                details = result.outcome["details"]
                result = replace(result, outcome={**result.outcome, "details": {**details,
                    "steps": protocol_progression(snapshot.outcome["details"], details["decisions"])}})
            return result

        try:
            async for message in socket:
                if message.type != WSMsgType.TEXT:
                    continue
                identifier = None
                try:
                    data = json.loads(message.data)
                    if (isinstance(data, dict) and isinstance(data.get("id"), str)
                            and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", data["id"])):
                        identifier = data["id"]
                    if (not isinstance(data, dict) or set(data) != {"id", "operation", "session_id", "parameters"}
                            or not isinstance(data["id"], str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", data["id"])
                            or data["operation"] not in OPERATIONS or not isinstance(data["parameters"], dict)):
                        raise ValueError("Invalid bounded browser request")
                    if data["operation"] == "launch_session" and set(data["parameters"]) != {
                            "selections", "config_parameters", "scientific_outputs"}:
                        raise ValueError("Launch accepts only framework selections/configuration/outputs")
                    # Browser identity and routing identity are never taken from JSON.
                    result = await submit(data["operation"], data["parameters"], data["session_id"],
                                          browser_id + "-" + identifier)
                    if socket.closed:
                        break
                    await socket.send_json({"type": "result", "id": identifier, "instance_id": context["instance_id"],
                                            "result": _storage_browser_result(result.to_dict())})
                except (ValueError, TypeError, KeyError) as error:
                    await socket.send_json({"type": "result", "id": identifier, "status": "rejected", "error": str(error)})
                except (ConnectionError, RuntimeError, OSError) as error:
                    if socket.closed:
                        break
                    await socket.send_json({"type": "result", "id": identifier, "status": "uncertain", "error": str(error)})
        finally:
            sockets.discard(socket)
            browser_contexts.pop(socket, None)
        return socket

    static = Path(__file__).with_name("static")

    async def index(request):
        # Presenters select fixture execution or connected bindings from this marker.
        text = (static / "index.html").read_text(encoding="utf-8")
        shell = _ConnectedShell()
        shell.feed(text)
        shell.close()
        return web.Response(text="".join(shell.parts), content_type="text/html")

    async def read_catalog(request):
        if catalog is None:
            return web.json_response({"error": "Durable catalog is not configured"}, status=503)
        try:
            return web.json_response(catalog.read())
        except (ValueError, TypeError, sqlite3.Error, OSError):
            return web.json_response({"error": "Catalog cannot be read; retained data was not replaced"}, status=503)

    async def write_catalog(request):
        if catalog is None:
            return web.json_response({"error": "Durable catalog is not configured"}, status=503)
        try:
            data = await request.json()
            if isinstance(data, dict) and set(data) == {"synchronization_configuration", "expected_revision", "administrator_id", "authorized"}:
                return web.json_response(catalog.put_synchronization(data["synchronization_configuration"],
                    expected_revision=data["expected_revision"], administrator_id=data["administrator_id"], authorized=data["authorized"]))
            if isinstance(data, dict) and set(data) == {"collection", "identity", "expected_revision", "actor", "administrator", "authorized"}:
                return web.json_response(catalog.remove(data["collection"], data["identity"],
                    expected_revision=data["expected_revision"], actor=data["actor"],
                    administrator=data["administrator"], authorized=data["authorized"]))
            if not isinstance(data, dict) or set(data) != {"collection", "record", "expected_revision", "actor"}:
                raise ValueError("Invalid bounded catalog mutation")
            return web.json_response(catalog.put(data["collection"], data["record"],
                expected_revision=data["expected_revision"], actor=data["actor"]))
        except CatalogConflict as error:
            return web.json_response({"error": str(error)}, status=409)
        except (ValueError, TypeError, KeyError) as error:
            return web.json_response({"error": str(error)}, status=400)
        except (sqlite3.Error, OSError):
            return web.json_response({"error": "Catalog save could not be confirmed. Your draft is retained; reload before retrying."}, status=503)

    async def backend_info(request):
        available = False
        if catalog is not None:
            try:
                catalog.read()
                available = True
            except (ValueError, sqlite3.Error, OSError):
                pass
        return web.json_response({"name": "GUI backend", "host": socket.gethostname(), "origin": origin,
            "controller_id": controller_id, "client_id": client_id, "status": "Responding",
            "catalog_path": str(catalog.path) if catalog else None, "catalog_available": available})

    app.on_startup.append(startup)
    app.on_cleanup.append(cleanup)
    app.router.add_get("/", index)
    app.router.add_get("/index.html", index)
    app.router.add_get("/ws", connect)
    app.router.add_get("/api/catalog", read_catalog)
    app.router.add_post("/api/catalog", write_catalog)
    app.router.add_get("/api/backend", backend_info)
    app.router.add_static("/", static, show_index=False, follow_symlinks=False)
    return app


def main():
    """Start only the separately packaged web client, never framework services."""
    parser = argparse.ArgumentParser()
    connection = parser.add_mutually_exclusive_group(required=True)
    connection.add_argument("--server", action="append")
    connection.add_argument("--deployment-config")
    parser.add_argument("--controller", required=True)
    parser.add_argument("--client", required=True)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--timeout", type=float, required=True)
    parser.add_argument("--catalog-path", required=True, help="Durable SQLite catalog outside the installed package")
    args = parser.parse_args()
    settings = {"servers": args.server}
    if args.deployment_config:
        from lab_sync_acquisition.nats_configuration import load_nats_configuration
        try:
            settings = load_nats_configuration(args.deployment_config)
        except ValueError:
            parser.error("Invalid NATS connection configuration")
    web.run_app(create_gui_app(**settings, controller_id=args.controller, client_id=args.client,
        origin=args.origin, timeout_s=args.timeout, catalog_path=args.catalog_path), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
