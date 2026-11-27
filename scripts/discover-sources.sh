#!/usr/bin/env bash
set -euo pipefail

OWNER="${1:-standardgalactic}"

mkdir -p cache

gh api graphql --paginate \
    -F owner="$OWNER" \
    -f query='
    query($owner: String!, $endCursor: String) {
      user(login: $owner) {
        repositories(
          first: 100
          after: $endCursor
          isFork: false
          ownerAffiliations: [OWNER]
          orderBy: {
            field: CREATED_AT
            direction: ASC
          }
        ) {
          nodes {
            name
            nameWithOwner
            url
            createdAt
            pushedAt
            isArchived
            isPrivate
            defaultBranchRef {
              name
              target {
                oid
              }
            }
          }
          pageInfo {
            hasNextPage
            endCursor
          }
        }
      }
    }' |
jq -s '
    [.[].data.user.repositories.nodes[]]
    | map(select(.isPrivate == false))
' > cache/source-repositories.json.tmp

mv cache/source-repositories.json.tmp \
   cache/source-repositories.json

echo "Source repositories discovered:"
jq length cache/source-repositories.json
