# Google Slides / Gemini: prompt pack for Group 18 deck

**Goal:** Generate a **factually faithful** slide deck from our rubric-aligned source files, with minimal hallucination (no invented win rates, no extra papers).

**Best practice (Google):** Use **Persona · Task · Context · Format**; attach **Drive sources**; approve the **presentation plan** before full generation; **fact-check** every number; prefer **~21-word+** prompts with constraints ([Workspace prompting guide](https://support.google.com/docs/answer/15013615), [Generate presentations help](https://support.google.com/docs/answer/17111393)).

---

## Recommended workflow (most accurate)

1. **Upload or sync to Google Drive** (same account as Slides):
   - `cwk/Presentation/2026-12-08-slides.md` (canonical slide text)
   - `docs/research/2026-12-06-presentation-rubric-maximization-research.md` (numbers and citations)
2. **Google Slides → blank deck → Ask Gemini** (side panel).
3. Run **Prompt A** (full deck). On the **outline/plan** screen, **edit each step** so titles match slides 1–13 in `2026-12-08-slides.md` verbatim; delete any extra steps Gemini invents.
4. Click **Approve** and wait for generation (keep tab open).
5. Run **Prompt B** (speaker notes) slide-by-slide, or paste notes from `2026-12-08-speaker-notes.md` manually (often more reliable).
6. Run **Prompt C** (diagrams) for slides 2–6 only.
7. **Human QA checklist** (bottom of this file) before presenting.

**If full-deck generation drifts:** Switch to **Prompt D** (one slide at a time) — slower, highest fidelity.

**Optional:** **Match presentation style** → add a simple prior deck (minimal bullets, dark title bar) so layouts stay consistent.

---

## Prompt A — Full presentation (paste into Gemini in Slides)

```
Persona: You are an academic presentation designer for a UK university AI coursework defence (COMP34111). The audience is examiners marking APPROACH and UNDERSTANDING, not a product demo.

Task: Create a new presentation of exactly 13 slides (+ 1 optional backup references slide) from the attached Drive files. Copy ON-SLIDE TEXT exactly from @2026-12-08-slides.md — do not paraphrase paper names, numbers, or experiment IDs. Do not add slides. Do not claim we have comprehensive match results; slide 12 must say results come after the presentation.

Context: Group 18 Hex agent — MoHex-inspired MCTS, 11×11, 5 min/player, 8 CPUs, no GPU, pie rule. Blocks: Approach (slides 1–8), Extras (slide 9), Evidence (slides 10–12), Close (slide 13). Use @2026-12-06-presentation-rubric-maximization-research.md only to verify citations and numbers already on the slides file — do not introduce new claims.

Format:
- Max 6 bullet lines per slide; tables where the markdown has tables.
- Title + subtitle layout; speaker names on slides 4–7 only (Laymoi, Ghiles, Idris) as in source.
- Visual style: clean, high contrast, dark blue headers, one amber accent for “Decision” / evidence callouts.
- Placeholder boxes labelled “DIAGRAM” for: hex board (slide 2), 3-stage pipeline (slide 3), MCTS loop (slide 4), bridge carriers (slide 5), teacher→student flow (slide 6).
- No stock photos; no cheesy clip art; no animations required.
- After generating, list any place you had to omit text due to space so I can edit manually.
```

---

## Prompt B — Speaker notes (Gemini side panel, after slides exist)

Run once per slide or for the whole deck:

```
Task: Add speaker notes to each slide using @2026-12-08-speaker-notes.md. Copy the spoken content faithfully; keep each slide’s notes under 150 words. Include timing hints (e.g. “~1:45”) and speaker name. Do not add new technical claims or results not in the notes file.
```

---

## Prompt C — Diagrams / images (per slide)

**Can Gemini draw diagrams?** Yes — in Google Slides use **Ask Gemini → Create an image** (or “Generate image for this slide”). That is separate from “create slide from text”: one-shot slide prompts often cram illegible graphics, wrong Hex topology, or invented labels. Recommended: **text slide first (Prompt D), then image on that slide (Prompt C)**. You can also ask for diagram + text in one prompt; fact-check the graphic.

```
Slide [N]: Create a simple flat vector-style diagram for this slide only. Use the description in @2026-12-08-slides.md visual spec. Colours: dark blue, white, amber accent. No text smaller than 18pt. Hex board on slide 2 must show Red connecting top-bottom and Blue left-right.
```

Suggested prompts:

- **Slide 2:** “Minimal 11×11 hex grid, arrows for Red vertical goal and Blue horizontal goal, no stones placed.”
- **Slide 3:** “Horizontal flowchart: Stage 1 → Stage 2 → Stage 2b → Stage 3, with a side box ‘USE_STUDENT=False fallback’ pointing to Stage 1.”
- **Slide 4:** “MCTS cycle: Select, Expand, Simulate, Backprop, circular arrows.”
- **Slide 5:** “Two Red stones, two empty carrier cells, opponent cut on one carrier, reply arrow on the other (savebridge).”
- **Slide 6:** “Teacher MCTS produces visit histogram; arrow to student; arrow to ‘root progressive bias only’.”

---

## Prompt D — Single-slide mode (highest accuracy)

**What `---` means:** In `2026-12-08-slides.md`, a line that is only `---` is a **markdown divider** between slides (see line 7 of that file: “Copy each `---` block to one Google Slide”). Each slide is one chunk:

1. Starts with `## Slide N — …`
2. Ends at the **next** `---` line (do not put `---` on the Google Slide).

**Example — Slide 1 chunk** (lines 13–20 in `slides.md`; this is what Gemini should turn into one slide):

```markdown
## Slide 1 — Title (Block A)

**COMP34111 · Group 18 — Hex agent approach**

*Planned method:* selective **MoHex-line** MCTS on **8 CPUs**, no GPU

**Abdullah · Laymoi · Ghiles · Idris**
```

**Workflow:** For N = 1…13, either attach `@2026-12-08-slides.md` or **paste the Slide N chunk** into the prompt below.

```
Task: Create exactly one new slide from the markdown below. Use it as the complete on-slide text (omit the ## Slide heading line or turn it into the slide title only). Do not invent content. Keep tables if present.

If the chunk says Diagram: either (a) leave a clear empty area and I will add an image in a follow-up prompt, or (b) add a simple diagram yourself using Create an image — no invented numbers or paper names.

[Paste ## Slide N section here]
```

Then insert slides into the deck in order. Slides **2–6**: run **Prompt C** on the same slide after text is correct (or draw in Slides / export from Mermaid).

**Slides without “Diagram” in the markdown:** use full slide for text/tables; no need to leave empty space.

---

## Prompt E — “Power prompt” refinement (optional)

In Gemini Advanced or side panel:

```
Make this a power prompt: [paste Prompt A here]
```

Review Gemini’s rewrite; ensure it still forbids hallucinated results and fixes slide count at 13.

---

## Post-generation QA checklist (required)

- [ ] **13 slides** match `2026-12-08-slides.md` headings and tables (spot-check slides 4–6, 10–11).
- [ ] Numbers present and unchanged: **+100 Elo** savebridge, **242 games**, **½ time once** unstable, **55%** top-1 CNN reference, **8 workers**, **USE_STUDENT = False**.
- [ ] **No** slide claims “we won X%” or “benchmark complete.”
- [ ] Experiment IDs **E2, E4a, E4b, E5, E6, E8, E9, E11** only as in source — no invented IDs.
- [ ] Paper attributions: **Arneson 2010**, **MoHex 2.0 (Huang et al.)**, **Anshelevich 2002**, **Pawlewicz 2015**, **van Rijswijck/Queenbee**, **ExIt**, **Gao 2018**, **Guo 2014**.
- [ ] Speaker notes attached from `2026-12-08-speaker-notes.md`.
- [ ] Team names on title slide; per-speaker tags on technical slides.
- [ ] Rehearse to **9:30**; hide slide 14 or mark “backup” in deck sorter.

---

## Why not “one vague prompt”?

Short prompts (~9 words) under-specify and cause **wrong audience**, **missing citations**, and **hallucinated results** ([Google prompt guide](https://services.google.com/fh/files/misc/gemini_for_workspace_prompt_guide_october_2024_digital_final.pdf): fruitful prompts average ~21 words). For technical coursework, **Drive-grounded** generation + **approved outline** + **QA checklist** beats a single “make slides about MoHex” request.

**Known limitation:** Some Gemini builds generate **one slide per prompt** more reliably than 13 at once ([user reports](https://www.androidpolice.com/create-google-slides-presentation-gemini-experience/)). Use Prompt D if Prompt A omits tables or invents outcomes.

---

## File map

| File | Role in Gemini |
|------|----------------|
| `2026-12-08-slides.md` | **Canonical on-slide text** — primary `@` source |
| `2026-12-08-speaker-notes.md` | Speaker notes — Prompt B or manual paste |
| `2026-12-08-rubric-aligned-outline.md` | Structure explanation for humans only |
| `docs/research/2026-12-06-presentation-rubric-maximization-research.md` | Fact-check backup; do not dump onto slides |