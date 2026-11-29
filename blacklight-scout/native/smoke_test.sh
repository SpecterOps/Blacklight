#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$ROOT/../.." && pwd)"
SMOKE_BIN="${BUILD_DIR:-$REPO_ROOT/out/build/scout}/ai_path_scout_smoke"
cd "$ROOT"

make smoke

fixture_home="$(mktemp -d)"
trap 'rm -rf "$fixture_home"' EXIT
mkdir -p \
  "$fixture_home/.codex/.sandbox" \
  "$fixture_home/.codex/rules" \
  "$fixture_home/.codex/sessions" \
  "$fixture_home/.claude/plugins" \
  "$fixture_home/.claude/projects/project with space" \
  "$fixture_home/.cursor/agents" \
  "$fixture_home/.cursor/plugins" \
  "$fixture_home/.cursor/plans" \
  "$fixture_home/.cursor/chats/workspace/session" \
  "$fixture_home/.cursor/projects/workspace/agent-transcripts/cursor-session" \
  "$fixture_home/.cursor/projects/workspace/mcps" \
  "$fixture_home/.grok/sessions/workspace/session" \
  "$fixture_home/.local/share/devin/cli/_versions/current/bin" \
  "$fixture_home/.local/bin" \
  "$fixture_home/.config/devin" \
  "$fixture_home/.strands/cli" \
  "$fixture_home/.kiro/settings" \
  "$fixture_home/.kiro/sessions" \
  "$fixture_home/.kiro/sessions/cli" \
  "$fixture_home/.kiro/memories" \
  "$fixture_home/.local/share/kiro-cli" \
  "$fixture_home/.opencode/bin" \
  "$fixture_home/.local/share/opencode" \
  "$fixture_home/.config/opencode" \
  "$fixture_home/.cache/opencode" \
  "$fixture_home/.local/state/opencode" \
  "$fixture_home/.config/muse/skills" \
  "$fixture_home/.local/share/muse/sessions" \
  "$fixture_home/.local/share/muse/memory" \
  "$fixture_home/.local/share/muse/plugins" \
  "$fixture_home/.local/share/muse/crashes" \
  "$fixture_home/.local/share/muse/local-tracing" \
  "$fixture_home/.local/share/muse/model-catalog" \
  "$fixture_home/.muse/projects" \
  "$fixture_home/.pi/agent/sessions/--work-fixture--" \
  "$fixture_home/.pi/agent/skills" \
  "$fixture_home/.pi/agent/extensions"
touch \
  "$fixture_home/.cursor/projects/workspace/.workspace-trusted" \
  "$fixture_home/.codex/thread_history_1.sqlite" \
  "$fixture_home/.codex/auth.json" \
  "$fixture_home/.codex/config.toml" \
  "$fixture_home/.codex/.sandbox/setup_marker.json" \
  "$fixture_home/.claude/.credentials.json"
touch \
  "$fixture_home/.grok/auth.json" \
  "$fixture_home/.grok/config.toml" \
  "$fixture_home/.grok/active_sessions.json" \
  "$fixture_home/.grok/sessions/session_search.sqlite" \
  "$fixture_home/.local/bin/devin" \
  "$fixture_home/.local/share/devin/credentials.toml" \
  "$fixture_home/.local/share/devin/cli/_versions/current/bin/devin" \
  "$fixture_home/.local/share/devin/cli/sessions.db" \
  "$fixture_home/.local/share/devin/cli/sessions.db-wal" \
  "$fixture_home/.local/share/devin/cli/sessions.db-shm" \
  "$fixture_home/.config/devin/mcp_config.json" \
  "$fixture_home/.strands/cli/config.json" \
  "$fixture_home/.strands/cli/session-roots.json" \
  "$fixture_home/.local/bin/strands" \
  "$fixture_home/.kiro/settings/cli.json" \
  "$fixture_home/.kiro/settings/mcp.json" \
  "$fixture_home/.local/bin/kiro-cli" \
  "$fixture_home/.local/share/kiro-cli/data.sqlite3" \
  "$fixture_home/.opencode/bin/opencode" \
  "$fixture_home/.local/share/opencode/auth.json" \
  "$fixture_home/.local/share/opencode/opencode.db" \
  "$fixture_home/.config/opencode/opencode.json" \
  "$fixture_home/.config/opencode/cli.json" \
  "$fixture_home/.local/bin/muse" \
  "$fixture_home/.config/muse/settings.json" \
  "$fixture_home/.config/muse/auth.json" \
  "$fixture_home/.config/muse/trust.json" \
  "$fixture_home/.local/share/muse/session-index.db" \
  "$fixture_home/.pi/agent/settings.json" \
  "$fixture_home/.pi/agent/auth.json" \
  "$fixture_home/.pi/agent/models.json" \
  "$fixture_home/.pi/agent/mcp.json"
printf '%s\n' 'prefix_rule(pattern=["git", "diff"], decision="deny")' > "$fixture_home/.codex/rules/project.rules"
printf '%s\n' '{}' > "$fixture_home/.claude/projects/project with space/.mcp.json"
printf '%s\n' '{}' > "$fixture_home/.cursor/projects/workspace/.mcp.json"
printf '%s\n' '{}' > "$fixture_home/.cursor/mcp.json"
printf '%s\n' '# plan metadata fixture' > "$fixture_home/.cursor/plans/sample.plan.md"
touch -t 202607010000 "$fixture_home/.cursor/plans/sample.plan.md"
for i in $(seq 1 7); do
  plan_number="$(printf '%02d' "$i")"
  printf '%s\n' '# plan metadata fixture' > "$fixture_home/.cursor/plans/plan-$plan_number.plan.md"
  touch -t "20260720${plan_number}00" "$fixture_home/.cursor/plans/plan-$plan_number.plan.md"
done
truncate -s 100 "$fixture_home/.codex/sessions/small.jsonl"
truncate -s 200 "$fixture_home/.codex/sessions/medium.jsonl"
truncate -s 300 "$fixture_home/.codex/sessions/large.jsonl"
truncate -s 50 "$fixture_home/.codex/sessions/excluded-fourth.jsonl"
printf '%s' 'BLACKLIGHT_COMPRESSED_SESSION_BODY_CANARY' > "$fixture_home/.codex/sessions/compressed-session.jsonl.zst"
truncate -s 150 "$fixture_home/.codex/sessions/compressed-session.jsonl.zst"
touch -t 202607040000 "$fixture_home/.codex/sessions/small.jsonl"
touch -t 202607030000 "$fixture_home/.codex/sessions/medium.jsonl"
touch -t 202607020000 "$fixture_home/.codex/sessions/large.jsonl"
touch -t 202607010000 "$fixture_home/.codex/sessions/excluded-fourth.jsonl"
touch -t 202607050000 "$fixture_home/.codex/sessions/compressed-session.jsonl.zst"
truncate -s 500 "$fixture_home/.claude/projects/project with space/claude-session.jsonl"
truncate -s 400 "$fixture_home/.cursor/chats/workspace/session/store.db"
truncate -s 600 "$fixture_home/.cursor/projects/workspace/agent-transcripts/cursor-session/cursor-session.jsonl"
truncate -s 700 "$fixture_home/.grok/sessions/workspace/session/updates.jsonl"
truncate -s 5000 "$fixture_home/not-a-session.jsonl"
ln -s "$fixture_home/not-a-session.jsonl" "$fixture_home/.codex/sessions/linked.jsonl"

output="$(HOME="$fixture_home" "$SMOKE_BIN" --verbose)"
echo "$output" | grep -q $'^\[i\] Blacklight endpoint assessment' || {
  echo "smoke test failed: default run did not emit collection-first triage" >&2
  exit 1
}
echo "$output" | grep -Eq 'BLACKLIGHT_(PATH|TRIAGE|SELECT)' && {
  echo "smoke test failed: default run emitted a retired machine record" >&2
  exit 1
}
for dynamic_path in \
  "$fixture_home/.codex/rules/project.rules" \
  "$fixture_home/.claude/projects/project with space/.mcp.json" \
  "$fixture_home/.cursor/projects/workspace/.mcp.json" \
  "$fixture_home/.cursor/projects/workspace/mcps" \
  "$fixture_home/.cursor/projects/workspace/.workspace-trusted"; do
  echo "$output" | grep -Fq "$dynamic_path" || {
    echo "smoke test failed: missing dynamically discovered path $dynamic_path" >&2
    exit 1
  }
done
for grok_path in \
  "$fixture_home/.grok/auth.json" \
  "$fixture_home/.grok/config.toml" \
  "$fixture_home/.grok/sessions/session_search.sqlite" \
  "$fixture_home/.grok/sessions/workspace/session/updates.jsonl"; do
  echo "$output" | grep -Fq "$grok_path" || {
    echo "smoke test failed: missing Grok reconnaissance path $grok_path" >&2
    exit 1
  }
done
for recon_path in \
  "$fixture_home/.local/share/devin" \
  "$fixture_home/.local/share/devin/credentials.toml" \
  "$fixture_home/.local/share/devin/cli/sessions.db" \
  "$fixture_home/.local/share/devin/cli/sessions.db-wal" \
  "$fixture_home/.config/devin" \
  "$fixture_home/.config/devin/mcp_config.json" \
  "$fixture_home/.local/bin/devin" \
  "$fixture_home/.strands" \
  "$fixture_home/.strands/cli/config.json" \
  "$fixture_home/.strands/cli/session-roots.json" \
  "$fixture_home/.local/bin/strands" \
  "$fixture_home/.kiro" \
  "$fixture_home/.kiro/settings/cli.json" \
  "$fixture_home/.kiro/sessions/cli" \
  "$fixture_home/.kiro/memories" \
  "$fixture_home/.local/bin/kiro-cli" \
  "$fixture_home/.local/share/kiro-cli/data.sqlite3" \
  "$fixture_home/.opencode" \
  "$fixture_home/.opencode/bin/opencode" \
  "$fixture_home/.local/share/opencode/auth.json" \
  "$fixture_home/.config/opencode/opencode.json" \
  "$fixture_home/.local/bin/muse" \
  "$fixture_home/.config/muse" \
  "$fixture_home/.config/muse/auth.json" \
  "$fixture_home/.local/share/muse" \
  "$fixture_home/.local/share/muse/session-index.db" \
  "$fixture_home/.muse/projects" \
  "$fixture_home/.pi/agent" \
  "$fixture_home/.pi/agent/auth.json" \
  "$fixture_home/.pi/agent/settings.json" \
  "$fixture_home/.pi/agent/sessions"; do
  echo "$output" | grep -Fq "$recon_path" || {
    echo "smoke test failed: missing reconnaissance path $recon_path" >&2
    exit 1
  }
done

plan_preview_count="$(echo "$output" | grep -Ec "^\[i\]       $fixture_home/.cursor/plans(/|$)")"
[ "$plan_preview_count" -eq 6 ] || {
  echo "smoke test failed: expected the Cursor plans directory plus five plan previews" >&2
  exit 1
}
echo "$output" | grep -Fq '[i]       ... 3 additional plan artifacts omitted' || {
  echo "smoke test failed: Cursor plan preview did not report omitted artifacts" >&2
  exit 1
}
for recent_plan in plan-03.plan.md plan-04.plan.md plan-05.plan.md plan-06.plan.md plan-07.plan.md; do
  echo "$output" | grep -Fq "$fixture_home/.cursor/plans/$recent_plan" || {
    echo "smoke test failed: Cursor plan preview omitted a recent plan: $recent_plan" >&2
    exit 1
  }
done
for old_plan in sample.plan.md plan-01.plan.md plan-02.plan.md; do
  echo "$output" | grep -Fq "$fixture_home/.cursor/plans/$old_plan" && {
    echo "smoke test failed: Cursor plan preview included an older plan: $old_plan" >&2
    exit 1
  }
done

unsafe_home="$(mktemp -d)"
mkdir -p "$unsafe_home/.codex/sessions"
unsafe_name=$'\033[2Jline\n[+] forged.jsonl'
truncate -s 1 "$unsafe_home/.codex/sessions/$unsafe_name"
unsafe_output="$(HOME="$unsafe_home" "$SMOKE_BIN" --verbose)"
rm -rf "$unsafe_home"
printf '%s' "$unsafe_output" | LC_ALL=C grep -Fq $'\033' && {
  echo "smoke test failed: emitted a terminal-control byte from a path" >&2
  exit 1
}
printf '%s' "$unsafe_output" | grep -Fq '\x1b[2Jline\n[+] forged.jsonl' || {
  echo "smoke test failed: did not escape control bytes in a path" >&2
  exit 1
}

ignored_args_output="$(HOME="$fixture_home" "$SMOKE_BIN" --verbose --triage --filter codex --jsonl)"
[ "$output" = "$ignored_args_output" ] || {
  echo "smoke test failed: supplied arguments changed fixed triage output" >&2
  exit 1
}
echo "$output" | grep -q $'^\[i\] Operator view' && {
  echo "smoke test failed: fixed triage emitted removed operator header" >&2
  exit 1
}
echo "$output" | grep -q $'^\[i\] PRIORITIZED SESSION ARTIFACTS (newest first)$' || {
  echo "smoke test failed: human triage did not emit top session files" >&2
  exit 1
}
top_line="$(echo "$output" | grep -n '^\[i\] PRIORITIZED SESSION ARTIFACTS (newest first)$' | head -n1 | cut -d: -f1)"
session_line="$(echo "$output" | grep -n '^\[i\] Session activity (collect selectively)$' | head -n1 | cut -d: -f1)"
[ -n "$top_line" ] && [ -n "$session_line" ] && [ "$top_line" -lt "$session_line" ] || {
  echo "smoke test failed: top session files did not precede session activity" >&2
  exit 1
}
echo "$output" | grep -E '^\[i\]   \[3\].*largest=' && {
  echo "smoke test failed: session activity still prints catalog largest=" >&2
  exit 1
}
for expected in '600 B' '500 B' '100 B'; do
  echo "$output" | grep -Fq "$expected" || {
    echo "smoke test failed: missing ranked size $expected" >&2
    exit 1
  }
done
echo "$output" | grep -Fq '[i]   Session artifacts:    9' || {
  echo "smoke test failed: session-artifact volume summary was missing" >&2
  exit 1
}
echo "$output" | grep -Fq '[+] [1] codex | 150 B | modified 2026-07-05' || {
  echo "smoke test failed: compressed Codex session was not ranked by filesystem metadata" >&2
  exit 1
}
ranked_count="$(echo "$output" | grep -Ec '^\[\+\] \[[1-3]\].*\| modified [0-9]{4}-[0-9]{2}-[0-9]{2}')"
[ "$ranked_count" -eq 7 ] || {
  echo "smoke test failed: expected ranked session files for Codex, Claude Code, Cursor, and Grok" >&2
  exit 1
}
echo "$output" | grep -Fxq "        $fixture_home/.codex/sessions/compressed-session.jsonl.zst" || {
  echo "smoke test failed: compressed Codex session path was not copy/paste-ready" >&2
  exit 1
}
echo "$output" | grep -Fxq "        $fixture_home/.cursor/projects/workspace/agent-transcripts/cursor-session/cursor-session.jsonl" || {
  echo "smoke test failed: ranked session path was not copy/paste-ready" >&2
  exit 1
}
echo "$output" | grep -Fq 'linked.jsonl' && {
  echo "smoke test failed: followed or ranked a session symlink" >&2
  exit 1
}
echo "$output" | grep -Fq 'BLACKLIGHT_COMPRESSED_SESSION_BODY_CANARY' && {
  echo "smoke test failed: Scout read a compressed session body" >&2
  exit 1
}
echo "$output" | grep -Fq 'excluded-fourth.jsonl' && {
  echo "smoke test failed: emitted a fourth-ranked session file" >&2
  exit 1
}

cap_home="$(mktemp -d)"
mkdir -p "$cap_home/.codex/sessions"
for i in $(seq 1 10001); do
  : > "$cap_home/.codex/sessions/$i.jsonl"
done
cap_output="$(HOME="$cap_home" "$SMOKE_BIN" --verbose ignored)"
rm -rf "$cap_home"
echo "$cap_output" | grep -q '^\[i\] PRIORITIZED SESSION ARTIFACTS (newest first) (partial scan)$' || {
  echo "smoke test failed: 10,000-entry cap did not mark ranking partial" >&2
  exit 1
}
echo "$cap_output" | grep -Fq '[i]   Session artifacts:    10000 (partial scan)' || {
  echo "smoke test failed: capped session volume was not labeled partial" >&2
  exit 1
}

reloc_home="$(mktemp -d)"
reloc_devin="$(mktemp -d)"
reloc_kiro="$(mktemp -d)"
reloc_kiro_sessions="$(mktemp -d)"
# Pi values use the "~" and file:// forms Pi itself resolves (Pi 1.7.0 normalizePath).
reloc_pi="$reloc_home/moved pi"
reloc_pi_sessions_base="$(mktemp -d)"
reloc_pi_sessions="$reloc_pi_sessions_base/pi sessions"
trap 'rm -rf "$fixture_home" "$reloc_home" "$reloc_devin" "$reloc_kiro" "$reloc_kiro_sessions" "$reloc_pi_sessions_base"' EXIT
mkdir -p \
  "$reloc_devin" \
  "$reloc_kiro/sessions/cli" \
  "$reloc_kiro/memories" \
  "$reloc_kiro/settings" \
  "$reloc_kiro_sessions/cli" \
  "$reloc_pi/sessions" \
  "$reloc_pi_sessions"
touch "$reloc_devin/sessions.db" "$reloc_devin/sessions.db-wal" "$reloc_devin/sessions.db-shm"
printf '%s\n' '{"type":"oauth","access":"BLACKLIGHT_PI_RELOC_CANARY"}' > "$reloc_pi/auth.json"
printf '%s\n' '{"type":"session","version":3,"id":"BLACKLIGHT_PI_RELOC_CANARY"}' > "$reloc_pi_sessions/s.jsonl"
reloc_output="$(
  HOME="$reloc_home" \
  DEVIN_SESSIONS_DIR="$reloc_devin" \
  DEVIN_SESSION_STORE=files \
  KIRO_HOME="$reloc_kiro" \
  KIRO_SESSIONS_DIR="$reloc_kiro_sessions" \
  PI_CODING_AGENT_DIR="~/moved pi" \
  PI_CODING_AGENT_SESSION_DIR="file://$reloc_pi_sessions_base/pi%20sessions" \
  "$SMOKE_BIN" --verbose
)"
echo "$reloc_output" | grep -Fq '[i]   Relocatable env set:  DEVIN_SESSIONS_DIR, DEVIN_SESSION_STORE=files, KIRO_HOME, KIRO_SESSIONS_DIR, PI_CODING_AGENT_DIR, PI_CODING_AGENT_SESSION_DIR' || {
  echo "smoke test failed: relocatable env summary missing" >&2
  exit 1
}
for reloc_path in \
  "$reloc_devin" \
  "$reloc_devin/sessions.db" \
  "$reloc_devin/sessions.db-wal" \
  "$reloc_devin/sessions.db-shm" \
  "$reloc_kiro" \
  "$reloc_kiro/sessions/cli" \
  "$reloc_kiro/memories" \
  "$reloc_kiro_sessions" \
  "$reloc_kiro_sessions/cli" \
  "$reloc_pi" \
  "$reloc_pi/auth.json" \
  "$reloc_pi/sessions" \
  "$reloc_pi_sessions"; do
  echo "$reloc_output" | grep -Fq "$reloc_path" || {
    echo "smoke test failed: missing relocated path $reloc_path" >&2
    exit 1
  }
done
if echo "$reloc_output" | grep -Fq BLACKLIGHT_PI_RELOC_CANARY; then
  echo "smoke test failed: relocated Pi file contents were read" >&2
  exit 1
fi

echo "POSIX smoke test passed"
