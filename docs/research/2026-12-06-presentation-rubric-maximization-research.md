# Group 18 Hex Presentation: Literature-Backed Approach and Rubric Maximization

**Purpose:** Give Group 18 a credible, literature-backed *planned approach* to present on 8 Dec. The presentation is marked on **approach**, not implementation.
**Research question:** Which papers justify each design decision in the Stage 1 → 2 → 2b → 3 plan? How do we present them, and what experiment protocol can we show in place of results?
**Author context:** COMP34111 Group 18, 11×11 Hex, pie rule, 5 min/match, 8 CPUs, no GPU. The plan is MoHex-inspired parallel UCT with Hex knowledge, a slow-MCTS teacher, a root-prior-only student, and an optional light RL stage.
**Date:** 2026-12-06
**Research verified:** **Partial-to-high.** All paper identities, venues and quoted numbers below were retrieved via EXA this session from primary or near-primary sources (Alberta Hayward site, DOIs, NeurIPS/IJCAI/Nature pages). Items marked `⚠️ UNVERIFIED` or `INFERENCE` are our own design reasoning or claims I did not confirm.

**Follow-on to:** [`2026-11-26-hex-agent-approaches.md`](./2026-11-26-hex-agent-approaches.md). That memo is the wide landscape; this one narrows to the presentation rubric.

**Corrections to the earlier memo (found while verifying):**

- The "FastVC" paper's actual title is **"Stronger Virtual Connections in Hex"**. It was published in *IEEE TCIAIG* 7(2), June 2015, pp. 156–166. Earlier it was cited only as "FastVC / Pawlewicz et al."
- Gao et al. "Move Prediction Using Deep CNNs in Hex" carries IEEE DOI `10.1109/TG.2017.2785042`, which is **IEEE Transactions on Games** 10(4), 2018. Some indexes list it under TCIAIG.

---

## Executive Summary

1. **Your plan is already the shape of the published state of the art.** The chain MCTS → Hex-specific pruning/knowledge → learned move priors → expert-iteration-style self-training is exactly the lineage MoHex → MoHex 2.0 → MoHex-CNN → MoHex-3HNN, with ExIt/AlphaGo Zero as the training-loop template. The pitch is *"we are re-implementing the cheap, high-ROI slice of a 15-year research line, and we know what we are deliberately leaving out and why."*
2. **Where the rubric bands are won.**
   - *Approach* is a Standard-vs-Advanced call. "Standard" is MCTS plus heuristics. "Advanced" needs **justified selectivity**: which knowledge goes where (tree vs rollout vs root), what it costs in simulations per second, and what is deliberately excluded.
   - The literature gives you three strong "we chose X *because of evidence*" moves (see the Decision cards in §2):
     - Cheap rollouts, with knowledge in the tree.
     - Full VC engine replaced by VC-lite, because of cost.
     - Neural prior at the root only, because of CPU inference cost.
3. **Evidence rubric (0–10%).** Aim for **6–8 papers each tied to one explicit decision on a slide** (~1 pt each up to 5), plus a **named experiment protocol** (~2 pts). Do not present a bibliography. A single appendix slide is only the backup.
4. **Strongest literature-backed arguments to say out loud:**

| Claim | Evidence (verified) |
|-------|---------------------|
| Knowledge in rollouts is expensive and can backfire | Arneson et al. 2010: techniques that fed connection strategies into simulations "greatly worsened performance". MoHex 2.0: probabilistic pattern playouts cost a factor of more than 2 in sims/sec and gained only slightly. |
| Cheap tactics in rollouts pay | MoHex: removing RAVE = −180 Elo, removing savebridge = a further −100 Elo. For scale, doubling simulations ≈ +36 Elo. |
| Learned priors help MCTS (GPU evidence) | MoHex-CNN beat MoHex 2.0 with a CNN prior at equal simulations (62.5–73%) and at equal 10 s time (61–79% by colour). ExIt's policy-net MCTS beat plain MCTS 97%, with a 2× slowdown. |
| Student ≠ teacher | Guo et al. 2014 expected the CNN to be worse than the UCT teacher. ExIt's best imitation net won only 87/162 games vs the MCTS it imitated. |

---

## Landscape map (variants considered, wide pass)

| ID | Variant | Representative systems | Verdict for Group 18 |
|----|---------|------------------------|----------------------|
| A | αβ + circuit/graph eval + VCs | Hexy, Six, Wolve | Reference for eval ideas (two-distance, resistance). Not our search. |
| B | αβ + two-distance | Queenbee | Source of our one → two-distance upgrade. |
| C | MCTS/UCT + RAVE + VC/inferior-cell pruning + solver | MoHex (2008–2013) | **Backbone of our Stage 1 (selectively).** |
| D | MCTS + learned patterns (MM) in tree and rollouts | MoHex 2.0 | Source for the pattern student and priors. |
| E | MCTS + CNN policy prior | MoHex-CNN (Gao 2017/18) | Source for the Stage 2b rationale. |
| F | MCTS + policy/state/action-value net | MoHex-3HNN (IJCAI 2018) | Mentioned as the ceiling; GPU-bound. |
| G | Tabula-rasa expert iteration / AlphaZero-style | ExIt (NeurIPS 2017), AlphaGo Zero | **Training-loop template for Stages 2–3.** |
| H | Offline-MCTS distillation | Guo et al. NeurIPS 2014 | Justifies teacher-student plus interleaving. |
| I | DFPN/solver threads | Benzene Solver | Out of scope (see Deprioritized). |
| J | Opening book plus swap maps | MoHex book, HexWiki swap maps | Included as a lightweight policy. |

---

## 1. Presentation strategy

**Structure for markers.** Run the talk as five "decision cards" rather than a tour of the repo. Each card has one slide: **Problem → Evidence (one paper, one number) → Our decision → How we will test it.** That layout hits all three weighted criteria at once: Approach (the decisions), Understanding (the mechanism sentence on each card), Evidence-based decisions (a paper attached to each choice, with a named experiment). The suggested order is:

1. Constraints and what wins (5 min total, 8 CPUs, 121 openings, pie rule).
2. Search core and speed.
3. Hex knowledge: tactics, bridges as VCs, two-distance.
4. Learning: teacher, student, root-only prior, fallback.
5. Evaluation protocol and risks.

**Why approach-first beats an implementation demo here.** The rubric gives 50% to Approach and 30% to Understanding, and the 0–10% evidence band explicitly credits papers *used to make decisions*. A live demo or code walk-through earns none of those and invites "is it working?" questions you cannot yet answer. An approach-first talk converts missing results into a feature: you present the **hypothesis and test for each decision** (the experiment protocol in §6), which is worth ~2 points on its own and shows researcher-level thinking.

**Citations in-flow, not appendix-only (recommendation: in-flow plus a one-slide backup).**

- Put a **short-form citation and one concrete number on the slide where the decision is made.** Example: "Savebridge rollout reply: +100 Elo in MoHex (Arneson et al. 2010)". Markers can then see the paper *driving* the decision.
- Keep **one appendix slide with full references** only for lookup.
- An appendix-only reference list is the "list of papers" the rubric says it will *not* credit.
- Cap in-flow citations at about **8–10 papers**. More dilutes the "used to make decisions" signal.

**Suggested slide skeleton (adjust to the time limit):**

| Slide | Content | Decision card paper(s) |
|-------|---------|------------------------|
| 1 | Problem and constraints | HexWiki (swap), `docs/GAME.md` |
| 2 | Why MCTS+knowledge, not αβ or pure NN | Arneson 2010, Browne survey, Kocsis UCT |
| 3 | Stage 1 core: parallel UCT, FastBoard, rollouts | Chaslot 2008, Arneson 2010 |
| 4 | Hex knowledge: bridges, VC-lite, two-distance | Anshelevich 2002, van Rijswijck, Pawlewicz 2015 |
| 5 | Time budgeting and anytime search | MoHex 2.0 |
| 6 | Stage 2/2b: teacher → student, root-only prior | ExIt, Gao 2018, Guo 2014 |
| 7 | Stage 3 (stretch) and safety fallback | AlphaGo Zero, Gao IJCAI 2018 |
| 8 | Experiment protocol | Arneson 2010 (121-opening rounds), MoHex 2.0 |
| 9 | Honest limits | — |

---

## 2. Paper bank

Each entry has a full citation, a primary link, and **one concrete decision** it drives. "Core" papers go in-flow on slides. "Support" papers are in the appendix or a one-line mention.

### Core (decision-driving; put on slides)

| # | Citation | Primary link | **Decision for Group 18** |
|---|----------|--------------|---------------------------|
| P1 | Arneson, B., Hayward, R. B., Henderson, P. (2010). *Monte Carlo Tree Search in Hex.* IEEE TCIAIG 2(4), 251–258. DOI 10.1109/TCIAIG.2010.2067212 | [PDF](https://sites.ualberta.ca/~hayward/papers/mcts-hex.pdf), [IEEE/DOI](https://doi.org/10.1109/tciaig.2010.2067212) | **Cheap rollouts, knowledge in the tree.** Use random fill-and-check-once rollouts plus **one bridge-reply rule** (savebridge). Do *not* put connection-strategy knowledge in rollouts: the paper reports all such attempts "greatly worsened performance". |
| P2 | Huang, S.-C., Arneson, B., Hayward, R., Müller, M., Pawlewicz, J. (2014). *MoHex 2.0: a pattern-based MCTS Hex player.* CG 2013, LNCS 8427, 60–71. DOI 10.1007/978-3-319-09165-5_6 | [PDF](https://sites.ualberta.ca/~hayward/papers/m2.pdf), [Springer](https://doi.org/10.1007/978-3-319-09165-5_6) | **Priors via progressive bias and anytime time rules.** Use `PB = c·ρ/√(n+1)` with a learned prior ρ. Adopt **extend-on-unstable** time management (extend by half the time, at most once) and the in-tree exploration form `(1−w)(U+E)+wR`. Also supports: MM-learned patterns (6/12-cell) as the cheap student. |
| P3 | Anshelevich, V. V. (2002). *A hierarchical approach to computer Hex.* Artificial Intelligence 134(1–2), 101–120. DOI 10.1016/S0004-3702(01)00154-0 | [DOI](https://doi.org/10.1016/s0004-3702(01)00154-0), [PDF mirror](https://www.cs.auckland.ac.nz/courses/compsci767s2c/resources/VAnshelevich-ARTINT.pdf) | **Bridge = depth-2 virtual connection; define "VC-lite".** Use the paper's definitions (VC, semi-connection, carrier) and the AND rule, restricted to chains of two-bridges plus edge templates. The OR rule is excluded because H-search is incomplete and costly. |
| P4 | Pawlewicz, J., Hayward, R., Henderson, P., Arneson, B. (2015). *Stronger Virtual Connections in Hex* (FastVC Search). IEEE TCIAIG 7(2), 156–166. DOI 10.1109/TCIAIG.2014.2345398 | [PDF](https://sites.ualberta.ca/~hayward/papers/strongervcs.pdf), [DOI](https://doi.org/10.1109/tciaig.2014.2345398) | **Why VC-lite, not full H-search, and why a time-aware limit.** Under tournament settings "the number of VCs occasionally explodes to the extent that MCTS search is crippled", so the *fast, restricted* VC engine is preferred. MoHex "spends most of its time in connection computation". Decision: cap VC work per node and use a restricted engine. |
| P5 | van Rijswijck, J. (2000). *Computer Hex: Are Bees Better Than Fruitflies?* MSc thesis, Univ. of Alberta (Queenbee; eval in Ch. 5); and van Rijswijck (2002), *Search and Evaluation in Hex*, tech. report. | [Thesis PDF](https://sites.ualberta.ca/~hayward/theses/jackmsc.pdf), [Report PDF](https://www.cs.cornell.edu/~adith/docs/y_hex.pdf) | **One-distance → two-distance upgrade.** Plain graph distance does not decrease after a centre stone, and two-distance "cannot percolate through a two-bridge" (it implicitly encodes bridge VCs). Use the Queenbee-style `e = M(pB−pW) − (aB−aW)`, `M=100`, as a **root/tree prior and progressive bias**, not inside rollouts. |
| P6 | Anthony, T., Tian, Z., Barber, D. (2017). *Thinking Fast and Slow with Deep Learning and Tree Search* (Expert Iteration). NeurIPS 30. | [arXiv 1705.08439](https://arxiv.org/abs/1705.08439), [NeurIPS PDF](https://proceedings.neurips.cc/paper_files/paper/2017/file/d8e1344e27a5b08cdfd5d027d9b8d6de-Paper.pdf) | **Teacher-student loop and target format.** Log the **root visit-count distribution** (tree-policy target), not just the argmax. Their TPT target was ~50±13 Elo stronger than the one-hot target at near-equal accuracy. Their prior bonus is `w·π̂(a|s)/(n(s,a)+1)` with `w≈100` (≈ average sims per root action). Match `w` to our own sims-per-root-action. |
| P7 | Gao, C., Hayward, R., Müller, M. (2018). *Move Prediction Using Deep Convolutional Neural Networks in Hex.* IEEE Trans. on Games 10(4), 336–343. DOI 10.1109/TG.2017.2785042 | [PDF](https://sites.ualberta.ca/~hayward/papers/movepredhex.pdf), [DOI](https://doi.org/10.1109/tg.2017.2785042) | **Student architecture and honest scale.** A small CNN (d=8, w=128 on 13×13) reaches ~55% top-1 and ~90% top-8 accuracy against MoHex 2.0 moves. Use bridge-pattern input planes (9 planes beat 3), 180° rotation augmentation, and a policy prior in MCTS. MoHex-CNN beat MoHex 2.0 at equal sims and at equal time, using a GPU and asynchronous evaluation. Our CPU version is a **smaller student used at the root only.** |
| P8 | Guo, X., Singh, S., Lee, H., Lewis, R. L., Wang, X. (2014). *Deep Learning for Real-Time Atari Game Play Using Offline Monte-Carlo Tree Search Planning.* NIPS 27. | [NeurIPS PDF](https://proceedings.neurips.cc/paper_files/paper/2014/file/88bf0c64edabeeb913c378227beef8f9-Paper.pdf) | **Teacher-student mechanism and fallback.** The planner provides training data for a fast net, and the net "will be worse than" the planner. Interleaving data collection with the student's own state distribution (a DAgger special case) beat plain imitation. Decision: keep the **student advisory (prior only), always with a Stage 1 fallback**, and optionally collect a second data batch from student-influenced games. |

### Support (one-liners or appendix)

| # | Citation | Link | Decision it supports |
|---|----------|------|----------------------|
| S1 | Kocsis, L., Szepesvári, C. (2006). *Bandit based Monte-Carlo planning.* ECML 2006, LNCS 4212, 282–293. | [PDF](https://sites.ualberta.ca/~szepesva/papers/ecml06.pdf) | UCT for selection. Failure probability at the root → 0, and the search is anytime and converges to minimax. |
| S2 | Gelly, S., Silver, D. (2011). *Monte-Carlo tree search and rapid action value estimation in computer Go.* Artificial Intelligence 175(11), 1856–1875. | [DOI](https://doi.org/10.1016/j.artint.2011.03.007), [PDF mirror](https://www.lamsade.dauphine.fr/~cazenave/mcts-gelly-silver.pdf) | RAVE as optional. Exploration rate optimum was ~0 with RAVE, so tune C with RAVE on/off. |
| S3 | Chaslot, G., Winands, M., van den Herik, H. J. (2008). *Parallel Monte-Carlo Tree Search.* CG 2008, LNCS 5131, 60–71. | [Springer](https://link.springer.com/chapter/10.1007/978-3-540-87608-3_6), [PDF](https://dke.maastrichtuniversity.nl/m.winands/documents/multithreadedMCTS2.pdf) | Root parallelization for the 8-CPU design. In 13×13 Go, root parallelization reached strength-speedup 14.9 at 16 threads, vs 8.5 for tree parallel with virtual loss. |
| S4 | Enzenberger, M., Müller, M. (2010). *A Lock-free Multithreaded Monte-Carlo Tree Search Algorithm.* ACG 2009, LNCS 6048, 14–20. | [PDF](http://webdocs.cs.ualberta.ca/%7Emmueller/ps/enzenberger-mueller-acg12.pdf) | Why a shared tree needs care: a global mutex stopped scaling at 2–3 threads; lock-free scaled to ~7. Also: pre-allocated node arrays. |
| S5 | Silver, D. et al. (2017). *Mastering the game of Go without human knowledge.* Nature 550, 354–359. DOI 10.1038/nature24270 | [Nature](https://www.nature.com/articles/nature24270) | Stage 3 template: MCTS as policy improvement, the PUCT form, root temperature τ=1 for early moves, Dirichlet noise at the root, subtree reuse. |
| S6 | Gao, C., Müller, M., Hayward, R. (2018). *Three-Head Neural Network Architecture for MCTS.* IJCAI-18, 3762–3768. | [IJCAI](https://ijcai.org/proceedings/2018/523), [PDF](https://sites.ualberta.ca/~hayward/papers/3hnn.pdf) | Shows the ceiling (82.4% vs MoHex 2.0) and that evaluations are costly (~1 ms/forward pass on a GTX 1080). Explains why we stop at a prior. |
| S7 | Henderson, P. (2010). *Playing and Solving the Game of Hex.* PhD thesis, Univ. of Alberta. Henderson & Hayward (2008), *Probing the 4-3-2 Edge Template in Hex*, CG 2008. | [Thesis](https://sites.ualberta.ca/~hayward/theses/ph.pdf), [4-3-2 paper](https://sites.ualberta.ca/~hayward/papers/probe432.pdf) | Dead / vulnerable / captured cells and local patterns. Edge bridges give "Black-captured" carriers → cheap pruning (a subset of 3–5 patterns). |
| S8 | Browne, C. et al. (2012). *A Survey of Monte Carlo Tree Search Methods.* IEEE TCIAIG 4(1), 1–43. | [DOI](https://doi.org/10.1109/tciaig.2012.2186810) | Taxonomy; UCT terminology on slides. |
| S9 | HexWiki: [Swap rule](https://www.hexwiki.net/index.php/Swap_rule), [Openings on 11×11](https://www.hexwiki.net/index.php/Openings_on_11_x_11). Tier 3. | linked | Swap-map seed (see §5 and §6, E8). |
| S10 | Hayward, R. et al. (2013). *MoHex wins Hex tournament* (Yokohama). ICGA Journal 36(3), 180–183; and the Tilburg 2012 report. | [Yokohama PDF](https://sites.ualberta.ca/~hayward/papers/rptYokohama.pdf), [Tilburg PDF](https://sites.ualberta.ca/~hayward/papers/rptTilburgrevised.pdf) | Opening-book method and scale: an offline book was built with 1M simulations per expanded node and 4 children by default (Lincke's method). VC/inferior-cell analysis runs once a node has ≥400 visits. |

**Source-tier note:** P1–P8 and S1–S6, S8, S10 are peer-reviewed or primary. HexWiki is community knowledge and its swap maps are subjective and unsolved for 11×11 (stated on the page).

---

## 3. Approach narrative (Advanced band, ~4 minutes)

> **Script outline.** Read slowly. Roughly 520 words.

**0:00 — Framing (20 s).** "Hex has a branching factor above 100 and no good hand-made evaluation, which is why the strongest programs for fifteen years have been Monte Carlo tree search players, from MoHex through to neural versions. We have eight CPUs and five minutes a game, no GPU. So our question is: *which parts of that research line pay for themselves under a CPU-and-clock budget?*"

**0:20 — Stage 1: a fast, selective MCTS (80 s).** "Our core is UCT, with eight root-parallel workers, over a FastBoard with precomputed neighbour tables. MoHex's own ablations show what to prioritise: simulations per second matter, but removing RAVE costs about 180 Elo and removing one bridge-reply rule costs about 100, while doubling simulations is worth about 36. So we put *cheap tactics* in the rollouts, a bridge-reply rule and nothing heavier, because the MoHex authors report that putting connection strategies into simulations made play worse. The expensive knowledge goes in the *tree*: immediate-win and must-block, bridge-as-virtual-connection tests (Anshelevich), and a two-distance evaluation that, unlike plain graph distance, implicitly understands two-bridges. We do not implement full H-search. The MoHex authors say VC computation can explode and cripple MCTS at tournament time limits, so we run a capped VC-lite with a per-node budget."

**1:40 — Time and openings (30 s).** "Time is anytime: we search in slices and extend once, by half, when the most-visited and the highest-win-rate moves disagree. That is MoHex 2.0's instability rule. For the pie rule we use a small swap map and opening list seeded from public Hex theory and checked against our own engine's 121-opening sweep."

**2:10 — Stages 2 and 2b: learn from our own search, but only as a prior (80 s).** "Our Stage 1 engine run with a large simulation budget becomes a slow teacher. It plays itself with opening randomisation, and we save the *root visit distribution*, not just the best move. Expert Iteration shows that target is better than one-hot labels. A student, first a pattern model, then a small CNN if it pays, learns to predict it. The student is used *only as a prior at the root* through a progressive-bias term that decays with visit count. Why only the root? Evaluation is the cost: published CNN priors ran on a GPU with asynchronous evaluation, and even then Expert Iteration saw a two-times search slowdown. One forward pass per move is nearly free on eight CPUs, and the root is where the first thousand simulations are allocated. If the student is absent or loses an A/B test, a flag disables it and Stage 1 plays unchanged."

**3:30 — Evidence and honesty (30 s).** "We have not run experiments yet. What we have is a protocol: for each decision there is a hypothesis, a fixed opponent set, a game count with a confidence interval, and a stop rule. We will tell you what we expect to be wrong: our VC-lite will miss much of what MoHex's engine finds, and our student will be smaller than the published ones."

---

## 4. Understanding depth (mechanism bullets)

Eight "explain the why" statements that go beyond the taught MCTS recipe. Each is one sentence you should be able to defend in a question.

1. **UCT is a bandit applied at every node, with convergence, not just a heuristic.** Kocsis & Szepesvári prove the failure probability at the root goes to 0 (polynomial rate), and empirically it converged at a rate of order `B^(D/2)`, like αβ on their random trees. Hence we can stop at any time and trust the most-visited child. *(S1)*
2. **We pick the most-visited child, not the highest win rate.** MCTS "selects the child with the largest subtree" (Arneson 2010). Visit counts are more stable than means for rarely-visited children, and MoHex 2.0 only *extends* when the two disagree. *(P1, P2)*
3. **A bridge is a virtual connection of depth 2.** Two stones with two common empty neighbours cannot be separated: if the opponent plays one cell, you play the other (Anshelevich's AND-rule composes these). The carrier is the two cells, so a probe is answered locally. That is why one bridge-reply rule in rollouts is so cheap and so effective. *(P3, P1)*
4. **Why two-distance beats one-distance as an evaluator.** Plain graph distance counts "free moves" ignoring the opponent. A centre stone does not decrease the opponent's distance at all. Two-distance takes the *second-best* neighbour distance (the opponent can block the best one), so it cannot percolate through a two-bridge. Known failure: it can mark a won position as lost (a rare counterexample), so tactical checks stay on top. *(P5)*
5. **Why knowledge and rollouts trade off against simulations per second.** Every rollout feature costs sims per second. MoHex 2.0's softmax pattern playouts gave only a slight gain despite a more-than-2× slowdown. Arneson et al. 2010 tried feeding connection strategies into simulations and "greatly worsened performance". So heavy knowledge belongs where it is paid once per node (tree), not once per playout. *(P1, P2)*
6. **Why VC-lite and not H-search.** H-search is incomplete (Anshelevich's own counterexample) and, in Arneson et al.'s numbers, an efficient implementation handles only ~25 positions/second on 11×11. Pawlewicz et al. found tournament-time VC explosions cripple MCTS. So we limit by carrier size and per-node budget and accept missing some connections. *(P3, P1, P4)*
7. **Why the student is a root prior and not a replacement.** A student imitates its teacher and is bounded by it: Guo et al. expected and observed a gap, and Expert Iteration's best imitator won only 87/162 against its own teacher. A prior only changes the *order* in which the teacher-like search spends simulations, and the bonus decays as visits grow (`∝ 1/(n+1)` or `1/√(n+1)`), so a wrong prior is eventually overridden by real playouts. *(P6, P8, P2)*
8. **Swap and openings: the opening is a game-theoretic balance problem.** Under the pie rule the second player has a theoretical win, but "the advantage is very small", and a first move should be near 50%. HexWiki states a1 and b1 are provably losing (so never swap them as the second player) and centre moves are far too strong (so swap them). 11×11 openings are *unsolved*, so any swap map is a heuristic, and we validate ours by playing it out ourselves. *(S9; MoHex-era testing iterated all 121 openings)* — plus **anytime search**: stopping at any moment is safe because the tree is always a valid, improving estimate, which is what makes time budgeting (extend-on-unstable) possible. *(S1, P2)*

---

## 5. Extras catalogue

The Extras band is for "clever software engineering for speed" and "advanced algorithmic features in the **method**". Status column: **P** = planned, **O** = optional, **S** = stretch, **✗** = excluded by evidence.

### 5a. Engineering (speed)

| Feature | Literature or standard practice | Status | One-line pitch |
|---------|--------------------------------|--------|----------------|
| FastBoard: flat arrays, precomputed neighbour/bridge tables, built once in `__init__` | Standard practice. Tied to the engine's init allowance (see `docs/GAME.md`). | **P** | Constant-time neighbour lookup in the hot loop. |
| **Shuffle-fill rollouts with one end-of-game connectivity check** | Arneson et al. 2010: filling the board gives the same winner as stopping at the first winning chain, so rollouts "need not check for game termination after each move" and AMAF stats come free. | **P** | Removes per-move win checks. Pure engineering from the paper. |
| Incremental union-find for win/connection tests | Standard practice. | **P** | Cheap root tactics (win/block). |
| **Parallel root MCTS** (8 independent trees, merge root counts) | Chaslot et al. 2008: best Go result at 13×13 (strength-speedup 14.9 at 16 threads), minimal communication, no locks. | **P** | Zero synchronisation across 8 CPUs, so it is also robust to the "no pondering" rule. |
| Tree parallel with virtual loss / lock-free updates | Chaslot (virtual loss); Enzenberger & Müller (lock-free; global mutex stalls at 2–3 threads). | **O** | Better sharing of one tree. Higher complexity. |
| Compiled search core (C++/Cython/Numba) | Standard practice. MoHex/Fuego are C++; MoHex ran ~1.4×10⁵ sims/s on 24 cores (Tilburg 2012 report). | **O** | Largest absolute speed lever if the language allows. Report your own sims/s and compare in order of magnitude only. |
| Pre-allocated node arrays, no per-node allocation | Fuego "never deletes nodes during a search; nodes are created in a pre-allocated memory array" (Enzenberger & Müller). | **O** | Memory-stable under 8 workers. |
| Tree reuse between our own moves | AlphaGo Zero reuses the played child's subtree. | **O** | Free simulations on our own turn (no pondering on the opponent's turn). |
| Self-play data pipeline: JSONL, multi-process | Standard practice. | **P** | Dataset for Stage 2. |

### 5b. Algorithmic (in the method)

| Feature | Literature | Status | Note |
|---------|------------|--------|------|
| UCT selection | Kocsis & Szepesvári 2006 | **P** | Baseline. |
| Savebridge rollout reply | Arneson 2010 (−100 Elo without it) | **P** | The one rollout rule. |
| Immediate win/block (root and tree) | Standard Hex tactics | **P** | Cheap, safe. |
| Bridge/VC-lite with per-node budget | Anshelevich 2002; Pawlewicz 2015 | **P** | **Planned but narrow**: AND-rule over bridges and edge templates, OR-rule excluded. Design is ours (INFERENCE); the paper bounds its limits. |
| One-distance → **two-distance** eval | van Rijswijck 2000/2002 | **P** (upgrade) | As tree prior and progressive bias. |
| **Two-distance inside rollouts** | No supporting evidence found. MoHex 2.0's analogous pattern playouts cost >2× speed for a slight gain. | **O / ✗ default** | Treat as an *experiment*, not default (E4b). |
| Progressive bias with a prior | MoHex 2.0 (`cpb·ρ/√(n+1)`, `cpb = 2.47` tuned by CLOP) | **P** | The mechanism that carries the student prior too. |
| RAVE / AMAF | Gelly & Silver 2011; MoHex (−180 Elo without) | **O** | Falls out of shuffle-fill rollouts. Testable as E3. Mind the exploration constant interaction. |
| PUCT form for the student prior | Rosin via AlphaGo Zero; Gao 2018 found a PUCT variant *worse* than the RAVE + progressive-bias form in MoHex-CNN | **O** | Use progressive bias first; PUCT is an alternative to test. |
| Extend-on-unstable time rule | MoHex 2.0 (extend by half, once) | **P** | Cheap to add. |
| Dead/inferior-cell patterns (3–5 local patterns) | Henderson thesis; Arneson 2010 (MoHex uses 19 dead/captured patterns) | **O** | Pruning junk moves only. |
| Opening book + swap map | HexWiki; MoHex book (Lincke method, Yokohama report) | **P** (small) | Few plies, offline-built. |
| Teacher self-play with temperature + root noise | AlphaGo Zero (τ=1 for early moves, Dirichlet noise ε=0.25); Gao 2018 (iterate all openings) | **P** | Data diversity. Hex-specific noise parameters are `⚠️ UNVERIFIED` (the Dirichlet value 0.03 was for Go). |
| Student (pattern → small CNN) as root prior | MoHex 2.0 patterns; Gao 2018; ExIt | **P** (2b) | USE_STUDENT flag plus fallback. |
| Light RL fine-tune | AlphaGo Zero / ExIt | **S** | Only after 2b is validated. |
| Solver thread (DFPN) | Henderson 2010; Arneson 2010 | **✗** | Out of scope. |

---

## 6. Experiment protocol (design only; for the ~2 mark band)

**General principles (all citable to the literature's own practice):**

- **Swap rule off for opening-robustness tests, swap on for final tests.** Arneson et al. 2010 iterate over all 11×11 openings with swap off, each program playing once as each colour: **one round = 11×11×2 = 242 games**. They note this dampens measured Elo gains because polarised openings are played twice, so *reported gains understate tournament gains*. Gao 2018/IJCAI-18 use the same all-openings format (with symmetric cells removed on 13×13). Adopt it as the standard A/B format. (Use 121 opening cells × 2 colours; symmetry removal is optional for 11×11.)
- **Two tiers of budget.**
  - *Tier A (fast, algorithmic):* fixed simulations per move (e.g. 2k–10k), as in MoHex-CNN's equal-sims test.
  - *Tier B (real constraints):* equal wall-clock per move, then a few full 5-minute matches. MoHex 2.0 reported results at 1, 3 and 5 min/game, and Gao reported equal-time as the decisive test. A feature that wins Tier A but loses Tier B is rejected (*cost counts*).
- **Statistics.** Report win rate ± standard error `√(p(1−p)/n)` and convert to Elo with `Elo = 400·log10(p/(1−p))`.
  - Sanity check against the literature: MoHex 2.0's .811 win rate ≈ 252 Elo (their paper reports "about 252").
  - Doubling-simulations calibration: MoHex ≈ +36 Elo (win rate ≈ .55); ExIt's 56% corresponds to ≈ +42 Elo.
  - With **n = 242** (one round), SE ≈ 3.2 points at p = 0.5, so a 95% CI is about ±6 points. To resolve a ~55% edge (~35 Elo) you want **≥ 400–500 games**, i.e. 2 rounds. Treat anything under n ≈ 240 as exploratory.
- **Pairing and seeds.** Every A/B uses *paired* games: the same opening and colour assignment for A and B, with a per-game seed `seed = base_seed + game_id` logged to the CSV. Run the full set twice with different `base_seed` values to measure run-to-run noise. (RNG note from the earlier memo: the engine seeds `random`/NumPy after import. Confirm in `docs/GAME.md` and use a local RNG if needed. `⚠️ confirm`.)
- **Opponent set.** (1) `NaiveAgent`, as a sanity floor. (2) Group 18's own previous version (self-ablation). (3) Last year's bots if the course makes them available. (4) External engine such as Benzene `mohex` only if installed and permitted for *testing*, matched to equal time. Do not assume (3) or (4) exist.

### CSV schema (one row per game)

| Column | Meaning |
|--------|---------|
| `exp_id` | e.g. `E1_C_sweep` |
| `arm` | `A` or `B` (config label) |
| `config_json` | Full hyperparameters (C, RAVE, workers, student on/off, ...) |
| `opponent` | Opponent id and version |
| `tier` | `A_fixed_sims` or `B_fixed_time` |
| `budget` | Sims per move or seconds per move |
| `opening_cell` | First move (engine coords) |
| `our_colour` | Red/Blue (before swap) |
| `swapped` | 0/1 (did the pie rule trigger) |
| `seed` | Per-game seed |
| `result` | Win / loss (1/0) from our side |
| `n_moves` | Plies played |
| `time_used_s` | Our total clock use |
| `sims_total`, `sims_per_s` | Throughput (speed claim) |
| `nn_calls`, `nn_ms_total` | Student cost (0 when off) |
| `unstable_extensions` | Count of extend-on-unstable events |
| `git_sha`, `date` | Provenance |

### A/B designs, tied to decisions

| ID | Decision (card) | Hypothesis (H1, with the evidence behind it) | Arms | Opponent / budget | N (games) | Stop / decision rule |
|----|-----------------|-----------------------------------------------|------|-------------------|-----------|----------------------|
| **E1** | UCT constant C (P1, P2, S2) | An interior optimum exists. With RAVE on, the best C may be ~0 (Gelly & Silver; MoHex). | C ∈ {0, 0.2, 0.4, 0.7, 1.0}, with and without RAVE | Previous best arm, Tier A | 242 × 2 per pair | Pick the best Elo; re-test the winner at Tier B. |
| **E2** | Rollout knowledge (P1) | Savebridge rollouts beat random at equal *time*. MoHex: ≈ +100 Elo. | random vs savebridge; heavier rule (optional) | self, Tier B | ≥ 484 | Reject heavier rules that lose at equal time. |
| **E3** | RAVE (S2, P2) | RAVE on > off. MoHex: ≈ +180 Elo. | RAVE off / on | self, Tier A and B | ≥ 242 each | Adopt if lower 95% bound > 50% at Tier B. |
| **E4a** | Two-distance as a tree prior (P5) | Two-distance bias > one-distance bias at equal sims. | none / 1-dist / 2-dist progressive bias | self, Tier A, then B | ≥ 484 | Keep if it wins at Tier B (cost of BFS counts). |
| **E4b** | Two-distance in rollouts (P1, P2, optional) | **Expected to lose at equal time**: rollout knowledge cost ≥ 2× speed (MoHex 2.0). | off / on | self, Tier B | ≥ 242 | If it loses, record as a *confirmed negative* (still an evidence point). |
| **E5** | VC-lite (P3, P4) | VC-lite helps with a bounded budget. A large or unbounded VC budget hurts (Pawlewicz). | off / on, per-node cap ∈ {low, med, high} | self, Tier B | ≥ 484 | Pick the cap on the Elo-vs-cost curve. |
| **E6** | Time budgeting (P2) | Extend-on-unstable beats uniform and phase-based allocation at equal total clock. | uniform / phased / + unstable extension | self, full 5-min games | ≥ 80 (exploratory) | Report loss-on-time count (must be 0). |
| **E7** | Parallelism (S3, S4) | Root parallelism gives a clear strength gain from 1→8 workers. | 1 / 2 / 4 / 8 workers | self, Tier B | ≥ 242 per pair | Report Elo gain per doubling vs the single-thread baseline. |
| **E8** | Opening and swap (S9, P1 protocol) | Our own 121-opening sweep identifies near-50% cells that match HexWiki's "balanced" set (e.g. c2, a3) better than chance. | swap off; Red plays each cell, both colours | self, Tier A, ≥ 2 rounds | 242+ per round | Output: win% by cell, "agreement rate" with the HexWiki map. Pick Red's opening from cells near 50%. |
| **E9** | Student on/off (P6, P7, P8) | Student prior helps at fixed sims, and still helps at equal *time* after paying its inference cost. | `USE_STUDENT` off / on (root prior only); weight `w` ∈ grid around sims-per-root-action | Stage 1 baseline, Tier A, then B | ≥ 484 | **Adopt only if the 95% lower bound > 50% at Tier B.** Else disable. |
| **E10** | Student placement (P2, P7) | Pattern student at *every* expansion (cheap lookups) beats root-only. A CNN at every node is too slow. | root-only / all-nodes (pattern only) | Stage 1 + student, Tier B | ≥ 484 | Optional extension. |
| **E11** | Teacher strength (P1, P6) | Teacher with ≥ N× sims beats the deployed Stage 1 by ≥ 65%. If not, the data is not "better than the student's play". | teacher budget N ∈ {4×, 16×, 64×} vs deployed budget | self | ≥ 242 | Choose N from the gap and the data-generation cost. |

### Student-specific offline metrics (no games needed)

- Top-1 / top-3 / top-8 agreement with teacher moves on a held-out split. Calibration points from the literature: Gao's CNN ≈ 55% top-1, ~90% at k=8, ~95% at k=12 on 13×13; ExIt reported imitation top-1 error ≈ 47% (≈ 53% accuracy) on its first dataset.
- KL/cross-entropy against the teacher's visit distribution (tree-policy target).
- Inference latency per call on **our** CPU, and `nn_ms_total / time_used_s` per game.
- Dataset size: Gao's was 15,520 games → ~1.1M state-action pairs; ExIt's first set was 100k MCTS moves. Ours will be far smaller, so expect lower accuracy. State the dataset size and say so openly.

---

## 7. Risks and honest limits

- **We will not reproduce MoHex's VC engine.** The MoHex 2.0 paper itself says MoHex's success "is arguably due more to the strength of its virtual connection engine than to its MCTS engine", and that MoHex is "rather weak without" the VC and inferior-cell engines. Our VC-lite is a bounded approximation and will miss connections. Pitch it as a budgeted subset, not a replacement.
- **Published neural gains are GPU, 13×13 and large-data.** MoHex-CNN, MoHex-3HNN and ExIt used GPUs and far more data than we can generate. Our smaller CPU student and root-only placement should *not* be expected to match those gains.
- **Elo figures come from different hardware, board sizes and baselines.** Use them as direction-of-effect and order-of-magnitude, not as predictions for Group 18.
- **Swap maps for 11×11 are unsolved and subjective** (HexWiki says so explicitly). Our swap policy is a heuristic validated by our own sweep, not a theorem.
- **Two-distance has known false negatives** (it can label a won position as lost). Keep tactical win/block checks above it.
- **Teacher quality caps everything.** The student cannot exceed its teacher. If the teacher is not clearly stronger (E11), Stage 2/2b adds little.
- **No results by 8 Dec.** Claim a protocol, not performance. Do not quote any expected win rate as ours.
- **`INFERENCE` flags in this memo:** VC-lite's exact scope; Hex-specific Dirichlet noise values; the claim that a root-only prior helps because early simulations are allocated at the root. The last is consistent with the decaying-bonus formulas in the papers but was *not directly tested* in any paper I found.

---

## Synthesis across sources

| Claim | Confidence | Basis |
|-------|------------|-------|
| MCTS + Hex-specific knowledge is the competitive line for Hex | **High** | Arneson 2010 (Olympiad gold 2009), MoHex 2.0, Olympiad reports |
| Heavy knowledge in rollouts is costly and may hurt | **High (in MoHex)** | Arneson 2010 §IX; MoHex 2.0 §4.6 |
| Cheap tactics in rollouts help | **High** | MoHex ablations (−100 Elo without savebridge, −180 without RAVE) |
| Full VC engines can cripple MCTS at tournament time | **High** | Pawlewicz 2015 (VC explosion) |
| Two-distance encodes bridges implicitly | **High** | van Rijswijck thesis, Ch. 5 |
| NN priors help MCTS | **High (GPU)**, **Medium (CPU root-only)** | Gao 2018, IJCAI 2018, ExIt; our setting is untested |
| Teacher-student loops work with visit-count targets | **High** | ExIt (TPT vs CAT), Guo 2014 |
| Student is bounded by teacher | **High** | Guo 2014; ExIt imitation result (87/162) |
| Parallel strategy (root vs tree) for 8 CPUs | **Medium** | Evidence is from Go (Mango, Fuego), not Hex |
| 11×11 swap map | **Low–Medium** | Community heuristics; board unsolved |

**Where sources conflict or differ:**

- **MoHex 2.0 vs MoHex-CNN on exploration form.** MoHex-CNN found the RAVE+progressive-bias form better than a PUCT variant; AlphaGo Zero uses PUCT. Resolution: the best form depends on whether RAVE is present, so test both (E3 and a PUCT arm).
- **Root vs tree parallelism.** Chaslot et al. found root parallelization best on 13×13 Go but at 9×9 comparable to tree parallelization, and note the answer may differ by board and time setting. Treat it as an experiment (E7), not a settled fact.
- **VC strength.** Pawlewicz et al. found *stronger or faster* VC engines helped MoHex but did *not* help Wolve (αβ). The lesson is that a VC's value depends on the search it feeds. For MCTS, speed matters more than completeness.

---

## Focused implications for Group 18 (what to do before 8 Dec)

1. **Slides.** Build the 5 decision cards (cost/evidence/decision/test) and use the §3 script as the spoken track. In-flow citations limited to P1–P8 (+ S1–S3 as one-liners).
2. **One-page protocol slide.** Show E2, E4a/b, E5, E8, E9 and the CSV schema, which is enough to credit "experiments described". Mark the rest as "queued".
3. **Resolve three `⚠️` items from the team's own knowledge** (they cannot be answered from literature): your engine's coordinate convention for the swap map, whether last year's bots are available as opponents, and whether you will have a compiled core.
4. **Run one cheap pilot if time allows**, e.g. a single 121-opening sweep (E8) at low simulations. Even a *partial* pilot gives something truthful to say, but do not claim it as a result unless it was actually run.

---

## Deprioritized / out of scope

- **Embedding Benzene/MoHex** as the submitted agent: integrity and scope.
- **DFPN solver / solving openings** (Henderson 2010; Pawlewicz & Hayward): research-scale compute.
- **Three-head/value networks and GPU inference at tree nodes** (IJCAI 2018): GPU-bound. Cited only as the ceiling.
- **Full H-search, XH-search, crossing rule** (Henderson, Arneson, Hayward 2010): incomplete in practice and costly. VC-lite is the sized-down version.
- **Resistance (Shannon/Anshelevich circuit) eval:** an alternative to two-distance. Not pursued since two-distance is simpler to implement with BFS. A swap-in candidate if two-distance disappoints.
- **Human-theory depth** (HexWiki opening-by-opening analysis) beyond the swap map and a short opening list.

---

## Research corpus

| # | Source | Tier | Topic | Key claim used |
|---|--------|------|-------|----------------|
| 1 | Arneson, Hayward, Henderson 2010, *MCTS in Hex* | 1 | MoHex | Rollout design, shuffle-fill, bridge reply, knowledge threshold, 242-game rounds, connection-strategy-in-simulation failure |
| 2 | Huang et al. 2014, *MoHex 2.0* | 1 | Patterns/priors | +250 Elo; ablations; progressive bias; extend-on-unstable; >2× slowdown for softmax playouts |
| 3 | Anshelevich 2002 | 1 | VCs | Bridge/VC definitions; AND/OR; H-search incomplete |
| 4 | Pawlewicz et al. 2015 | 1 | FastVC | VC explosion cripples MCTS; fast VC preferred at tournament settings |
| 5 | van Rijswijck 2000/2002 | 1–2 | Two-distance | Eval definition; bridge percolation; false-negative counterexample |
| 6 | Anthony, Tian, Barber 2017 | 1 | ExIt | TPT targets; prior bonus form and weight; 2× slowdown; MoHex 1.0 comparison |
| 7 | Gao, Hayward, Müller 2018 | 1 | CNN priors | Accuracy numbers; MoHex-CNN vs MoHex 2.0; async inference; PUCT variant weaker |
| 8 | Gao, Müller, Hayward IJCAI-18 | 1 | 3HNN | Ceiling; forward-pass cost |
| 9 | Guo et al. 2014 | 1 | Offline MCTS distillation | Student weaker than planner; interleaved data helps |
| 10 | Kocsis & Szepesvári 2006 | 1 | UCT | Consistency of UCT |
| 11 | Gelly & Silver 2011 | 1 | RAVE | AMAF/RAVE and exploration optimum ≈ 0 |
| 12 | Chaslot et al. 2008; Enzenberger & Müller 2010 | 1 | Parallel MCTS | Root vs tree vs lock-free scaling |
| 13 | Silver et al. 2017 | 1 | AlphaGo Zero | PUCT; MCTS as policy improvement; τ, noise, reuse |
| 14 | Henderson 2010 thesis; Henderson & Hayward 2008 | 1 | Inferior cells | Dead/vulnerable/captured cells |
| 15 | Hayward et al. ICGA reports 2012/2013 | 1–2 | Book and VC thresholds | Offline book method; 400-visit VC threshold |
| 16 | HexWiki swap/openings pages | 3 | Swap map | Never swap a1/b1; balanced set; "unsolved, subjective" |
| 17 | Browne et al. 2012 survey | 1 | MCTS survey | Taxonomy |

---

## Sources

### Primary / peer-reviewed

- [Arneson, Hayward, Henderson (2010), Monte Carlo Tree Search in Hex, IEEE TCIAIG, PDF](https://sites.ualberta.ca/~hayward/papers/mcts-hex.pdf) · [DOI](https://doi.org/10.1109/tciaig.2010.2067212)
- [Huang et al. (2014), MoHex 2.0, PDF](https://sites.ualberta.ca/~hayward/papers/m2.pdf) · [Springer DOI](https://doi.org/10.1007/978-3-319-09165-5_6)
- [Anshelevich (2002), A hierarchical approach to computer Hex, DOI](https://doi.org/10.1016/s0004-3702(01)00154-0) · [PDF mirror](https://www.cs.auckland.ac.nz/courses/compsci767s2c/resources/VAnshelevich-ARTINT.pdf)
- [Pawlewicz et al. (2015), Stronger Virtual Connections in Hex, PDF](https://sites.ualberta.ca/~hayward/papers/strongervcs.pdf) · [DOI](https://doi.org/10.1109/tciaig.2014.2345398)
- [van Rijswijck (2000), Computer Hex: Are Bees Better Than Fruitflies?, thesis PDF](https://sites.ualberta.ca/~hayward/theses/jackmsc.pdf) · [van Rijswijck (2002), Search and Evaluation in Hex, PDF](https://www.cs.cornell.edu/~adith/docs/y_hex.pdf)
- [Anthony, Tian, Barber (2017), Expert Iteration, arXiv](https://arxiv.org/abs/1705.08439) · [NeurIPS PDF](https://proceedings.neurips.cc/paper_files/paper/2017/file/d8e1344e27a5b08cdfd5d027d9b8d6de-Paper.pdf)
- [Gao, Hayward, Müller (2018), Move Prediction Using Deep CNNs in Hex, PDF](https://sites.ualberta.ca/~hayward/papers/movepredhex.pdf) · [DOI](https://doi.org/10.1109/tg.2017.2785042)
- [Gao, Müller, Hayward (2018), Three-Head NN Architecture for MCTS, IJCAI](https://ijcai.org/proceedings/2018/523)
- [Guo et al. (2014), Deep Learning for Real-Time Atari Game Play Using Offline MCTS Planning, NeurIPS PDF](https://proceedings.neurips.cc/paper_files/paper/2014/file/88bf0c64edabeeb913c378227beef8f9-Paper.pdf)
- [Kocsis & Szepesvári (2006), Bandit based Monte-Carlo planning, PDF](https://sites.ualberta.ca/~szepesva/papers/ecml06.pdf)
- [Gelly & Silver (2011), MCTS and RAVE in computer Go, DOI](https://doi.org/10.1016/j.artint.2011.03.007)
- [Chaslot, Winands, van den Herik (2008), Parallel Monte-Carlo Tree Search, Springer](https://link.springer.com/chapter/10.1007/978-3-540-87608-3_6)
- [Enzenberger & Müller (2010), Lock-free multithreaded MCTS, PDF](http://webdocs.cs.ualberta.ca/%7Emmueller/ps/enzenberger-mueller-acg12.pdf)
- [Silver et al. (2017), Mastering the game of Go without human knowledge, Nature](https://www.nature.com/articles/nature24270)
- [Henderson (2010), Playing and Solving the Game of Hex, PhD thesis PDF](https://sites.ualberta.ca/~hayward/theses/ph.pdf) · [Henderson & Hayward (2008), Probing the 4-3-2 Edge Template, PDF](https://sites.ualberta.ca/~hayward/papers/probe432.pdf)
- [Browne et al. (2012), A Survey of MCTS Methods, DOI](https://doi.org/10.1109/tciaig.2012.2186810)
- [Hayward et al., MoHex wins Hex tournament, Yokohama 2013, ICGA PDF](https://sites.ualberta.ca/~hayward/papers/rptYokohama.pdf) · [Tilburg 2011/12 report PDF](https://sites.ualberta.ca/~hayward/papers/rptTilburgrevised.pdf)
- [Univ. of Alberta Computer Hex Research Group](https://sites.ualberta.ca/~hayward/hex/)

### Community (Tier 3; heuristic, not proofs)

- [HexWiki: Swap rule](https://www.hexwiki.net/index.php/Swap_rule)
- [HexWiki: Openings on 11×11](https://www.hexwiki.net/index.php/Openings_on_11_x_11)

### Local

- `docs/GAME.md`, `docs/GROUP018-CONTRACT.md` (engine rules and module layout)
- [`2026-11-26-hex-agent-approaches.md`](./2026-11-26-hex-agent-approaches.md)

---

*Global research memo. Wide landscape and corpus first, then narrowed to the presentation rubric. Numbers are quoted from the cited papers as retrieved in this session; where a conclusion is our own reasoning it is flagged `INFERENCE` or `⚠️`.*
