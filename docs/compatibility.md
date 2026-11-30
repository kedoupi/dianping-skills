# Compatibility matrix

Agent Skills format: https://agentskills.io/specification
Standard installer: https://github.com/vercel-labs/skills
Installer agent paths: https://github.com/vercel-labs/skills/blob/main/docs/agents.md

| Host | Installation | status |
|---|---|---|
| Codex | .agents/skills | local installer test only |
| Claude Code | .claude/skills | local installer test only |
| Cursor, Gemini CLI, OpenCode, GitHub Copilot, Pi, Kimi Code | use skills CLI automatic detection or its documented agent flag | target; runtime untested |
| ChatGPT | platform-specific private plugin packaging | owner package publication and source readback verified; fresh-session end-to-end invocation not fully tested |
| Other plugin hosts | platform-specific import or packaging | target; runtime untested |

A compatible skill loader does not imply web access or image editing. The host must independently offer those capabilities. For supported platforms use the official installer list, and verify discovery in a new session. Do not claim real integration until tested.

The local installer supports explicit --target to avoid hard-coded paths for all other agents. Use a directory supported by your agent.

See [installation](getting-started.md) for the actual local CLI options and [examples](examples.md) for illustrative workflows. Published AI examples are not host compatibility tests.
