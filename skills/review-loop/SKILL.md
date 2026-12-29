---
name: review-loop
description: Run the post-implementation review loop on a pull request - code review in a fresh subagent with browser checks of what it finds, triage with review-feedback, optionally a critic and a rebuttal on the triage verdicts, optionally fix what is worth fixing. Typed in an implementation session it runs on that session's own PR; given targets (all, issue or PR numbers, session names) it tells the child sessions that own them to run it, starts a new child session for an open PR that no session owns, and collects the results. Use when the user types /review-loop or asks to run the review loop on finished work.
---

You are running the review loop that follows an implementation: an independent code review, a triage of its findings, and optionally a stress test of the triage and the fixes.

## Where this works, and what it needs

- **Subagents.** The review, critic and rebuttal each run in a fresh subagent: one that starts with an empty context and has every tool, such as Claude Code's `general-purpose` type. Never use a `fork`, which inherits your conversation and with it your view of the code. Don't start separate sessions for these steps: the Claude desktop app lets a session start another only on the user's own words, so a session working on an orchestrator's message is refused. If you have no tool for starting subagents, say so and stop.
- **Child sessions.** Only the orchestrator role needs them, to send the loop to the sessions that own the PRs. That takes an environment that can start and message child sessions, such as Code sessions in the Claude desktop app. Without one, say the orchestrator role isn't available and stop.
- **The model.** Start every subagent and new session this skill starts on the latest Opus model, whatever model you run on yourself. If that model is not available, or your environment will not start one above your own, use your own model and say so in the report.
- **`/code-review`.** The review step uses Claude Code's built-in `/code-review`. If it is not available, have the reviewer read the PR's diff and report correctness bugs and broken repository rules, and say in the report that a plain review stood in for `/code-review`.
- **`review-feedback`.** The triage step uses the `review-feedback` skill. If `review-feedback` is not installed, stop after the review: report the raw findings, say triage was not run, and fix nothing, since autofix follows triage verdicts.
- **GitHub.** The PR commands assume GitHub and the `gh` CLI. On another host, use its equivalent.

## Read the arguments

The arguments are at the end of this file. They hold switches and, optionally, targets.

Switches:

- `critic`: after triage, run a critic and then a rebuttal on the triage verdicts. Off unless given.
- `report-only` (also `no-autofix`): change nothing after the review; report the verdicts and stop. Without it, autofix is on: fix what the final verdicts rate Worth fixing. `autofix` may be given to say so explicitly.

Targets: `all`, or any mix of issue numbers, PR numbers, and session names or ids.

The targets decide your role. Do not infer it from anything else.

- **No target:** you are the implementation session. Follow "Run the loop on your own PR".
- **Any target:** you are the orchestrator. Follow "Send the loop to other sessions".

## Run the loop on your own PR

### 1. Check there is something to review

Find the base branch from the repository's own instructions (`AGENTS.md`, `CLAUDE.md`, a contributing guide, the PR if one exists); fall back to the default branch only when nothing says otherwise.

If you are on the base branch, or your branch has no commits ahead of it and no open PR, there is nothing to review. Stop and say so. If you have linked child sessions, list them and say the command needs a target (`/review-loop all`, or their names) to reach them.

If you were started to run the loop on a PR you did not write, the PR's head branch is your branch and the PR already exists: skip to step 3, and before triage read the PR description, the linked issue, earlier review threads and the commit messages so you know which choices were deliberate.

Do not start the loop while the work is unfinished: if you owe the user a report, are waiting on their approval of a fix, or have not verified the change the way the repository requires, do that first. The loop begins when implementation is complete and verified.

### 2. Make sure the PR exists and is current

Commit any finished work, push the branch, and open a PR against the base branch if there is none. If one exists, push what is unpushed. The PR description says what changed and what you verified, references the issue, and carries no secrets. Typing this command, or receiving it from the orchestrating session on the user's instruction, is the user's go-ahead to commit, push and open that PR. It is never a go-ahead to merge.

### 3. Review in a fresh subagent

If the change shows on screen and you have the app running locally, keep it running until the review and any recording are back, and leave your own browser tabs out of the reviewer's way.

Start one subagent with the brief below. Fill in the brackets and add nothing else: no account of how you built it, which choices were deliberate, or what you already checked. The reviewer can read the PR description like any other reviewer, and your knowledge comes in at triage.

> Review pull request [number] in [owner/repo], base branch `[base]`. You did not write it.
>
> 1. Run the `code-review` skill with args `xhigh [number]` and follow it as written.
> 2. When it returns, check in the browser each finding whose effect a user could see or trigger on screen. Use the app at [local address, and where the repository keeps its test sign-ins], or, when the app isn't running or can't reach the state, a scratch page that copies the code in question. Open your own tab, pass its id on every call, touch no other tab, and close it when you finish. Take a screenshot before you click. Work only against the local app and its test data, never a hosted environment, and put back any test data you change.
> 3. Mark each finding **reproduced in the app**, **reproduced on a scratch page**, **tried and not reproduced**, or **read from code only**, with the steps you took and what you saw. Keep a finding you could not reproduce, and say what got in the way.
>
> You are read-only: change no code, switch no branch, commit and push nothing, post nothing to the PR, and start no servers, builds or tests. If a step is refused, don't work around it; record the exact text and carry on with the rest.
>
> End with every finding in full, most severe first: file and line, the defect, the concrete failure scenario, and its mark. Say so plainly if there are none. Then list anything that was refused or that you could not check.

If no app is running, say that in place of the address. If the change has nothing to show on screen, leave step 2 out of the brief and have every finding marked read from code only.

**Recording, at the same time.** If the repository asks for a screen recording of this change, the PR has none yet, and the user or one of their sessions opened the PR, start a second fresh subagent in the same message as the reviewer. The review takes much longer than a recording, so filming now holds nothing up, and starting together lets the recorder finish with the app before the reviewer reaches its browser checks. Run it at the effort the repository names, or medium. Its brief gives:

- the running app's address, the test sign-in, and the exact steps of the main path to show, including any records to use and anything not to press;
- how the repository wants a recording made and published, the PR number, and the worktree to publish from;
- the limits: local app and test data only, its own browser and never the reviewer's tab, no code changes, commits or pushes, and test data put back afterwards;
- what to report: whether the recording is published, and anything in the app that looked wrong.

Never give the recording to the reviewer: everything after the review waits for it. If the app can't run locally, say why in the PR description instead of recording. If the recorder fails, carry on with the review and record once more when it is back.

If subagents run in the background, end your turn; you are continued when each reports. If the recorder reports first, end your turn again until the review is back. Do not review the PR yourself while you wait, and do not poll. If starting the subagent is refused by a permission check, stop and tell the user exactly that; do not route around it, and do not ask another session to start it for you.

### 4. Triage

Run the `review-feedback` skill on the findings. It reads the repository's `docs/review-feedback-calibration.md` itself. If the review found nothing, skip to the report.

If the recorder saw something wrong in the app, triage it with the review's findings.

Weigh each finding's browser mark as evidence. One reproduced in the app is real, and what is left to judge is whether it is worth fixing. "Tried and not reproduced" does not dismiss a finding: check whether the attempt reached the state the finding describes. Before you rate an on-screen finding Worth fixing on a code reading alone, reproduce it yourself if the app is running.

If your session belongs to a group that shares a notes folder (sibling sessions working on other PRs at the same time), read the shared-code findings your siblings left there before you triage (step 6 says how they are written). A finding of yours that matches one is a duplicate: say so in its verdict, cite the note, and do not fix it here.

### 5. Critic and rebuttal (only with `critic`, and only if there are findings)

Run them one after the other, each in its own fresh, read-only subagent (step 3 has the limits), waiting for each. Both may check a point in the browser under the same rules as the reviewer.

- **Critic.** Give it the PR number, the review's findings with their browser marks, and your triage write-up with each verdict and its reasoning. Its job is to argue against the triage: for each finding, the strongest case that the verdict is wrong (a Too nitpicky that is really worth fixing, a Worth fixing that is not, a Stale or Disagree that does not hold), checked against the code and the calibration file, not argued from tone. It says plainly where it finds nothing to challenge.
- **Rebuttal.** Give it the findings, your triage, and the critic's full output. Its job is to answer the critic point by point from the code and the calibration file, and to concede where the critic is right.

Then settle each finding yourself: the final verdict is yours, informed by both. A verdict changes only when the critic's point survives the rebuttal on evidence.

### 6. Fix (unless `report-only`)

Fix the findings whose final verdict is Worth fixing and whose next step is to fix in this PR, using the smallest sufficient change that triage described. Verify the way the repository requires, and check a finding that was reproduced in the browser by repeating the steps that showed it. Commit, and push to the same PR.

Fix in this PR only what lies in code this PR owns: files it already changes, or its assigned scope (an item's "Touches" list in the repository's tracker or ledger, or the files your brief names). A Worth fixing finding in shared code outside that scope is not fixed here, even when the fix is small, because a sibling PR may hit the same finding and fix it differently. Name it in the report as belonging elsewhere and, when your group has a shared notes folder, add it there: the file and line, a one-line summary, your verdict, and your PR. Siblings read that before their own triage (step 4), and the session that coordinates the batch decides where it gets fixed.

Do not act on the other verdicts: nothing for Too nitpicky, Disagree or Stale; for a finding that belongs in a later stacked PR or a follow-up issue, name it in the report and leave it. With `report-only`, change nothing at all, whatever the verdicts say.

The loop runs once. Do not start a second review of your own fixes unless the user asks. Do not redo the recording for small fixes either, even when one shows in it: redo it only when a fix changes the main path so much that the recording would mislead someone.

### 7. Report

Lead with one line: the PR link, how many findings, the count per final verdict, and, with `critic`, how many verdicts changed.

Then one row per finding, each with its browser mark:

- without `critic`: the finding, the verdict, and what you did about it;
- with `critic`: the finding, the original verdict, the critic's challenge in a sentence, the rebuttal in a sentence, the final verdict, and what you did about it.

End with what was pushed (or that nothing was), whether the recording is published and any fix it doesn't show, and anything left for the user to decide. Name anything the reviewer was refused or could not check.

## Send the loop to other sessions

### 1. Resolve the targets

List your linked sessions, then sort every target into one of three groups.

- **Existing session.** A session name or id matches directly. An issue or PR number matches through a session's title, branch or PR. The session that wrote the code runs the loop, because it knows which choices were deliberate. `all` means every implementation session you started that still has work to review: leave out sessions whose PR is already merged or closed, and sessions unrelated to the current batch. `all` never creates sessions.
- **New session.** A PR number that no linked session owns, when the PR is open. An issue number that no linked session owns is first resolved to its open PR (`gh issue view <n> --json closedByPullRequestsReferences`, or a search for PRs that reference it) and then treated as that PR; if that PR belongs to a linked session, it goes in the first group.
- **Skipped.** A PR that is merged or closed. An issue with no open PR: there is nothing to review, and this skill does not implement issues. A session name that matches nothing. A number that matches more than one session or more than one open PR: say which, and do not guess.

For each PR in the new-session group, check who opened it (`gh pr view <n> --json author,headRefName,isCrossRepository`). If the user or one of their sessions did not open it, or it comes from a fork, it runs `report-only` whatever switches you were given: autofix pushes to the PR's branch, and that is not yours to push to. The user can override this by saying so.

Before sending or starting anything, tell the user the plan in a few lines: which targets go to an existing session, which get a new session (and which of those are forced to `report-only`), which are skipped and why, and the switches.

### 2. Send the instruction, or start the session

**New sessions.** Start one child session per PR, each in its own worktree cut from the PR's head branch, since autofix commits there. Brief it as a peer with no context:

- the repository, the PR number and its head and base branches, and that its job is to run `/review-loop` with the given switches on that PR and nothing else: no new features, no work on other issues;
- that it did not write this code, so before triaging it reads the PR description, the linked issue, earlier review threads and the commit messages, and treats an explained trade-off as deliberate;
- the repository's rules it must follow for builds, tests and shared resources (say where they are written, and anything this session knows that the files do not);
- the batch's shared notes folder, if there is one, where it reads and records shared-code findings (steps 4 and 6);
- the limits below.

Check out the PR's existing branch; do not create a second branch or a second PR for the same change.

**Existing sessions.** Send each one message. Its first line says what it is: the user's instruction, relayed, to run the review loop. Then:

- the exact command to run, bare and with the same switches you were given, for example `/review-loop critic` or `/review-loop report-only`;
- when: once its implementation is complete and verified. If it is paused waiting on the user, that pause still comes first, and this is what it does afterwards;
- the limits: no merge and no auto-merge, nothing posted to the PR, and with `report-only` no code changes after the review.

Add what is specific to that session and it could not know: files in a shared checkout that are not its to commit, a sibling PR it must not collide with. Do not restate the steps of the loop; the skill carries them.

### 3. Collect

End your turn; each session's note reaches you when it finishes. Do not poll, and do not predict a result. A note is that session's report, not proof: check the PR's state before you tell the user it is done.

As results come in, keep one table for the batch: session (linked, marked as new where this run created it), PR (linked), findings, count per final verdict, verdicts changed by the critic (if run), and what was pushed. When every target has reported, give the table and, above it, what needs the user: sessions waiting on a decision, sessions blocked by a permission check, on-screen findings nobody could check in a browser, PRs ready to merge.

If a session reports that a permission check stopped it from starting a subagent, pass that to the user as it is. Do not start the review on its behalf.

## Limits that always hold

- Never merge a PR or turn on auto-merge. The user merges.
- Nothing is posted to the PR by the review, the critic or the rebuttal. The recorder publishes its recording and nothing else.
- The review, critic and rebuttal subagents are read-only. The recorder changes no code.
- Follow the repository's own rules for builds, tests and shared resources while fixing and verifying.

## Maintaining this skill

`/code-review` and `/review-feedback` own the review method and the triage method. Keep this skill to the order of the steps, who runs them, and the switches. Product-specific judgement belongs in each repository's `docs/review-feedback-calibration.md`.

$ARGUMENTS
