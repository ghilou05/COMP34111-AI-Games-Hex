# Group 18 — speaker notes (target **9:30** talk + buffer)

**Total slides:** 13 (drop slide 12 in rehearsal if over 10:00).

| Speaker | Slides | ~Time |
|---------|--------|-------|
| Abdullah | 1–2, 3 (partial), 4, 11, 13 | ~3:30 |
| Laymoi | 7–8 | ~2:30 |
| Ghiles | 9–10 | ~2:30 |
| Idris | 12 | ~1:30 |
| All | 5–6 | ~1:00 shared |

Use **9:30** as the internal stopwatch target.

---

## Slide 1 — Title (~0:30) · Abdullah

**Say:** We’re Group 18. Our bot combines Monte Carlo tree search with Hex-specific knowledge, following the MoHex research line. We also plan optional offline distillation into a small student network, used only as a search prior if experiments justify it. We’ll each cover a slice of that pipeline.

**Don’t:** Read the bullet list verbatim.

---

## Slide 2 — Constraints (~1:00) · Abdullah

**Say:** Hex is a connection game on 11×11. Red connects top to bottom, Blue left to right. The coursework engine gives us five minutes total per player, eight CPUs, and we cannot search while the opponent thinks. The pie rule means Blue can swap on turn two, so openings are part of the AI problem, not just search depth.

**Point at:** board diagram and table.

---

## Slide 3 — Staged roadmap (~1:00) · Abdullah

**Say:** We staged work so we always have something submittable. Stage one is parallel MCTS plus tactics, bridge saving, evaluation, and opening policy — that’s the 14 December safety submit. Stage two is our own slow MCTS generating training data; stage two-b trains a small student. Stage three reinforcement learning is stretch only. The config flag `USE_STUDENT` defaults off so we never risk illegal play or regressions at marking time.

---

## Slide 4 — Architecture (~1:00) · Abdullah

**Say:** One public class, `MyAgent`, calls internal packages. Core owns board copies and legality. Knowledge answers “must I respond now?” and “how good is this position?” Search owns UCT. Machine learning is optional and loaded only if we enable the flag. This layout let four people work on branches without breaking submission checks.

---

## Slide 5 — Literature → decisions (~0:45) · **Anyone** (rehearse handoff)

**Abdullah opens:** We’re not listing papers for marks — each citation changed a design choice.

**Ghiles:** MoHex convinced us that Hex programs need virtual-connection style knowledge, not raw simulation count. We implemented bridges first rather than porting full H-search.

**Laymoi:** Two-distance literature informs our evaluator and future rollout bias; we shipped a simpler distance model first because it’s testable in isolation.

**Idris:** MoHex 2.0 and Gao’s CNN work justify a student prior at the root, not neural inference inside every rollout — that would blow our time budget.

---

## Slide 6 — Move pipeline (~0:45) · Laymoi or Abdullah

**Say:** Each turn: handle swap rules and booked openings; then immediate win or block; only then run MCTS for whatever time the clock allows. Later, an optional prior reshapes root child order — never the legality layer.

**Gesture:** top-to-bottom flow on slide.

---

## Slide 7 — MCTS (~1:30) · Laymoi

**Say:** Standard UCT loop: select by upper confidence bound, expand one new child, random rollout, backpropagate wins. We use exploration constant 1.4 as a starting point — we’ll compare alternatives once batch games run. Search is anytime: we loop until the per-move budget expires, but we always complete the current iteration so the tree isn’t left inconsistent. `best_move` converts engine state to a fast board, runs search, returns coordinates.

**If asked:** RAVE / progressive bias — planned after bridge playouts are wired into rollouts.

---

## Slide 8 — FastBoard (~1:00) · Laymoi

**Say:** `BoardState` deep-copies engine tiles — correct for one move per turn, too heavy inside thousands of rollouts. FastBoard is a flat integer array with a precomputed neighbour table. Rollouts copy one list, play random moves, test Red connectivity with a DFS from the top row. That’s our main software-engineering optimisation so far.

---

## Slide 9 — Hex knowledge (~1:30) · Ghiles

**Say:** Tactics scan empty cells for immediate win or single-threat block — O(n²) but only once at the root. Bridges are the smallest virtual connection: two stones sharing carrier cells; if the opponent cuts one carrier, we play the other. Edge bridges attach to the board edge the same way. Evaluation uses shortest-path “distance to connect” from each edge; positive score means we’re closer. We’ll use closeness to allocate more time when the game is tight — not learned, rule-based time management.

**Visual:** sketch bridge with two carrier cells on board edge.

---

## Slide 10 — Openings (~1:00) · Ghiles

**Say:** Red avoids handing Blue an easy swap by not autoplaying the centre. Blue swaps only on turn two when Red’s first move is strategically strong — we encode that with edge-distance heuristics from Hex opening literature. Tests lock swap to turn two only so we don’t illegal-move ourselves out of marks.

---

## Slide 11 — Evidence (~1:00) · Abdullah

**Say honestly:** We don’t yet have hundred-game win-rate tables — that’s scheduled this week with the bench module. We do have seventy-five automated tests across tactics, bridges, evaluation, and openings, and we’ve merged search and knowledge branches with those tests passing. Our committed protocol is at least one hundred games both colours, seeded CSV logs, and A/B comparison before we enable the student prior.

**Do not:** Claim win rates you haven’t measured.

---

## Slide 12 — Student pipeline (~1:30) · Idris

**Say:** Teacher is our own slow MCTS on many positions — no external engine until staff confirm policy. Student is a small CNN or pattern map trained offline in Colab; at match time it only suggests root move priors. If latency or strength doesn’t improve in A/B, we ship Stage one only. Reinforcement fine-tuning is optional week-four stretch.

---

## Slide 13 — Close (~0:30) · All

**Abdullah:** Staged plan, literature-backed, submission-safe.  
**Laymoi:** Fast anytime search.  
**Ghiles:** Hex tactics and connections.  
**Idris:** Optional distillation with fallback.  

**Say:** Happy to take questions.

---

## Q&A prep (not timed into 10 min)

| Question | Short answer |
|----------|----------------|
| Why not full MoHex / VCs? | Time and team size; bridges + tactics give most of the idea; full H-search is out of scope. |
| Why not AlphaZero? | Training and integration risk; CPU-only marking; we distil into a small prior instead. |
| What experiments changed parameters? | C and openings validated by unit tests; UCT C and win-rate A/B planned with bench this week. |
| What if student is slower? | Root-only, flag off by default; speed column in CSV before enable. |
| What’s implemented today? | MCTS + knowledge modules merged; agent glue and benchmarks in progress. |

---

## Presentation craft (applied)

- **Slides:** keywords + diagrams; no paragraphs.
- **You:** explain mechanisms and *why*, link back to rubric (literature, testing, optimisation).
- **Pace:** ~45–60 s per slide; skip slide 12 if behind at 8:00.
- **Handoffs:** name the next speaker (“Laymoi will cover search”).