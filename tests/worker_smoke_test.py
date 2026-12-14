"""Live smoke test for the deployed Brain-X Agent Alpha Worker.

Only public readiness and unauthenticated access controls are checked here.
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE_URL = os.environ.get(
    "BRAINX_BASE_URL",
    "https://brain-x-ai.gamerax-brainx-ai.workers.dev",
).rstrip("/")


def request(path, method="GET", payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Accept": "application/json", "User-Agent": "BrainX-Agent-SmokeTest/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return error.code, parsed


def main():
    # A Worker deployment can race this workflow after a push. Wait briefly for
    # the health endpoint to report the newly deployed tool set.
    expected_agent_tools = {"memory_save", "memory_list", "memory_delete", "task_plan", "file_analyze"}
    health = None
    for attempt in range(15):
        status, candidate = request("/api/health")
        available = set(candidate.get("tools", [])) if isinstance(candidate, dict) else set()
        if status == 200 and expected_agent_tools.issubset(available):
            health = candidate
            break
        time.sleep(2)
    assert health is not None, f"Agent Alpha tool set did not appear after deployment; last response: {candidate}"
    assert health.get("ok") is True
    assert health.get("agentRuntimeReady") is True
    assert health.get("agentToolsReady") is True
    assert health.get("textModelReady") is False, "Do not report an untrained model as ready."
    assert health.get("thirdPartyModelApis") is False
    print("PASS: health reports Agent Alpha tools online and base model not trained.")

    status, catalog = request("/api/agent/tools")
    assert status == 200, f"Tool catalog returned HTTP {status}: {catalog}"
    names = {item.get("name") for item in catalog.get("tools", [])}
    expected = {"calculator", "unit_convert", "clock", "wikipedia_search", "text_analyze", "memory_save", "memory_list", "memory_delete", "task_plan"}
    assert expected.issubset(names), f"Missing tools: {expected - names}"
    print("PASS: all five expected tools are listed.")

    status, response = request("/api/agent/run", "POST", {"task": "Calculate 2 + 2"})
    assert status == 401, f"Unauthenticated agent run should return 401, got {status}: {response}"
    print("PASS: agent execution requires Supabase authentication.")

    status, response = request("/api/chat", "POST", {"messages": [{"role": "user", "content": "hi"}]})
    assert status == 401, f"Unauthenticated chat should return 401, got {status}: {response}"
    print("PASS: chat endpoint requires Supabase authentication.")

    status, response = request("/api/agent/memories")
    assert status == 401, f"Unauthenticated memory list should return 401, got {status}: {response}"
    print("PASS: private memory endpoint requires Supabase authentication.")

    status, response = request("/api/agent/plan", "POST", {"steps": ["Calculate 2 + 2", "Convert 1 km to m"]})
    assert status == 401, f"Unauthenticated plan should return 401, got {status}: {response}"
    print("PASS: multi-step plan endpoint requires Supabase authentication.")

    status, response = request(
        "/api/agent/files/analyze",
        "POST",
        {"filename": "sample.txt", "content": "hello"}
    )
    assert status == 401, f"Unauthenticated file analysis should return 401, got {status}: {response}"
    print("PASS: file analysis endpoint requires Supabase authentication.")


if __name__ == "__main__":
    main()
