#!/usr/bin/env python3
"""The parts of /land that must come out the same every time.

  land.py wait-codex PR [--timeout SECONDS]   wait for Codex's review of the head commit
  land.py threads PR                          list unresolved review threads
  land.py resolve THREAD_ID                   resolve one thread
  land.py gate PR [options]                   say whether the pull request may merge
  land.py merge PR --fixes N [options]        run the gate again, then merge

Options for gate and merge:
  --base NAME            the branch the repository's rules say to target (required)
  --approved             the user said yes, in chat, to merging this pull request
  --codex-at SHA         accept a Codex review of this earlier commit of the branch
  --no-codex             the repository has no Codex reviews
  --fixes N              issue the merge closes (repeatable); merge also takes --no-issue

Exit codes: 0 ready or done, 1 not ready, 2 needs the user's yes, 3 error.
Needs the gh CLI, signed in, run from a checkout of the repository.
"""

import argparse
import json
import re
import subprocess
import sys
import time

CODEX = "chatgpt-codex-connector"
CODEX_STATE = re.compile(r"<!-- codex-review-state:v1 (\{.*?\}) -->", re.S)
PRODUCTION_BRANCHES = {"main", "master", "production", "prod"}
GOOD_CHECKS = {"pass", "skipping"}

# A mistake here costs data, money or access, so a person says yes first.
SENSITIVE = [
    ("database migrations", re.compile(r"(^|/)migrations/")),
    ("sign-in or access rules", re.compile(
        r"(^|[/_.-])(auth|authentication|oauth|login|sign-?in|two-?factor|mfa|permissions?|entitlements?|access|rls|roles?)([/_.-]|$)", re.I)),
    ("billing", re.compile(r"(^|[/_.-])(billing|stripe|payments?|checkout|subscriptions?|pricing)([/_.-]|$)", re.I)),
    ("CI or deployment", re.compile(r"(^|/)(\.github/|supabase/config\.toml$|vercel\.(json|ts)$)")),
    ("secrets or environment", re.compile(r"(^|/)\.env")),
]
# Tests and prose can't break production, whatever they are named.
HARMLESS = re.compile(r"(\.(test|spec)\.[a-z]+$|\.test\.sql$|(^|/)(tests?|__tests__|docs|updates)/|\.md$)", re.I)


def gh(*args):
    result = subprocess.run(["gh", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])}: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def graphql(query, **variables):
    args = ["api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        args += ["-F" if isinstance(value, int) else "-f", f"{name}={value}"]
    return json.loads(gh(*args))["data"]


def repo():
    data = json.loads(gh("repo", "view", "--json", "owner,name,defaultBranchRef"))
    return data["owner"]["login"], data["name"], data["defaultBranchRef"]["name"]


def pull_request(number):
    fields = "number,url,title,state,isDraft,author,baseRefName,headRefOid,isCrossRepository,mergeable,mergeStateStatus,reviewDecision"
    return json.loads(gh("pr", "view", str(number), "--json", fields))


def pages(path):
    """Every item of a paginated REST list."""
    out = gh("api", "--paginate", path, "--jq", ".[] | @json")
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def codex_review(owner, name, number):
    """Codex's latest code review as it reports it, or None before it posts."""
    for comment in reversed(pages(f"repos/{owner}/{name}/issues/{number}/comments")):
        if comment["user"]["login"].removesuffix("[bot]") != CODEX:
            continue
        match = CODEX_STATE.search(comment["body"])
        if match:
            return json.loads(match.group(1)).get("code_review")
    return None


def threads(owner, name, number):
    """Unresolved review threads."""
    query = """query($owner:String!,$name:String!,$number:Int!,$after:String){
      repository(owner:$owner,name:$name){pullRequest(number:$number){
        reviewThreads(first:100,after:$after){pageInfo{hasNextPage endCursor}
          nodes{id isResolved isOutdated path line
            comments(first:1){nodes{databaseId url body author{login}}}}}}}}"""
    found, after = [], None
    while True:
        variables = {"owner": owner, "name": name, "number": number}
        if after:
            variables["after"] = after
        page = graphql(query, **variables)["repository"]["pullRequest"]["reviewThreads"]
        for node in page["nodes"]:
            if node["isResolved"]:
                continue
            first = node["comments"]["nodes"][0]
            found.append({
                "thread": node["id"], "comment": first["databaseId"], "url": first["url"],
                "author": (first["author"] or {}).get("login"), "path": node["path"],
                "line": node["line"], "outdated": node["isOutdated"], "body": first["body"],
            })
        if not page["pageInfo"]["hasNextPage"]:
            return found
        after = page["pageInfo"]["endCursor"]


def checks(number):
    result = subprocess.run(
        ["gh", "pr", "checks", str(number), "--json", "name,bucket"], capture_output=True, text=True)
    # gh exits non-zero while checks fail or run, and still prints them.
    if result.stdout.strip():
        return json.loads(result.stdout)
    if "no checks reported" in result.stderr:
        return []
    raise RuntimeError(f"gh pr checks: {result.stderr.strip()}")


def sensitive_areas(owner, name, number):
    areas = {}
    for item in pages(f"repos/{owner}/{name}/pulls/{number}/files"):
        # A rename out of a sensitive folder counts as a change to it.
        for path in filter(None, (item["filename"], item.get("previous_filename"))):
            if HARMLESS.search(path):
                continue
            for label, pattern in SENSITIVE:
                if pattern.search(path):
                    areas.setdefault(label, set()).add(path)
    return {label: sorted(paths) for label, paths in areas.items()}


def commits(owner, name, number):
    return [item["sha"] for item in pages(f"repos/{owner}/{name}/pulls/{number}/commits")]


def gate(args):
    """(what blocks the merge, what needs the user's yes, the pull request)."""
    owner, name, default_branch = repo()
    pr = pull_request(args.pr)
    blocked, ask = [], []

    if pr["state"] != "OPEN":
        return [f"it is {pr['state'].lower()}"], [], pr
    if pr["isDraft"]:
        blocked.append("it is a draft")
    if pr["baseRefName"] != args.base:
        blocked.append(f"it targets {pr['baseRefName']}, not {args.base}")

    me = gh("api", "user", "--jq", ".login").strip()
    if pr["author"]["login"] != me or pr["isCrossRepository"]:
        blocked.append(f"{pr['author']['login']} opened it, so it isn't this skill's to merge")

    if pr["mergeable"] != "MERGEABLE":
        blocked.append("it conflicts with its base" if pr["mergeable"] == "CONFLICTING"
                       else "GitHub is still working out whether it merges cleanly")
    if pr["reviewDecision"] in ("CHANGES_REQUESTED", "REVIEW_REQUIRED"):
        blocked.append(f"review decision is {pr['reviewDecision'].lower().replace('_', ' ')}")

    all_checks = checks(args.pr)
    if not all_checks:
        blocked.append("no checks have reported")
    for check in all_checks:
        if check["bucket"] not in GOOD_CHECKS:
            blocked.append(f"check {check['name']!r} is {check['bucket']}")

    if not args.no_codex:
        review = codex_review(owner, name, args.pr)
        head = pr["headRefOid"]
        if not review or review.get("status") != "completed":
            blocked.append("Codex hasn't finished a review")
        elif review["commit_sha"] != head:
            reviewed = review["commit_sha"]
            accepted = args.codex_at and reviewed.startswith(args.codex_at) and len(args.codex_at) >= 7
            if not accepted:
                blocked.append(f"Codex reviewed {reviewed[:8]}, not the head {head[:8]}")
            elif reviewed not in commits(owner, name, args.pr):
                blocked.append(f"{reviewed[:8]} is no longer a commit of this pull request")

    open_threads = threads(owner, name, args.pr)
    if open_threads:
        blocked.append(f"{len(open_threads)} review thread(s) are unresolved")

    if pr["baseRefName"] in PRODUCTION_BRANCHES | {default_branch}:
        ask.append(f"merging into {pr['baseRefName']} may release it")
    for label, paths in sensitive_areas(owner, name, args.pr).items():
        more = f" and {len(paths) - 3} more" if len(paths) > 3 else ""
        ask.append(f"it changes {label}: {', '.join(paths[:3])}{more}")
    return blocked, ask, pr


def report(blocked, ask, approved):
    for reason in blocked:
        print(f"NOT READY: {reason}")
    for reason in ask:
        print(f"{'APPROVED' if approved else 'NEEDS A YES'}: {reason}")
    if blocked:
        return 1
    if ask and not approved:
        return 2
    print("READY")
    return 0


def cmd_gate(args):
    blocked, ask, _ = gate(args)
    return report(blocked, ask, args.approved)


def cmd_merge(args):
    if not args.fixes and not args.no_issue:
        print("Name the issue with --fixes N, or pass --no-issue.")
        return 3
    blocked, ask, pr = gate(args)
    code = report(blocked, ask, args.approved)
    if code:
        return code
    body = "\n\n".join([pr["title"], *(["\n".join(f"Fixes #{n}" for n in args.fixes)] if args.fixes else [])])
    # --match-head-commit refuses the merge if anything was pushed since the gate.
    gh("pr", "merge", str(args.pr), "--merge", "--match-head-commit", pr["headRefOid"], "--body", body)
    merged = json.loads(gh("pr", "view", str(args.pr), "--json", "state,mergeCommit"))
    if merged["state"] != "MERGED":
        print(f"GitHub reports it as {merged['state'].lower()} after the merge.")
        return 1
    print(f"MERGED into {pr['baseRefName']} as {merged['mergeCommit']['oid'][:8]}: {pr['url']}")
    return 0


def cmd_wait_codex(args):
    owner, name, _ = repo()
    head = pull_request(args.pr)["headRefOid"]
    deadline = time.monotonic() + args.timeout
    while True:
        review = codex_review(owner, name, args.pr)
        if review and review.get("status") == "completed" and review["commit_sha"] == head:
            print(f"Codex finished its review of {head[:8]}: "
                  f"{'findings' if review['has_any_findings'] else 'no findings'}.")
            return 0
        if time.monotonic() >= deadline:
            seen = f"{review['status']} at {str(review['commit_sha'])[:8]}" if review else "no status comment"
            print(f"Codex did not finish a review of {head[:8]} in {args.timeout}s ({seen}).")
            return 1
        time.sleep(15)


def cmd_threads(args):
    owner, name, _ = repo()
    print(json.dumps(threads(owner, name, args.pr), indent=2))
    return 0


def cmd_resolve(args):
    data = graphql("mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{isResolved}}}", id=args.thread)
    print("resolved" if data["resolveReviewThread"]["thread"]["isResolved"] else "still open")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    wait = commands.add_parser("wait-codex")
    wait.add_argument("pr", type=int)
    wait.add_argument("--timeout", type=int, default=600)
    wait.set_defaults(run=cmd_wait_codex)

    listing = commands.add_parser("threads")
    listing.add_argument("pr", type=int)
    listing.set_defaults(run=cmd_threads)

    resolve = commands.add_parser("resolve")
    resolve.add_argument("thread")
    resolve.set_defaults(run=cmd_resolve)

    for command, run in (("gate", cmd_gate), ("merge", cmd_merge)):
        sub = commands.add_parser(command)
        sub.add_argument("pr", type=int)
        sub.add_argument("--base", required=True)
        sub.add_argument("--approved", action="store_true")
        sub.add_argument("--codex-at")
        sub.add_argument("--no-codex", action="store_true")
        sub.add_argument("--fixes", type=int, action="append", default=[])
        sub.add_argument("--no-issue", action="store_true")
        sub.set_defaults(run=run)

    args = parser.parse_args()
    try:
        return args.run(args)
    except (RuntimeError, KeyError, json.JSONDecodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
