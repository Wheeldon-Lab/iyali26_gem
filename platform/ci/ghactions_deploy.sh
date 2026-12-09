#!/usr/bin/env bash

# Do NOT set -v or -x or your GitHub API token will be leaked!
set -euo pipefail

echo "Parse memote.ini for values."
parse_ini() {
  local key="$1"
  awk -F '=' -v k="$key" \
    '$0 !~ /^[[:space:]]*[;#]/ && $1 ~ ("^[[:space:]]*" k "[[:space:]]*$") {gsub(/[[:space:]]/, "", $2); print $2; exit}' \
    memote.ini
}

model=$(parse_ini model)
deployment=$(parse_ini deployment)
location=$(parse_ini location)

test -n "${model}" && test -f "${model}"
test -n "${deployment}"
test -n "${location}"

git config --global user.name "github-actions[bot]"
git config --global user.email "41898282+github-actions[bot]@users.noreply.github.com"

if [[ "${GITHUB_EVENT_NAME:-}" == "pull_request" ]]; then
  echo "Untracked build."
  memote run --solver glpk --skip test_inconsistent_min_stoichiometry --ignore-git "${model}"
  echo "Skip deploy."
  exit 0
fi

# Always need the deployment branch available locally for storing results.
echo "Checking if deployment branch ${deployment} is available"
git fetch --no-tags origin "${deployment}"
git checkout "${deployment}"
echo "Back to base ${HEAD_REF}"
git checkout "${HEAD_REF}"

echo "Tracked build."
mkdir -p "${location}"
memote run \
  --solver glpk \
  --skip test_inconsistent_min_stoichiometry \
  --skip-unchanged \
  --location "${location}" \
  --deployment "${deployment}" \
  "${model}"

# Generate the history report on the deployment branch, passing model/location/deployment
# explicitly so stale memote.ini files on gh-pages cannot override them.
output="index.html"
git checkout "${deployment}"
echo "Generating updated history report '${output}'."
memote report history \
  --location "${location}" \
  --model "${model}" \
  --deployment "${deployment}" \
  --filename "${output}"

git add "${output}"
if ! git diff --cached --quiet; then
  git commit -m "Github actions report # ${GITHUB_SHA}"
fi

if [[ "$(git rev-list --count "origin/${deployment}..${deployment}")" -gt 0 ]]; then
  echo "Pushing updated results and history report to ${deployment}..."
  git push --quiet origin "${deployment}"
else
  echo "No new MEMOTE results to deploy."
fi

owner="${GITHUB_REPOSITORY_OWNER:-wheeldon-lab}"
repo_full="${GITHUB_REPOSITORY:-wheeldon-lab/iyali26_gem}"
repo="${repo_full#*/}"
echo "Your new report will be visible at https://${owner}.github.io/${repo} in a moment."
