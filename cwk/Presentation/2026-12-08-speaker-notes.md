# Group 18 — speaker notes (rubric-aligned)

**Target:** **9:30** talk (+ Q&A if any) · **13 live slides** (skip slide 14 references in the room).  
**Outline:** [`2026-12-08-rubric-aligned-outline.md`](./2026-12-08-rubric-aligned-outline.md) · **Script core:** research memo §3.  
**Slides:** [`2026-12-08-slides.md`](./2026-12-08-slides.md)

| Speaker | Slides | ~Time |
|---------|--------|-------|
| Abdullah | 1–3, 8–10, 12–13 | ~4:15 |
| Laymoi | 4 (+ engineering row on 9) | ~2:15 |
| Ghiles | 5, 11 (+ algorithm row on 9) | ~2:30 |
| Idris | 6–7 (+ student row on 9) | ~2:00 |
| Shared | 9 (handoffs) | ~0:30 |

**Pace:** ~40–50 s/slide average; slides 4–6 carry extra understanding — do not rush the “why.”

**Handoffs:** Name the next speaker. Example: “Ghiles will explain where Hex knowledge sits relative to rollouts.”

---

## Slide 1 — Title (~0:25) · Abdullah

**Say:** We are Group 18. We are presenting our **planned approach** to a competitive 11×11 Hex agent under coursework constraints: five minutes per player, eight CPUs, no GPU. The plan follows the published MoHex research line, but we are deliberately selective about what we implement. Laymoi covers search, Ghiles Hex knowledge, Idris the optional learning loop.

**Don’t:** Demo code or claim tournament strength.

---

## Slide 2 — Constraints (~0:50) · Abdullah

**Say:** Hex has a huge branching factor and no hand-crafted evaluation like chess. Strong programs for fifteen years have been MCTS players with Hex-specific knowledge. Our constraints force architecture: we need **anytime** search because the clock is finite; we use **root parallelism** because we get eight cores and cannot ponder on the opponent’s turn; the **pie rule** means openings and swap policy are part of the AI, not an afterthought. No GPU means we cannot put a CNN at every node — any learning must be cheap at match time.

**Point at:** table rows as you speak.

---

## Slide 3 — Staged plan (~0:55) · Abdullah

**Say:** We staged work so we always have something submittable by the **real deadline — Friday 18 December, 2 p.m.** — bot plus signed approach PDF. Stage one is parallel MCTS plus tactics, VC-lite bridges, evaluation, and opening policy; that is what we ship even if later stages slip. Monday **14 December** is only the optional **dry-run**: if we submit early, staff check the bot runs on their machine — it is not the final due date. Stage two is our **own** slow search as a teacher. Stage two-b trains a small student on root visit distributions. Stage three is stretch RL only if two-b wins A/B. `USE_STUDENT` defaults off.

---

## Slide 4 — Stage 1 search (~1:45) · Laymoi

**Say (Approach):** The core loop is UCT on a fast board. Eight workers each run independent trees; we merge visit counts at the root so we avoid lock contention on a shared tree — Chaslot et al. report root parallelization as a strong multicore strategy. Rollouts shuffle-fill empty cells and check connectivity **once** at the end, as Arneson et al. describe — that is cheaper and statistically equivalent for winners. The **only** rollout tactic we commit to is **savebridge**: if the opponent cuts one carrier of a two-bridge, we reply on the other. MoHex’s ablation suggests that alone is worth on the order of **a hundred Elo**, while putting heavier connection reasoning **inside** rollouts made play **worse** in their experiments.

**Say (Understanding U1):** UCT is an anytime bandit planner: we can stop at the deadline and still trust the tree. We return the **most-visited** child, not the highest mean win rate, because visits are stabler for rare children — MoHex 2.0 only **extends** search when those two disagree.

**If asked:** RAVE is optional — shuffle-fill gives AMAF for free; we will A/B RAVE on/off (E3).

---

## Slide 5 — Hex layer (~1:50) · Ghiles

**Say (Approach):** Before MCTS we scan for immediate win or single-threat block. Bridges are **virtual connections of depth two**: two stones with two empty carriers; the opponent cannot cut both. Anshelevich formalises that; we implement a **VC-lite** — bridges and edge templates with a **per-node time budget**, not full hierarchical H-search, which is incomplete and slow. Evaluation starts as one-distance BFS to connecting edges; we plan a **two-distance** upgrade from Queenbee: use the second-best neighbour distance so a centre stone does not falsely look harmless and so two-bridges are respected implicitly. Pawlewicz et al. warn that full VC sets can **explode** and cripple MCTS at tournament limits — that justifies the cap.

**Say (Understanding U2–U3):** Knowledge is **expensive per rollout** but cheap **once per tree node**, which is why eval and VC-lite live in the tree, not in thousands of playouts. For time, we adopt MoHex 2.0’s **extend-on-unstable** rule: if the most-visited move is not the highest win-rate move, we spend **half** the remaining slice **once**, then still play the most-visited move.

**Openings:** HexWiki gives heuristics — never swap provably bad replies; swap centre overplays. Eleven-by-eleven openings are **unsolved**, so we validate our swap map with a **121-opening sweep** (E8).

---

## Slide 6 — Teacher & student (~1:35) · Idris

**Say (Approach):** The teacher is not Benzene — it is our stage-one engine at a higher simulation budget playing itself with opening randomisation. We store the **full root visit histogram** as the training target. Expert Iteration shows that beats one-hot labels and is the right object to imitate if the student will sit inside MCTS. The student is a pattern table first, optionally a small CNN; at match time it supplies **ρ** in MoHex 2.0’s progressive bias **PB ∝ ρ/√(n+1)** so early simulations follow the prior and later simulations override mistakes. Gao’s MoHex-CNN results are our **scale reference** — they used a GPU and beat MoHex 2.0 — we expect a smaller CPU root-only prior, adopted only if experiment E9 clears Tier B.

**Say (Understanding U4):** Guo et al. explicitly expect the net to be **weaker than** the planner; ExIt’s best imitator still lost many games to its teacher. That is why we never replace search with the net — only bias the root, with a hard fallback flag.

---

## Slide 7 — Stretch & ceiling (~0:45) · Idris

**Say:** Stage three is expert-iteration-style self-play fine-tuning **only** if the student prior already wins at equal clock in Tier B. MoHex-3HNN is the literature ceiling — policy and value inside the tree — but forward passes are milliseconds even on a GPU, which is incompatible with our marking setup. We cite AlphaGo Zero as the template for **how** people train, not as what we ship in December.

---

## Slide 8 — Exclusions (~0:50) · Abdullah

**Say:** We want markers to see **selectivity**, not ambition without bounds. Full H-search and DFPN solving are research-scale. GPU AlphaZero in the match loop is out of scope. We also **exclude** heavy rollout knowledge because the MoHex authors measured slowdown and sometimes harm. We are re-implementing a **high-ROI slice** of a fifteen-year line, not cloning MoHex.

---

## Slide 9 — Extras (~1:15) · All

**Abdullah (~25 s):** The extras band rewards speed engineering and advanced method features **in the plan** — implemented or credibly planned. Left column is our hot path: flat board, shuffle-fill rollouts, eight-way root parallel, JSONL logging. Right column is method: savebridge, optional RAVE, progressive bias, capped VC-lite, two-distance in the tree.

**Laymoi (~15 s):** One example — precomputed neighbour tables so each rollout step is array indexing, not graph allocation.

**Ghiles (~15 s):** One example — VC-lite capped per node so search never stalls in connection enumeration.

**Idris (~15 s):** One example — student invoked **once per move** at the root, not per expansion, so inference stays sub-second on CPU.

---

## Slide 10 — Five decision cards (~0:50) · Abdullah

**Say:** Evidence marks reward papers **used to decide**, not listed. Each row has three parts: a **design choice**, the **paper that motivated it**, and an **E-number** — that is our label for a **planned A/B match study** on *our* bot, logged in CSV as `exp_id`. We are not reproducing MoHex’s Elo tables; the paper is the reason we built the feature, and the A/B is how we will keep or drop it under our five-minute clock. Example: **E2** is random rollouts versus savebridge at **equal time**, hundreds of paired games — same idea Arneson tested in MoHex, different engine and hardware.

**Point at:** the footnote on the slide if markers look confused about E#.

---

## Slide 11 — Protocol (~0:55) · Ghiles

**Say:** Every **E-number** is the same shape: a hypothesis, two configurations arm A and B, usually we play the new build against the previous one, Tier A for fixed simulations and Tier B for fixed clock, enough games for a confidence interval, and a stop rule documented in the journal. We do not have comprehensive results for this talk — by design. The **match protocol** follows Hex papers: 121 openings times two colours is 242 games per round; Tier B matters because a tactic that wins at fixed sims but loses at equal time costs too much. CSV rows tie back to slide ten’s E IDs via `exp_id`.

**Optional footnote:** Unit tests prove module correctness; they are not substitutes for these matches.

---

## Slide 12 — Honesty (~0:40) · Abdullah

**Say:** We will not quote win rates we have not measured. After the presentation, the bench module runs E2, E4, E5, E8, and E9. We expect VC-lite to miss connections MoHex finds and our student to be smaller than published CNNs — saying that upfront is part of the approach grade.

---

## Slide 13 — Close (~0:35) · All

**Abdullah:** Staged MoHex-line plan with explicit exclusions.  
**Laymoi:** Anytime parallel search with cheap rollouts.  
**Ghiles:** Hex tactics, VC-lite, two-distance, protocol.  
**Idris:** Optional distillation with decaying prior and fallback.  

**Say (if closing on experiments):** E-numbers are planned A/B studies, not paper test IDs — slide ten links each to a citation; slide eleven defines how we run them.

**Say:** Happy to take questions.

---

## Slide 14 — Backup references (not spoken)

Use only if an examiner asks for a full citation. Otherwise skip.

---

## Q&A crib sheet

| Question | Short answer |
|----------|----------------|
| Why not full MoHex VCs? | Tournament-time explosion risk; we use capped VC-lite (Pawlewicz 2015). MoHex 2.0 credits much strength to the full VC engine — we approximate a subset. |
| Most-visited vs best win rate? | Arneson 2010 / MoHex 2.0: play most visits; extend time when they disagree. |
| One-distance vs two-distance vs lookahead? | Graph **path costs**, not 1–2 ply search. Two-distance uses second-best neighbour (Queenbee). |
| H-search vs our VC-lite? | Full AND/OR H-search incomplete; we use bridge AND-rule + templates only. |
| PUCT vs progressive bias? | MoHex-CNN found RAVE + progressive bias beat their PUCT variant; we follow MoHex 2.0 form first. |
| What is implemented vs planned? | Integration on main: MCTS + knowledge modules; student and comprehensive bench post-presentation unless pilot E8 runs. |
| Smoke tests vs evidence? | Smoke games sanity only; evidence band needs protocol + paper-linked decisions. |

---

## Delivery reminders

- **Slides = cues**; you carry mechanisms and numbers.
- **Never** imply 242-game results exist unless they do.
- If **behind at 8:00**, shorten slide 7 and slide 9 member examples, not slide 4 or 5.
- Rehearse **handoffs** once with a timer.