# Review feedback calibration (example)

This is an example for an imaginary product, a shared team notes app. Copy it to `docs/review-feedback-calibration.md` in your repository and replace every section with your own product's answers. The `review-feedback` skill holds the method; this file tells it who your product trusts and what counts as a boundary. Keep it short, and review changes to it the way you review code.

## Trust model

Say who is a stranger to whom, and where the boundary is enforced.

- Workspaces are strangers to each other. One workspace reading or changing another's notes is the central boundary. It is enforced in the database, so a path that crosses it is in scope even when it needs a hand-made request.
- Members of one workspace are trusted with each other's shared notes. A member rearranging or renaming a colleague's shared note is not a security finding. Private notes are the exception: only their author may read them.
- Staff tools are internal. Stale or over-broad data inside the support console is usually Too nitpicky. A support action that skips its audit entry is a real finding.

## Data

Say what data may be read to settle a finding, and what state the product is in.

- Read-only queries against the staging database are allowed for counting affected rows. Do not query production. Report counts and shapes, not people's records.
- The product has paying customers, so records saved under older rules exist. A finding about an old record shape is real if a query finds such rows.

## Independently severe here

Treat these as serious even when the path is narrow.

- Anything that could bill a workspace twice or for the wrong plan.
- A private note shown to anyone but its author.
- A deleted note that can still be fetched.

## Usually Too nitpicky here

- Requests for tests of copy, styling or static layout.
- Brief staleness on a screen that already refreshes, when nothing can be done from the stale state.
- Hardening of values that only the client's own telemetry carries.

## Extra sanity-check questions

Questions to ask before a verdict, on top of the skill's own.

- Does the scenario need a member to attack their own workspace while gaining nothing they could not already see?

## Example verdicts

Give a few in your product's own terms. They anchor the skill better than rules do.

Too nitpicky:

- The note list could show a renamed title for a moment before its refresh lands.

Worth fixing:

- A member of one workspace can open a note from another by changing the id in the request.
- Export includes private notes written by other members.
