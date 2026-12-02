"""Run the evaluation questions and test scenarios against the running backend.

Usage (from the project root, with the backend running and the documents indexed):

    backend/.venv/bin/python evaluation/run_evaluation.py
    backend/.venv/bin/python evaluation/run_evaluation.py --modes standard_rag version_aware_rag
    backend/.venv/bin/python evaluation/run_evaluation.py --resume evaluation/results/run-....json

Results are saved after every answer, so an interrupted run can be resumed without asking the
same questions again. Only the question, mode and revision are sent to POST /api/chat. The expected answers in
questions.json are never sent; they are for grading the saved results by hand. Requests run one
at a time, like the frontend's Compare all modes, because the backend serializes inference.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import httpx

API_URL = "http://127.0.0.1:8000"
MODES = ["without_rag", "standard_rag", "version_aware_rag"]
EVALUATION_DIR = Path(__file__).resolve().parent


def ask(client: httpx.Client, question: str, mode: str, revision: int) -> dict:
    response = client.post(
        "/api/chat", json={"question": question, "mode": mode, "revision": revision}
    )
    body = response.json()
    if not body["success"]:
        return {"error": body["message"], "status_code": response.status_code}
    data = body["data"]
    return {
        "answer": data["answer"],
        "selected_revision": data["selected_revision"]["label"],
        "citations": [
            {
                "source_id": citation["source_id"],
                "chunk_id": citation["chunk_id"],
                "section_label": citation["section_label"],
                "documents": sorted({passage["filename"] for passage in citation["provenance"]}),
            }
            for citation in data["citations"]
        ],
        "invalid_citations": data["invalid_citations"],
        "support_status": data["support_status"],
        "retrieved_chunks": [
            {
                "rank": chunk["rank"],
                "chunk_id": chunk["chunk_id"],
                "section_label": chunk["section_label"],
                "cosine_similarity": round(chunk["cosine_similarity"], 3),
                "included_in_prompt": chunk["included_in_prompt"],
            }
            for chunk in data["retrieved_chunks"]
        ],
        "version_warnings": (data["version_resolution"] or {}).get("warnings", []),
        "prompt_tokens": data["prompt_tokens"],
        "output_tokens": data["output_tokens"],
        "retrieval_time_ms": data["retrieval_time_ms"],
        "generation_time_ms": data["generation_time_ms"],
        "total_response_time_ms": data["total_response_time_ms"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", choices=MODES, default=MODES)
    parser.add_argument("--resume", type=Path, help="results file of an interrupted run")
    args = parser.parse_args()

    dataset = json.loads((EVALUATION_DIR / "questions.json").read_text(encoding="utf-8"))
    if args.resume:
        path = args.resume
        output = json.loads(path.read_text(encoding="utf-8"))
    else:
        started = datetime.now()
        path = EVALUATION_DIR / "results" / f"run-{started:%Y-%m-%d-%H%M}.json"
        output = {"started_at": started.isoformat(timespec="seconds"), "runs": []}
    done = {(run["id"], run["revision"], run["mode"]) for run in output["runs"] if "answer" in run}
    output["runs"] = [run for run in output["runs"] if "answer" in run]

    with httpx.Client(base_url=API_URL, timeout=300) as client:
        options = client.get("/api/chat/options").json()["data"]
        if not options["revisions"]:
            sys.exit("No revisions available: index the documents first.")
        output["revisions"] = options["revisions"]
        for group in ("evaluation_questions", "test_scenarios"):
            for item in dataset[group]:
                for revision in item["revisions"]:
                    for mode in args.modes:
                        if (item["id"], revision, mode) in done:
                            continue
                        result = ask(client, item["question"], mode, revision)
                        output["runs"].append(
                            {"group": group, "id": item["id"], "question": item["question"],
                             "revision": revision, "mode": mode, **result}
                        )
                        # Saved after every answer, so nothing is lost if the run is interrupted.
                        output["finished_at"] = datetime.now().isoformat(timespec="seconds")
                        path.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                        answer = result.get("answer", result.get("error", ""))
                        print(f"{item['id']:>4} V{revision} {mode:<18} {answer[:110]!r}", flush=True)
    print(f"Saved {len(output['runs'])} results to {path}")


if __name__ == "__main__":
    main()
