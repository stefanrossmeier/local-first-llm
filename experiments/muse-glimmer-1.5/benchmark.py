#!/usr/bin/env python3
"""Measure llama.cpp text inference with exact-length token prompts."""
import argparse
import concurrent.futures
import json
import statistics
import time
import urllib.error
import urllib.request
from pathlib import Path

CONTEXTS = (1024, 4096, 8192, 16384, 28672)
OUTPUT_TOKENS = 128
REPEATS = 2


class Client:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(self, route, payload):
        req = urllib.request.Request(
            self.base_url + route,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            return self.opener.open(req, timeout=600)
        except urllib.error.HTTPError as error:
            raise RuntimeError(f"{route} HTTP {error.code}: {error.read().decode()}") from error

    def tokenize(self, content):
        with self.request("/tokenize", {"content": content, "parse_special": True}) as response:
            return json.load(response)["tokens"]

    def completion(self, tokens, cache=False, slot=None):
        payload = {
            "prompt": tokens,
            "stream": True,
            "n_predict": OUTPUT_TOKENS,
            "ignore_eos": True,
            "cache_prompt": cache,
            "temperature": 0.0,
            "seed": 42,
        }
        if slot is not None:
            payload["id_slot"] = slot
        start = time.perf_counter()
        first_token = final = None
        with self.request("/completion", payload) as response:
            for line in response:
                if not line.startswith(b"data:"):
                    continue
                value = line[5:].strip()
                if value == b"[DONE]":
                    break
                chunk = json.loads(value)
                if "error" in chunk:
                    raise RuntimeError(chunk["error"])
                if chunk.get("content") and first_token is None:
                    first_token = time.perf_counter() - start
                if chunk.get("stop"):
                    final = chunk
        wall = time.perf_counter() - start
        if not final or not final.get("timings") or first_token is None:
            raise RuntimeError("Completion ended without a token or final timing record")
        timings = final["timings"]
        if timings["predicted_n"] != OUTPUT_TOKENS or final.get("truncated"):
            raise RuntimeError(f"Incomplete or truncated completion: {timings}")
        return {
            "prompt_tokens": len(tokens),
            "first_text_s": first_token,
            "wall_s": wall,
            "slot": final.get("id_slot"),
            "stop_type": final.get("stop_type"),
            "tokens_cached": final.get("tokens_cached"),
            "timings": timings,
        }


def benchmark(client, out, contexts):
    corpus_text = "".join(
        f"def normalize_batch_{i}(values):\n"
        f"    counts = {{}}\n    for value in values:\n"
        f"        counts[value] = counts.get(value, 0) + {i % 7 + 1}\n"
        "    return sorted(counts.items())\n\n"
        for i in range(1100)
    )
    corpus = client.tokenize(corpus_text)
    ending = client.tokenize("\n# Continue with another Python normalization function.\n")
    data = {
        "protocol": "Native llama.cpp /completion, synthetic code, greedy sampling, exact token lengths",
        "contexts": contexts,
        "output_tokens": OUTPUT_TOKENS,
        "repeats": REPEATS,
        "runs": [],
    }

    def prompt(count, index, tail=ending):
        header = client.tokenize(f"# Synthetic Python corpus {index}\n\n")
        n_body = count - len(header) - len(tail)
        if not 0 < n_body <= len(corpus):
            raise ValueError(f"Cannot build {count}-token prompt from corpus")
        return header + corpus[:n_body] + tail

    def record(row):
        data["runs"].append(row)
        (out / "inference.json").write_text(json.dumps(data, indent=2) + "\n")
        print(
            f"{row['suite']} {row['prompt_tokens']} tokens | "
            f"{row['first_text_s']:.2f}s first text | "
            f"{row['timings']['predicted_per_second']:.2f} tok/s decode",
            flush=True,
        )

    client.completion(prompt(256, "warmup"), slot=0)
    for count in contexts:
        for repeat in range(1, REPEATS + 1):
            row = client.completion(prompt(count, f"context {count} run {repeat}"), slot=0)
            if row["timings"]["prompt_n"] != count:
                raise RuntimeError(f"Expected {count} uncached prompt tokens: {row}")
            record({"suite": "context", "repeat": repeat, **row})

    for repeat in range(1, REPEATS + 1):
        for state, cache in (("cold", False), ("changed suffix", True)):
            suffix = client.tokenize(f"\n# {state}: Continue with a Python function.\n")
            row = client.completion(prompt(8192, f"cache pair {repeat}", suffix), cache=cache, slot=0)
            row["reused_prompt_tokens"] = row["prompt_tokens"] - row["timings"]["prompt_n"]
            record({"suite": "prefix", "state": state, "repeat": repeat, **row})

    for concurrency in (1, 2):
        prompts = [prompt(4096, f"concurrency {concurrency} client {i}") for i in range(concurrency)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
            start = time.perf_counter()
            rows = list(pool.map(client.completion, prompts))
            makespan = time.perf_counter() - start
        for row in rows:
            record({
                "suite": "concurrency",
                "clients": concurrency,
                "group_wall_s": makespan,
                "group_output_tps": concurrency * OUTPUT_TOKENS / makespan,
                **row,
            })
    data["complete"] = True
    (out / "inference.json").write_text(json.dumps(data, indent=2) + "\n")
    report(data, out / "inference.md")


def report(data, path):
    rows = data["runs"]
    lines = [
        "# Inference benchmark", "",
        "Two uncached samples per context. TTFT is client time to first streamed text.",
        "Prefill and decode rates come from llama.cpp timings.", "",
        "| Prompt tokens | Prefill tok/s | Decode tok/s | TTFT s | Wall s | Draft accepted / proposed |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for count in data["contexts"]:
        samples = [r for r in rows if r["suite"] == "context" and r["prompt_tokens"] == count]
        prefill = statistics.median(r["timings"]["prompt_per_second"] for r in samples)
        decode = statistics.median(r["timings"]["predicted_per_second"] for r in samples)
        first = statistics.median(r["first_text_s"] for r in samples)
        wall = statistics.median(r["wall_s"] for r in samples)
        proposed = sum(r["timings"].get("draft_n", 0) for r in samples)
        accepted = sum(r["timings"].get("draft_n_accepted", 0) for r in samples)
        drafting = f"{accepted}/{proposed}" if proposed else "—"
        lines.append(f"| {count:,} | {prefill:.2f} | {decode:.2f} | {first:.3f} | {wall:.3f} | {drafting} |")
    lines += [
        "", "## Prefix reuse at 8,192 tokens", "",
        "| Request | Reused tokens (median) | TTFT s (median) |",
        "|---|---:|---:|",
    ]
    for state in ("cold", "changed suffix"):
        samples = [r for r in rows if r["suite"] == "prefix" and r["state"] == state]
        reuse = statistics.median(r["reused_prompt_tokens"] for r in samples)
        first = statistics.median(r["first_text_s"] for r in samples)
        lines.append(f"| {state} | {reuse:,.0f} | {first:.3f} |")
    lines += [
        "", "## Concurrent requests at 4,096 tokens each", "",
        "| Clients | Slots used | Group wall s | Aggregate output tokens/s incl. prefill |",
        "|---:|---|---:|---:|",
    ]
    for concurrency in (1, 2):
        samples = [r for r in rows if r["suite"] == "concurrency" and r["clients"] == concurrency]
        row = samples[0]
        slots = ", ".join(str(slot) for slot in sorted({str(r["slot"]) for r in samples}))
        lines.append(f"| {concurrency} | {slots} | {row['group_wall_s']:.3f} | {row['group_output_tps']:.2f} |")
    path.write_text("\n".join(lines) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--contexts", type=int, nargs="+", default=CONTEXTS)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    benchmark(Client(args.url), args.out, args.contexts)


if __name__ == "__main__":
    main()
