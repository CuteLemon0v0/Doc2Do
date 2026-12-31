"""Evaluate at most five built-in synthetic guides through a running local Doc2Do API."""

import argparse
import json
from pathlib import Path
from typing import Any

import httpx

from app.schemas.workflow import NodeType, WorkflowDefinition

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "markdown_eval"


def evaluate_sample(api: httpx.Client, workspace: str, name: str) -> dict[str, Any]:
    source = (FIXTURES / name).read_text(encoding="utf-8")
    response = api.post(f"{workspace}/documents", files={"file": (name, source)})
    response.raise_for_status()
    document = response.json()
    blocks = {block["id"]: block for block in document["blocks"]}
    response = api.post(
        f"{workspace}/workflows/preview",
        json={"document_id": document["document_id"], "block_ids": list(blocks)},
    )
    response.raise_for_status()
    final_event = None
    with api.stream(
        "POST",
        f"{workspace}/workflows/generate",
        json={"preview_id": response.json()["preview_id"]},
    ) as stream:
        stream.raise_for_status()
        for line in stream.iter_lines():
            if line.startswith("event: "):
                final_event = line.removeprefix("event: ")
            elif line.startswith("data: ") and final_event in {"result", "error"}:
                payload = json.loads(line.removeprefix("data: "))
                break
        else:
            return {"error": "missing_terminal_event"}
    if final_event == "error":
        return {"error": payload["error"]["code"]}

    graph = WorkflowDefinition.model_validate(payload["workflow"])
    steps = [node for node in graph.nodes if node.type not in {NodeType.START, NodeType.END}]
    lines = source.split("\n")
    valid_citations = 0
    citations = 0
    uncited_steps = 0
    for step in steps:
        valid = 0
        for evidence in step.evidence:
            for block_id in evidence.block_ids:
                citations += 1
                block = blocks.get(block_id)
                if (
                    evidence.document_id != document["document_id"]
                    or not block
                    or not evidence.quote
                ):
                    continue
                start = block["location"]["start_line"]
                end = block["location"]["end_line"]
                original = "\n".join(lines[start - 1 : end])
                if block["text"] == original and evidence.quote in original:
                    valid += 1
        valid_citations += valid
        uncited_steps += valid == 0
    return {
        "workflow_id": payload["workflow_id"],
        "steps": len(steps),
        "citations": citations,
        "valid_citations": valid_citations,
        "steps_without_exact_citation": uncited_steps,
        "condition_edges": sum(edge.condition is not None for edge in graph.edges),
        "workflow": graph.model_dump(mode="json"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default="http://127.0.0.1:8000/api", help="Loopback API base URL")
    args = parser.parse_args()
    url = httpx.URL(args.api.rstrip("/"))
    if (
        url.scheme != "http"
        or url.host not in {"127.0.0.1", "localhost", "::1"}
        or url.userinfo or url.query or url.fragment
    ):
        parser.error("--api must be an HTTP loopback URL without credentials")
    expected = json.loads((FIXTURES / "expected.json").read_text(encoding="utf-8"))
    with httpx.Client(base_url=url, timeout=180, trust_env=False) as api:
        try:
            model = api.get("/model")
            model.raise_for_status()
            if not model.json()["configured"]:
                print(json.dumps({
                    "blocked": "Configure LLM_BASE_URL, LLM_MODEL and any required key."
                }))
                return 2
            connection = api.post("/model/test")
            if not connection.is_success:
                print(json.dumps({"connection_error": connection.json()["error"]["code"]}))
                return 1
            workspace = api.post("/workspaces", json={"name": "Markdown evaluation (synthetic)"})
            workspace.raise_for_status()
        except httpx.HTTPStatusError as exc:
            print(json.dumps({"error": f"local_api_http_{exc.response.status_code}"}))
            return 1
        except httpx.RequestError:
            print(json.dumps({"blocked": "The local Doc2Do API could not be reached."}))
            return 2
        path = f"/workspaces/{workspace.json()['id']}"
        results = {}
        for name in expected:
            try:
                results[name] = evaluate_sample(api, path, name)
            except httpx.HTTPStatusError as exc:
                results[name] = {"error": f"local_api_http_{exc.response.status_code}"}
            except httpx.RequestError:
                results[name] = {"error": "local_api_unreachable_or_timed_out"}
    successful = sum("error" not in result for result in results.values())
    print(json.dumps({
        "model": model.json()["model"],
        "workspace_id": workspace.json()["id"],
        "valid_workflows": successful,
        "attempted_samples": len(results),
        "samples": results,
    }, ensure_ascii=True, indent=2))
    return 0 if successful == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
