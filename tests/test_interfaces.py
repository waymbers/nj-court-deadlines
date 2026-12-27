import asyncio
import json
import subprocess
import sys

from fastapi.testclient import TestClient
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from nj_court_deadlines import DeadlineRequest, calculate_deadline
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


def test_real_mcp_stdio_call():
    async def run():
        params = StdioServerParameters(command=sys.executable, args=["-m", "nj_court_deadlines.mcp_server"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                assert len(tools.tools) == 8
                evidence = await session.call_tool("get_deadline_evidence", {"topic": "opra_denial"})
                assert not evidence.isError
                assert evidence.structuredContent["status"] == "needs_review"
                assert evidence.structuredContent["due_date"] is None
                result = await session.call_tool("calculate_deadline", {
                    "deadline_type": "appeal", "anchor_date": "2026-12-01", "court": "Superior Court"})
                assert not result.isError
                assert result.structuredContent == calculate_deadline(
                    DeadlineRequest("appeal", "2026-12-01", "Superior Court"))
    asyncio.run(run())
