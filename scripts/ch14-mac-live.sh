#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python_bin=${1:-.venv/bin/python}
runner=${WP_LLAMA_SERVER:-/Applications/Ollama.app/Contents/Resources/llama-server}
checksum=dde5aa3fc5ffc17176b5e8bdc82f587b24b2678c6c66101bf7da77af9f7ccdff
weights=${WP_MODEL_FILE:-"$HOME/.ollama/models/blobs/sha256-$checksum"}
model=llama-3.2-3b-instruct-q4_k_m
work_dir=$(mktemp -d "${TMPDIR:-/tmp}/wealthpilot-ch14.XXXXXXXX")
pids=()
stop_services() {
    for pid in ${pids[@]+"${pids[@]}"}; do
        kill "$pid" 2>/dev/null || true
    done
}
trap stop_services EXIT
printf 'Logs and temporary databases: %s\n' "$work_dir"
[[ -x "$python_bin" && -x "$runner" && -f "$weights" ]]
printf '%s  %s\n' "$checksum" "$weights" | shasum -a 256 -c -
"$runner" --version > "$work_dir/llama-version.txt" 2>&1
"$python_bin" scripts/seed_demo_prices.py
"$python_bin" -m pytest -q -rs --junitxml="$work_dir/pytest.xml" | tee "$work_dir/pytest.log"

wait_for_service() {
    local url=$1 pid=$2
    for ((attempt=0; attempt<120; attempt++)); do
        kill -0 "$pid" || return 1
        if curl --noproxy '*' --max-time 2 --silent --fail "$url" >/dev/null; then
            return 0
        fi
        sleep 1
    done
    printf 'Timed out waiting for %s\n' "$url" >&2
    return 1
}

"$runner" -m "$weights" --alias "$model" --host 127.0.0.1 --port 18134 \
    --device none -ngl 0 --fit off -t 4 -c 4096 -np 1 --jinja > "$work_dir/llama.log" 2>&1 &
pids+=("$!")
wait_for_service http://127.0.0.1:18134/v1/models "$!"
export WEALTHPILOT_SNAPSHOT_DIRECTORY="$PWD/data/demo-prices"
env -u WEALTHPILOT_LLM_MODEL WEALTHPILOT_DATABASE="$work_dir/template.db" \
    "$python_bin" app.py --serve --port 18081 > "$work_dir/template.log" 2>&1 &
pids+=("$!")
wait_for_service http://127.0.0.1:18081/api/status "$!"
WEALTHPILOT_DATABASE="$work_dir/model.db" WEALTHPILOT_LLM_MODEL="$model" \
    WEALTHPILOT_LLM_BASE_URL=http://127.0.0.1:18134/v1 WEALTHPILOT_LLM_RUNTIME=llama.cpp \
    WEALTHPILOT_LLM_TIMEOUT=60 "$python_bin" app.py --serve --port 18080 > "$work_dir/model.log" 2>&1 &
pids+=("$!")
wait_for_service http://127.0.0.1:18080/api/status "$!"
"$python_bin" scripts/verify_ch14.py --template-url http://127.0.0.1:18081 \
    --language-model-url http://127.0.0.1:18080 --output "$work_dir/ch14-two-arm-result.json"
printf 'Verification evidence: %s\n' "$work_dir/ch14-two-arm-result.json"
