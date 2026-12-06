# Group 18 — presentation prep plan (8 Dec 2026)

**Target talk time:** ~10 minutes (plan for **4 groups × 60 min** → ~15 min slots; leave ~3–5 min for handover and questions).

**Q&A:** Not mentioned in the coursework brief or presentation rubric. Assume staff may ask questions **after** your slot or during transitions — prepare 30-second answers (see speaker notes). Do not pad the talk to fill 15 minutes.

**Marking focus:** Approach and understanding (rubric), not slide polish. All four members speak.

---

## Branch strategy (after merge to `main`)

- **`main`:** normal week-2+ development (Laymoi/Ghiles ownership of search/knowledge integration).
- **`presentation`:** short-lived — wired `MyAgent`, slide evidence, deck tweaks; merge or cherry-pick after 8 Dec, or abandon once `main` catches up.

**Live demo:** **not** required by the rubric. Optional smoke games are sanity only; slide 12 honesty slide — not the evidence story (protocol on slide 11).

## Phase 0 — Git merge (done on `main`)

Branches merged:

- `origin/ghiles` — knowledge (tactics, bridges, evaluate, opening) + tests
- `origin/feat/search-mcts` — `FastBoard`, UCT MCTS, `best_move`

Post-merge fixes on integration branch:

- `knowledge/grid.py` — missing `EMPTY`/`RED`/`BLUE`, `my_colour`, `other()` typo
- `knowledge/bridges.py` — blue right-edge carrier tuple

**Verify:** `python3 -m pytest agents/Group018/tests -q` → **75 passed**

### Commands you run (merge into `main` and push)

From repo root, with a clean tree (stash unrelated edits if needed):

```bash
git status
git stash push -m "wip" -- docs/WEEK1-TASKS.md
```

```bash
git checkout main
git merge integration/stage1-merge
```

```bash
git push origin main
```

If `git fetch` / `git push` fails (SSH), fix GitHub auth locally, then:

```bash
git fetch origin
git merge integration/stage1-merge
git push origin main
```

Optional: delete integration branch after push:

```bash
git branch -d integration/stage1-merge
git push origin --delete integration/stage1-merge
```

**Conflict help:** If Git stops on `board_state.py`, keep **both** the TODO comment from `ghiles` and your `main` logic — discard conflict markers only.

---

## Phase 1 — Integration for demo (before slides finalised)

| Step | Owner | Done when |
|------|--------|-----------|
| Wire `MyAgent.make_move`: opening/swap → tactical → MCTS + time budget | Abs | Plays legal moves vs `NaiveAgent` |
| Export `knowledge` API in `knowledge/__init__.py` if needed | Abs/Ghiles | Clean imports from `MyAgent` |
| Smoke: 5 games vs `NaiveAgent`, no CRASH/TIMEOUT | Any | Logged in group chat |
| Optional evidence slide: pytest count + smoke outcome | Abs | Numbers on slide 11 |

Not required for Monday: bench CSV, teacher, CNN student (present as **planned** Stage 2–3).

---

## Phase 2 — Slide assets (~10 min deck)

**Primary structure:** rubric order (Approach → Understanding → Extras → Evidence) — see [`2026-12-08-rubric-aligned-outline.md`](./2026-12-08-rubric-aligned-outline.md).  
**Research:** [`docs/research/2026-12-06-presentation-rubric-maximization-research.md`](../../docs/research/2026-12-06-presentation-rubric-maximization-research.md).

| Deliverable | Path |
|-------------|------|
| **Rubric-aligned outline (canonical)** | [`2026-12-08-rubric-aligned-outline.md`](./2026-12-08-rubric-aligned-outline.md) |
| Slide source (rubric Blocks A→D) | [`2026-12-08-slides.md`](./2026-12-08-slides.md) |
| Speaker notes (~9:30) | [`2026-12-08-speaker-notes.md`](./2026-12-08-speaker-notes.md) |
| Google Slides / Gemini prompts | [`2026-12-08-google-slides-gemini-prompt.md`](./2026-12-08-google-slides-gemini-prompt.md) |

**Build slides:** Upload `slides.md` + research memo to Drive → Gemini **Prompt A** in prompt pack → edit generated plan → QA checklist. Diagrams: hex constraints, stage pipeline, MCTS loop, bridge, teacher→student.

**Cut list if running long:** Slide 10 (Stage 3 detail), extra literature row on slide 5.

---

## Phase 3 — Rehearsal (Sun 7 / Mon 8 morning)

| Time | Activity |
|------|----------|
| 30 min | Dry run with timer — aim **9:30** finish |
| 15 min | Q&A drill (4 questions in speaker notes) |
| 10 min | Assign who advances slides; backup PDF export |

---

## Phase 4 — After presentation (journal alignment)

- Repeat experiment protocol in group diary when bench lands.
- Final statement (18 Dec) reuses same literature→decision narrative.

---

## Rubric checklist (quick)

- [ ] **Approach 50%** — staged MCTS + Hex knowledge + distillation plan
- [ ] **Understanding 30%** — UCT, bridges/VC, eval, swap, constraints
- [ ] **Extras 0–10%** — `FastBoard`, modular layout, tests
- [ ] **Evidence 0–10%** — papers tied to decisions + pytest/smoke numbers
- [ ] **Everyone speaks**