#!/usr/bin/env bash
# Create Week 1 tasks from docs/WEEK1-TASKS.md on GitHub.
# Requires: gh auth, Issues enabled on ghilou05/COMP34111-AI-Games-Hex
# Run from anywhere: bash docs/scripts/import-week1-github-issues.sh

set -euo pipefail
REPO=ghilou05/COMP34111-AI-Games-Hex

if [ "$(gh api "repos/${REPO}" --jq .has_issues)" != "true" ]; then
  echo "Issues are still disabled on ${REPO}."
  echo "Enable Issues under Settings → General → Features."
  exit 1
fi

BASE="Reference: docs/WEEK1-TASKS.md and docs/research/2026-11-26-four-week-team-plan.md"

# --- Owner A (merged on abs/stage1 / PR #1 — close after merge) ---
gh issue create --repo "$REPO" --title "[W1][A] Docker amd64 + team dev setup" \
  --label "week-1,stage-1,owner-A" \
  --body "${BASE}

**Acceptance:** All four run \`python3 Hex.py\` vs Naive in amd64 Docker.

**Status:** Done — see docs/GROUP018-DEV.md (close after PR #1 merged)."

gh issue create --repo "$REPO" --title "[W1][A] Scaffold agents/Group018" \
  --label "week-1,stage-1,owner-A" \
  --body "${BASE}

**Acceptance:** \`check_submission.py 18\` finds folder + cmd.txt.

**Status:** Done in agents/Group018/ (close after PR #1 merged)."

gh issue create --repo "$REPO" --title "[W1][A] core.BoardState + GROUP018-CONTRACT v0.1" \
  --label "week-1,stage-1,owner-A" \
  --body "${BASE}

**Acceptance:** Round-trip tests; docs/GROUP018-CONTRACT.md on main by Wed W1.

**Status:** Done — agents/Group018/core/, tests/test_core.py (close after PR #1 merged)."

gh issue create --repo "$REPO" --title "[W1][A] MyAgent legal play vs NaiveAgent" \
  --label "week-1,stage-1,owner-A" \
  --body "${BASE}

**Acceptance:** Both colours; no CRASH/TIMEOUT/BAD_MOVE.

**Status:** Done — passes check_submission.py 18 (close after PR #1 merged)."

# --- Open work (B/C/D) ---
gh issue create --repo "$REPO" --title "[W1][B] search/ skeleton MCTS (UCT, random rollouts)" \
  --label "week-1,stage-1,owner-B" \
  --body "${BASE}

**Owner:** Laymoi

**Acceptance:** \`search/best_move\` per docs/GROUP018-CONTRACT.md; 10 games without crash.

**Depends on:** core API on main (PR #1)."

gh issue create --repo "$REPO" --title "[W1][B+C] Agree Stage 1 time-budget constants" \
  --label "week-1,stage-1,owner-B,owner-C" \
  --body "${BASE}

**Owners:** Laymoi + Ghiles

**Acceptance:** Documented in config.py + group minutes (pre-flight #10): book ~0s, typical 1–2s, boost on tight eval."

gh issue create --repo "$REPO" --title "[W1][C] Root win/block in knowledge/" \
  --label "week-1,stage-1,owner-C" \
  --body "${BASE}

**Owner:** Ghiles

**Acceptance:** \`tactical_move\` — unit tests win in 1, block in 1."

gh issue create --repo "$REPO" --title "[W1][C] bench/ harness stub (optional W1)" \
  --label "week-1,stage-1,owner-C" \
  --body "${BASE}

**Owner:** Ghiles

**Acceptance:** CLI can run a scripted series from config paths."

gh issue create --repo "$REPO" --title "[W1][D] ML schema + empty policy_prior loader" \
  --label "week-1,stage-1,owner-D" \
  --body "${BASE}

**Owner:** Idris

**Acceptance:** \`ml/\` stub; \`USE_STUDENT=False\`; not required for legal play."

gh issue create --repo "$REPO" --title "[W1][D] Pre-flight spike: NaiveAgent timings + check_submission" \
  --label "week-1,stage-1,owner-D" \
  --body "${BASE}

**Owner:** Idris + one other

**Acceptance:** Naive vs self mean move times; dry-run check_submission notes in journal/chat."

echo "Created 10 Week 1 issues on ${REPO}. Close A issues #1–#4 after PR #1 merges."