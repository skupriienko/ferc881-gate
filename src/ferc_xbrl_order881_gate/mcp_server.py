"""MCP 2026-07-28 stdio JSON-RPC 2.0 server for FERC eForms XBRL & Order 881 TROLIE Gate."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, BinaryIO

from .eforms_xbrl import FercEformsValidator
from .models import FERC_RULES
from .order881_trolie import Order881TrolieValidator, validate_temperature_curve

MCP_PROTOCOL_VERSION = "2026-07-28"
MAX_MESSAGE_BYTES = 4 * 1024 * 1024  # 4 MiB stdio frame guard
SERVER_NAME = "ferc-xbrl-order881-gate"
SERVER_VERSION = "1.0.0"

_TOOLS: list[dict[str, Any]] = [
    {
        "name": "ferc_audit_eforms_xbrl",
        "description": "Audit a US FERC eForms XBRL filing (Form 1/2/6/60/714) from xml_text or xml_path.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml_text": {"type": "string", "description": "Raw FERC eForms XBRL XML string."},
                "xml_path": {"type": "string", "description": "Path to FERC eForms XBRL file on disk."},
            },
        },
    },
    {
        "name": "ferc_audit_order881_aar",
        "description": "Audit a FERC Order 881 TROLIE AAR JSON payload (240h horizon, limits, seasonal & temp curve).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "aar_payload": {"type": "object", "description": "TROLIE AAR JSON object."},
                "json_path": {"type": "string", "description": "Path to TROLIE AAR JSON file on disk."},
            },
        },
    },
    {
        "name": "ferc_check_temp_curve",
        "description": "Validate a temperature-to-MVA rating curve for strict non-increasing monotonicity.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "points": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "List of {temp_f, rating_mva} points.",
                }
            },
            "required": ["points"],
        },
    },
    {
        "name": "ferc_inspect_eforms_xbrl",
        "description": "Inspect FERC eForms XBRL filing form type, entity CIDs, contexts, units, and fact count.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "xml_text": {"type": "string"},
                "xml_path": {"type": "string"},
            },
        },
    },
    {
        "name": "ferc_list_rules",
        "description": "List deterministic FERC eForms XBRL and Order 881 TROLIE validation rules.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _jsonrpc_result(req_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _jsonrpc_error(req_id: Any, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def _tool_text_result(payload: Any, *, is_error: bool = False) -> dict[str, Any]:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, indent=2)}],
        "isError": is_error,
    }


def _load_xml_bytes(arguments: dict[str, Any]) -> bytes:
    xml_path = arguments.get("xml_path")
    xml_text = arguments.get("xml_text")
    if isinstance(xml_path, str) and xml_path.strip():
        path = Path(xml_path)
        if not path.is_file():
            raise FileNotFoundError(f"XML file not found: {xml_path}")
        data = path.read_bytes()
    elif isinstance(xml_text, str):
        data = xml_text.encode("utf-8")
    else:
        raise ValueError("Provide either 'xml_path' or 'xml_text'.")
    if len(data) > MAX_MESSAGE_BYTES:
        raise ValueError(f"XML payload exceeds {MAX_MESSAGE_BYTES} byte limit.")
    return data


def _dispatch_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    xbrl_validator = FercEformsValidator()
    aar_validator = Order881TrolieValidator()

    if name == "ferc_audit_eforms_xbrl":
        try:
            payload = _load_xml_bytes(arguments)
        except (FileNotFoundError, ValueError) as exc:
            return _tool_text_result({"error": str(exc)}, is_error=True)
        report = xbrl_validator.validate_xml_bytes(payload)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "ferc_inspect_eforms_xbrl":
        try:
            payload = _load_xml_bytes(arguments)
        except (FileNotFoundError, ValueError) as exc:
            return _tool_text_result({"error": str(exc)}, is_error=True)
        summary = xbrl_validator.inspect_xml_bytes(payload)
        return _tool_text_result(summary, is_error=not bool(summary.get("valid_xbrl", False)))

    if name == "ferc_audit_order881_aar":
        aar_obj = arguments.get("aar_payload")
        json_path = arguments.get("json_path")
        if isinstance(json_path, str) and json_path.strip():
            path = Path(json_path)
            if not path.is_file():
                return _tool_text_result({"error": f"JSON file not found: {json_path}"}, is_error=True)
            report = aar_validator.validate_json_file(path)
        elif isinstance(aar_obj, dict):
            report = aar_validator.validate_aar_payload(aar_obj)
        else:
            return _tool_text_result({"error": "Provide 'aar_payload' (object) or 'json_path' (str)."}, is_error=True)
        return _tool_text_result(report.to_dict(), is_error=not report.valid)

    if name == "ferc_check_temp_curve":
        points = arguments.get("points")
        if not isinstance(points, list):
            return _tool_text_result({"error": "'points' must be an array of {temp_f, rating_mva}."}, is_error=True)
        ok, reason = validate_temperature_curve(points)
        return _tool_text_result({"valid": ok, "reason": reason}, is_error=not ok)

    if name == "ferc_list_rules":
        return _tool_text_result({"rule_count": len(FERC_RULES), "rules": FERC_RULES})

    return _tool_text_result({"error": f"Unknown tool: {name}"}, is_error=True)


def handle_jsonrpc(request: dict[str, Any]) -> dict[str, Any] | None:
    """Process a single MCP JSON-RPC 2.0 request dict and return response dict (or None for notifications)."""
    req_id = request.get("id")
    method = request.get("method")
    if request.get("jsonrpc") != "2.0" or not isinstance(method, str):
        return _jsonrpc_error(req_id, -32600, "Invalid Request: expected jsonrpc='2.0' and string method.")

    params = request.get("params")
    if params is None:
        params_dict: dict[str, Any] = {}
    elif isinstance(params, dict):
        params_dict = params
    else:
        return _jsonrpc_error(req_id, -32602, "Invalid params: expected JSON object.")

    if method == "notifications/initialized" or method.startswith("notifications/"):
        return None

    if method == "initialize":
        return _jsonrpc_result(
            req_id,
            {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        )

    if method == "ping":
        return _jsonrpc_result(req_id, {})

    if method == "tools/list":
        return _jsonrpc_result(req_id, {"tools": _TOOLS})

    if method == "tools/call":
        tool_name = params_dict.get("name")
        arguments = params_dict.get("arguments", {})
        if not isinstance(tool_name, str) or not isinstance(arguments, dict):
            return _jsonrpc_error(req_id, -32602, "Invalid tools/call params: expected 'name' and 'arguments' object.")
        if tool_name not in {t["name"] for t in _TOOLS}:
            return _jsonrpc_error(req_id, -32601, f"Tool not found: {tool_name}")
        return _jsonrpc_result(req_id, _dispatch_tool(tool_name, arguments))

    return _jsonrpc_error(req_id, -32601, f"Method not found: {method}")


def handle_raw_line(raw_line: bytes) -> bytes | None:
    """Process a single raw UTF-8 JSON-RPC line with strict 4 MiB guard."""
    if len(raw_line) > MAX_MESSAGE_BYTES:
        err = _jsonrpc_error(None, -32600, f"Message exceeds maximum allowed size of {MAX_MESSAGE_BYTES} bytes.")
        return (json.dumps(err) + "\n").encode("utf-8")

    stripped = raw_line.strip()
    if not stripped:
        return None

    try:
        parsed = json.loads(stripped.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        err = _jsonrpc_error(None, -32700, f"Parse error: {exc}")
        return (json.dumps(err) + "\n").encode("utf-8")

    if not isinstance(parsed, dict):
        err = _jsonrpc_error(None, -32600, "Invalid Request: expected JSON object.")
        return (json.dumps(err) + "\n").encode("utf-8")

    resp = handle_jsonrpc(parsed)
    if resp is None:
        return None
    return (json.dumps(resp) + "\n").encode("utf-8")


def serve_stdio(stdin: BinaryIO | None = None, stdout: BinaryIO | None = None) -> int:
    """Run the MCP stdio JSON-RPC 2.0 loop until EOF."""
    in_stream = stdin or sys.stdin.buffer
    out_stream = stdout or sys.stdout.buffer

    while True:
        raw_line = in_stream.readline(MAX_MESSAGE_BYTES + 1)
        if not raw_line:
            break
        if len(raw_line) > MAX_MESSAGE_BYTES and not raw_line.endswith(b"\n"):
            while True:
                chunk = in_stream.read(65536)
                if not chunk or b"\n" in chunk:
                    break
        response_bytes = handle_raw_line(raw_line)
        if response_bytes is not None:
            out_stream.write(response_bytes)
            out_stream.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entrypoint for ferc-xbrl-order881-gate-mcp."""
    _ = argv
    return serve_stdio()


if __name__ == "__main__":
    sys.exit(main())
