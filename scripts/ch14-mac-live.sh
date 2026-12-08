#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

python_bin=${1:-.venv/bin/python}
runner=${WP_LLAMA_SERVER:-/Applications/Ollama.app/Contents/Resources/llama-server}
checksum=dde5aa3fc5ffc17176b5e8bdc82f587b24b2678c6c66101bf7da77af9f7ccdff
weights=${WP_MODEL_FILE:-"$HOME/.ollama/models/blobs/sha256-$checksum"}
model=llama-3.2-3b-instruct-q4_k_m
model_port=18134
template_port=18081
application_port=18080

require_executable() {
    if [[ ! -x "$2" ]]; then
        printf 'Cannot run %s at %s. %s\n' "$1" "$2" "$3" >&2
        exit 1
    fi
}

require_executable Python "$python_bin" 'Create .venv or pass the executable Python path as the first argument.'
require_executable llama-server "$runner" 'Set WP_LLAMA_SERVER to the installed executable.'
if [[ ! -r "$weights" ]]; then
    printf 'Cannot read GGUF model at %s. Set WP_MODEL_FILE to the pinned model file.\n' "$weights" >&2
    exit 1
fi
lsof_bin=$(command -v lsof) || { printf 'lsof is required to verify process ownership of each listener.\n' >&2; exit 1; }
"$python_bin" - "$model_port" "$template_port" "$application_port" <<'PY'
import socket
import sys
from contextlib import ExitStack

with ExitStack() as stack:
    for port in map(int, sys.argv[1:]):
        listener = stack.enter_context(socket.socket())
        try:
            listener.bind(("127.0.0.1", port))
        except OSError as error:
            sys.exit(f"Cannot reserve loopback port {port}: {error}. Check the listener before retrying.")
PY

work_dir=$(mktemp -d "${TMPDIR:-/tmp}/wealthpilot-ch14.XXXXXXXX")
pids=()
stop_services() {
    for pid in ${pids[@]+"${pids[@]}"}; do
        kill "$pid" 2>/dev/null || true
    done
}
trap stop_services EXIT
printf 'Logs and temporary databases: %s\n' "$work_dir"
printf '%s  %s\n' "$checksum" "$weights" | shasum -a 256 -c -
"$runner" --version > "$work_dir/llama-version.txt" 2>&1
"$python_bin" scripts/seed_demo_prices.py
"$python_bin" -m pytest -q -rs --junitxml="$work_dir/pytest.xml" | tee "$work_dir/pytest.log"

wait_for_service() {
    local url=$1 pid=$2 port=$3 log_path=$4
    for ((attempt=0; attempt<120; attempt++)); do
        if ! kill -0 "$pid" 2>/dev/null; then
            printf 'Service exited before reaching %s. See %s\n' "$url" "$log_path" >&2
            tail -n 15 "$log_path" >&2
            return 1
        fi
        if "$lsof_bin" -nP -a -p "$pid" -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1 &&
            curl --noproxy '*' --max-time 2 --silent --fail "$url" >/dev/null &&
            kill -0 "$pid" 2>/dev/null; then
            return 0
        fi
        sleep 1
    done
    printf 'Timed out waiting for the new process to serve %s. See %s\n' "$url" "$log_path" >&2
    return 1
}

"$runner" -m "$weights" --alias "$model" --host 127.0.0.1 --port "$model_port" \
    --device none -ngl 0 --fit off -t 4 -c 4096 -np 1 --jinja > "$work_dir/llama.log" 2>&1 &
pids+=("$!")
wait_for_service "http://127.0.0.1:$model_port/v1/models" "$!" "$model_port" "$work_dir/llama.log"
export WEALTHPILOT_SNAPSHOT_DIRECTORY="$PWD/data/demo-prices"
env -u WEALTHPILOT_LLM_MODEL WEALTHPILOT_DATABASE="$work_dir/template.db" \
    "$python_bin" app.py --serve --port "$template_port" > "$work_dir/template.log" 2>&1 &
pids+=("$!")
wait_for_service "http://127.0.0.1:$template_port/api/status" "$!" "$template_port" "$work_dir/template.log"
WEALTHPILOT_DATABASE="$work_dir/model.db" WEALTHPILOT_LLM_MODEL="$model" \
    WEALTHPILOT_LLM_BASE_URL="http://127.0.0.1:$model_port/v1" WEALTHPILOT_LLM_RUNTIME=llama.cpp \
    WEALTHPILOT_LLM_TIMEOUT=60 "$python_bin" app.py --serve --port "$application_port" > "$work_dir/model.log" 2>&1 &
pids+=("$!")
wait_for_service "http://127.0.0.1:$application_port/api/status" "$!" "$application_port" "$work_dir/model.log"
"$python_bin" scripts/verify_ch14.py --template-url "http://127.0.0.1:$template_port" \
    --language-model-url "http://127.0.0.1:$application_port" --output "$work_dir/ch14-two-arm-result.json"
evidence_dir=$(mktemp -d "evidence/ch14/live-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
cp "$work_dir/ch14-two-arm-result.json" "$work_dir/pytest.xml" "$work_dir/llama-version.txt" "$evidence_dir/"
printf '%s\n' "$checksum" > "$evidence_dir/model-sha256.txt"
printf 'Verification evidence: %s/%s\n' "$PWD" "$evidence_dir"
