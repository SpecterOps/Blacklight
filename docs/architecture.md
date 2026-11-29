# Blacklight Architecture

## Purpose

Blacklight helps an operator and a defender work with local AI-agent artifacts.
Scout and Defender Rules support Codex, Claude Code, Cursor, Antigravity CLI, Grok, Devin CLI, Strands Agents, Kiro CLI, OpenCode, Muse Code, and Pi artifacts. Python Session Analysis parses the first four tools, selected Grok chat artifacts, OpenCode V1/V2 SQLite sessions, recognized Muse durable events, and Pi session trees. It does not parse Grok auth, memory, logs, terminal logs, or Scout bodies, and it does not parse Devin, Strands, or Kiro bodies. See the [agent and CLI collection matrix](matrix.md) for Scout path-family coverage.

Codex and Cursor additional stores are cataloged for Scout discovery and defender inventory, not session-body analysis. Scout records Cursor project `mcps` directories and `.workspace-trusted` files without reading their contents. For collection, preserve Cursor `store.db` with its WAL and SHM sidecars; global Codex state and Cursor terminal, tool output, worker logs, compaction, canvas, upload, and asset paths are Rules-only collection leads and may contain sensitive content. These deferred paths are not Scout targets or local session candidates.

Devin, Strands, and Kiro coverage is existence and path enumeration only. Muse parsing is limited to the recognized durable events described in [Muse sessions](muse-sessions.md). Scout continues to enumerate OpenCode paths without parsing bodies. Kiro includes legacy Amazon Q paths; temporary logs and machine-wide Program Files installs are outside its home-relative catalog. OpenCode uses `.local`, `.config`, and `.cache` under the profile on Windows as well as POSIX. Muse uses `.config/muse` and `.local/share/muse`, with a Windows install root under `AppData/Local/Programs/muse`. Pi uses `.pi/agent` under the profile on every platform; Scout enumerates its paths without reading `auth.json`, `models.json`, or session bodies, and Session Analysis parses Pi sessions as described in [Pi sessions](pi-sessions.md).

Kiro's `.kiro/memories/` and `.kiro/sessions/cli/` are exact directory targets. Preserve the complete CLI session directory, including companion metadata and lock files, when selecting artifacts; this catalog does not assert a fixed V3 record schema or parse those bodies. Cloud sessions can exist without a local transcript, so an absent directory does not establish that there were no sessions. See [Kiro session management](https://kiro.dev/docs/cli/chat/session-management/) and [ACP migration](https://kiro.dev/docs/cli/v3/acp-migration/). The [artifact-root helper](artifact-root-discovery.md) honors `KIRO_SESSIONS_DIR` as a Blacklight collection override; Scout's static home-relative targets do not evaluate it.

Devin's `cli/sessions.db` is cataloged as a session artifact under `.local/share/devin/` and `AppData/Local/devin/`. Preserve adjacent `sessions.db-wal` and `sessions.db-shm` when collecting a live store. User MCP configuration is inventoried at `.config/devin/mcp_config.json` and `AppData/Roaming/devin/mcp_config.json`; project `.devin/mcp_config.json` and `.devin/mcp_config.local.json` remain project context. See [Devin MCP configuration](https://docs.devin.ai/cli/extensibility/mcp/configuration). Select both `*.log` and `*.log.gz` from its log directories: startup compresses inactive logs after 48 hours, as described in [Devin troubleshooting](https://docs.devin.ai/cli/troubleshooting). Session SQLite and gzip log bodies remain unparsed. The [artifact-root helper](artifact-root-discovery.md) honors `DEVIN_SESSIONS_DIR` as a Blacklight collection override; static Scout targets do not resolve environment overrides.

Strands' seven home-relative Scout targets locate its installation, configuration, and session-root registry, not its conversation bodies. For collection, use the [artifact-root helper](artifact-root-discovery.md) to resolve existing storage directories from the version 1 `~/.strands/cli/session-roots.json` registry; for each authorized project, select the complete `./.agent/sessions/` directory, including offloaded tool results. Check the launched agent's configured `session.dir` for a custom store rather than assuming every root uses the default. The [Strands session documentation](https://strandsagents.com/docs/user-guide/harness/configure/sessions/) describes the default project directory and custom storage. The registry is a collection lead, not proof that a referenced directory or transcript still exists. Scout does not follow registry entries, traverse arbitrary project roots, or count the registry as chat content, and Python Session Analysis does not yet parse Strands bodies. Project storage and custom backends require explicit operator selection; an absent home registry does not establish that there are no sessions.

Scout's static catalog stays home-relative (`$HOME` / `%USERPROFILE%`). At runtime it also honors relocatable environment roots without reading their contents: `DEVIN_SESSIONS_DIR` (plus `sessions.db` / `-wal` / `-shm` siblings, and the directory itself when `DEVIN_SESSION_STORE=files`), `KIRO_HOME` (mirrors the `~/.kiro` layout under that root), `KIRO_SESSIONS_DIR`, `PI_CODING_AGENT_DIR` (mirrors the `~/.pi/agent` layout under that root), and `PI_CODING_AGENT_SESSION_DIR` (both resolved as Pi resolves them, including `~` and `file://`; see [Pi session trees](pi-sessions.md)). When any of these are set, assessment summary lists the variable names under `Relocatable env set` so an empty default path is not misread as absence. Values are not printed; only existing relocated paths are enumerated.

Project-relative markers such as Kiro's `.kiro/` and `.amazonq/`, OpenCode's `.opencode/` and `opencode.json`/`opencode.jsonc`, Muse's `.agents/`, `.muse/hooks.json`, `.mcp.json`, and `AGENTS.md`, and Pi's project `.pi/` directory (`settings.json`, `skills/`, `extensions/`) are reference context, not additional home-catalog targets or a promise of project discovery. Windows executable aliases include `kiro-cli`, `opencode-ai`, `muse`/`muse-code`, and `pi-coding-agent`/`pi-agent` for the canonical IDs `kiro`, `opencode`, `muse_code`, and `pi`.

The repository separates two different tasks:

1. Scout checks an endpoint for known artifact paths and metadata.
2. Session Analysis processes selected session files, either from an explicit path or known local agent session roots.

This separation is a required security boundary for the normal CLI workflow. Scout does not read session bodies. The `sessions` command does not connect to an endpoint. With an explicit path it scans that input; `sessions local` selects known session locations below the current user's home. The Python package also exposes an explicit direct-root library capability described below.

The repository also contains defender rules. These rules help a defender inventory artifacts and detect file access. The rules do not collect or parse session content.

## Repository Layout

| Path | Function |
| --- | --- |
| `blacklight/` | Python package for analysis of downloaded session artifacts. |
| `blacklight-scout/` | Endpoint Scout source, catalog, build files, tests, and release contracts. |
| `blacklight-rules/` | Defender inventory, detection content, and Windows audit utilities. |
| `docs/` | Operator, release, and architecture documentation. |
| `skills/` | Local agent skills for session analysis and new artifact integration. |
| `.github/workflows/` | Automated release workflow. |
| `out/` | Local build and report output. This directory is generated output, not source. |
| `README.md` | Main workflow and entry point for repository users. |
| `pyproject.toml` | Python package name, version, Python version requirement, and CLI entry point. |
| `CHANGELOG.md` | Release notes source. |
| `.gitignore` | Excludes generated builds, reports, local environments, and local agent state from Git. |

The Python package requires Python 3.11 or later. Its command name is `blacklight`.

## End-to-End Data Flow

The normal flow has four stages.

1. Scout runs on an endpoint and reports recognized artifact paths and limited metadata.
2. An operator selects session files and transfers them to a separate analysis host.
3. The Python CLI detects supported downloaded artifacts and parses them locally.
4. The CLI writes a redacted report and a ranked source-file list for later review.

Scout output is not an input requirement for Session Analysis. The analysis host can process any selected directory. The files can be in nested directories. They can have changed names. Detection uses file structure and supported schemas when possible.

For a focused review, select the newest or largest ranked session artifacts for each agent and transfer complete JSONL or SQLite files to one local directory. The reported session-artifact volume helps decide whether broader collection is needed. Session Analysis writes paired JSON and text reports; use their input inventory to review partial, unsupported, ambiguous, failed, and file-limit results.

The endpoint and analysis-host parts have different content rules.

| Part | May read artifact body | Main output |
| --- | --- | --- |
| Scout BOF and POSIX library | No | Bounded human triage of paths and file metadata. |
| Scout Windows executable | Yes, for known non-session metadata files only | Count-only configuration, rules, and authentication metadata plus session paths. |
| Python `sessions` command | Yes, for an explicit input or known local agent session roots | Local session report with activity-based scores and source paths. |
| Python direct-root library API | Yes, for files below explicitly selected local agent roots | Parser-specific local reports; no transport. |
| Defender Rules | No | Inventory rows, audit configuration, and detection queries. |

## Python Session Analysis

The `blacklight/` directory is the analysis package. It has no endpoint transport feature. The CLI accepts a supplied path or selects local session roots. Its exported parser APIs also retain an explicit direct-root mode described under Analysis Engine.

### Command Layer

`blacklight/cli.py` defines the command-line interface. It accepts the `sessions` command and passes the selected limits and filters to the session workflow. It can print a human summary or a JSON terminal summary.

The command supports an input file or directory. `local`, also the default when the path is omitted, selects known Codex, Claude, Cursor, Antigravity, and Grok session locations. It also supports a run identifier, an output directory, a tool selector or hint, include patterns, exclude patterns, a maximum file count, and a maximum file size. In local mode `--tool` selects one root and `--max-files` counts selected session candidates. With an explicit path `--tool` resolves ambiguous evidence and the file limit retains its broad-discovery meaning. A hint does not replace schema detection for a clearly identified artifact.

`blacklight/__main__.py` makes the package runnable as a Python module. `blacklight/__init__.py` identifies the package.

### Session Workflow

`blacklight/sessions.py` coordinates one complete analysis run.

It creates a run identifier when the user does not provide one. It selects a default report directory beside the input. It calls discovery, session-detail parsing, and session targeting. It then combines the results into one JSON report and one text report.

The workflow keeps supported input files separate from unsupported, ambiguous, skipped, and failed files. A partial parse does not stop other supported files. The final inventory records the parse state for every recognized source.

The workflow displays session scores from 0 through 99, using captured content size (40 points), logical message count (30), recency (20), and recent same-tool/project session frequency (10). See the [exact scoring formula](session-analysis.md#session-score-activity-v1). The rank is a review order. It is not a statement that a session is malicious or sensitive.

The workflow also makes scanner targets. A scanner target is an exact source path with a reason for later review. Blacklight does not start a secret scanner or transfer files to another system.

### Input Discovery

`blacklight/session_input.py` finds and classifies downloaded artifacts. Its main data records are `SessionSource`, `SessionInputIssue`, and `SessionInputDiscovery`.

Discovery walks the supplied directory tree with configured file-count and file-size limits. It rejects a top-level symbolic-link input and skips links and special files inside a selected directory. This prevents a link from moving the scan outside the selected input area. It records when a limit stops discovery.

The detector supports JSONL and SQLite inputs. It checks JSONL records for strong tool-specific structures. It checks SQLite files for supported table and schema structures. File names are useful evidence, but names alone do not control a positive result.

The initial supported source types are:

- Codex session, rollout, index, history, and compatible JSONL files.
- Claude Code project, history, subagent, index, and compatible JSONL files. From Claude Code 2.1.299 onward, @-mentioned PDF bytes are no longer written into session transcripts (JSONL shape is unchanged). Missing PDF content in a newer transcript is not evidence the PDF was unread.
- Cursor chat `store.db` files and agent transcript JSONL files, including subagent transcripts under `agent-transcripts/<conversation-id>/subagents/`.
- Antigravity CLI transcript and compatible history JSONL files, JSON conversation metadata, and the observed AGY 1.5.9 summary protobuf layout. Conversation indexes correlate with transcripts by conversation ID and retain source metadata.
- Antigravity conversation SQLite files for schema and count metadata.
- Grok ACP session updates (`session/update` and `_x.ai/session/update`), chat history, prompt history, and pretty-printed session summaries.

Grok discovery is schema-based, so renamed chat artifacts are recognized outside a `.grok` directory. A `.grok` path or a generic session identifier alone does not establish a chat artifact. Other files under `.grok/sessions` are skipped and preserved in the JSON inventory; they do not contribute sessions or parse failures. `--tool grok` and the Scout alias `--tool grok-cli` only disambiguate generic records. They do not override a conflicting Codex or Claude schema. Session Analysis does not parse Grok auth, memory, logs, terminal logs, events, or Scout bodies. Adjacent ACP message chunks form one logical message; completed turns and raw chunk counts remain separate diagnostics.

SQLite inputs use a temporary read-only copy of the selected database and its exact adjacent WAL and SHM sidecars, when present. This includes uncheckpointed WAL transactions without changing the selected files. Acquire a consistent snapshot or quiesce the source client before copying a live store. Symbolic-link sidecars are rejected. Codex state indexes and corruption backups provide table counts only; their rows do not prove referenced rollout files exist. See [Codex state inputs](codex-state-input.md).

### Analysis Engine

`blacklight/analyze.py` contains the parsers and targeting logic.

The session-detail parser recovers session identifiers, activity counts, timestamps, response-capture state, title context, project or worktree context, source coverage, and parse health. It normalizes records from different tools into a common session form.

There is no indicator-scanning pass. The targeting layer uses session-detail results. It selects the most useful source path for a recovered session from the accepted input sources. It handles aggregate files and subagent files without searching sibling agent roots or adding paths that discovery did not accept. It produces per-session rows and aggregate counts.

`blacklight/common.py` provides shared support. It creates report envelopes, normalizes safe file-name text, reads JSON and JSONL, flattens structured values, extracts text fragments, calculates hashes, resolves input roots, and writes JSON and text outputs. It also provides host and collection time metadata.

### Direct-Root Library Capability

The exported `run_session_detail` and `run_session_targeting_report` functions accept `package_root`, `target_root`, `live_root`, and tool-specific root arguments. `live_root=True` defaults to the current user's Codex, Claude Code, Cursor, and Antigravity CLI roots. It does not default to `~/.grok`. An explicit `grok_root`, or `target_root` with tool `grok`, enumerates Grok `summary.json`, `updates.jsonl`, `chat_history.jsonl`, and `prompt_history.jsonl` below that root. These programmatic modes enumerate and parse supported files below those local roots. They do not execute recovered content, reuse credentials, or provide network transport. The `sessions` command still reads only its selected input.

The `sessions local` CLI selector is separate from those exported direct-root APIs. The CLI applies `max_files` and `max_file_size` to selected candidates. Direct-root library calls do not use the CLI's discovery limits, so callers must choose their local roots deliberately.

### Reports and Sensitivity

The default report directory is `blacklight-reports` below an input directory, or beside an input file. Each run writes one JSON file and one text file. The file name contains the run identifier and `Session_Report`.

The report includes these sections:

- run, host, operating system, user, input, and output context;
- content policy for the report;
- summary counts and parse-health counts;
- artifact inventory and discovery issues;
- ranked session rows;
- scoring inputs, component contributions, formula version, and reference time; and
- external scanner target paths.

The report does not include raw message text or raw credential values. It includes source paths, session titles, project context, timestamps, and hashes when the input provides them. These fields can reveal operational information. Treat all reports as sensitive evidence.

## Scout

`blacklight-scout/` is the endpoint part of Blacklight. It finds known local artifact paths and emits bounded triage. It supports Windows, Linux, and macOS delivery surfaces.

Scout uses eleven stable tool identifiers: `codex`, `claude_code`, `cursor`, `antigravity_cli`, `grok`, `devin`, `strands`, `kiro`, `opencode`, `muse_code`, and `pi`. It also accepts common operator aliases in the Windows executable interfaces.

### Scout Catalog

`blacklight-scout/catalog/targets.json` is the canonical path catalog. It defines known artifacts, tool IDs, artifact families, platforms, and path patterns.

`blacklight-scout/catalog/generate_targets.py` generates language-specific catalog data from that JSON file. The generated C header is `static_targets_generated.h`. The managed source also receives generated target data during the build process. This design keeps native and managed Scout coverage aligned.

The Defender inventory content uses the same catalog vocabulary and path coverage. The Python tests check this alignment.

### Native Shared Core

`blacklight-scout/native/ai_path_scout_core.c` and `ai_path_scout_core.h` contain shared native functions. They normalize tool filters, match allowed tools, assign triage priority, expand known target patterns, and scan static targets.

The shared core returns records through platform-specific callback functions. Each platform implementation decides how to test a path, list a directory, expand an environment path, and print the result.

### Windows Native Executable

`blacklight-scout/native/ai_path_scout_windows.c` builds the Windows standalone executable. It supports optional tool filters, output-file selection, maximum-depth control, and dynamic-discovery budget control.

The executable checks recognized configuration, rules, authentication, and session locations. It can inspect allowlisted non-session text files for count-only metadata. It does not print configuration values, credentials, identities, project names, commands, endpoints, or chat text. It does not inspect SQLite rows or session bodies.

The executable ranks up to three recognized session candidates for each detected tool. It reports their paths and sizes. It reports other recognized paths as a count.

File reading has fixed limits. The executable inspects at most 64 files, up to 8 MiB per file, and up to 32 MiB for one run. Directory traversal has hard entry and depth limits. It does not follow Windows reparse points. It marks output as partial when an access error or a limit prevents complete work.

### Windows BOF

`blacklight-scout/native/ai_path_scout_bof.c` builds the Windows x64 BOF. Its entry point is `go`.

The BOF is a no-argument callback snapshot. It does not accept a filter. It reads file metadata and bounded directory listings only. It never reads artifact bodies.

It groups output by collection priority and tool. It reports discovered paths, compact counts, and ranked session candidates. It uses fixed storage for recognized targets and emits an incomplete-results warning if that storage or a discovery budget is full.

`beacon.h` provides the Beacon API declarations needed to build the BOF without a full Beacon SDK source dependency.

### POSIX Library and Standalone Form

`blacklight-scout/native/ai_path_scout_posix.c` implements the Linux shared object, macOS dynamic library, and a POSIX standalone form. The library entry point is `bl_scout_run`, which returns a heap copy of its bounded output through Poseidon's `char *(int argc, char **argv)` native-module ABI. The standalone form writes that returned output to stdout and frees it.

This surface is no-argument and unfiltered. Supplied standalone command tokens are ignored. It produces the same fixed human-triage form as the BOF. It checks paths, file metadata, and bounded directory listings. It never reads artifact bodies.

The POSIX implementation does not follow symbolic links. It has separate limits for session discovery, dynamic discovery, child counting, stored targets, and traversal depth. It reports partial results when a limit or access error occurs.

### Managed Windows Assembly

`blacklight-scout/managed/Program.cs` implements the .NET Framework 4.7.2 assembly for managed Windows runners. The project file is `ai_path_scout-managed.csproj`.

The managed assembly uses generated catalog targets and has the same endpoint boundary as the native Windows executable. It supports tool filtering and bounded dynamic discovery. It emits a human assessment with count-only metadata and session candidate paths. It does not emit raw secrets or session bodies.

The managed assembly is for runners that load a .NET assembly. The BOF and native executable have different runner contracts. These artifacts must not be substituted without checking the runner type.

### Dynamic Discovery and Limits

Some session and rules locations use dynamic discovery because a path contains user-created names. Scout reserves dynamic scan capacity for each root. A large directory for one tool cannot use the full budget for another tool.

All Scout surfaces use collection boundaries:

- They do not follow links or reparse points.
- They continue after an inaccessible entry when possible.
- They stop at fixed entry and depth budgets.
- They store at most 256 recognized targets.
- They mark incomplete output when a cap or access failure affects results.

The Windows executable and managed assembly can inspect non-session metadata under their fixed inspection limits. The BOF and POSIX surfaces cannot. This difference is intentional.

## Scout Builds and Releases

`blacklight-scout/Makefile` defines Scout build targets. `build.ps1` and `build.sh` are host wrappers for the normal Docker build. `Dockerfile` and `docker-entrypoint.sh` define the container build environment for the Windows and Linux matrix.

The container build produces the Windows BOF, Windows native executable, Windows managed executable, and Linux shared object. A macOS dynamic library must be built on macOS because it needs the Darwin toolchain.

Local build products go under `out/build/scout/`. Source directories must not contain compiled Scout artifacts.

`blacklight-scout/releases/` defines release bundle content. `metadata.json` records loader and entry-point contracts. `sample_output.txt` is a sanitized output example. `verify_matrix.py` checks metadata and expected build files.

The root release documentation is `docs/RELEASE.md`. `.github/workflows/release.yml` builds and publishes tagged Scout releases. It checks version agreement, catalog generation, artifact presence, release metadata, and the Windows executable smoke test. The Python unit suite is a separate required check before a release tag.

## Defender Rules

`blacklight-rules/` is for defensive monitoring of local AI-agent artifact access. It does not execute Scout and does not parse session files.

### Inventory

`blacklight-rules/inventory/` contains osquery SQL files for Windows and POSIX inventory. They identify known paths and return metadata needed for monitoring decisions. The POSIX exposed-artifacts query identifies high-value artifacts that are readable by a group or by all users.

The inventory queries use the same artifact families as the Scout catalog. They should run before telemetry changes so a defender can limit monitoring to installed tools and useful paths.

### Detection

`blacklight-rules/detection/windows/telemetry.md` contains the complete Windows
workflow: audit-policy and SACL setup, local validation, rollback, and query
forms for Splunk, Microsoft Sentinel, Elastic Security, Google SecOps, and
Microsoft Defender XDR.

Windows object-access detections use Security event 4663 with file-object and read or directory-list access conditions. These records can show that a process read or listed an in-scope path when Windows auditing and a matching SACL are active. A command-line reference to a path is only context. It does not prove file access.

`blacklight-rules/detection/linux/osquery-file-events.conf` and
`blacklight-rules/detection/macos/osquery-file-events.conf` configure the
platform-local osquery file-event profiles. They report file-change activity on
Linux and macOS. On Linux, an optional access mode can report access events.
macOS FSEvents does not provide equivalent proof of reads. A defender must use
suitable endpoint-security telemetry when proof of reads is required.

### Windows Utilities

`blacklight-rules/powershell/Invoke-BlacklightWindowsTelemetry.ps1` reviews, applies, or rolls back Windows file-system audit configuration with self-cleaning rollback state (SACL and audit-policy only). Changes require an approved administrative change.

`blacklight-rules/catalog/confirmed_artifacts.json` records confirmed artifact coverage for the defender content.

## Tests and Quality Controls

The Python tests are in `blacklight/tests/`.

`test_sessions.py` checks session discovery, parsing, report behavior, limits, and redaction-related output behavior. `test_targets_catalog.py` checks that catalog definitions remain aligned across relevant components. `test_rules_content.py` checks expected defender-rule content. `test_release_version.py` checks release version consistency.

`blacklight-scout/tests/exe_triage_smoke.ps1` runs a Windows executable smoke test with a controlled fixture. `blacklight-scout/native/smoke_test.sh` supports native smoke checks. The release verifier checks release-bundle metadata and files.

Tests validate expected behavior. They do not prove that every endpoint path exists or that a defender telemetry deployment is complete. Operators and defenders must validate those conditions in their own environment.

## Documentation and Agent Skills

The README contains the concise operator workflow; this document defines its boundaries, data flow, and processing limits.

`docs/RELEASE.md` is the release procedure. It defines artifact, version, build, verification, and publishing checks.

`skills/session-analysis/` provides guidance for interpreting Blacklight session-analysis output. `skills/blacklight-add-agent-artifact/` provides a structured process and references for adding support for another agent artifact. These skills support consistent maintenance. They are not part of the runtime data path.

## Operational Boundaries

Use the following rules when operating or changing Blacklight:

1. Do not add transcript-body parsing to Scout.
2. Do not add endpoint transport to the Python analysis package. Keep `sessions local` bounded to known session roots and explicit path scans limited to their selected input.
3. Keep raw credential values and raw message bodies out of reports.
4. Keep catalog changes aligned across Scout, defender inventory, and tests.
5. Treat paths, session titles, project context, timestamps, and hashes as sensitive data.

These boundaries keep endpoint triage bounded, make offline analysis explicit, and give defenders focused coverage for local artifact access.

Cursor IDE databases, project terminal captures, and agent-tool outputs have bounded metadata-only Scout inventory; their content parsing remains deferred. See [Cursor acquisition](session-analysis.md#cursor-ide-and-project-acquisition) for platform roots and SQLite companion acquisition. Worker-log discovery remains deferred.
