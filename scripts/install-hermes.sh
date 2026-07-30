#!/usr/bin/env bash
# Optional: install Nous Research Hermes Agent CLI.
set -euo pipefail
if command -v hermes >/dev/null 2>&1; then
  echo "hermes already installed: $(command -v hermes)"
  hermes --version 2>/dev/null || true
  exit 0
fi
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
export PATH="${HOME}/.local/bin:${HOME}/.hermes/bin:${PATH}"
command -v hermes >/dev/null 2>&1 || {
  echo "hermes install failed" >&2
  exit 1
}
echo "hermes: $(command -v hermes)"
