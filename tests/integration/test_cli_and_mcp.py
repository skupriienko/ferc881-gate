"""Integration tests for CLI commands and MCP 2026-07-28 stdio JSON-RPC 2.0 server."""

from __future__ import annotations

import io
import json
from pathlib import Path

from conftest import VALID_EFORMS_XBRL, build_valid_aar_payload

from ferc_xbrl_order881_gate.cli import main as cli_main
from ferc_xbrl_order881_gate.mcp_server import MCP_PROTOCOL_VERSION, serve_stdio


def test_cli_end_to_end(tmp_path: Path, capsys: object) -> None:
    xml_path = tmp_path / "form1.xml"
    xml_path.write_text(VALID_EFORMS_XBRL, encoding="utf-8")
    aar_path = tmp_path / "trolie_aar.json"
    aar_path.write_text(json.dumps(build_valid_aar_payload()), encoding="utf-8")

    assert cli_main(["selftest", "--json"]) == 0
    assert cli_main(["version", "--json"]) == 0
    assert cli_main(["rules", "--json"]) == 0
    assert cli_main(["inspect", str(xml_path), "--json"]) == 0
    assert cli_main(["audit", str(xml_path), "--json"]) == 0
    assert cli_main(["validate", str(xml_path), "--json"]) == 0
    assert cli_main(["audit-aar", str(aar_path), "--json"]) == 0

    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert '"ok": true' in captured.out
    assert '"horizon_hours": 240' in captured.out


def test_mcp_stdio_protocol_and_all_tools(tmp_path: Path) -> None:
    xml_path = tmp_path / "form1.xml"
    xml_path.write_text(VALID_EFORMS_XBRL, encoding="utf-8")

    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": MCP_PROTOCOL_VERSION}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "ferc_audit_eforms_xbrl", "arguments": {"xml_text": VALID_EFORMS_XBRL}},
        },
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "ferc_inspect_eforms_xbrl", "arguments": {"xml_path": str(xml_path)}},
        },
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "ferc_audit_order881_aar", "arguments": {"aar_payload": build_valid_aar_payload()}},
        },
        {
            "jsonrpc": "2.0",
            "id": 6,
            "method": "tools/call",
            "params": {
                "name": "ferc_check_temp_curve",
                "arguments": {"points": [{"temp_f": 32.0, "rating_mva": 450.0}, {"temp_f": 95.0, "rating_mva": 370.0}]},
            },
        },
        {
            "jsonrpc": "2.0",
            "id": 7,
            "method": "tools/call",
            "params": {"name": "ferc_list_rules", "arguments": {}},
        },
    ]
    stdin_buf = io.BytesIO(b"".join((json.dumps(r) + "\n").encode("utf-8") for r in requests))
    stdout_buf = io.BytesIO()

    assert serve_stdio(stdin=stdin_buf, stdout=stdout_buf) == 0

    responses = [json.loads(line) for line in stdout_buf.getvalue().decode("utf-8").splitlines() if line.strip()]
    assert len(responses) == 7
    assert responses[0]["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    tools = responses[1]["result"]["tools"]
    assert len(tools) >= 5
    for tool_resp in responses[2:]:
        assert tool_resp["result"]["isError"] is False
