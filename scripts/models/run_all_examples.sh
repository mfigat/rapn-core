#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<EOF
Usage: $0 [OPTIONS]

Run all RAPN examples using:
  rapn-draw net.yaml --steps N
  rapn net.yaml --steps N

Options:
  --root-dir DIR    Root directory with examples (default: \$HOME/rapn_test)
  --steps N         Number of simulation steps (default: 100)
  --jobs N          Parallel jobs (default: 1)
  -h, --help        Show this help message

Example:
  $0 --root-dir \$HOME/rapn_test --steps 1000 --jobs 4
EOF
}

ROOT_DIR="${HOME}/rapn_test"
STEPS="100"
JOBS="1"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --root-dir|--out-dir)
      ROOT_DIR="$2"
      shift 2
      ;;
    --steps)
      STEPS="$2"
      shift 2
      ;;
    --jobs)
      JOBS="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1"
      usage
      exit 1
      ;;
  esac
done

if [[ ! -d "$ROOT_DIR" ]]; then
  echo "Directory does not exist: $ROOT_DIR"
  exit 1
fi

mapfile -t NET_FILES < <(find "$ROOT_DIR" -type f -name "net.yaml" | sort)

TOTAL="${#NET_FILES[@]}"
PASSED=0
FAILED=0

PASSED_EXAMPLES=()
FAILED_EXAMPLES=()
FAILED_LOGS=()

if [[ "$TOTAL" -eq 0 ]]; then
  echo "No net.yaml files found in: $ROOT_DIR"
  exit 1
fi

echo "=== RAPN Example Runner ==="
echo "Root:  $ROOT_DIR"
echo "Steps: $STEPS"
echo "Jobs:  $JOBS"
echo "Total: $TOTAL"
echo "Logs:  each example directory / run.log"
echo

draw_progress() {
  local current="$1"
  local total="$2"
  local width=30

  local percent=$(( current * 100 / total ))
  local filled=$(( current * width / total ))
  local empty=$(( width - filled ))

  local bar=""
  for ((i=0; i<filled; i++)); do bar+="#"; done
  for ((i=0; i<empty; i++)); do bar+="-"; done

  printf "[%s] %3d%% (%d/%d)\n" "$bar" "$percent" "$current" "$total"
}

run_single() {
  local net_file="$1"
  local steps="$2"

  local example_dir
  example_dir="$(dirname "$net_file")"

  (
    cd "$example_dir" || exit 1

    echo "Working directory: $example_dir"
    echo "Command: rapn-draw net.yaml --steps $steps"
    rapn-draw net.yaml --steps "$steps"

    echo
    echo "Command: rapn --config run.yaml"
    rapn --config run.yaml
  )
}

run_parallel() {
  local net_file="$1"
  local steps="$2"

  local example_dir
  local log_file

  example_dir="$(dirname "$net_file")"
  log_file="$example_dir/run.log"

  : > "$log_file"

  if run_single "$net_file" "$steps" > "$log_file" 2>&1; then
    echo "PASS::$example_dir::$log_file"
  else
    echo "FAIL::$example_dir::$log_file"
  fi
}

export -f run_single
export -f run_parallel

if [[ "$JOBS" -eq 1 ]]; then
  CURRENT=0

  for net_file in "${NET_FILES[@]}"; do
    CURRENT=$((CURRENT + 1))

    example_dir="$(dirname "$net_file")"
    log_file="$example_dir/run.log"
    : > "$log_file"

    echo
    echo "----------------------------------------"
    draw_progress "$CURRENT" "$TOTAL"
    echo "[RUN] $example_dir"
    echo "Log: $log_file"
    echo "----------------------------------------"

    run_single "$net_file" "$STEPS" 2>&1 | tee "$log_file"
    status=${PIPESTATUS[0]}

    if [[ "$status" -eq 0 ]]; then
      PASSED=$((PASSED + 1))
      PASSED_EXAMPLES+=("$example_dir")
      echo "[PASS] $example_dir"
    else
      FAILED=$((FAILED + 1))
      FAILED_EXAMPLES+=("$example_dir")
      FAILED_LOGS+=("$log_file")
      echo "[FAIL] $example_dir"
      echo "Log: $log_file"
    fi
  done

else
  echo "Running in parallel..."

  tmp_results="$(mktemp)"

  printf "%s\n" "${NET_FILES[@]}" | \
    xargs -P "$JOBS" -I{} bash -c 'run_parallel "$@"' _ {} "$STEPS" \
    >> "$tmp_results"

  while IFS= read -r line; do
    status="${line%%::*}"
    rest="${line#*::}"
    example="${rest%%::*}"
    log_file="${rest#*::}"

    if [[ "$status" == "PASS" ]]; then
      PASSED=$((PASSED + 1))
      PASSED_EXAMPLES+=("$example")
    else
      FAILED=$((FAILED + 1))
      FAILED_EXAMPLES+=("$example")
      FAILED_LOGS+=("$log_file")
    fi
  done < "$tmp_results"

  rm -f "$tmp_results"
fi

echo
echo "----------------------------------------"
echo "Passed examples:"
echo "----------------------------------------"
for example in "${PASSED_EXAMPLES[@]}"; do
  echo "  [OK] $example"
done

if [[ "$FAILED" -gt 0 ]]; then
  echo
  echo "----------------------------------------"
  echo "Failed examples:"
  echo "----------------------------------------"

  for i in "${!FAILED_EXAMPLES[@]}"; do
    echo "  [FAIL] ${FAILED_EXAMPLES[$i]}"
    echo "    log: ${FAILED_LOGS[$i]}"
  done
fi

echo
echo "========================================"
echo "Summary"
echo "========================================"
echo "Total:  $TOTAL"
echo "Passed: $PASSED"
echo "Failed: $FAILED"
echo "Logs:   each example directory / run.log"

if [[ "$FAILED" -gt 0 ]]; then
  exit 1
fi

echo
echo "All examples finished successfully."