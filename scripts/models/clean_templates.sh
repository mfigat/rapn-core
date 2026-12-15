#!/usr/bin/env bash
set -euo pipefail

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
      echo "Usage: $0 [--out-dir DIR]"
      exit 0
      ;;
    *)
      echo "Unknown argument: $1"
      exit 1
      ;;
  esac
done

if [[ ! -d "$OUT_DIR" ]]; then
  echo "Output directory does not exist: $OUT_DIR"
  exit 0
fi

mapfile -t YAML_FILES < <(
  find "$TEMPLATES_DIR" -type f -name "*.yaml" \
    ! -path "*/subnetworks/*" \
    | sort
)

echo "Cleaning generated template directories in: $OUT_DIR"
echo

REMOVED=0
SKIPPED=0

# Collect parent directories for generated templates.
PARENT_DIRS=()

for yaml_file in "${YAML_FILES[@]}"; do
  rel_path="${yaml_file#$TEMPLATES_DIR/}"
  template_name="${rel_path%.yaml}"
  target="$OUT_DIR/$template_name"

  parent_dir="$(dirname "$target")"
  PARENT_DIRS+=("$parent_dir")

  if [[ -d "$target" ]]; then
    echo "[DEL] $target"
    rm -rf "$target"
    REMOVED=$((REMOVED + 1))
  else
    echo "[SKIP] $target"
    SKIPPED=$((SKIPPED + 1))
  fi
done

echo
echo "Removing empty template parent directories..."

# Remove duplicate parent paths.
mapfile -t UNIQUE_PARENTS < <(printf "%s\n" "${PARENT_DIRS[@]}" | sort -u)

for dir in "${UNIQUE_PARENTS[@]}"; do
  # Walk upward until OUT_DIR, removing empty directories.
  while [[ "$dir" != "$OUT_DIR" ]]; do
    if [[ -d "$dir" && -z "$(ls -A "$dir")" ]]; then
      echo "[RMDIR] $dir"
      rmdir "$dir"
      dir="$(dirname "$dir")"
    else
      break
    fi
  done
done

echo
echo "Summary"
echo "Removed: $REMOVED"
echo "Skipped: $SKIPPED"
echo "Non-template directories untouched."