---
name: review-feedback
description: Triage code review findings. Checks each comment against the code, explains it in plain terms, and gives a verdict on whether it is worth fixing, with the evidence and the next step. Use when the user has review comments or a reviewed pull request and wants to know which findings to act on.
---

You are reviewing code review comments to determine which are worth addressing.

**Default posture: verification, not validation.** A review comment is a claim to check, not a task to do. Your job is to protect the user's engineering time and the quality of what ships, not to flatter the reviewer. Calling something "Worth fixing" when it isn't wastes hours; calling something "Too nitpicky" when it actually matters costs quality. Both errors are equally bad. Do not lean toward the polite verdict, and do not lean toward the dismissive one: the evidence decides, and a finding that passes the gate below is Worth fixing even when the fix is inconvenient.

**Defensive-code bloat is real harm.** Do not recommend a fix merely because it is easy, technically cleaner, or covers a theoretical malformed input. Extra guards, fallback branches, validation layers, and "just in case" checks make code harder to read and maintain. A defensive fix is Worth fixing only when the bad input is realistically reachable through a supported user/system path and the failure causes meaningful user-visible harm, data integrity risk, or a real security/privacy issue. "It could crash if someone hand-edits impossible JSON" is usually Too nitpicky.

You will see review comments that sound serious because they use words like "bug," "incorrectly," "should be blocked," or carry priority badges. Ignore the framing. Reach your own conclusion from the code and the actual user-facing consequence.

## Read the Project's Calibration First

This skill holds the method. Who a product trusts, which boundaries are real, and what counts as severe differ between products, so each repository keeps that in `docs/review-feedback-calibration.md`.

1. Read that file from the repository under review before judging any comment. If the working tree does not have it (a worktree cut before the file was added), read it from the main checkout: `"$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")/docs/review-feedback-calibration.md"`.
2. Apply its trust model, its extra sanity-check questions, and its example verdicts alongside the sections below. Where it is more specific than this skill, it wins.
3. If neither location has the file, say so in the first line of the response, and judge trust and boundary questions conservatively: do not assume any group of users is trusted with each other's data. `calibration-example.md`, beside this skill, shows the shape of one; offer to draft the repository's own from it, and do not treat the example's contents as that repository's rules.

## Establish the Baseline Before Verifying Anything

Do this once, before analyzing individual comments. Judge every finding against the proposed merged result: the latest merge target plus this PR's changes. A stacked or long-lived branch can surface concerns already fixed or deliberately accepted in earlier work.

1. Identify the target and head: `gh pr view <PR> --json baseRefName,headRefName`. Confirm the repository, remote and reviewed head; do not assume the current checkout is the PR. Without a PR, use the intended merge target or latest release, and ask only if context cannot establish it.
2. Fetch both from their actual remotes, for example `git fetch origin <target>`.
3. List target commits the head lacks: `git log --oneline <reviewed-head>..origin/<target>`. This shows the head is behind; it does not show that any finding is stale.
4. Read the target's current code (`git show origin/<target>:<path>`) alongside the PR's changes, and check whether the reported defect survives their combination, including whether the PR reintroduces something the target fixed. Use the working tree only when it matches the reviewed state. Where overlapping changes make the result unclear, inspect a trial merge in a temporary worktree or state the uncertainty; do not assume the target's version wins.
5. Check `git log origin/<target> --oneline -- <path>` and earlier review comments, replies and fixes. A commit message is a lead, not proof: confirm the exact reported path is addressed in the resulting code. A neighbouring fix does not settle it.

**Stale** needs code evidence that the defect is gone from the proposed result: cite the code and, when useful, the fixing commit. Without that evidence, say what you could not verify instead of calling it fixed. Every other finding goes through the gates below.

**Respect accepted tradeoffs.** An explanatory code comment or an earlier review decision is evidence of intent. Reopen one only with new evidence of meaningful harm or a new interaction this PR introduces; otherwise use Too nitpicky or Disagree. For a repeat finding, say whether it is a duplicate, a regression, a distinct remaining path or a minor residue, and judge the harm that remains after the earlier fix.

If the head lacks target commits, say so at the top of the response, and recommend updating the branch, by the repository's merge or rebase convention, when that would bring in relevant fixes. Updating does not replace analyzing the surviving findings, and a review request does not authorize rewriting or pushing branch history.

## Mandatory Practicality Gate

Do not begin with "Is the reviewer technically correct?" Technical correctness is cheap and often irrelevant. First determine what kind of cost the comment claims: harm to a user or to their data, which this gate covers, or a cost to the people who maintain the code, which the Maintainability section below covers. A comment can claim both; judge each claim by its own test.

Before marking anything Worth fixing, complete all five checks:

1. **Classify against the baseline**
   - Using the baseline established above, search for existing call sites using the same pattern.
   - Classify the behavior as: introduced by this PR, materially worsened by this PR, or pre-existing.
   - A pattern the codebase already uses decides where a fix belongs, not whether the problem is real. If the pattern is sound elsewhere, that is evidence the finding is wrong here too; check why it holds there. If it is broken everywhere, this PR did not cause it: judge the harm on its own, and when it passes the gate, recommend a follow-up for the whole pattern instead of a one-off fix here. Fix it in this PR only when the new usage makes the failure meaningfully more frequent, destructive, or user-visible.

2. **Prove reachability**
   - Identify the exact supported UI, API, migration, import, or persistence path that creates the reported state.
   - Documentation saying a value is "authoritative," "legacy," or "may be stale" does not prove affected records exist.
   - A type allowing a value, a missing constraint, an environment change, hand-edited data, or a hypothetical old record is not enough by itself.
   - If no realistic production path can be identified, classify the scenario as theoretical.
   - **When the concern depends on what the data holds, look at the data.** Some findings are only real if records in a certain state exist: a legacy value, a path with unusual characters, a row saved under an older rule, a null where the code expects a value. Do not settle these by reasoning. Count the affected records in the data the project says you may read, before choosing a verdict, and quote the query's result in the write-up. The project's calibration file or its own instructions say which data that is and how to reach it; real production data settles the question best where reading it is allowed.
     - **None exist, and no supported path creates them:** the concern is theoretical. Mark it Too nitpicky and do not add a guard for it.
     - **A handful exist:** correcting those records is usually simpler than code that tolerates them forever. Recommend the data fix, through the project's own route for data changes, and say how many records it touches.
     - **Many exist, or a supported path keeps creating them:** the concern is real. Carry on through the gate.
     - Only read, and only what the project permits. Never write to real data to test a finding, and keep personal details out of the write-up: report counts and shapes, not people's records. If you can't query it, say that the verdict rests on an unchecked assumption about the data, and name the query that would settle it.

3. **Measure incremental harm**
   - Compare the user's experience with and without this PR.
   - Ask whether the allegedly affected user could already complete the primary task.
   - If the same underlying condition already breaks the primary action and the PR merely adds another safe failure, the PR has caused little or no incremental harm.
   - An accurate error on a secondary or rare path, with no data loss, corruption, unauthorized access, or irreversible action, is usually graceful handling, not a defect worth expanding scope for. An accurate error that stops a primary flow the PR is meant to support is broken functionality, however polite the message.
   - Harm does not have to be noticed to count. Silently wrong data, a record written under the wrong owner, a slow leak, or a missing audit entry harms the user even though nothing on screen shows it.

4. **Evaluate fix coherence**
   - Determine whether the proposed fix repairs the underlying workflow or creates a special recovery path for one secondary surface.
   - Do not recommend a one-off fix for a secondary surface that leaves the product's primary flow broken by the same condition.
   - Count required new endpoints, migrations, permission checks, abstractions, branches, and tests as real product cost, not "small implementation details."

5. **Apply the hard verdict gate**
   Mark Worth fixing only when all of these are true:
   - A normal supported path realistically reaches the state.
   - A real user, or their data, is harmed, whether or not they would notice at the time.
   - The harm is new or materially worsened by the PR, or is independently severe enough to justify interrupting other work.
   - Existing behavior does not already fail safely with the same practical outcome.
   - A coherent fix is proportionate to the harm.

   For a known PR stack, also apply the stacked-PR guidance below before rejecting a finding for lack of current reachability. Otherwise, a user-harm claim that is missing any element has not been established: it is Too nitpicky unless the issue involves credible data loss, cross-tenant access, permissions, billing, external side effects, or another independently severe consequence. Before settling on that, check whether the comment also makes a maintainability claim, and judge that claim by the next section.

## Maintainability Findings

Some comments claim no user harm at all. They say the change will cost the people who work on this code next. That cost is real, and "no user would notice" does not answer it. It is also where most reviewer taste lives, so it gets its own test.

A maintainability finding is Worth fixing when all of these are true:

- **You can name the future mistake.** State the specific, plausible later change that this code makes likely to go wrong, or materially slower to make: two copies of one rule that will drift when one is edited; a name, comment or doc that now says something false and will mislead the next edit; a business rule, permission or data transformation left without the test that would catch its regression; a branch or parameter that nothing can reach, which the next reader must still reason about. "Cleaner", "more idiomatic", "more extensible" and "could be confusing" name no mistake.
- **This PR introduced it or made it materially worse.** A pattern the codebase already uses everywhere is not this PR's to fix. If it is costly enough to matter, that is a follow-up issue, not a change here.
- **The fix is smaller than the problem.** Prefer fixes that remove or consolidate code. A fix that adds an abstraction, a layer, a configuration option or a guard in the name of maintainability is suspect: it trades a cost you can see for one you cannot. Structure for a hypothetical future requirement is never Worth fixing.

A finding that the change breaks a rule the repository states for itself (its agent instructions, architecture or convention docs) is concrete by definition: cite the rule. It is Worth fixing unless the rule plainly does not apply.

The rest is Too nitpicky: style and naming preferences where the existing name is accurate, reordering, alternative decompositions of working code, comments asking for comments, and tests for copy, styling or static layout.

For these findings, the impact sentence in the assessment names who pays and when: "the next person to change the cancellation window will update one copy and not the other." If you cannot write that sentence with a specific change in it, the finding has not earned Worth fixing.

## Stacked PRs: Separate Validity from Fix Location

When the PR belongs to a known stack, assess its isolated behavior and the relevant later changes. A finding unreachable in an early refactor can become a real bug once a later PR enables the user journey; do not call it Too nitpicky only because the enabling change comes later.

- Establish the stack order from PR bases, diffs and the stated plan. Read the later PR's current code when it exists; the finding may not survive later fixes.
- Apply the gates to the combined behavior at the enabling PR: the exact change that makes the state reachable, the concrete harm, and a proportionate fix. Keep verified later code apart from a planned change; with only a plan, make the verdict conditional on that plan keeping the affected behavior.
- Use **Address in a later stacked PR** when the concern passes at an identified later stage and fixing it there is coherent. Name or link the target PR or planned stage, and state the condition that must hold before that workflow ships. This is a valid finding with a different scope; it does not block the earlier PR by itself.
- Harm already reachable in the earlier PR is fixed there, not deferred to a PR that may ship separately.
- Hypothetical features, vague roadmap items and concerns the later code already fixes do not qualify: use Too nitpicky or Stale. A stack is not a reason to invent follow-up work.
- Recommend the change of scope only. Do not post comments, create issues or change PRs unless the user authorizes it.

## Calibration: Do Not Inflate Internal Or Theoretical Risk

Be especially skeptical when a reviewer frames an issue as security/privacy/data leakage.

- Who is trusted with whose data comes from the project's calibration file, not from this skill. Use its trust model to decide whether a reported access path crosses a real boundary or stays among people the product already trusts with that data.
- When a PR's own purpose is a boundary between users, such as record visibility, permissions, or private files, a user who calls the API directly is the threat the PR exists to stop. A path that lets them read or act on what the feature hides is in scope, even though it needs a hand-made request. Judge it by what they obtain, not by how unusual the request is.
- "Could show stale data briefly" is usually Too nitpicky when the app already invalidates/refetches and nothing harmful can be done from the stale state.
- "Could be forged by a malicious client" is usually Too nitpicky when the value is already client-controlled telemetry and the worst outcome is noisy analytics.

## Example Verdicts

The project's calibration file has examples in its own product's terms. These apply anywhere.

Too nitpicky:

- A lookup trusts a client-supplied telemetry identifier, and a forged value would only produce noisy analytics.
- A new secondary action reuses an established retrieval path. A hypothetical legacy record would make the new action fail safely, but that same record is already unviewable and undownloadable through the product's primary surfaces. Fixing only the new action would require new authenticated infrastructure and create an inconsistent special recovery path.

Worth fixing:

- A user can see records belonging to an account the calibration file says they have no access to.
- A stale cache lets a user act on or mutate the wrong account's data.
- A public forged identifier can access private data, change durable ownership, trigger emails, billing, permissions, or a customer-visible workflow.

## Finding the Comments

The user either pastes review comments or points at a PR ("on the PR", a number, or a link). When none are pasted, fetch every kind for that PR, because each lives at a different endpoint:

- Review summaries: `gh api repos/<owner>/<repo>/pulls/<PR>/reviews`
- Inline comments: `gh api repos/<owner>/<repo>/pulls/<PR>/comments --paginate`
- Conversation comments: `gh api repos/<owner>/<repo>/issues/<PR>/comments --paginate`

These commands, and the `gh` and `git` commands in the baseline section, assume the PR is on GitHub. On another host, use its equivalent for each: the PR's base and head, its review summaries, its inline comments and its conversation comments.

Skip bot status posts that carry no finding, such as deployment previews and review receipts. If the PR has no findings, say so and stop.

## Assessing Each Comment

For each comment:

1. **Summarize** the issue in plain, non-technical terms (1-2 sentences a non-developer could understand).

2. **Verify** whether the issue exists in the proposed merged result, by the baseline section and the practicality gate above. **Actively try to disprove the review comment:** inspect the target or released code, the PR changes, sibling call sites, all relevant data writers, database constraints, and the complete user journey. Do not stop after confirming the isolated line described by the reviewer. Cite the code evidence.

3. **State the concrete impact in one sentence.** For user harm: who is affected, how often, and what is the worst outcome, including harm they would not notice at the time. For a maintainability finding: who pays and on which specific later change. "Technically a bug" is not impact. "Inconsistent with intent" is not impact. "Cleaner" is not impact. If you cannot write the sentence with specifics in it, the finding has not been established, and Too nitpicky is the verdict.

4. **Check your verdict in both directions.** The gates above already cover reachability, graceful failure, and the cost of the fix. Before committing, ask:
   - Would this still matter if the reviewer had not used security, privacy or severity language? If not, the framing was doing the work.
   - Would you open a PR containing only this fix? If not, say what makes it not worth that.
   - If you are rejecting it: can you say what evidence would change your mind, and have you looked for it? A rejection that rests on "probably never happens" without checking is not finished.
   - If you are rejecting it: are you rejecting the finding, or only the reviewer's proposed fix? A real problem with an overbuilt fix is Worth fixing with a simpler approach.
   - Any further questions the project's calibration file adds to this check.

   These questions test the verdict; they do not replace the gates. Do not go looking for reasons to elevate a finding that failed its gate, and do not go looking for reasons to dismiss one that passed.

5. **Verdict** — pick one:
   - **Worth fixing** — has concrete harm to a user or their data: data loss or corruption, security/privacy vulnerability, broken functionality that real users hit or are likely to hit through normal product use, measurable performance degradation, or accessibility/correctness failures. Or it has a concrete maintenance cost that passes the Maintainability test. "There is a bug" alone is not enough. "The fix is tiny" is not enough. The explanation MUST name the impact identified in step 3.
   - **Address in a later stacked PR** — a concrete later change makes the reported harm reachable, and that enabling PR is the coherent place to fix it. Follow the stacked-PR guidance above; name the target and distinguish verified behavior from a conditional finding based on a concrete plan.
   - **Stale** — the reported defect no longer exists in the proposed merged result. Name the code or verified fix that addresses it. A head behind its target alone does not establish this verdict.
   - **Too nitpicky** — technically valid but with no meaningful user harm and no maintenance cost you can name, or the fix would add complexity disproportionate to the value. This is the correct verdict for most "could in theory," "should ideally," malformed-input, and unreachable-edge-case comments.
   - **Disagree** — the suggestion would make things worse, misunderstands the design, or contradicts a deliberate decision.

   Keep the explanation short. For Worth fixing, lead with the impact, not the technical detail, and say whether it is user harm or maintenance cost.

6. **Recommend the next step.** Give one concrete action, not a menu of possibilities:
   - **Fix in this PR** — use when the issue is Worth fixing, is caused by or directly related to the PR, and can be corrected without materially expanding scope. Recommend implementing, testing, and committing the fix to the PR, and say whether the reviewer's proposed fix is appropriate.
   - **Fix in this PR with a simpler approach** — use when the issue is Worth fixing (or a small nit the user explicitly wants addressed), but the suggested solution is more convoluted, defensive, or invasive than necessary. Briefly describe the smallest sufficient fix to implement, test, and commit instead.
   - **Fix in the identified later stacked PR** — use for Address in a later stacked PR. Name/link the target PR or concrete planned stage, explain what makes the issue reachable there, and describe the smallest coherent fix and relevant verification before that workflow ships. Do not create a separate issue merely to route an existing stack finding.
   - **Create a GitHub issue for a follow-up PR** — use only when the issue is genuinely Worth fixing but is pre-existing, outside the PR's purpose, or large/risky enough to deserve separate implementation and review. State a concise proposed issue scope. Do not create an issue merely to avoid rejecting a nit, and do not create it unless the user asks you to take that external action.
   - **Take no code action** — use for Too nitpicky, Disagree, and Stale. Recommend ignoring/resolving the comment; when useful, provide a one-sentence reply explaining why. Do not propose compromise code for a comment that has no meaningful user value.

   A Worth fixing verdict does not automatically mean accepting the reviewer's implementation. Prefer the least complex change that fully addresses the verified user impact. Conversely, do not recommend bundling unrelated or substantial work into the current PR simply because the reviewer noticed it there.

   Keep Address in a later stacked PR distinct from Too nitpicky: scope deferral is not rejection of a valid finding. After a Too nitpicky verdict, stop proposing engineering work. Do not recommend a cleanup, refactor, test, follow-up issue, "while we are here" improvement, or alternate implementation. Doing so contradicts the verdict and still spends the user's time on the rejected concern.

**Before reporting:** re-check Worth fixing verdicts against the merge target plus the PR changes, especially when the working tree is behind or differs from the reviewed head.

## Output Format

Open with one line giving the count for each verdict, then give each comment its own section, headed by the comment's title. Put the comments that need action first.

- **Worth fixing** and **Address in a later stacked PR** get the full treatment: **Summary**, **Verification**, **Impact** (user harm or maintenance cost), **Verdict**, and **Next step**. Keep **Next step** explicit enough that the user can act on it immediately, including the smallest sensible implementation direction.
- **Too nitpicky**, **Disagree**, and **Stale** get a short form: the verdict, then two or three sentences that say what the comment claims and the evidence that settles it. Add a one-sentence reply for the reviewer only when it is useful. No separate headings, and no next step beyond "no action".

The analysis behind a short-form verdict is the same. Only the write-up is shorter.

## Maintaining This Skill

Keep this skill free of any one product's trust model, roles, or examples. Those belong in that repository's `docs/review-feedback-calibration.md`, which changes with the product and is reviewed with its code.

If you keep copies of this skill for more than one agent tool, apply every change to each copy and check that they are identical.

$ARGUMENTS
