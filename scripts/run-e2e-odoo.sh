#!/usr/bin/env bash
# E2E: visual pack for Odoo (local checkout) + user prompt.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Prefer existing local odoo checkouts from experiments
CANDIDATES=(
  "${ODOO_PATH:-}"
  "$HOME/Documents/experiments/odoo-luffy-e2e"
  "$HOME/Documents/experiments/odoo"
  "/tmp/odoo-snapforge"
)

REPO=""
for c in "${CANDIDATES[@]}"; do
  [[ -z "$c" ]] && continue
  if [[ -d "$c/odoo" || -f "$c/odoo-bin" || -d "$c/.git" ]]; then
    REPO="$c"
    break
  fi
done

if [[ -z "$REPO" ]]; then
  echo "No local Odoo checkout found. Set ODOO_PATH=..." >&2
  echo "Attempting shallow clone of odoo/odoo (sparse-ish)…" >&2
  REPO="/tmp/odoo-snapforge"
  if [[ ! -d "$REPO/.git" ]]; then
    git clone --depth 1 --filter=blob:none --sparse https://github.com/odoo/odoo.git "$REPO"
    git -C "$REPO" sparse-checkout set odoo/orm odoo/http.py odoo/modules odoo/cli odoo-bin README.md
  fi
fi

OUT="${OUT_DIR:-$ROOT/docs/showcase/e2e-odoo}"
PROMPT="${SNAPFORGE_PROMPT:-Explain the Odoo ORM model lifecycle (create/write) and HTTP request entry for a technical conference deck with code cards}"

export OUT_DIR="$OUT"
export SNAPFORGE_PROMPT="$PROMPT"
export REPO_PATH="$REPO"
# Optional Hermes if key present
if [[ -n "${OPENROUTER_API_KEY:-}" && "${SNAPFORGE_HERMES:-1}" == "1" ]]; then
  export SNAPFORGE_HERMES=1
else
  export SNAPFORGE_HERMES=0
fi

# Prefer hermes planning when available; always verify offline path too
mkdir -p "$OUT"
chmod +x "$ROOT/scripts/"*.sh

echo "E2E repo=$REPO" >&2
echo "E2E prompt=$PROMPT" >&2

# 1) Offline keyword path (must always pass)
export PYTHONPATH="${ROOT}/src${PYTHONPATH:+:$PYTHONPATH}"
python3 -m snapforge.cli e2e "$REPO" \
  -p "$PROMPT" \
  -o "${OUT}-offline" \
  --renderer pillow \
  --max-snippets 6 \
  --agent-root "$ROOT"

# 2) Hermes/OpenRouter path when key available
if [[ -n "${OPENROUTER_API_KEY:-}" ]]; then
  set +e
  python3 -m snapforge.cli e2e "$REPO" \
    -p "$PROMPT" \
    -o "${OUT}-hermes" \
    --renderer pillow \
    --max-snippets 6 \
    --hermes \
    --agent-root "$ROOT" \
    --hermes-timeout 240
  HERMES_RC=$?
  set -e
  if [[ $HERMES_RC -ne 0 ]]; then
    echo "WARN: hermes e2e failed (rc=$HERMES_RC); offline path already passed" >&2
  fi
fi

# Publish primary showcase from offline (stable) or hermes if better
if [[ -f "${OUT}-hermes/manifest.json" ]]; then
  rm -rf "$OUT"
  cp -R "${OUT}-hermes" "$OUT"
else
  rm -rf "$OUT"
  cp -R "${OUT}-offline" "$OUT"
fi

python3 - <<'PY' "$OUT"
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
m = json.loads((out / "manifest.json").read_text())
assert m.get("ok"), m
assert len(m.get("assets") or []) >= 3
print("E2E SHOWCASE OK", out, "assets=", len(m["assets"]))
PY

echo "E2E complete → $OUT" >&2
