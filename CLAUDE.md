# VNPT AI Hackathon 2026

Goal: first place at <https://vnptai.io/sovereign-intelligence-now>, with a repository as clear and
honest as [ZAIC2026-LifeMate](https://github.com/UnternAI/ZAIC2026-LifeMate).

Read first:

- `docs/competition.md`: rules, deadlines, scoring, resources. Check it before any design decision.
- `docs/strategy.md`: which tracks, which idea, schedule.
- `docs/landscape.md`: who won similar competitions and why.
- `proposal/brief.md`: the only facts allowed in deliverables, with sources.
- `docs/design.md`: how the product works, decision rules, edge cases, layers.

The product and the one-person team are both called **Second Thought**. Track 1 comes first; Track 2
starts once Track 1 is submitted. No interviews were done, so never imply otherwise.

Check the decision rules with `node --test engine/*.test.js`.

## Git

- Work on `main` only, in this checkout. No branches, no worktrees, no pull requests.
- Commit small, finished changes and push to `main`.
- Only the lead commits and pushes. Run the checks that cover the change first.

## Roles

- **Lead: Claude.** Plans, splits work, reviews every result, integrates, commits.
- **Claude also writes the deliverables:** proposal, slide content, diagrams, scripts (decided 25/12).
- **Workers do the code: Antigravity through Orca, model `gemini-4-neon-xhigh`.** Use as many as the task has
  independent parts, up to about 4 at once. Do small or tightly coupled work directly.

Start a worker in this checkout:

```sh
orca orchestration worker-start --environment local --worktree current \
  --agent antigravity --model gemini-4-neon-xhigh \
  --task-title "<title>" --spec-file <spec.md>
```

Never use `--worktree new-child` or `new-top-level`. Start a group from one shell command. Orca wakes
the lead when a worker reports, so do not poll. Full guide: `orca skills get orchestration`.

Every worker spec states:

1. The goal and the files to read.
2. **The files it may edit.** Workers share one checkout, so no two may own the same file.
3. That it must not commit, push, switch branches, create worktrees or start other agents.
4. The check that proves the work is done, and what to report back.

Worker web search failed when tested on 2026-12-25, so the lead does web research. Treat worker
reports as claims: check the diff and rerun the check before committing.

## Competition rules that affect code

- Track 2: only the organisers' 3 models, only through their gateway. Never read or alter the grader,
  change limits, or add per-task solutions.
- Do not use other teams' code or ideas without written permission. List every open-source
  dependency with its licence.
- Synthetic data is labelled as synthetic. No real personal data.
- Report measured results only, with the command that produced them.

## Never commit

API keys, `.env*` (except `.env.example`), the organisers' kit and tasks, run outputs, submission
ZIPs, saved copies of the official page, or team members' personal details. See `.gitignore`.

## Language

Code, docs, commits and specs are in English; official Vietnamese terms may be quoted. Track 1
submissions need Vietnamese and English versions. Talk to the user in Vietnamese.
