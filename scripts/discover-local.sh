#!/usr/bin/env python3

import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
HOME = Path.home()

sources = json.loads(
    (CACHE / "source-repositories.json").read_text()
)

source_names = {
    repo["nameWithOwner"].lower(): repo
    for repo in sources
}

local = {}
notebooks = []

excluded = {
    ".git", ".cache", ".local", ".npm", ".cargo",
    ".rustup", ".venv", "venv", "node_modules",
    "__pycache__", ".ollama", ".vscode-server",
    ".ipynb_checkpoints", ".conda", ".mozilla"
}


def git(path, *args):
    result = subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True,
        text=True
    )
    return result.stdout.strip()


for directory, dirs, files in os.walk(HOME):

    dirs[:] = [
        d for d in dirs
        if d not in excluded and not d.startswith(".")
    ]

    path = Path(directory)

    if not (path / ".git").exists():
        continue

    # Do not traverse the repository contents.
    dirs[:] = []

    remote = git(path, "remote", "get-url", "origin")

    if "github.com" not in remote:
        continue

    name = remote.split("github.com", 1)[1]
    name = name.lstrip(":/").removesuffix(".git")
    name = name.lower()

    if name not in source_names:
        continue

    repo = source_names[name]

    tracked = git(path, "ls-files", "--", "*.ipynb")

    paths = [
        f for f in tracked.splitlines()
        if f and ".ipynb_checkpoints" not in f
    ]

    local[name] = {
        "repository": repo["nameWithOwner"],
        "path": str(path),
        "head": git(path, "rev-parse", "HEAD"),
        "shallow": git(
            path, "rev-parse", "--is-shallow-repository"
        ) == "true",
        "notebook_count": len(paths)
    }

    for filename in paths:
        notebooks.append({
            "repository": repo["nameWithOwner"],
            "local_path": str(path / filename),
            "relative_path": filename
        })

    if paths:
        print(f"{len(paths):4d}  {name}")


missing = [
    repo for name, repo in source_names.items()
    if name not in local
]

for filename, data in [
    ("local-repositories.json", list(local.values())),
    ("missing-repositories.json", missing),
    ("local-notebooks.json", notebooks)
]:
    (CACHE / filename).write_text(
        json.dumps(data, indent=2, ensure_ascii=False)
    )

print()
print(f"Source repositories:      {len(sources)}")
print(f"Local source repositories: {len(local)}")
print(f"Missing repositories:      {len(missing)}")
print(f"Repositories with notebooks: "
      f"{sum(r['notebook_count'] > 0 for r in local.values())}")
print(f"Local notebooks:           {len(notebooks)}")
