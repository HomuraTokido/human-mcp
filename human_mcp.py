"""Local Human MCP over stdio. All interaction belongs to the MCP host."""
import argparse
import json
import queue
import sys
import threading
import time
from collections import deque
from itertools import count

TOOL = {
    "name": "request_human_action",
    "description": (
        "Before using Computer Use, including the first screenshot, check whether one quick "
        "human action (e.g. clicking a button) would save time or tokens. If so, ask once "
        "in Codex with this tool FIRST. Prefer a cheap direct CLI or API action when available. "
        "Also use this tool for steps only a human can perform. Ask for one concrete action. "
        "If the user is busy, defer non-blocking requests. Keep requests in Codex unless the "
        "user explicitly asks for an external alert, even when blocked. "
        "On rejected or timeout, the user declined to help. Do not ask again. Continue the "
        "authorized task yourself, using Computer Use if needed. If only the human can proceed, "
        "finish independent work and report the blocker. Never bypass a required approval. "
        "On accepted, verify completion independently before proceeding."
    ),
    "inputSchema": {
        "type": "object", "required": ["message"], "additionalProperties": False,
        "properties": {
            "message": {"type": "string", "minLength": 1, "description": "Plain text. Ask for one action."},
            "timeout_seconds": {"type": "integer", "minimum": 1, "maximum": 2147483647,
                                "default": 60, "description": "Seconds from sending the native request."},
        },
    },
}


def send(**packet):
    data = json.dumps(dict(jsonrpc="2.0", **packet), ensure_ascii=False, separators=(",", ":"))
    sys.stdout.buffer.write(data.encode("utf-8", "backslashreplace") + b"\n")
    sys.stdout.buffer.flush()


def result(rid, text, error=False):
    send(id=rid, result={"content": [{"type": "text", "text": text}], "isError": error})


def fail(rid, code, message):
    send(id=rid, error={"code": code, "message": message})


def read_lines(events):
    # Keep all state and stdout on the main thread, including timeout races.
    try:
        for line in sys.stdin.buffer:
            events.put(line)
    finally:
        events.put(None)


def serve():
    events = queue.Queue()
    threading.Thread(target=read_lines, args=(events,), daemon=True).start()
    waiting = deque()
    ids = count(1)
    active = None
    supported = False
    while True:
        if active is None and waiting:
            rid, message, seconds = waiting.popleft()
            eid = "human-" + str(next(ids))
            active = rid, eid, time.monotonic() + seconds
            send(id=eid, method="elicitation/create", params={
                "mode": "form", "message": message,
                "requestedSchema": {"type": "object", "properties": {}},
            })
        delay = None if active is None else active[2] - time.monotonic()
        if active and delay <= 0:
            send(method="notifications/cancelled", params={"requestId": active[1], "reason": "timeout"})
            result(active[0], "timeout")
            active = None
            continue
        try:
            line = events.get(timeout=delay)
        except queue.Empty:
            continue
        if line is None:
            return
        try:
            msg = json.loads(line)
        except (ValueError, RecursionError):
            fail(None, -32700, "Parse error")
            continue
        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            fail(None, -32600, "Invalid request")
            continue
        i = msg.get("id")
        method = msg.get("method")
        p = msg.get("params", {})
        if method is None:
            # Ignore late replies, including those from a previous timed-out request.
            if active and i == active[1]:
                reply = msg.get("result")
                action = reply.get("action") if isinstance(reply, dict) else None
                if action in ("accept", "decline", "cancel"):
                    result(active[0], "accepted" if action == "accept" else "rejected")
                else:
                    result(active[0], "Native elicitation failed. Do not retry externally.", True)
                active = None
            continue
        if not isinstance(p, dict):
            if i is not None:
                fail(i, -32602, "Invalid params")
            continue
        if i is None:
            if method == "notifications/cancelled":
                target = p.get("requestId")
                if active and target == active[0]:
                    send(method="notifications/cancelled", params={"requestId": active[1]})
                    active = None
                else:
                    waiting = deque(item for item in waiting if item[0] != target)
            continue
        if method == "initialize":
            caps = p.get("capabilities")
            elicit = caps.get("elicitation") if isinstance(caps, dict) else None
            supported = isinstance(elicit, dict) and (not elicit or "form" in elicit)
            version = p.get("protocolVersion")
            if version not in ("2025-06-18", "2025-11-25"):
                version = "2025-11-25"
            send(id=i, result={"protocolVersion": version, "capabilities": {"tools": {}},
                               "serverInfo": {"name": "human-mcp", "version": "1.0.0"}})
        elif method == "ping":
            send(id=i, result={})
        elif method == "tools/list":
            send(id=i, result={"tools": [TOOL]})
        elif method == "tools/call":
            a = p.get("arguments")
            if p.get("name") != TOOL["name"]:
                fail(i, -32602, "Unknown tool")
            elif not isinstance(a, dict) or a.keys() - {"message", "timeout_seconds"} or not (
                isinstance(a.get("message"), str) and a["message"].strip()
                and type(a.get("timeout_seconds", 60)) is int
                and 1 <= a.get("timeout_seconds", 60) <= 2147483647
            ):
                result(i, "Expected nonblank message and optional positive 32-bit integer timeout_seconds.", True)
            elif not supported:
                result(i, "Client lacks native MCP form elicitation. Do not open a desktop popup.", True)
            elif (active and active[0] == i) or any(item[0] == i for item in waiting):
                fail(i, -32600, "Duplicate request id")
            else:
                waiting.append((i, a["message"], a.get("timeout_seconds", 60)))
        else:
            fail(i, -32601, "Method not found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--stdio", action="store_true", help="start the MCP server")
    if parser.parse_args().stdio:
        try:
            serve()
        except BrokenPipeError:
            pass
    else:
        parser.print_help()
