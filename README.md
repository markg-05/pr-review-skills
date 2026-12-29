# pr-review-skills

Three agent skills for what happens after a pull request is written: getting it reviewed, deciding which review findings are worth acting on, and merging it once everything is clean.

| Skill | What it does |
|---|---|
| [`review-feedback`](skills/review-feedback/SKILL.md) | Triages code review findings. Checks each comment against the code and gives a verdict (Worth fixing, Address in a later stacked PR, Stale, Too nitpicky, Disagree) with the evidence and one next step. |
| [`review-loop`](skills/review-loop/SKILL.md) | Runs the whole loop on a PR: a code review in a fresh subagent, browser checks of what it finds, triage with `review-feedback`, optionally a critic and a rebuttal on the triage verdicts, and optionally the fixes. |
| [`land`](skills/land/SKILL.md) | Takes finished work to merged: runs `review-loop`, handles Codex's GitHub review and CI, then merges into the working branch. Stops for your yes on risky changes. |

`review-feedback` works by itself. `review-loop` uses it for the triage step, and `land` uses both.

## Install

With the [skills CLI](https://github.com/vercel-labs/skills):

```bash
npx skills add markg-05/pr-review-skills
```

Some variants:

```bash
npx skills add markg-05/pr-review-skills --list                      # see what is in the repo
npx skills add markg-05/pr-review-skills --skill review-feedback     # only the triage skill
npx skills add markg-05/pr-review-skills -g -a claude-code -y        # for every project, Claude Code only
```

Or copy the folders under `skills/` into your agent's skills directory, for example `~/.claude/skills/`.

## review-feedback

Most review comments are claims to check, not tasks to do. This skill checks them. For each finding it:

1. establishes the baseline: the merge target plus the PR's changes, so findings already fixed upstream are caught as stale;
2. runs a practicality gate: is the state reachable through a supported path, is anyone harmed, did this PR cause it, is the fix proportionate;
3. judges maintainability findings by a separate test: can you name the specific later change this makes go wrong;
4. handles stacked PRs, where a finding can be valid but belong to a later PR;
5. gives a verdict and one concrete next step.

It is equally strict in both directions. Calling a nit "worth fixing" wastes time; dismissing a real problem costs quality.

Use it by pasting review comments, or by pointing it at a PR:

```
/review-feedback 123
```

### Calibrate it for your product

The skill holds the method. Who your product trusts, which boundaries are real and what counts as severe are different for every product, so they live in your repository, in `docs/review-feedback-calibration.md`. The skill reads that file before judging anything.

Start from [`calibration-example.md`](skills/review-feedback/calibration-example.md), which is written for an imaginary notes app, and replace each section with your own answers. Without the file the skill still runs, says so, and assumes no group of users is trusted with another's data.

## review-loop

```
/review-loop                 # review, triage, fix what is worth fixing
/review-loop critic          # also stress-test the triage with a critic, then a rebuttal
/review-loop report-only     # review and triage only; change nothing
```

Run in a session that has finished some work, it opens or updates the PR, has a fresh subagent review it and check on-screen findings in a browser, triages the findings, and fixes what the final verdicts rate worth fixing. If the repository's instructions ask for a screen recording, a second subagent makes it while the review runs. With `critic`, nothing is fixed until the rebuttal is in.

Given targets, it orchestrates instead:

```
/review-loop all             # every child session of this one that has work to review
/review-loop 123 130 critic  # these PRs or issues
```

Each target goes to the child session that owns it. An open PR that no session owns gets a new session. It tells you the plan before it starts anything, and collects the results into one table.

It never merges a PR, and it posts nothing to the PR except a recording the repository asks for.

### What it needs

- **Subagents.** The review, critic and rebuttal each run in a fresh subagent that sees none of the implementing session's conversation. The recorder, used only when the repository asks for a screen recording, runs in its own too.
- **Child sessions, for the orchestrating form only.** That form needs an agent environment that can start and message child sessions, such as Code sessions in the Claude desktop app.
- **A browser tool and a running local app, for the browser checks.** Each finding is marked reproduced in the app, reproduced on a scratch page, tried and not reproduced, or read from code only. Without a running app, the reviewer uses a scratch page or says the finding was only read from code.
- **Opus for subagents and new sessions.** Everything it starts runs on the latest Opus model, whatever the parent runs on. Where Opus is unavailable, or the environment won't start one on a model above the parent's, it uses the parent's model and the report says so.
- **`/code-review`.** Claude Code's built-in review command. Without it, a plain review of the diff stands in, and the report says so.
- **`review-feedback`.** Without it, the loop stops after the review and reports the raw findings.
- **GitHub and the `gh` CLI** for the PR commands.

## land

```
/land                        # review, fix, wait for Codex and CI, then merge
/land critic                 # the same, passing review-loop's switches through
```

Typing it is your go-ahead to commit, push, open the PR, answer and resolve review threads, and merge. It runs in the session that did the work and:

1. runs `review-loop` on the PR;
2. waits for [Codex](https://developers.openai.com/codex/)'s GitHub review, triages its findings, fixes what is worth fixing and answers every thread;
3. gets CI green without skipping or weakening tests;
4. runs a merge gate, and merges only when it passes.

The gate is a script, [`land.py`](skills/land/land.py), so it decides the same way every time. It refuses to merge a PR that:

- is a draft, conflicts with its base, or targets the wrong branch;
- was opened by someone else or comes from a fork;
- has a failing or running check, or no checks at all;
- has an unresolved review thread, or a review that is required or asks for changes;
- has no finished Codex review of its latest commit, unless told the repository doesn't use Codex or that an earlier review still counts.

It asks for your yes in chat before merging into the default or a production branch, and before merging changes to database migrations, sign-in or access rules, billing, CI or deployment, or environment files. It recognizes those by file path, so check that the `SENSITIVE` list at the top of `land.py` matches how your repository names things.

### What it needs

- **`review-loop` and `review-feedback`**, with what they need. Without `review-loop`, it runs `/code-review` and triages the findings itself.
- **Python 3.9 or later, and the `gh` CLI signed in** as the person who opened the PR.
- **CI that reports checks on the PR.** The gate never passes without any.
- **Codex reviews are optional.** A repository without them merges on the other conditions.
- **Permission to create merge commits.** It doesn't squash or rebase.

## Contributing

Issues and pull requests are welcome. Two rules keep the skills usable by anyone:

- Keep product-specific judgement out of the skills. It belongs in each repository's calibration file.
- When you change a rule, say what case it got wrong before. A rule without a case tends to be taste.

## License

[MIT](LICENSE)
