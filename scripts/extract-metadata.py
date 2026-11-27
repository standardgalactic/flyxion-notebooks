#!/usr/bin/env python3

import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "cache"
REPORTS = ROOT / "reports"

REPORTS.mkdir(exist_ok=True)


def load(name):
    return json.loads((CACHE / name).read_text())


def save(name, data):
    path = CACHE / name
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(
        data, indent=2, ensure_ascii=False
    ))
    tmp.replace(path)


def git(repo, *args):
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True
    )

    if result.returncode:
        raise RuntimeError(
            result.stderr.decode(errors="replace").strip()
        )

    return result.stdout


def digest(data):
    return hashlib.sha256(data).hexdigest()


def cell_source(cell):
    source = cell.get("source", "")
    return "".join(source) if isinstance(source, list) else source


def extract_description(cells, fallback):
    title = fallback
    description = ""
    found_title = False

    for cell in cells:
        if cell.get("cell_type") != "markdown":
            continue

        source = cell_source(cell).strip()

        for line in source.splitlines():
            if re.match(r"^#{1,6}\s+", line):
                title = line.lstrip("#").strip()
                found_title = True
                break

        if found_title:
            break

    for cell in cells:
        if cell.get("cell_type") != "markdown":
            continue

        lines = [
            line.strip()
            for line in cell_source(cell).splitlines()
            if line.strip()
            and not line.startswith("#")
            and not line.startswith("![")
            and not line.startswith("<")
        ]

        if lines:
            description = " ".join(lines)[:500]
            break

    return title, description


sources = {
    r["nameWithOwner"].lower(): r
    for r in load("source-repositories.json")
}

local = {
    r["repository"].lower(): r
    for r in load("local-repositories.json")
}

inventory = load("combined-notebooks.json")

metadata = []
errors = []

for i, item in enumerate(inventory, 1):

    name = item["repository"]
    key = name.lower()
    filename = item["relative_path"]

    print(
        f"[{i:3d}/{len(inventory)}] {name}/{filename}",
        flush=True
    )

    if key in local:
        repo = Path(local[key]["path"])
    else:
        repo = CACHE / "git" / (
            key.split("/", 1)[1] + ".git"
        )

    try:
        if not repo.exists():
            raise RuntimeError("Repository unavailable")

        source = sources.get(key, {})
        branch = source.get("defaultBranchRef") or {}
        target = branch.get("target") or {}

        expected_sha = target.get("oid")
        head = git(repo, "rev-parse", "HEAD").decode().strip()

        revision = head

        if expected_sha:
            try:
                git(repo, "cat-file", "-e",
                    expected_sha + "^{commit}")
                revision = expected_sha
            except RuntimeError:
                pass

        raw = git(repo, "show", f"{revision}:{filename}")

        notebook = json.loads(raw)
        cells = notebook.get("cells", [])
        nbmeta = notebook.get("metadata", {})

        title, description = extract_description(
            cells,
            Path(filename).stem.replace("_", " ")
        )

        history = git(
            repo,
            "log",
            "--follow",
            "--format=%aI%x09%an%x09%ae%x09%H",
            revision,
            "--",
            filename
        ).decode(errors="replace").splitlines()

        if not history:
            raise RuntimeError("No notebook history found")

        first = history[-1].split("\t", 3)
        latest = history[0].split("\t", 3)

        normalized = [
            {
                "type": cell.get("cell_type"),
                "source": cell_source(cell)
            }
            for cell in cells
        ]

        normalized_bytes = json.dumps(
            normalized,
            ensure_ascii=False,
            sort_keys=True
        ).encode()

        language = (
            nbmeta.get("language_info", {}).get("name")
            or nbmeta.get("kernelspec", {}).get("language")
            or "unknown"
        )

        shallow = git(
            repo,
            "rev-parse",
            "--is-shallow-repository"
        ).decode().strip() == "true"

        metadata.append({
            "repository": name,
            "path": filename,
            "title": title,
            "description": description,
            "year": int(first[0][:4]),
            "first_commit_date": first[0],
            "first_author": first[1],
            "first_commit": first[3],
            "last_commit_date": latest[0],
            "last_author": latest[1],
            "last_commit": latest[3],
            "revision": revision,
            "shallow_history": shallow,
            "stale_revision": bool(
                expected_sha and revision != expected_sha
            ),
            "language": language,
            "cells": len(cells),
            "code_cells": sum(
                c.get("cell_type") == "code"
                for c in cells
            ),
            "markdown_cells": sum(
                c.get("cell_type") == "markdown"
                for c in cells
            ),
            "bytes": len(raw),
            "sha256": digest(raw),
            "normalized_sha256": digest(normalized_bytes),
            "url": (
                f"https://github.com/{name}/blob/"
                f"{revision}/{quote(filename, safe='/')}"
            )
        })

    except Exception as error:
        errors.append({
            "repository": name,
            "path": filename,
            "error": str(error)
        })
        print(f"  ERROR: {error}", flush=True)

    save("notebook-metadata.json", metadata)
    save("metadata-errors.json", errors)

print()
print(f"Notebook paths:      {len(inventory)}")
print(f"Metadata extracted:  {len(metadata)}")
print(f"Errors:              {len(errors)}")
print(f"Exact unique files:  "
      f"{len({r['sha256'] for r in metadata})}")
print(f"Normalized unique:   "
      f"{len({r['normalized_sha256'] for r in metadata})}")
print(f"Shallow histories:   "
      f"{sum(r['shallow_history'] for r in metadata)}")
print(f"Stale revisions:     "
      f"{sum(r['stale_revision'] for r in metadata)}")
