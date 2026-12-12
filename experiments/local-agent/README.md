# Local Agent

A small educational chatbot with **one LangChain agent and two real tools**: local Markdown search and a safe decimal calculator. Qwen3.5-4B decides when to call each tool through Ollama's native tool-calling API. Streamlit shows the answer and the actual tool arguments, results and retrieved source filenames.

Everything runs in Linux containers on the CPU. No host Python, uv, Ollama, GPU or API key is required. Initial setup needs internet for images, Python packages and model weights. Subsequent operation uses an isolated Docker network without external egress.

## Quick start

Install Docker Desktop, or Docker Engine with Compose v2 or newer, and have Bash available (macOS Bash 3.2 works). Start the Docker daemon yourself. Allow adequate Docker memory and disk space; 8 GB host RAM can be tight, and 16 GB is preferable for the default 4B model plus Docker and other applications.

```bash
git clone https://github.com/stefanrossmeier/local-first-llm.git
cd local-first-llm/experiments/local-agent
./setup.sh
./run.sh
```

Open <http://localhost:8501>. Stop with:

```bash
./stop.sh
```

Setup builds the locked application image, downloads missing models, rebuilds the document index, then stops the experiment's containers. Repeating setup reuses present models and replaces the tiny index. Run never pulls images, installs packages or downloads models. It validates models and the existing index before starting the UI. Health checks verify server readiness, not that a CPU inference has completed.

Named volumes `local-first-llm-agent_models` and `local-first-llm-agent_index` preserve model weights and Chroma data across stop/start. The scripts use an explicit project name and operate only on this experiment. Run one checkout/instance at a time.

## Try the demonstration

Submit this exact question:

> I want to order three Tern-X17 robots for delivery to Germany. What is the total cost including shipping, and how long is the warranty?

Expected output (acceptance values, not a measured transcript):

| Item | Expected result |
|---|---:|
| Three robots at €137.40 each | €412.20 |
| German shipping, merchandise subtotal below €500 | €18.70 |
| Total including shipping | **€430.90** |
| Robot warranty | **19 months** |

A successful demonstration includes actual `search_documents` and `calculate` executions. Expand the tool panels: the retrieved evidence must include `products.md`, `shipping.md` and `warranty.md`. The answer should cite these files. The model may search more than once or calculate in several steps; wording and behavior can vary even at temperature zero. The expected total exists only in documentation/tests, never the system prompt or indexed corpus.

For a secondary missing-information check, ask who the CEO of Velmora Robotics is. The supplied documents do not say; the model should acknowledge that after searching.

## Architecture

```mermaid
flowchart TD
    Browser[Browser: localhost:8501] --> UI
    subgraph app[app container]
        UI[Streamlit chat] --> Agent[LangChain create_agent]
        Agent <--> Search[search_documents]
        Agent <--> Calc[calculate: Decimal AST]
        Search <--> DB[(Embedded persistent Chroma)]
        Docs[Read-only Markdown] -->|Explicit setup: split and embed| DB
    end
    subgraph ollama[ollama container]
        Chat[Qwen3.5 4B]
        Embeddings[Qwen3 Embedding 0.6B]
    end
    Agent <--> Chat
    DB <--> Embeddings
```

Exactly two long-running services share the internal `runtime` network. The app talks to `http://ollama:11434`; Ollama has no published host port. The UI binds to `0.0.0.0:8501` inside its container and is published only on host `127.0.0.1`.

The setup-profile `download` service temporarily uses an ordinary bridge network and the model volume. Setup stops all experiment services before using it, removes it before starting regular Ollama, and cleans up on success or failure. Two Ollama instances never intentionally share the weights concurrently. Indexing uses a one-off app container on the isolated network. No vector database server, API server or frontend service is added.

**Docker port-publishing limitation and implemented deviation:** Docker Engine 29 does not wire published ports on internal-only bridge networks ([upstream discussion](https://github.com/moby/moby/discussions/53256)). This was reproduced on the test Mac: healthy services, an empty published-port mapping, and a refused localhost connection. The app therefore also attaches to a dedicated `ui` bridge. Before running any Python/Streamlit code, `entrypoint.sh` removes **all IPv4 and IPv6 default routes** in the app's network namespace and verifies their absence, then uses `setpriv` to become UID 1000, drop every capability and prevent privilege regain. Only this brief initialization receives `NET_ADMIN`; it never changes host networking. External DNS forwarding is disabled with a loopback resolver; Docker's local service-name resolution remains available. The app can answer browser connections through the connected UI bridge and reach Ollama through the internal bridge, but has no route to the external internet. This extra bridge/startup script and the `iproute2`/`util-linux` image packages are required for working loopback access on the tested Docker release. There is no third runtime service or host networking requirement. Connected Docker subnets and their host bridge addresses remain reachable; this is not host-service isolation.

## How it works

An **LLM** generates text and can request named tool calls. **RAG** supplies reference material the model did not already know: setup loads UTF-8 Markdown in filename order, splits it into overlapping character chunks and embeds each chunk into a numeric vector. Chroma persists those vectors with the text and source filename. Search embeds the question locally and returns the nearest `TOP_K` chunks using vector similarity.

The Qwen embedding model's [official model card](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) recommends a task instruction for retrieval queries and no instruction for documents. `QueryEmbeddings` applies that policy consistently at setup/runtime. The index marker records the instruction, models, document hash and chunk settings.

An **agent** chooses its next action from the conversation and tool results. Here `create_agent` alternates model calls and genuine tool executions until it gets a final answer or hits a bound. Retrieval is available as a tool rather than a fixed step before every answer. A normal conversational answer can use no tools. The calculator parses an allowlisted arithmetic AST with `Decimal`; it cannot execute Python, access variables or call functions.

The model sees at most the last completed user/final-answer pair plus the current question and its new tool messages. Previous tool requests/results are omitted together. The UI retains the last eight exchanges in session memory only. Clear chat removes both answers and traces. A conservative approximate token guard reserves space for the system/tool schemas and output, stopping with an actionable error instead of knowingly overflowing context. It is not an exact tokenizer guarantee.

## Code and scripts

| File | Responsibility |
|---|---|
| `rag.py` | Small settings validator, local-model checks, explicit index build and retrieval |
| `agent.py` | Safe arithmetic, exactly two tools, `ChatOllama`/`create_agent`, bounded execution and extraction of real tool traces |
| `app.py` | Native Streamlit chat, per-session history, errors and tool expanders |
| `common.sh` | Shared Compose invocation, prerequisites, artifact/host-HTTP checks and direct Compose wrapper |
| `entrypoint.sh` | Remove app default routes, then permanently drop root and capabilities |
| `setup.sh` | Download/build online, acquire models, rebuild index, stop containers |
| `run.sh` / `stop.sh` | Start from existing artifacts with bounded health waits / stop preserving volumes |
| `test.sh` | Repeatable syntax, compile, unit, real-model and isolation checks |
| `tests/test_demo.py` | Standard-library tests, keeping expected answers out of runtime code |

The core construction is `create_agent(model=ChatOllama(..., reasoning=False), tools=[search_documents, calculate], ...)`. Search results carry filenames both in model-facing JSON and in tool artifacts. The UI renders those artifacts, not just citations the model writes. It never displays reasoning metadata or intermediate AI prose. On failures it preserves completed tool evidence and shows an error rather than an invented answer.

## Configuration and selected versions

The scripts always load `.env.example` first. An optional `.env` overrides it, and exported shell variables take precedence, following Compose's interpolation rules. No script sources configuration as shell code or overwrites `.env`. Direct Compose commands must use the same env files (or use the `common.sh` Compose wrapper shown below).

```bash
cp .env.example .env  # Only if .env does not already exist.
# Edit .env, for example CHAT_MODEL=qwen3.5:2b
./setup.sh
./run.sh
```

| Setting | Default | Validation / meaning |
|---|---|---|
| `CHAT_MODEL` | `qwen3.5:4b` | Nonempty local model tag; 4B is intentional |
| `EMBEDDING_MODEL` | `qwen3-embedding:0.6b` | Nonempty local embedding tag |
| `CONTEXT_LENGTH` | `4096` | Integer 2048–32768; more context needs more RAM |
| `TEMPERATURE` | `0` | Finite number 0–2; does not guarantee determinism |
| `CHUNK_SIZE` | `500` | Characters, integer 100–1000 |
| `CHUNK_OVERLAP` | `50` | Characters, 0 to less than chunk size |
| `TOP_K` | `3` | Retrieved chunks per search, integer 1–5 |
| `MAX_AGENT_STEPS` | `6` | Model invocations per question, integer 1–12, including the final answer |
| `WEB_PORT` | `8501` | Valid available host TCP port; Compose/Docker validates it |

`ModelCallLimitMiddleware` stops on the next attempted call after the model invocation budget is spent, with a displayed error. A separate larger LangGraph recursion limit is a fallback for graph/middleware supersteps; it is not the user-facing step count. Tool calls themselves do not consume the model-call counter. Output is capped at 768 model tokens, questions/search queries at 1000 characters and calculator expressions at 200 characters. Calculator magnitude is limited to 1e15 and decimal precision to 28 significant digits. Increase context or clear chat when the context guard stops a long exchange.

Rerun setup after changing either model, chunk settings or Markdown content. Model/document configuration mismatch invalidates the index. Other numeric settings take effect on restart. A different embedding family may require adapting the Qwen-specific query instruction. The supported lightweight alternative changes only `CHAT_MODEL=qwen3.5:2b` in configuration; no source change or model selector is needed.

Selected stable releases (all dependency versions, including transitives, are in the real generated `uv.lock`):

| Component | Pinned version/tag |
|---|---|
| Python image | `python:3.12.12-slim-bookworm` |
| uv image | `ghcr.io/astral-sh/uv:0.13.14` |
| Ollama image | `ollama/ollama:0.40.22` |
| LangChain | `1.6.0` |
| langchain-ollama | `1.2.0` |
| langchain-chroma | `1.2.0` |
| langchain-text-splitters | `1.2.0` |
| Streamlit | `1.68.0` |
| Chat model | `qwen3.5:4b` (optional `qwen3.5:2b`) |
| Embedding model | `qwen3-embedding:0.6b` |

These image tags have ARM64 and x86-64 manifests. Model tags remain upstream-mutable: setup reuses existing local weights rather than forcing an update. This is a package lock, not a guarantee of immutable future model weights. The app runs as UID 1000 after the entrypoint prepares its network namespace; Docker initializes the index volume from a directory owned by that user.

## Use your own documents

Add, edit or delete UTF-8 `.md` files directly inside `data/`, then rerun `./setup.sh` and `./run.sh`. Setup fully replaces the collection, reflecting edits/deletions without duplicate chunks. The ready marker is removed before rebuilding and written only on success. A failure requires a clean retry of setup. Runtime refuses missing, empty or incompatible indexes; it does not ingest silently. The mounted directory is read-only and generated data stays in the volume. Source metadata contains filenames, never absolute host paths.

The included Velmora Robotics corpus is synthetic, purpose-written test data. Its distinctive identifiers and policies are intended to be absent from original model knowledge; publication cannot guarantee their absence from future training data. The expected combined order total is absent from `data/`.

## Privacy and offline checks

Ollama attaches only to the internal network; the app shares it and has a dedicated UI bridge with its default routes removed before application startup. `OLLAMA_NO_CLOUD=1` disables Ollama cloud functionality. Ollama concurrency and loaded-model count are each limited to one, and keep-alive is zero: chat and embeddings need not remain resident together. Chroma anonymized telemetry, LangSmith/LangChain tracing and Streamlit usage statistics are explicitly disabled. No cloud API keys, external assets or analytics are configured. Chat is held in Streamlit session memory, not persisted in the index.

```bash
./test.sh offline
```

This checks the host-published HTTP health endpoint, Docker's `Internal` flag and the app's absent default routes, checks that a connection to external IP `1.1.1.1:443` fails, checks Streamlit's internal health endpoint, then runs the actual retrieval/agent tests on the internal network. For a stronger manual check, disconnect the host from the internet after successful setup, stop/start with the scripts and run the same demo in the browser. Confirm that the loopback URL is reachable and tool sources appear. The single IP probe does not constitute a complete security audit.

Inspect networking and bindings with:

```bash
./common.sh ps
./common.sh config
docker network inspect local-first-llm-agent_runtime
```

Isolation depends on Docker's platform networking and must be checked on the target host; do not bypass the entrypoint or restore default routes to make the app work. This is a single-user local demo without authentication or production hardening. Documents are untrusted: the prompt tells the model to treat them as data, but a small model may follow malicious instructions or hallucinate. Loopback and telemetry settings are not a claim of absolute security.

## Hardware and platforms

CPU-first Linux containers target both ARM64 and x86-64. macOS Docker containers do not normally access Apple Metal acceleration. Allocate enough memory to Docker as well as the host. 16 GB host RAM is preferable; an 8 GB host may struggle. Try the optional 2B model if necessary, with setup rerun. No inference speed or universal laptop compatibility is promised.

Allow several GB for model downloads plus images, dependencies and Docker build cache; compressed download size, on-disk size and working RAM are different quantities. CPU response latency can be minutes, especially when model loading alternates between tools. The server readiness timeout is 180 seconds; individual model HTTP requests allow up to 600 seconds. Model downloads display progress and can be interrupted/retried; partial model blobs are managed by Ollama.

## Tests and troubleshooting

```bash
./test.sh unit     # Bash syntax, Python compile, deterministic unittest tests
./test.sh smoke    # Requires setup: actual embeddings, main agent demo, missing facts
./test.sh offline  # Runtime isolation checks plus the same real-model suite
```

The smoke test invokes the **same `make_agent` and `run_agent` functions as Streamlit**. It prints the actual final answer and tool evidence, checks successful retrieval/calculation calls, retrieved facts and sources, calculator output and numeric/semantic answer values. It does not impose an exact tool sequence or prose. Real-model tests are explicitly skipped in `unit` mode. CPU tests can take time; small-model reliability is probabilistic.

- **Docker unavailable:** install/start Docker manually and ensure `docker info` and `docker compose version` work. Scripts never install host software, use sudo or start Docker Desktop.
- **Missing image, model, changed documents or incompatible index:** rerun setup. It can require internet even when weights are present. Check available disk space and model tags. `ollama show` validates local models without downloading them.
- **Memory pressure or container exit:** increase Docker memory, close other memory-heavy apps or select 2B in `.env`, then rerun setup. Model weight size is not total RAM usage.
- **Port occupied:** set `WEB_PORT` in `.env` to an available port and run again. The printed URL reflects Docker's actual mapping.
- **Wrong answer or missing tool call:** inspect trace arguments, returned passages and sources. Run the retrieval smoke test. Try a fresh chat, verify the default configuration, inspect context limits and adjust the general prompt/schema only if actual evidence warrants it. Never hardcode the demo answer or force a fixed tool route.
- **Step/context/output limit:** clear chat, ask a shorter question, or adjust the documented limits. An empty/truncated final response is surfaced as an error when detectable.
- **Logs/restart:** `./common.sh logs --tail 100 app ollama`, then `./stop.sh` and `./run.sh`. Streamlit health confirms HTTP readiness; it does not prove a browser chat or model answer works.

Destructive reset, only when you intend to delete **this experiment's downloaded models and index**:

```bash
./common.sh --profile setup down -v
./setup.sh
```

## Verification record

Tested on 12 December 2026 on a macOS Apple Silicon host, Docker Engine 29.4.0, Compose 5.1.1 and Bash 3.2.57. The Docker Linux ARM64 VM had 14 CPUs and about 7.7 GiB of RAM. This is a functional check, not a performance benchmark.

- The real uv lock resolved 122 packages; the frozen image build, Python compile, Bash syntax and executable-permission checks passed.
- Deterministic mode passed seven tests and explicitly skipped four real-model tests.
- The full smoke suite passed all 11 tests, including actual embedding retrieval, missing CEO information, repeated indexing without duplication, and changed/deleted scratch documents.
- Repeated setup reused both models and rebuilt four chunks. Stop/start preserved models and the index. Downloaded tags were `qwen3.5:4b` (local ID `d8b0f5e9760c`, about 3.3 GB) and `qwen3-embedding:0.6b` (local ID `ac6da0dfba84`, about 639 MB).
- The final offline suite passed all 11 tests as well. In the actual browser, the main question displayed the correct answer and expandable successful search/calculator panels, including arguments, results and all three source filenames. Clear chat removed both messages and traces. A normal greeting returned a response without tools.
- Host HTTP access succeeded on `127.0.0.1:8501`, with no published Ollama port. The internal-network flag and missing app default routes were inspected; external TCP connection and external DNS lookup probes failed as intended. Streamlit ran as UID 1000 with zero effective/bounding capabilities and `NoNewPrivs=1`.

The observed main tool trace on the final prompt used `search_documents("Tern-X17 robot price shipping warranty Germany")`, returning `products.md`, `warranty.md` and `shipping.md`, followed by `calculate("137.40 * 3 + 18.70")`, returning `430.90`. The actual final answer stated EUR 430.90, 19 months from purchase, and cited all three filenames. Early prompt variants omitted citations or skipped calculation; the final general tool-use instruction was strengthened and the acceptance tests rerun. These observations do not guarantee reliability on every question or model run. The scratch reindex tests can emit an upstream HTTP-client `ResourceWarning` during garbage collection; their assertions pass.

Not yet verified: native Linux/x86-64 execution, the optional 2B model, a different host port, or physically disconnecting the host's internet connection. Multi-architecture base-image manifests were inspected, but that is not an x86-64 runtime test. Follow the quick start and offline/browser checks on each target platform.

## Scope and limitations

Markdown only, small corpus, approximate context accounting, no reranking, long-term memory, uploads, web access or autonomous work. No authentication, multi-user isolation or production deployment features. Safe arithmetic is bounded and does not provide unlimited precision mathematics. Model failures and document prompt injection remain possible. Temperature zero reduces sampling variation but does not guarantee identical runs or correct answers.

Official references: [Ollama](https://docs.ollama.com/), [Qwen3.5 tags](https://ollama.com/library/qwen3.5), [Qwen3 embedding tags](https://ollama.com/library/qwen3-embedding), [LangChain agents](https://docs.langchain.com/oss/python/langchain/agents), [ChatOllama](https://docs.langchain.com/oss/python/integrations/chat/ollama), [Chroma integration](https://docs.langchain.com/oss/python/integrations/vectorstores/chroma), [Streamlit](https://docs.streamlit.io/), [uv](https://docs.astral.sh/uv/), [Docker Compose](https://docs.docker.com/compose/).
