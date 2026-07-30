#!/usr/bin/env bash
# Snapforge orchestrator (Luffy-style): plan → render → verify.
#
# Env / args:
#   REPO_PATH or first arg          local checkout
#   SNAPFORGE_PROMPT or -p          user intent (required)
#   OPENROUTER_API_KEY              for --hermes
#   OUT_DIR                         default: .snapforge-out
#   SNAPFORGE_HERMES=1              enable Hermes/OpenRouter planning
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="${ROOT}/.venv/bin:${HOME}/.local/bin:${HOME}/.hermes/bin:${PATH}"

# load .env
if [[ -f "$ROOT/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/.env"
  set +a
fi

REPO_PATH="${REPO_PATH:-}"
PROMPT="${SNAPFORGE_PROMPT:-}"
OUT_DIR="${OUT_DIR:-$ROOT/.snapforge-out}"
THEME="${THEME:-dracula}"
MAX_SNIPPETS="${MAX_SNIPPETS:-8}"
RENDERER="${RENDERER:-auto}"
USE_HERMES="${SNAPFORGE_HERMES:-0}"

usage() {
  cat <<EOF
Usage: $0 -r <repo-path> -p "<user prompt>" [-o out-dir] [--hermes]

Examples:
  $0 -r ~/src/odoo -p "ORM create/write for a conference deck"
  SNAPFORGE_HERMES=1 $0 -r ./odoo -p "HTTP request lifecycle cards"
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -r|--repo) REPO_PATH="$2"; shift 2 ;;
    -p|--prompt) PROMPT="$2"; shift 2 ;;
    -o|--out) OUT_DIR="$2"; shift 2 ;;
    --hermes) USE_HERMES=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown arg: $1" >&2; usage; exit 2 ;;
  esac
done

[[ -n "$REPO_PATH" ]] || { echo "REPO_PATH required" >&2; usage; exit 2; }
[[ -n "$PROMPT" ]] || { echo "PROMPT required" >&2; usage; exit 2; }
[[ -d "$REPO_PATH" ]] || { echo "Not a directory: $REPO_PATH" >&2; exit 2; }

mkdir -p "$OUT_DIR"
export PYTHONPATH="${ROOT}/src${PYTHONPATH:+:$PYTHONPATH}"

ARGS=(build "$REPO_PATH" -p "$PROMPT" -o "$OUT_DIR" --theme "$THEME" --max-snippets "$MAX_SNIPPETS" --renderer "$RENDERER" --agent-root "$ROOT")
if [[ "$USE_HERMES" == "1" ]]; then
  ARGS+=(--hermes)
fi

echo "::notice::Snapforge · repo=$REPO_PATH out=$OUT_DIR hermes=$USE_HERMES" >&2
python3 -m snapforge.cli "${ARGS[@]}"
