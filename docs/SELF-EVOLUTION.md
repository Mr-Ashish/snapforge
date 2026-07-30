# Self-evolution (Hermes)

Snapforge is designed to improve selection quality via
[hermes-agent-self-evolution](https://github.com/NousResearch/hermes-agent-self-evolution).

## Suggested loop

1. Collect plan quality evals: for a fixed set of `(repo, prompt)` pairs, score whether snippet paths answer the prompt.
2. Evolve `skills/snap-repo-visuals/SKILL.md` and/or `agent/snap-prompt.md` with GEPA.
3. Gate: unit tests + `snapforge e2e` must pass before merge.

```bash
git clone https://github.com/NousResearch/hermes-agent-self-evolution.git
# point HERMES_AGENT_REPO / skill path at this project’s skills/
```

Phase 1 of self-evolution (skill files) is the highest ROI for Snapforge.
