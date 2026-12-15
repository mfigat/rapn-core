#!/usr/bin/env bash
set -uo pipefail

usage() {
  cat <<EOF
Usage: $0 [OPTIONS]

Generate all RAPN templates into a target directory.

Options:
  --out-dir DIR     Output directory (default: \$HOME/rapn_test)
  -h, --help        Show this help message

Example:
  $0 --out-dir \$HOME/my_examples
EOF
}

RAPN_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TEMPLATES_DIR="$RAPN_ROOT/src/rapn/templates"

OUT_DIR="${HOME}/rapn_test"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out-dir)
      OUT_DIR="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1"
      echo
      usage
      exit 1
      ;;
  esac
done

mkdir -p "$OUT_DIR"

mapfile -t YAML_FILES < <(
  find "$TEMPLATES_DIR" -type f \
    -name "*.yaml" \
    ! -name "*_template.yaml" \
    ! -name "template.yaml" \
    ! -path "*/subnetworks/*" \
    | sort
)

TOTAL="${#YAML_FILES[@]}"
PASSED=0
FAILED=0
CURRENT=0

if [[ "$TOTAL" -eq 0 ]]; then
  echo "No templates found in: $TEMPLATES_DIR"
  exit 1
fi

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

FAILED_TEMPLATES=()

echo "=== RAPN Template Generator ==="
echo "Templates: $TEMPLATES_DIR"
echo "Output:    $OUT_DIR"
echo "Total:     $TOTAL"
echo

for yaml_file in "${YAML_FILES[@]}"; do
  CURRENT=$((CURRENT + 1))

  rel_path="${yaml_file#$TEMPLATES_DIR/}"
  template_name="${rel_path%.yaml}"
  target="$OUT_DIR/$template_name"

  echo
  draw_progress "$CURRENT" "$TOTAL"
  echo "[GEN] $template_name"

  mkdir -p "$(dirname "$target")"

  rapn-init --template "$template_name" "$target"
  status=$?

  if [[ "$status" -eq 0 ]]; then
    PASSED=$((PASSED + 1))
    echo "[OK]  $template_name"
  else
    FAILED=$((FAILED + 1))
    FAILED_TEMPLATES+=("$template_name")
    echo "[ERR] $template_name"
  fi
done

echo
echo "========================================"
echo "Summary"
echo "========================================"
echo "Total:  $TOTAL"
echo "OK:     $PASSED"
echo "Failed: $FAILED"

if [[ "$FAILED" -gt 0 ]]; then
  echo
  echo "Failed templates:"
  for t in "${FAILED_TEMPLATES[@]}"; do
    echo "  - $t"
  done
  exit 1
fi

echo
echo "All templates generated successfully."