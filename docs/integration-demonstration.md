# Run the Chapter 13 integration demonstration

## Get the reviewed code and seed the demo

The `main` branch contains the final build: the Chapter 13 integration and the Chapter 14 correction to the loss wording. To compare with the Chapter 13 results exactly, check out the commit listed in that report.

```sh
git clone https://github.com/sysen5151-fall2026/wealthpilot.git
cd wealthpilot
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt -c constraints-ci.txt
python scripts/seed_demo_prices.py
```

The grader fixture is `synthetic-demo-5151-v1`, containing 10,080 synthetic observations from a fixed seed. The learner-facing plan identifies the fixture as synthetic. The grading workflow uses this dataset offline. See [environment.md](environment.md) for authorized local historical replay.

## Start the same local model used in verification

The measured configuration uses Meta Llama 3.2 3B Instruct, GGUF Q4_K_M, served by `llama-server` from the [Ollama v0.34.2 macOS release](https://github.com/ollama/ollama/releases/tag/v0.34.2). The observed `llama-server --version` was 0.4.1-dev, build 1, commit 391fac164. The [upstream source revision](https://github.com/ggml-org/llama.cpp/commit/391fac16460f15233a7740550d858ac96df3419d) is available for other platforms. Recheck performance on a different build or hardware.

Before opening Terminal A, download the official [Ollama-darwin.zip for v0.34.2](https://github.com/ollama/ollama/releases/download/v0.34.2/Ollama-darwin.zip). Verify the archive SHA-256 is `a0f49ba612d54c06ff54e4bd2050494838351a14d3cd4851362ae5c17571dc7b` with `shasum -a 256 Ollama-darwin.zip`, expand it, then set `WP_LLAMA_SERVER` below to the extracted app’s `Contents/Resources/llama-server`. The example path assumes the exact app is in /Applications. A separately extracted copy also works without overwriting a newer installation.

In Terminal A, from the repository root:

```sh
WP_MODEL_FILE="$PWD/data/demo-prices/Llama-3.2-3B-Instruct-Q4_K_M.gguf"
WP_MODEL_HASH=dde5aa3fc5ffc17176b5e8bdc82f587b24b2678c6c66101bf7da77af9f7ccdff
WP_LLAMA_SERVER=/Applications/Ollama.app/Contents/Resources/llama-server

# Source: verified model layer in the public Ollama llama3.2:3b manifest.
curl --fail --location \
  "https://registry.ollama.ai/v2/library/llama3.2/blobs/sha256:$WP_MODEL_HASH" \
  --output "$WP_MODEL_FILE"
printf '%s  %s\n' "$WP_MODEL_HASH" "$WP_MODEL_FILE" | shasum -a 256 -c - &&
  "$WP_LLAMA_SERVER" --version &&
  "$WP_LLAMA_SERVER" -m "$WP_MODEL_FILE" --alias llama-3.2-3b-instruct-q4_k_m \
    --host 127.0.0.1 --port 18134 --device none -ngl 0 --fit off \
    -t 4 -c 4096 -np 1 --jinja --cors-origins http://127.0.0.1:18080
```

An existing copy of the exact GGUF may be used by setting `WP_MODEL_FILE` to that file and running the checksum and server commands. The model is governed by the [Llama 3.2 Community License](https://ollama.com/library/llama3.2). The repository does not store model weights.

## Start the browser app and exercise UC.1

In Terminal B, from the repository root:

```sh
source .venv/bin/activate
curl --fail http://127.0.0.1:18134/v1/models
export WEALTHPILOT_SNAPSHOT_DIRECTORY="$PWD/data/demo-prices"
export WEALTHPILOT_DATABASE="$PWD/data/demo-prices/ch13-demo.db"
export WEALTHPILOT_LLM_BASE_URL=http://127.0.0.1:18134/v1
export WEALTHPILOT_LLM_MODEL=llama-3.2-3b-instruct-q4_k_m
export WEALTHPILOT_LLM_RUNTIME=llama.cpp
export WEALTHPILOT_LLM_TIMEOUT=60
python app.py --serve --port 18080
```

1. Open http://127.0.0.1:18080. Choose Retirement, 25 years, age 34, income $85,000, cash $25,000, monthly contribution $500 and early need Unlikely. Enter VTI at $5,000. For the questionnaire choose Hold and wait, A little, 20%, Balanced growth and Somewhat stable.
2. Confirm the profile. Expect risk score 70, Moderately Aggressive, a $30,000 simulated plan and the synthetic-price disclosure. The plan should show the Llama model as the explanation source. The API records the same value in `presented_plan.content.explanation.generated_by`.
3. Click **Save this simulated plan** and reopen it from **Saved plans**. Compare the displayed explanation and weights. The saved record retains the reviewed plan and leaves the simulated portfolio unchanged.

From a third terminal, run these independent checks:

```sh
source .venv/bin/activate
python scripts/verify_integration.py
python scripts/benchmark_integration.py --base-url http://127.0.0.1:18080 \
  --warmups 5 --trials 30 --output data/demo-prices/local-model-timing.json
python -m pytest -q -rs
```

The controlled exercise exercises three integer but out-of-range selections, eight strings injected directly into the integer `summary_index` field, and one unavailable model. The eight strings exercise the same engine type check through a test double. HTTP JSON parsing, status errors, retry, redirect refusal and connection failure are covered separately by `tests/test_explanation_language_model.py` (`test_lm_studio_*`, `test_inference_with_a_nonlocal_endpoint_returns_the_template` and `test_local_model_redirect_is_not_followed`). The [actual benchmark record](../evidence/ch13-real-model-benchmark.json) covers confirmation-to-plan via HTTP with the cache warmed and enabled. See the [recorded Chrome and API trials](../evidence/ch13-live-verification.json) for the separate live demonstration. The benchmark excludes browser rendering and does not replace a full performance qualification.

The course pilot can still start in template mode. LM Studio is an optional compatible runner under ADR-0002. The verification above used llama.cpp.

## Inspect the model choices

With the same llama-server running, use the environment values in Terminal B and run:

```sh
python scripts/audit_model_selections.py --output data/demo-prices/model-selection-audit.json
```

The [recorded selection audit](../evidence/ch13-model-selection-audit.json) uses the application’s ASGI test client and the actual loopback model adapter. It records only numeric selection fields, allocation, risk band and verification outcomes. It uses five synthetic profiles that vary risk answers and plan horizon, and repeats each profile six times after warm-up. The timed loopback HTTP benchmark is a separate, single-outcome latency sample. Neither exercise measures which wording a first-time investor finds most helpful.

## Component sources and terms

| Element | Version and source | Terms and evidence |
| --- | --- | --- |
| Runtime delivery | [Ollama v0.34.2](https://github.com/ollama/ollama/releases/tag/v0.34.2); [llama.cpp source](https://github.com/ggml-org/llama.cpp/tree/391fac16460f15233a7740550d858ac96df3419d) | MIT runtime software. The Ollama archive supplies the tested binary, and the Ollama registry supplies the verified GGUF bytes. Inference and application data stay on loopback. |
| Model weights | Llama 3.2 3B Instruct, Q4_K_M; digest in the above steps | [Llama 3.2 Community License](https://ollama.com/library/llama3.2). The weights have separate terms from both runtime packages. |
| API and data storage | Python 3.12; FastAPI 0.161.1; Uvicorn 0.53.0; Python SQLite binding | [PSF License](https://docs.python.org/3.12/license.html), [MIT](https://github.com/fastapi/fastapi/blob/master/LICENSE), [BSD-3-Clause](https://github.com/Kludex/uvicorn/blob/main/LICENSE.md), [SQLite public domain](https://sqlite.org/copyright.html), respectively. Versions for Python packages are pinned in `constraints-ci.txt`. |
