import asyncio
import json
import subprocess
import sys

from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from nj_court_deadlines import DeadlineRequest, calculate_deadline, get_capabilities
from nj_court_deadlines.rest import app


def test_cli_and_rest_match_engine():
    expected = calculate_deadline(DeadlineRequest("appeal", "2026-12-01", "Superior Court"))
    output = subprocess.check_output([sys.executable, "-m", "nj_court_deadlines.cli", "calculate",
                                      "--type", "appeal", "--anchor-date", "2026-12-01",
                                      "--court", "Superior Court"], text=True)
    assert json.loads(output) == expected
    client = TestClient(app)
    response = client.post("/v1/deadlines", json={"deadline_type": "appeal", "anchor_date": "2026-12-01",
                                                   "court": "Superior Court"})
    assert response.status_code == 200
    assert response.json() == expected
    assert client.get("/openapi.json").status_code == 200
    assert client.post("/v1/deadlines", json={}).status_code == 422


def test_rest_health_and_capabilities_are_explicit():
    client = TestClient(app)
    health = client.get("/healthz")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "calculation_status": "unsupported"}
    capabilities = client.get("/v1/capabilities")
    assert capabilities.status_code == 200
    assert capabilities.json() == get_capabilities()
    assert capabilities.json()["calculation_policy"] == "fail_closed"


def test_real_mcp_stdio_call():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "nj_court_deadlines.mcp_server"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert len(tools.tools) == 8
                names = {tool.name for tool in tools.tools}
                assert "get_capabilities" in names
                result = await session.call_tool("calculate_deadline", {
                    "deadline_type": "appeal", "anchor_date": "2026-12-01", "court": "Superior Court"})
                assert not result.isError
                assert result.structuredContent == calculate_deadline(
                    DeadlineRequest("appeal", "2026-12-01", "Superior Court"))
                capabilities = await session.call_tool("get_capabilities", {})
                assert not capabilities.isError
                assert capabilities.structuredContent == get_capabilities()
    asyncio.run(run())
