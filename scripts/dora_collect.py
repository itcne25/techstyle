"""Collect GitHub deployments and incidents into the course's CSV format."""

import argparse
import csv
import json
import os
import re
from datetime import datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from dora import timestamp


class GitHub:
    def __init__(self, repository, token):
        self.base = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
        self.repo = "/repos/" + repository
        self.headers = {"Accept": "application/vnd.github+json", "User-Agent": "techstyle-dora",
                        "X-GitHub-Api-Version": "2022-11-28"}
        if token:
            self.headers["Authorization"] = f"Bearer {token}"

    def pages(self, path, key=None, **filters):
        page = 1
        while True:
            query = urlencode(dict(filters, per_page=100, page=page))
            request = Request(self.base + self.repo + path + "?" + query, headers=self.headers)
            with urlopen(request, timeout=30) as response:
                data = json.load(response)
                links = response.headers.get("Link", "")
            yield from data[key] if key else data
            if 'rel="next"' not in links:
                break
            page += 1


def deployments(api, workflow, branch, since):
    path = f"/actions/workflows/{quote(workflow, safe='')}/runs"
    # The lookback supplies the preceding SHA for the first in-window deployment.
    lookback = since - timedelta(days=365)
    runs = sorted(api.pages(path, "workflow_runs", branch=branch, status="success",
                            created=f">={lookback:%Y-%m-%d}"), key=lambda run: run["updated_at"])
    rows = []
    previous_sha = None
    for run in runs:
        deployed_at = timestamp(run["updated_at"])
        sha = run["head_sha"]
        if deployed_at < since:
            previous_sha = sha
            continue
        head = run.get("head_commit") or {}
        committed_at = timestamp(head.get("timestamp") or run["created_at"])
        if previous_sha and sha != previous_sha:
            try:
                commits = api.pages(f"/compare/{previous_sha}...{sha}", "commits")
                committed_at = min((timestamp(commit["commit"]["committer"]["date"])
                                    for commit in commits), default=committed_at)
            except HTTPError as error:
                if error.code != 404:
                    raise
        rows.append(dict(sha=sha, message=head.get("message", ""), deployed_at=deployed_at,
                         committed_at=min(committed_at, deployed_at), failed=False,
                         restored_at=None, rework=False))
        previous_sha = sha
    return rows


def apply_incidents(rows, issues):
    for issue in issues:
        if "pull_request" in issue:
            continue
        body = issue.get("body") or ""
        field = re.search(r"(?m)^### Betroffenes Deployment[^\n]*\n\s*([0-9a-f]{7,40})\b", body)
        if field is None:
            continue
        affected_sha = field.group(1)
        closed = timestamp(issue["closed_at"]) if issue.get("closed_at") else None
        matches = [row for row in rows if row["sha"].startswith(affected_sha)
                   and row["deployed_at"] <= timestamp(issue["created_at"])]
        if matches:
            affected = matches[-1]
            affected["failed"] = True
            if closed:
                affected["restored_at"] = min(affected["restored_at"] or closed, closed)
        closing = re.compile(rf"\b(?:clos(?:e[sd]?)|fix(?:e[sd])?|resolv(?:e[sd]?))\s+#"
                             rf"{issue['number']}\b", re.IGNORECASE)
        for row in rows:
            if closing.search(row["message"]):
                row["rework"] = True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    args = parser.parse_args()
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
        parser.error("GITHUB_REPOSITORY muss owner/repo sein")
    days = int(os.environ.get("DORA_TAGE") or "28")
    if days < 1:
        parser.error("DORA_TAGE muss positiv sein")
    since = datetime.now(timezone.utc) - timedelta(days=days)
    api = GitHub(repository, os.environ.get("GITHUB_TOKEN"))
    rows = deployments(api, os.environ.get("DORA_WORKFLOW") or "deploy-aws.yml",
                       os.environ.get("DORA_BRANCH") or "main", since)
    apply_incidents(rows, api.pages("/issues", labels="incident", state="all", since=since.isoformat()))

    with open(args.output, "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["deployed_at", "committed_at", "failed", "restored_at", "rework"])
        for row in rows:
            writer.writerow([row["deployed_at"].isoformat(), row["committed_at"].isoformat(),
                             "ja" if row["failed"] else "nein",
                             row["restored_at"].isoformat() if row["restored_at"] else "",
                             "ja" if row["rework"] else "nein"])


if __name__ == "__main__":
    main()
