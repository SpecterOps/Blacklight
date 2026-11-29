# Pi session trees

Session Analysis reads selected Pi coding agent session files from the default
`.pi/agent/sessions/--<encoded-cwd>--/<timestamp>_<session-id>.jsonl` layout. Use
`uv run --locked blacklight sessions local --tool pi` or pass an explicitly
selected file or directory. Renamed files are recognized by the session header
schema, not by name.

Each file is one session. The first record is a `{"type": "session"}` header
that carries the session id, start time, and working directory. Later records
are tree entries linked by `id` and `parentId`. Pi can branch a conversation, so
one file can hold several alternative continuations. The reader counts every
entry on every branch, including abandoned branches; it does not reconstruct
which branch was active.

The reader recognizes:

- user text;
- assistant text and tool-call arguments (thinking blocks are skipped);
- textual tool results and `!` shell executions;
- compaction summaries, branch summaries, and extension-injected messages,
  counted as machine context; and
- session names set with `session_info`, reported as the session title.

Model changes, usage, labels, and unknown entry or message types are skipped.
Image content is not read. Unknown-only files never create synthetic sessions.

Pi v0.30.0 wrote sessions directly under `.pi/agent/` instead of a per-directory
subfolder; later versions migrate them. Local mode checks both locations.

`PI_CODING_AGENT_DIR` and `PI_CODING_AGENT_SESSION_DIR` move the agent and
session directories. A `sessionDir` setting (global or project `.pi/settings.json`)
and the `--session-dir` flag also relocate sessions. Scout and local mode only check the default home-relative locations,
so an absent `.pi/agent/sessions` directory is not proof that there were no Pi
sessions. Select relocated session directories explicitly.

`auth.json`, `mcp-auth.json`, and the legacy `oauth.json` hold provider API keys
and OAuth tokens. `models.json` can also hold credentials in custom provider
headers. Scout reports these paths without reading them, and Session Analysis
does not parse them.

Format evidence is the Pi source in
[badlogic/pi-mono](https://github.com/badlogic/pi-mono):
`packages/coding-agent/src/core/session-manager.ts` (session format version 3),
`packages/coding-agent/src/core/messages.ts`, `packages/ai/src/types.ts`, and
`packages/coding-agent/src/config.ts` for the directory layout. This is a bounded
format implementation, not a claim of compatibility with every Pi release. No
Pi executable was launched for these changes.
