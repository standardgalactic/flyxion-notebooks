#!/usr/bin/env python3

import json
import subprocess
import time
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
TREES = CACHE / "repository-trees"

TREES.mkdir(parents=True, exist_ok=True)

DELAY = 1.0
RATE_RESERVE = 500
CHECK_INTERVAL = 25


def load(filename):
    return json.loads((CACHE / filename).read_text())


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(
        json.dumps(data, indent=2, ensure_ascii=False)
    )
    tmp.replace(path)


def api(endpoint):
    result = subprocess.run(
        ["gh", "api", endpoint],
        capture_output=True,
        text=True
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())

    return json.loads(result.stdout)


def remaining():
    return api("rate_limit")["resources"]["core"]["remaining"]


sources = load("source-repositories.json")

local = {
    r["repository"].lower(): r
    for r in load("local-repositories.json")
}

targets = []
empty = []

for repo in sources:
    name = repo["nameWithOwner"]
    branch = repo.get("defaultBranchRef")

    if not branch or not branch.get("target"):
        empty.append(name)
        continue

    sha = branch["target"]["oid"]
    existing = local.get(name.lower())

    if existing and existing["head"] == sha:
        continue

    targets.append({
        "repository": name,
        "branch": branch["name"],
        "sha": sha
    })


def cache_path(repo):
    name = repo["repository"].replace("/", "__")
    return TREES / f"{name}--{repo['sha']}.json"


def notebook_paths(tree):
    return [
        item["path"]
        for item in tree.get("tree", [])
        if item["type"] == "blob"
        and item["path"].lower().endswith(".ipynb")
        and ".ipynb_checkpoints" not in item["path"].split("/")
    ]


pending = [
    repo for repo in targets
    if not cache_path(repo).exists()
]

print(f"Remote targets:  {len(targets)}")
print(f"Cached trees:    {len(targets) - len(pending)}")
print(f"Pending trees:   {len(pending)}")
print(f"Empty repos:     {len(empty)}")
print()

requests = 0
missing = []

try:
    if pending:
        quota = remaining()
        print(f"REST allowance:  {quota}")
        print()

        for i, repo in enumerate(pending, 1):

            if requests % CHECK_INTERVAL == 0:
                quota = remaining()

            if quota <= RATE_RESERVE:
                print("Rate-limit reserve reached. Stopping.")
                break

            name = repo["repository"]
            sha = repo["sha"]

            endpoint = (
                f"repos/{name}/git/trees/"
                f"{quote(sha, safe='')}?recursive=1"
            )

            try:
                tree = api(endpoint)
            except RuntimeError as error:
                if "HTTP 404" not in str(error):
                    raise
                print(f"[{i:3d}/{len(pending)}]  404  {name}",
                      flush=True)
                missing.append({**repo, "error": str(error)})
                requests += 1
                quota -= 1
                time.sleep(DELAY)
                continue

            paths = notebook_paths(tree)

            record = {
                **repo,
                "truncated": tree.get("truncated", False),
                "notebooks": paths
            }

            save(cache_path(repo), record)

            requests += 1
            quota -= 1

            warning = (
                " [TRUNCATED]"
                if record["truncated"]
                else ""
            )

            print(
                f"[{i:3d}/{len(pending)}] "
                f"{len(paths):4d}  {name}{warning}",
                flush=True
            )

            time.sleep(DELAY)

except KeyboardInterrupt:
    print("\nInterrupted. Cached results preserved.")

except RuntimeError as error:
    print(f"\nGitHub API stopped: {error}")
    print("Run again later to resume.")


# Rebuild the inventory from all cached results.

notebooks = []
scanned = []
unscanned = []
truncated = []

for repo in targets:
    path = cache_path(repo)

    if not path.exists():
        unscanned.append(repo)
        continue

    record = json.loads(path.read_text())
    scanned.append(record)

    if record["truncated"]:
        truncated.append(record)

    for filename in record["notebooks"]:
        notebooks.append({
            "repository": record["repository"],
            "branch": record["branch"],
            "sha": record["sha"],
            "relative_path": filename,
            "url": (
                "https://github.com/"
                f"{record['repository']}/blob/"
                f"{record['sha']}/"
                f"{quote(filename, safe='/')}"
            )
        })

save(CACHE / "remote-notebooks.json", notebooks)
save(CACHE / "remote-repositories.json", scanned)
save(CACHE / "unscanned-repositories.json", unscanned)
save(CACHE / "truncated-repositories.json", truncated)
save(CACHE / "not-found-repositories.json", missing)

print()
print("Discovery summary")
print("-----------------")
print(f"Remote requests this run:    {requests}")
print(f"Remote repositories scanned: {len(scanned)}")
print(f"Repositories with notebooks: "
      f"{sum(bool(r['notebooks']) for r in scanned)}")
print(f"Remote notebooks:            {len(notebooks)}")
print(f"Unscanned repositories:      {len(unscanned)}")
print(f"Truncated trees:             {len(truncated)}")
