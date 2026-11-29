# LLM eval prompts

These files are prompt scenarios for checking that an LLM client picks and uses this
server's tools correctly: whether the tool names, descriptions and schemas are clear enough for
a model to act on. Each eval is a `prompt` plus an `expected_result` that a grader compares the
reply against.

- `smoke-tests.yaml`: a quick pass over note creation, search, error handling and tool listing.
- `simplenote-evals.yaml`: realistic multi-step workflows.
- `comprehensive-evals.yaml`: a broader set that includes edge cases and error conditions.

**Nothing runs these files today.** They used to drive the Evaluation Quality Gate, which ran
them with [mcp-evals](https://github.com/mclenhard/mcp-evals) and an OpenAI grader on every
pull request. The gate was removed (see `CHANGELOG.md`): it ran against the offline mock, the
pytest suites already cover that behaviour, and the grader needed a paid API key. The
`model:` block at the top of each file is left over from mcp-evals and is not read by anything.

The prompts are kept as input for a pre-release check run with Claude against the server in
offline mode, for example Claude Code in headless mode (`claude -p` with the server in
`--mcp-config`) or a manual pass in Claude Desktop.
