# Group 18 — Git/GitHub workflow for a submittable `main`

**Purpose:** Actionable collaboration guide for four undergraduates sharing one Hex repo, where only `agents/Group018/` is submitted and `main` must stay markable.
**Research question:** Which branching, review, CI, and coordination practices keep parallel work (A platform, B search, C knowledge+bench, D ml) integrable twice a week without merge hell or a broken pre-check?
**Author context:** COMP34111 Group 18. Repo `ghilou05/COMP34111-AI-Games-Hex` is **public**, default branch **`main`** (checked 2026-12-03). Owners in the team plan: A Abs (platform/contract), B Laymoi (search), C Ghiles (knowledge + bench), D Idris (ml). Labels `owner-A`–`owner-D`, `week-1`, `stage-1` already exist. PR #1 merged the platform. Existing workflow: `.github/workflows/basic-python-check.yaml` (job id `test`, display name "Tests") on every push and pull request: `unittest discover`, one Python game, one Java `ExternalAgent` game. Python in that workflow and in the course `Dockerfile` is **3.12** on **ubuntu:24.04**.
**Date:** 2026-12-03
**Research verified:** Yes for GitHub rules, CODEOWNERS, Actions path-filter behaviour, plans, and Actions billing (docs fetched this session). Partial for "how many reviewers find the most defects" (two studies disagree; recommendation is the coursework trade-off, not a universal optimum).

**Ownership note:** This memo follows the brief: search = B, knowledge = C, bench = C, ml = D, glue/contract = A. The 26 Nov plan still calls knowledge "B2". Use the brief, and fix that label in the plan when you next edit it, or CODEOWNERS will page the wrong person.

---

## Executive Summary

- Use **GitHub Flow constrained like trunk-based development**: one long-lived branch (`main`), short-lived `feat/` and `fix/` branches, pull requests, squash-merge, delete the branch. Do not add `develop`, per-person branches, or forks.
- `main` stays a submission candidate. Protect it on this **public** Free repo (rulesets and required reviews are available). Require **one** approving review, the existing Actions job, and **no admin bypass**. Do not require two reviewers, signed commits, or a code-owner approval rule (sole owners cannot approve their own PRs).
- Keep PRs to **one issue and one owner’s directory** when possible. Google’s review guidance treats ~100 lines as a comfortable change and ~1,000 as too big; the SWE-at-Google write-up uses ~200 lines as the usual cap. Tests ship with the change. Unfinished ML stays behind the existing flag (`USE_STUDENT = False`), not on a long branch.
- CI: keep the course workflow as the **required** check (it always runs). Add a Group 018 unit-test workflow that also always runs if you want it required. Run `python3 check_submission.py 18` on a **manual / twice-weekly** workflow, not on every push — the script plays three games on the real chess clock. Do not path-filter a required workflow: GitHub leaves that check **Pending** and the PR cannot merge.
- Coordinate with the issues you already have, draft PRs, and **three milestones** (pre-check 14 Dec, freeze 12 Dec, final 18 Dec). Skip a project board. Sync a branch by **merging `origin/main` into it**, not by rebasing and force-pushing.

---

## Landscape map (variants considered)

| ID | Variant | Who it is for | Why it loses or wins here |
|----|---------|---------------|---------------------------|
| 1 | **Trunk-based, direct to `main`** | Tiny teams with strong CI, committing many times a day | `main` is the marking tree. Mixed experience plus frozen `src/`, `Hex.py`, `Dockerfile` makes unreviewed pushes the main accident. |
| 2 | **Trunk-based via short-lived PRs** | Teams that want `main` always releasable and branches gone in a couple of days | **Target.** Same shape as GitHub Flow, plus a hard limit on branch age and "one author per branch". |
| 3 | **GitHub Flow** | Anyone who can keep `main` deployable: branch, PR, review, merge, delete | **Adopt this vocabulary** (GitHub’s own docs). Add the trunk-based age limit so "feature branch" does not become a week-long fork of `main`. |
| 4 | **Gitflow** (`develop`, release, hotfix) | Versioned products with a release manager | Two integration branches. You would not know which one is submittable on 14 Dec. |
| 5 | **Fork and pull** | Outside contributors who must not have write access | All four of you need write on one repo. Extra remote, extra failure mode. A 2022 computing-education paper found this complexity cost novices more than it protected `main`. |
| 6 | **One long-lived branch per person** | Some teaching labs (personal branch all term) | Diverges for days. Same paper tells instructors to steer students off long-lived feature branches. |
| 7 | **GitLab Flow / environment branches** | Staged deploy (staging, production) | You have no staging environment. The "environment" is `main` plus a tag at freeze. |
| 8 | **Release branch only at freeze** | Teams that must keep experimenting after a submission cut | Optional on **12 Dec**: tag `stage1-precheck` from green `main`. Not a second development branch. |
| 9 | **Rulesets** | Public repos on Free; public and private on Pro/Team/Enterprise | **Use on this public repo.** Several rulesets can target `main`; read access can see them; enforcement can be Active or Disabled. |
| 10 | **Classic branch protection** | Same plan gate as rulesets for public Free | Works. Only one protection rule applies per branch. Prefer one ruleset so the whole team can see it without admin. |
| 11 | **Push rulesets to forbid `src/`** | Team and Enterprise, private/internal repos | **Unavailable** on a public repo (and on Free private). Cannot mechanically ban `src/` edits. Use ownership + review instead. |
| 12 | **Feature flags on trunk** | Trunk-based teams hiding unfinished work | Already your contract: `USE_STUDENT = False` until bench evidence. Keep using it. |

---

## Recommended default workflow

Weekly rhythm, from today through the 14 Dec pre-check. Feature freeze is **12 Dec**: after that, `main` gets fixes only (load, timeout, illegal move, swap), not new search or ML.

### Branch rules

1. Branch from fresh `main`. Name: `feat/<letter>-<issue>-<slug>` or `fix/<letter>-<issue>-<slug>`. Examples: `feat/b-12-mcts-rollout`, `fix/a-9-swap-colour`.
2. One author per branch (a pair counts as one author). Do not park the week’s work on `laymoi` or `dev`.
3. Lifetime: merge at the next integration slot or sooner. Trunk-based guidance is a couple of days; your slot is twice a week, so a branch should not cross two slots.
4. Shared files are A’s edit unless the PR says otherwise: `MyAgent.py`, `config.py`, `cmd.txt`, `build.sh`, `core/`, `docs/GROUP018-CONTRACT.md`. B/C/D call the frozen signatures; they do not reshape them inside a feature PR. A breaking change is its own PR to the contract, merged first; everyone else merges `main` after.
5. Before you ask for review, update the branch:

```bash
git fetch origin
git switch feat/b-12-mcts-rollout
git merge origin/main
# fix conflicts in your files only, then
git push
```

Merging `main` in (rather than rebasing) avoids force-push. Squash happens later, on the GitHub merge button, so `main` still gets one commit.

### Twice-weekly integration (pick two days, keep them)

1. Push the branch and open a **draft PR** into `main` early, with `Closes #<issue>` in the description. Drafts do not notify code owners. Mark **Ready for review** only when the slice is one issue, tests are included, and you have merged `main`.
2. One teammate reviews the same day. Prefer the directory owner when the author is someone else; if the author is the owner, anyone else with write access reviews. A reviews anything that touches `core/`, `MyAgent.py`, `config.py`, the contract, `.github/`, `src/`, `Hex.py`, or `Dockerfile`.
3. Author squash-merges, then deletes the branch (GitHub can do this automatically).
4. On updated `main`, inside the course image (Apple Silicon: `docker build --platform linux/amd64 -t hex .`):

```bash
python3 -m unittest discover -s agents/Group018/tests -v
python3 Hex.py -p1 "agents.Group018.MyAgent MyAgent" -p2 "agents.DefaultAgents.NaiveAgent NaiveAgent" --seed 1 -l /tmp/g18-1.log
```

Repeat seeds 1–5 (the team’s 5-game smoke). Read the last line of each log. This is a human ritual, not a required GitHub check.

5. On the **Thursday before 14 Dec**, and once on **12 Dec** before the tag: `python3 check_submission.py 18` inside that image. Passing means load, legal moves, swap, and resource limits — not strength.
6. **12 Dec:** from green `main`, tag `stage1-precheck`. Submit that tag’s `agents/Group018/` on 14 Dec even if a later commit lands on `main`.
7. Friday: diary / minutes. Move unfinished issues to the next milestone; do not leave them implied on a stale branch.

### Pull request shape

- Title: `B: random-rollout MCTS (#12)`.
- Body: what changed, how you tested, `Closes #12`. Keywords `Closes` / `Fixes` / `Resolves` auto-close the issue **only when the PR targets the default branch** (`main`).
- Size: one self-contained change plus its tests. Aim for a review a teammate can finish in one sitting. Split a "whole MCTS" PR into rollout, then selection, then time budget. Deletions and generated files are cheaper to review than 200 lines of new logic spread across `MyAgent.py` and three packages.
- Review bar: does it respect the contract, stay inside `agents/Group018/`, leave `USE_STUDENT` off unless the PR is explicitly the flag flip, and pass unit tests? Not a design seminar.

### Conflict rules

- Stay inside your directory: `search/` (B), `knowledge/` and `bench/` (C), `ml/` and `weights/` (D), `core/` + glue (A).
- Tests may sit in `agents/Group018/tests/` in the same PR. Don’t all edit one `test_everything.py`; add `test_<module>.py`.
- If Git marks a conflict in a file you don’t own, stop and talk. Do not "accept theirs" on `core/` and do not re-clone the repo to throw the conflict away (students in a studied project course did this and lost work).
- Contract change: issue labelled `owner-A`, PR merges to `main`, then other branches merge `main`. No silent signature edits.

---

## GitHub settings checklist

Repo is **public** under `ghilou05`, so rulesets, protected branches, required reviews, and CODEOWNERS are in the Free feature set. Standard GitHub-hosted runners are free on public repos. If someone later makes the repo **private** on a Free personal account, those protections drop off (they are Pro features for private personal repos) and Actions minutes start drawing on the owner’s included compute. Keep it public.

Settings → General → Pull Requests:

- Allow **squash** merging only. Turn off merge commits and rebase merging.
- Suggest updating the branch (the button). Leave "require branches up to date" **off** until CI is fast and stable (strict mode re-runs checks after every other merge).
- Automatically delete head branches.

Settings → Rules → Rulesets (one ruleset, target `main`, enforcement **Active**, bypass list **empty**):

- Require a pull request before merging.
- Required approvals: **1**.
- Do **not** require review from code owners (see trap below).
- Do **not** dismiss stale reviews yet (a one-line fix after approval should not need a second round before 14 Dec). Turn it on after the pre-check if you want.
- Require status checks to pass. In the picker, choose the check that already appears on PRs from `.github/workflows/basic-python-check.yaml`. The job id is `test`; the UI often shows `Tests / test`. Copy the exact string from a recent PR. Required checks must have succeeded in the repo in the past seven days, so run the workflow once before you require it.
- Leave "require branches to be up to date" **unchecked** (loose).
- Block force pushes. Block deletions.
- Do not require signed commits, linear history (squash already linearises), or a merge queue.
- No bypass for administrators. On classic branch protection the same switch is "Do not allow bypassing the above settings". Without it, the repo owner can merge with red checks or no review. Admins can also merge despite an open "request changes" unless bypass is removed.

CODEOWNERS (auto-request only, while the rule above is off):

- File: `.github/CODEOWNERS` on `main` (GitHub uses the first of `.github/CODEOWNERS`, `/CODEOWNERS`, `/docs/CODEOWNERS`).
- The file on the **base** branch (`main`) is the one that requests reviews.
- Paths are **case-sensitive**. `Group018` must match the folder.
- **Last matching pattern wins.** Put broad rules first, specific paths after.
- Two names on one line means **either** owner satisfies a code-owner rule, not both. A later duplicate line replaces the earlier owners; it does not add them.
- `!` negation and character ranges do not work.
- Each name needs **write** access. A wrong username assigns nobody.
- Draft PRs do not request owners until "Ready for review".

**Trap:** if you turn on "require review from code owners" and `search/` lists only B, B’s own PRs can never collect that approval. Do not enable the requirement for this team. CODEOWNERS is still worth it as a routing list.

Replace the placeholders with real GitHub usernames (write access). `ghilou05` is the repo owner account; map people explicitly, don’t guess from names.

```text
# .github/CODEOWNERS — last match wins. Requests review; does not block.
# Engine and submission surface. Do not edit these for marks.
/src/                        @OWNER_A
/Hex.py                      @OWNER_A
/Dockerfile                  @OWNER_A
/.github/                    @OWNER_A
/check_submission.py         @OWNER_A
/docs/GROUP018-CONTRACT.md   @OWNER_A

/agents/Group018/core/       @OWNER_A
/agents/Group018/MyAgent.py  @OWNER_A
/agents/Group018/config.py   @OWNER_A
/agents/Group018/cmd.txt     @OWNER_A
/agents/Group018/build.sh    @OWNER_A

/agents/Group018/search/     @OWNER_B
/agents/Group018/knowledge/  @OWNER_C
/agents/Group018/bench/      @OWNER_C
/agents/Group018/ml/         @OWNER_D
/agents/Group018/weights/    @OWNER_D
/agents/Group018/tests/      @OWNER_A @OWNER_B @OWNER_C @OWNER_D
```

Issues, not a board:

- Keep labels `owner-A`–`owner-D`, `week-N`, `stage-1`.
- Milestones with due dates: `pre-check 14 Dec`, `freeze 12 Dec`, `final 18 Dec`. A milestone shows open vs closed and a due date. A Projects board is a second list nobody will drag during week 3.
- One issue per mergeable slice. Branch name carries the issue number. PR description contains `Closes #<n>`.

---

## CI skeleton (commands, not a full YAML)

**Already present — keep as the required check.** `.github/workflows/basic-python-check.yaml`, on `push` and `pull_request`, `ubuntu-24.04`, Python 3.12:

```bash
python3 -m unittest discover
python3 Hex.py -l /tmp/py.log && tail -1 /tmp/py.log
python3 Hex.py -p1 "agents.DefaultAgents.ExternalAgent ExternalAgent" -l /tmp/java.log && tail -1 /tmp/java.log
```

Do not path-filter this file. A skipped required workflow stays **Pending** and blocks the merge. A job skipped with `if:` reports success and does not block; that is a different mechanism. Don’t need it here.

**Add — Group 018 unit tests, also on every PR, safe to require later.** New file, for example `.github/workflows/group018-unit.yaml`. No `paths:` filter if this job will be required. Trigger `pull_request` and `push` to `main`.

```bash
python3 -m unittest discover -s agents/Group018/tests -v
```

Use a **unique job id** (not `test`, which the course workflow already uses). Duplicate job names make required checks ambiguous.

**Add — submission gate, not required.** `.github/workflows/group018-submission.yaml`. Triggers: `workflow_dispatch` only, plus an optional `schedule` if you want a robot to run it on your two integration mornings. Hosted runners are linux/amd64, same arch as marking. Docker is the closer match to the course image; run it when you are willing to wait, not on every push.

```bash
python3 check_submission.py 18
docker build --platform linux/amd64 -t hex .
docker run --rm hex python3 check_submission.py 18
```

`check_submission.py 18` checks `agents/Group018/` and `cmd.txt`, then plays three clocked games (you vs Naive as Red, Naive vs you as Blue, you vs a swapper). Wall time can be long. That is why it is manual. The 5-seed smoke stays a local step; it is not a substitute for this script, and this script is not a strength test.

After 12 Dec, do not add a workflow that builds the `build` image or runs `build.sh` unless B’s compiled-search decision is actually in the tree. The default marking image is `docker build -t hex .` (target `game`).

---

## Minimal vs ideal

| | Minimal (do this week) | Ideal (if the minimal week is calm) |
|--|------------------------|--------------------------------------|
| Branches | `feat/` `fix/` off `main`, one author, squash merge, delete branch | Same, plus tag `stage1-precheck` on 12 Dec |
| Sync | `git merge origin/main` before ready | Same. Still no required rebase |
| Protection | Ruleset on `main`: PR + 1 approval + required `Tests / test` + no force-push + no admin bypass | Also require the Group 018 unit job, after it has gone green once |
| CODEOWNERS | File committed, code-owner **requirement off** | Still off. Add a second username on a line only if you later turn the requirement on |
| Review | 1 teammate, same day, one issue per PR | Author leaves a short test note in the PR body |
| CI | Leave the existing workflow required. Run `check_submission.py 18` locally at the two pre-check moments | Manual workflow for `check_submission.py 18` and, on 12 Dec only, the same command inside `docker run` |
| Tracker | Issues + labels + 3 milestones. Draft PR, `Closes #n` | Nothing else. No Projects board |
| Contract | A merges signature changes alone; others merge `main` after | Feature flag stays default-off for ML |
| Engine files | Social rule: no edits to `src/`, `Hex.py`, `Dockerfile` | CODEOWNERS requests A if someone touches them |

Adopt minimal even if ideal slips. A protected `main` plus short branches matters more than a second workflow.

---

## What not to do

These are the failures that show up in student teams and in the branching literature, mapped onto this repo.

- **Gitflow or a `develop` branch.** You then have two "latest" lines and a coin-flip on 14 Dec.
- **Forks between teammates**, or **one branch per person for the whole project**. Novices lose more time to the extra remote and to stale branches than they save in safety. Feature branches are the right model; they have to die at the merge slot.
- **Pushing straight to `main`**, including "tiny" edits to `Hex.py`, the `Dockerfile`, or `src/`. Those files are not in the tar, and changing them does not change the marker’s image. The repo owner can still do this until bypass is turned off.
- **A week-sized PR** the night before the integration slot. Review gets shallow, conflicts pile up, and a rejected approach wastes the week. Google’s practice is to reject oversized changes rather than review them badly.
- **Re-cloning to escape a conflict**, or accepting "theirs" on `core/` without A. Conflict means two edits to the same lines; the fix is on the branch, then a re-test.
- **Rebase and force-push as the team standard.** Fine for someone who already does it. As a rule for mixed experience it rewrites the branch the reviewer just read.
- **Required code-owner reviews with one owner per directory**, two required reviewers, signed commits, or a merge queue. Each one stalls a four-person evening. Studies of industrial review do not justify two reviewers here: Google’s measured median is one reviewer on small changes; an earlier multi-company study argued two reviewers find more defects. For this deadline, one careful review of a small diff is the available option.
- **Path filters on a required workflow.** Official Actions docs: the check stays Pending and the PR cannot merge. Filter only optional workflows.
- **`check_submission.py` on every push.** Three real-time games will queue behind coursework and still will not prove the bot is strong.
- **A GitHub Project board as the plan.** You already have issues, labels, and a dated pre-check. Milestones attach to those. A board becomes a second, stale status.
- **Holding ML or a compiled `build.sh` on a long branch** "until it works". Land it dark (`USE_STUDENT = False`, or don’t add `build.sh` until the week-2 sim-count decision). `main` must play legal moves without that work.
- **Editing `GROUP018-CONTRACT.md` inside a search/knowledge PR.** The contract is the API freeze. Change it in the open, then rebase everyone onto it by merging `main`.

---

## Synthesis across sources

| Claim | Confidence | Why |
|-------|------------|-----|
| Short-lived branches into one releasable `main` fit this team; Gitflow, forks, and personal long-lived branches do not | High | GitHub Flow docs, trunk-based "couple of days / one author", ACE 2022 classroom paper (feature branching over fork-and-pull; warn against long-lived branches), AWS prescriptive guide ranking ceremony |
| Public Free repos can use rulesets, required reviews, and CODEOWNERS; private Free personal repos cannot | High | GitHub plans page and rulesets availability note. This repo is public |
| Rulesets layer with each other and with classic protection; the strictest version of a repeated rule wins; only one classic protection rule applies | High | About rulesets |
| CODEOWNERS: last match wins; any one listed owner is enough; file must be on the base branch; drafts do not request owners | High | About code owners; changing the stage of a pull request |
| Sole code-owner requirement blocks the owner’s own PRs | High as a practical consequence | Required approval must come from a reviewer with write access, and a single listed owner who opened the PR cannot be that reviewer. Not turned into a docs quotation about "self-approval" because the fetched review page did not contain that sentence; the safe setting is to leave the requirement off |
| Admins can merge without the required review unless bypass is disabled | High | Approving-a-PR docs tip, fetched this session |
| A path-filtered skip of a **workflow** leaves a required check Pending; a conditional skip of a **job** counts as success | High | Triggering a workflow; using conditions to control job execution |
| Standard runners are free on public repositories; $12 included compute is for private/internal use on Free | High | GitHub Actions billing |
| Push rulesets cannot protect `src/` here | High | Push rulesets are Team/Enterprise and private or internal |
| One reviewer is the right count for this team | Medium | Google ICSE 2018 median reviewer count is 1 and median diff is 24 lines; Rigby and Bird’s earlier study favoured 2. Course constraint (4 people, 2 merges/week) decides it |
| ~100–200 lines is a useful PR ceiling | Medium | Google eng-practices ("100 usually reasonable, 1000 usually too large"); *Software Engineering at Google* ch. 9 ("about 200"). Neither is a hard tool limit |
| Milestones beat a new board for a 4-week dated plan | Medium | Milestones are GitHub’s dated issue groups. The "boards go stale" part is a fit judgement for this team, not a study |

`Closes #n` works only for PRs into the default branch. Your default branch is `main`, so the keyword is safe if you stop opening PRs into personal branches.

---

## Focused implications for Group 18

1. A configures the ruleset and squash-only merges. Until "no bypass" is on, process is optional and the owner account can still push `main`.
2. Everyone else: one directory, one issue, one short branch, draft PR, merge `main` before ready, one review, squash.
3. Do not spend the week before 14 Dec on a Projects board, fork workflow, or Docker-on-every-PR. Spend it on the ruleset, CODEOWNERS usernames, and two successful `check_submission.py 18` runs (integration week and 12 Dec).
4. C’s tree is both `knowledge/` and `bench/`. Those two directories will conflict with each other if C uses two branches that both edit `bench/` helpers. One branch at a time, or split bench helpers into the earlier PR.
5. D’s work is the most likely long branch. Land loader stubs on `main` with the flag off; keep training scripts mergeable even when weights are empty.
6. B’s possible `build.sh` is a contract-level change (new file at the submission root, build image, time). It gets its own issue and A’s review, after the week-2 sim-count decision, not a quiet commit on the MCTS branch.

---

## Deprioritized / out of scope

- **Gitflow, GitLab Flow, fork-and-pull, per-person long-lived branches, direct-to-`main` trunk.** Considered above; they fight the "always submittable" rule or the experience mix.
- **Merge queue, signed commits, ruleset commit-message regex, CODEOWNERS-as-a-hard-gate, path-filtered required CI.** Cost is higher than the defect rate you can afford to catch in three weeks.
- **GitHub Projects, org-level rulesets, required-reviewer teams.** This repo is user-owned. The ruleset "required reviewers" team picker does not exist on user-owned repositories (no teams). Milestones and `CODEOWNERS` usernames cover it.
- **Push rulesets and "block `src/` in Git".** Plan limitation, stated above. Review plus a social rule is the available control.
- **How many defects a second reviewer would find in this codebase.** Not measurable from the sources; the cadence argument is the one that applies.
- **Rewriting the agent, the contract, or CI YAML in the repo.** This memo does not change the tree. Someone still has to add the ruleset in the GitHub UI and, if you want the extra workflows, commit them.

---

## Sources

### Primary / official

- [About rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) — multiple rulesets, layering, Active/Disabled, 75 per repo. Availability snippet in [github/docs `repo-rules.md`](https://github.com/github/docs/blob/main/data/reusables/gated-features/repo-rules.md): rulesets on public repos for Free; public and private for Pro, Team, Enterprise Cloud. Push rulesets are not on Free public.
- [Available rules for rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) — required PR, code owners (any one owner), strict vs loose status checks. Team required-reviewers "not available on user-owned repositories".
- [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) — one classic rule, required checks, unique job names, admin behaviour.
- [Troubleshooting required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks) — success includes skipped and neutral; check must have passed in the past seven days; `workflow_dispatch` checks do not satisfy a PR rule.
- [About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners) — syntax, last match, drafts, any-owner approval, write permission.
- [GitHub flow](https://docs.github.com/en/get-started/using-github/github-flow) — branch, draft PR, review, merge, delete.
- [Changing the stage of a pull request](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/changing-the-stage-of-a-pull-request) — ready-for-review notifies code owners; drafts cannot be merged.
- [Linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue) — `Closes`/`Fixes`/`Resolves` only when targeting the default branch.
- [About milestones](https://docs.github.com/en/issues/using-labels-and-milestones-to-track-work/about-milestones).
- [GitHub’s plans](https://docs.github.com/en/get-started/learning-about-github/githubs-plans) — Free public "full feature set"; protected branches, required reviewers, and code owners listed under Pro for **private** repositories.
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) — standard hosted runners free on public repos; Free plan $12 included compute for private use.
- [Trigger a workflow](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow) — path filters; skipped **workflow** stays Pending and blocks a required check.
- [Control jobs with conditions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions) — skipped **job** reports success.
- [Approving a pull request with required reviews](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/reviewing-changes-in-pull-requests/approving-a-pull-request-with-required-reviews) — owners can merge without approval unless bypass is removed; "request changes" blocks only when PR rules are on.
- Course repo (local, 2026-12-03): `.github/workflows/basic-python-check.yaml`, `Dockerfile` (`ubuntu:24.04`, `python3.12`), `check_submission.py` header, `docs/GROUP018-CONTRACT.md`, `docs/GROUP018-DEV.md`. `gh repo view`: `visibility=PUBLIC`, default branch `main`.

### Authoritative secondary

- [Trunk Based Development](https://trunkbaseddevelopment.com/) and [Short-lived feature branches](https://trunkbaseddevelopment.com/short-lived-feature-branches/) — branch age of a couple of days, one author (or a pair), PR variant still counts as trunk-based. The same pages discuss AI-agent commit rate; that discussion is not why this team should use PRs.
- [Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html) — ~100 lines usually reasonable, ~1,000 usually too large; no hard cutoff.
- [Software Engineering at Google, ch. 9](https://abseil.io/resources/swe-book/html/ch09.html) — about 200 lines; one reviewer is normal when changes are small.
- Sadowski et al., "Modern code review: a case study at Google", ICSE 2018. [ACM](https://doi.org/10.1145/3183519.3183525), [author PDF](https://www.ifi.uzh.ch/dam/jcr:d3de75f7-1464-4463-a539-dde7714f0035/icse2018seip.pdf) — median diff 24 lines; fewer than 25% of changes have more than one reviewer.
- [AWS Prescriptive Guidance: Git branching strategies](https://docs.aws.amazon.com/prescriptive-guidance/latest/choosing-git-branch-approach/git-branching-strategies.html) — trunk vs GitHub Flow vs Gitflow, ceremony compared. Vendor guide; used for the taxonomy, not for a claim that AWS customers succeed with one model.

### Education / industry (method noted)

- "GitHub in the Classroom: Lessons Learnt", Australasian Computing Education Conference, 2022. [ACM HTML](https://dl.acm.org/doi/fullHtml/10.1145/3511861.3511879) — mandate feature branching for novices; fork-and-pull cost more than it saved; long-lived feature branches were the failure mode they had to unteach. Author names were not in the fetched text.
- Course report PDF, [cochez.nl `dvcs-misconceptions-final.pdf`](https://www.cochez.nl/papers/dvcs-misconceptions-final.pdf) — students described re-cloning to get past conflicts; VCS did not replace knowing whether teammates were moving. Survey n is small (21 of 26 in one cohort; supervision experience cited as 170 students). Treat as a failure-mode source, not a rate.

### Low confidence (not used for recommendations)

- Third-party Gitflow comparison tables and CODEOWNERS blog posts. They match the official pages on last-match and branch types; they are not cited as evidence where a docs page exists.
- Duke and UCSD lab pages that **teach** a personal branch or a deliberate conflict. Useful as examples of the long-lived-branch variant, not as a workflow to copy for marking.

---

*Global research memo. Wide corpus first; executive summary reflects holistic synthesis filtered to Group 18’s submission constraints.*
