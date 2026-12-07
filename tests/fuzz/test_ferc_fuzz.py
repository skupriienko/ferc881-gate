"""Fuzz tests for FERC XBRL/JSON parsers and MCP 4 MiB stdio guard."""

from __future__ import annotations

import random

from ferc_xbrl_order881_gate import FercEformsValidator, Order881TrolieValidator
from ferc_xbrl_order881_gate.mcp_server import MAX_MESSAGE_BYTES, handle_raw_line


def test_fuzz_xbrl_and_aar_bytes_never_raise() -> None:
    xbrl_val = FercEformsValidator()
    aar_val = Order881TrolieValidator()
    rng = random.Random(881)  # noqa: S311
    for size in (0, 1, 16, 128, 512):
        payload = bytes(rng.randrange(0, 256) for _ in range(size))
        r1 = xbrl_val.validate_xml_bytes(payload)
        r2 = aar_val.validate_json_bytes(payload)
        assert r1.valid is False
        assert r2.valid is False


def test_fuzz_mcp_4mib_guard_and_bad_json() -> None:
    oversized = b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"pad":"' + (b"x" * MAX_MESSAGE_BYTES) + b'"}}\n'
    resp = handle_raw_line(oversized)
    assert resp is not None
    assert b"-32600" in resp

    for bad in (b"{broken\n", b"\xff\xfe\n", b"[1,2]\n", b'{"jsonrpc":"1.0"}\n'):
        out = handle_raw_line(bad)
        assert out is not None
        assert b'"error"' in out
