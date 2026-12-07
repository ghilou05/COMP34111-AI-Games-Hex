# Group 18 presentation outline — aligned to the marking rubric

**Audience:** COMP34111 examiners (approach mark, not implementation demo).  
**Target time:** ~9–10 minutes talk + informal Q&A if any.  
**Research base:** [`docs/research/2026-12-06-presentation-rubric-maximization-research.md`](../../docs/research/2026-12-06-presentation-rubric-maximization-research.md) (papers verified, experiment protocol, extras catalogue).  
**Principle:** Structure the talk **in the same order as the rubric** so markers can tick bands without hunting.

---

## How marks map to this talk (your strategy)

| Rubric block | Weight of presentation score | Target band | What we deliver |
|--------------|------------------------------|-------------|-----------------|
| **Approach** | **50%** | Advanced (**75%** of band) | One coherent planned method: staged MCTS + Hex knowledge + teacher → root-prior student + fallback |
| **Understanding** | **30%** | Solid beyond taught (**75%**) | Why each part works (mechanisms, not buzzwords) — woven into Approach and Extras |
| **Extras** | **0–10%** | High | Named engineering + algorithm features from the plan (implemented or **planned** is fine) |
| **Evidence-based decisions** | **0–10%** | **~7/10 realistic** | **≥5 papers** each driving **one decision** (in-flow); **experiment protocol** with hypotheses (no comprehensive results) |

**Accept:** We will **not** claim comprehensive experiments (~5 points within the evidence band). We **will** claim a **designed** evaluation programme (~2 points) and **integrated** literature (~up to 5 points). **Smoke games are optional** — they do not substitute for comprehensive experiments and are **not** the story of this talk.

**Citation style (research recommendation):** **In-flow** on the slide where the decision is made (paper + one number + our choice). One **backup** slide with full references only.

---

## Talk structure (follow rubric order)

### Block A — **Approach** (~4 min, 50%)

**Goal:** Examiners hear a single credible **Advanced**-band plan: selective, scoped, MoHex-lineage, honest about exclusions.

| Slide | Content (on slide: keywords + diagram only) | Speaker |
|-------|---------------------------------------------|---------|
| A1 | **Title** + one-sentence approach | Abdullah |
| A2 | **Constraints:** 11×11, pie rule, 5 min, 8 CPUs, no GPU → drives architecture | Abdullah |
| A3 | **Answer to “what are we building?”** Three stages + `USE_STUDENT` fallback (diagram) | Abdullah |
| A4 | **Stage 1 core:** Parallel UCT, FastBoard rollouts, knowledge in **tree** not heavy rollouts | Laymoi |
| A5 | **Stage 1 Hex layer:** tactics, bridge/VC-lite, one-distance → two-distance eval, opening/swap | Ghiles |
| A6 | **Stages 2–2b:** Own slow-MCTS teacher → root visit targets → pattern/CNN **root prior only** | Idris |
| A7 | **Stage 3 (stretch):** Light self-play fine-tune; only if 2b wins A/B | Idris |
| A8 | **What we deliberately exclude** (full H-search, DFPN solver, GPU-scale AZ) + **why** (one line each) | Abdullah |

**Closing line for Block A:** “This is the approach we are executing through 18 Dec; the rest of the talk is why it should work, what extra features we add, and how papers and experiments support each choice.”

---

### Block B — **Understanding** (~3 min, 30%)

**Goal:** Show **solid understanding beyond taught** — explain **why/how**, not repo status.

Deliver as **4 mechanism cards** (can reuse slides A4–A6 with a “why” overlay, or 4 dedicated slides). Each card: **claim → mechanism → one paper**.

| # | Mechanism (say aloud) | Paper hook | Speaker |
|---|------------------------|------------|---------|
| U1 | UCT as anytime bandit; **most-visited** child at root; instability extension when MV ≠ best win rate | Kocsis & Szepesvári; MoHex 2.0 | Laymoi |
| U2 | Bridge = depth-2 VC; **savebridge** in rollouts only; connection-in-rollouts **hurts** in MoHex | Anshelevich; Arneson et al. | Ghiles |
| U3 | Two-distance vs one-distance; eval for progressive bias / time, **not** expensive rollout knowledge | van Rijswijck (Queenbee) | Ghiles |
| U4 | Teacher logs **visit distribution**; student is **prior** with decaying bias; student bounded by teacher | ExIt; Guo et al. 2014 | Idris |

**Optional U5 (if time):** VC-lite capped per node — Pawlewicz *Stronger Virtual Connections* (explosion risk).

**Do not:** Walk through `MyAgent.py` unless asked. Understanding is **method**, not files.

---

### Block C — **Extras** (~1.5 min, 0–10%)

**Goal:** Tick “clever engineering” + “advanced algorithmic features **in the method**” from the plan (see research memo §5).

**One slide, two columns:**

| Engineering (speed) | Algorithm (method) |
|---------------------|---------------------|
| FastBoard + neighbour tables (**P**) | Savebridge rollout (**P**) |
| Shuffle-fill rollouts, one win check (**P**) | RAVE optional (**O**) |
| Parallel **root** MCTS, 8 workers (**P**) | Progressive bias + student prior (**P**) |
| JSONL teacher pipeline (**P**) | VC-lite with per-node budget (**P**) |
| Compiled search core (**O**) | Two-distance in tree; in rollouts only if A/B wins (**O**) |
| Opening book + swap map (**P**) | Dead-cell patterns subset (**O**) |

Legend: **P** planned · **O** optional · **S** stretch (Stage 3).

**Speaker:** Abdullah (30 s) frames columns; Laymoi/Ghiles/Idris (15 s each) give **one** example from their column.

---

### Block D — **Evidence-based decisions** (~1.5 min, 0–10%)

**Goal:** Papers **used**, not listed; experiments **designed**, not faked.

| Slide | Content | Speaker |
|-------|---------|---------|
| D1 | **Five decision cards:** Decision → Paper → **Planned A/B** (`exp_id` E2, E5, …) | Abdullah |
| D2 | **Protocol headline:** 121 openings × 2 colours = 242 games/round; Tier A (fixed sims) + Tier B (clock); CSV columns; paired seeds | Ghiles or Abdullah |
| D3 | **Honesty:** “Comprehensive results after presentation; hypothesis for each A/B in journal.” | Abdullah |

**Core five in-flow papers (target full literature credit):**

| Paper | Decision |
|-------|----------|
| Arneson et al. 2010 MoHex | MCTS + cheap rollouts; savebridge; no heavy connection in rollouts |
| MoHex 2.0 Huang et al. | Progressive bias, extend-on-unstable time |
| Anshelevich 2002 | Bridge / VC-lite scope |
| van Rijswijck Queenbee | Two-distance eval upgrade |
| ExIt / Gao CNN / Guo distillation | Teacher targets + root-only student + fallback |

**Backup slide:** Full reference list (P1–P8 + support from research memo).

---

### Close (~30 s)

“We welcome questions.” **All four** name one thing they own post-presentation (bench, parallel MCTS, teacher job, slide hygiene).

---

## Speaker allocation summary

| Person | Blocks | ~Minutes |
|--------|--------|----------|
| **Abdullah** | A1–A3, A8, Extras frame, D1/D3, close | ~4 |
| **Laymoi** | A4, U1, engineering column example | ~2.5 |
| **Ghiles** | A5, U2–U3, D2 (or share), algorithm example | ~2.5 |
| **Idris** | A6–A7, U4, student prior example | ~2 |

**Shared:** Block B hooks can be split as in table; rehearse handoffs.

---

## Deliverables checklist (before Monday)

- [x] [`2026-12-08-slides.md`](./2026-12-08-slides.md) and [`2026-12-08-speaker-notes.md`](./2026-12-08-speaker-notes.md) rewritten to this outline.
- [ ] Build Google Slides via [`2026-12-08-google-slides-gemini-prompt.md`](./2026-12-08-google-slides-gemini-prompt.md).
- [ ] One diagram: stages pipeline; one: MCTS loop; one: bridge carrier; optional: teacher → student.
- [ ] Backup references slide from research memo §2.
- [ ] Team read research memo §3 (4‑min script) + §4 (mechanism bullets) for Q&A.

---

## Why this follows good rubric-based presenting

1. **Marker cognitive load:** Same order as rubric → easier high bands.  
2. **Approach-first:** 80% of weighted criteria before “extras/evidence.”  
3. **Literature as decisions:** Avoids “bibliography slide” trap.  
4. **Honest gap on results:** Converts missing comprehensive experiments into a **protocol** (still earns evidence points).

---

## Next actions (repo)

1. **Rewrite** `2026-12-08-slides.md` to match Blocks A–D (optional: do on `presentation` branch).  
2. **Rewrite** speaker notes to match.  
3. **Do not** centre slide 11 on smoke wins unless you want a single footnote: “sanity only.”  
4. **Main line after Monday:** Ghiles **bench** runs protocol; Laymoi parallel + rollout bridge; journal tables for 18 Dec.