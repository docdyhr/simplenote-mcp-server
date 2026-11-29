#!/bin/bash
# Check whether a usable OPENAI_API_KEY is available and write has-api-key
# to $GITHUB_OUTPUT. Every evals/*.yaml uses `provider: openai`, so this is
# the key mcp-evals needs.
#
# The key is absent for Dependabot/fork PRs, which have no repo secret
# access. A key that is present can still be expired or revoked, and
# mcp-evals 2.0.1 never exits after an LLM API error: it hangs until
# run_mcp_evaluations.sh's timeout fires, ~10 minutes later (#1092). So a
# present key gets one cheap authenticated call, GET /v1/models, first. A
# 401 means the key is rejected (expired, revoked, wrong) and is treated
# like a missing one. Any other result is not evidence that the evals would
# fail, so they still run: a 403 can be a restricted key that lacks only the
# models scope, and a network error, 429 or 5xx says nothing about the key.
# A key whose billing quota is used up still lists models, so this check
# does not catch it.
#
# When the evaluations are skipped, write the placeholder
# evaluation-output.txt that parse_eval_results.py reports as "skipped".
#
# OPENAI_MODELS_URL overrides the endpoint (tests point it at a stub).

set -euo pipefail

MODELS_URL="${OPENAI_MODELS_URL:-https://api.openai.com/v1/models}"

skip() {
  echo "has-api-key=false" >> "$GITHUB_OUTPUT"
  echo "Evaluations skipped: $1" > evaluation-output.txt
}

if [ -z "${OPENAI_API_KEY:-}" ]; then
  skip "API key not available"
  echo "⚠️ OpenAI API key not available (Dependabot/fork PR) — skipping LLM evaluations"
  exit 0
fi

# A quote, backslash or whitespace would break the curl config line below,
# and no real key contains one (a secret pasted with quotes or a newline).
case "$OPENAI_API_KEY" in
  *[\"\\[:space:]]*)
    skip "OpenAI API key malformed (contains a quote, backslash or whitespace)"
    echo "::warning title=OpenAI API key malformed::the OPENAI_API_KEY secret contains a quote, backslash or whitespace, so the LLM evaluations were skipped. Re-enter the secret."
    exit 0
    ;;
esac

# The header goes through curl's config on stdin, never argv, so the key
# stays out of the process list.
status=$(printf 'header = "Authorization: Bearer %s"\n' "$OPENAI_API_KEY" |
  curl --config - --silent --show-error --output /dev/null --write-out '%{http_code}' \
    --max-time 20 "$MODELS_URL") || status="000"

case "$status" in
  200)
    echo "has-api-key=true" >> "$GITHUB_OUTPUT"
    echo "✅ OpenAI API key is available and accepted"
    ;;
  401)
    skip "OpenAI API key rejected (HTTP 401)"
    echo "::warning title=OpenAI API key rejected::GET /v1/models returned HTTP 401: the OPENAI_API_KEY secret is expired, revoked or wrong, so the LLM evaluations were skipped. Replace or delete the secret."
    ;;
  *)
    echo "has-api-key=true" >> "$GITHUB_OUTPUT"
    echo "::warning title=OpenAI key check inconclusive::GET /v1/models returned HTTP $status (403 can mean a restricted key without the models scope); running the evaluations anyway."
    ;;
esac
