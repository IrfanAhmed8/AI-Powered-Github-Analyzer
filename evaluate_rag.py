#!/usr/bin/env python3
"""
RAG benchmark runner for file-based chunking.

Runs a fixed question set against the existing FastAPI /chat endpoint.
It records answers and latency, then creates a CSV for human grading.

Usage:
  pip install requests
  # Windows PowerShell:
  $env:API_URL="https://ai-powered-github-analyzer.onrender.com"
  python evaluate_rag.py --dataset benchmark.json --repo AI-Revenue-Recovery-Agent

Expected API request:
  POST {API_URL}/chat
  {"repo_name": "...", "user_query": "..."}

The script deliberately does NOT pretend to calculate retrieval Recall@K or
MRR from answers alone. Those require the backend to expose retrieved chunk
IDs/file paths and relevance labels.
"""
import argparse
import csv
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


def normalize(text):
    return re.sub(r"\s+", " ", str(text or "").lower()).strip()


def extract_answer(payload):
    if isinstance(payload, dict):
        for key in ("answer", "response", "message", "result"):
            value = payload.get(key)
            if isinstance(value, str):
                return value
        return json.dumps(payload, ensure_ascii=False)
    return str(payload)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", default="benchmark.json")
    parser.add_argument("--repo", default=os.getenv("REPO_NAME", "AI-Revenue-Recovery-Agent"))
    parser.add_argument("--api-url", default=os.getenv("API_URL", "http://localhost:8000"))
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--output-dir", default="rag_eval_results")
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        raise SystemExit(f"Dataset not found: {dataset_path}")

    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    questions = dataset["questions"]
    base_url = args.api_url.rstrip("/")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = output_dir / f"run_{stamp}.json"
    csv_path = output_dir / f"grading_{stamp}.csv"

    results = []
    for index, item in enumerate(questions, start=1):
        qid = item["id"]
        question = item["question"]
        print(f"[{index}/{len(questions)}] {qid}: {question}")

        started = time.perf_counter()
        try:
            response = requests.post(
                f"{base_url}/chat",
                json={"repo_name": args.repo, "user_query": question},
                timeout=args.timeout,
            )
            latency = time.perf_counter() - started
            response.raise_for_status()
            payload = response.json()
            answer = extract_answer(payload)
            status = "ok"
            error = ""
        except Exception as exc:
            latency = time.perf_counter() - started
            payload = None
            answer = ""
            status = "error"
            error = repr(exc)
            print(f"  ERROR: {error}")

        results.append({
            "id": qid,
            "question": question,
            "answer": answer,
            "status": status,
            "http_latency_seconds": round(latency, 3),
            "error": error,
            "raw_response": payload,
            "reference_answer": item.get("reference_answer", ""),
            "expected_facts": item.get("expected_facts", []),
            "relevant_files": item.get("relevant_files", []),
        })

    json_path.write_text(json.dumps({
        "repo_name": args.repo,
        "api_url": base_url,
        "created_at_utc": stamp,
        "experiment": dataset.get("experiment", "file-based-chunking"),
        "results": results,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    columns = [
        "id", "question", "answer", "status", "http_latency_seconds", "error",
        "reference_answer", "expected_facts", "relevant_files",
        "correctness_0_to_2", "completeness_0_to_2",
        "faithfulness_0_to_2", "notes",
    ]
    with csv_path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for result in results:
            row = {key: result.get(key, "") for key in columns}
            for key in ("expected_facts", "relevant_files"):
                row[key] = " | ".join(result.get(key, []))
            row.update({
                "correctness_0_to_2": "",
                "completeness_0_to_2": "",
                "faithfulness_0_to_2": "",
                "notes": "",
            })
            writer.writerow(row)

    successful = [r for r in results if r["status"] == "ok"]
    latencies = sorted(r["http_latency_seconds"] for r in successful)
    if latencies:
        p95_index = max(0, min(len(latencies) - 1, int(0.95 * len(latencies) + 0.999) - 1))
        print(f"\nSuccessful: {len(successful)}/{len(results)}")
        print(f"Mean latency: {sum(latencies) / len(latencies):.2f}s")
        print(f"P95 latency:  {latencies[p95_index]:.2f}s")
    print(f"\nRaw results: {json_path}")
    print(f"Grading sheet: {csv_path}")
    print("Fill the three grading columns (0-2) before calculating answer-quality scores.")


if __name__ == "__main__":
    main()
