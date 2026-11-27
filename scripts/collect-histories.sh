#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p cache/git
mkdir -p reports

jq -r '.[].repository' \
    cache/combined-notebooks.json |
    tr "[:upper:]" "[:lower:]" | LC_ALL=C sort -u > cache/notebook-repositories.txt

jq -r '.[].repository' \
    cache/local-repositories.json |
    tr "[:upper:]" "[:lower:]" | LC_ALL=C sort -u > cache/local-repository-names.txt

LC_ALL=C comm -23 \
    cache/notebook-repositories.txt \
    cache/local-repository-names.txt \
    > cache/clone-targets.txt

total=$(wc -l < cache/clone-targets.txt)
i=0

while IFS= read -r repo; do
    i=$((i + 1))
    name="${repo#*/}"
    dest="cache/git/${name}.git"

    printf '[%d/%d] %s\n' "$i" "$total" "$repo"

    if [ -d "$dest" ]; then
        echo "  Already cached"
        continue
    fi

    if git clone \
        --quiet \
        --bare \
        --filter=blob:none \
        --single-branch \
        "https://github.com/${repo}.git" \
        "${dest}.tmp"
    then
        mv "${dest}.tmp" "$dest"
    else
        printf '%s\n' "$repo" \
            >> reports/failed-clones.txt
        rm -rf "${dest}.tmp"
    fi

    sleep 1

done < cache/clone-targets.txt

echo "History collection finished."
