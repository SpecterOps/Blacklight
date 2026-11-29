from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from blacklight.pi_sessions import is_pi_header, iter_pi_records
from blacklight.session_input import discover_local_session_inputs, discover_session_inputs
from blacklight.sessions import run_sessions_analysis

SESSION_ID = '0198c1d2-0000-7000-8000-00000000f1x7'
SESSION_DIR = '.pi/agent/sessions/--work-fixture--'
FILE_NAME = f'2026-11-09T10-00-00-000Z_{SESSION_ID}.jsonl'


def entry(kind, entry_id, parent_id, **fields):
    return {'type': kind, 'id': entry_id, 'parentId': parent_id, 'timestamp': '2026-11-09T10:00:01.000Z', **fields}


def message(entry_id, parent_id, msg):
    return entry('message', entry_id, parent_id, message=msg)


def fixture_records():
    return [
        {'type': 'session', 'version': 3, 'id': SESSION_ID, 'timestamp': '2026-11-09T10:00:00.000Z', 'cwd': '/work/fixture'},
        entry('model_change', 'e1', None, provider='synthetic', modelId='synthetic-model'),
        message('e2', 'e1', {'role': 'user', 'content': 'inspect 10.2.3.4', 'timestamp': 1}),
        message('e3', 'e2', {'role': 'assistant', 'content': [
            {'type': 'thinking', 'thinking': 'THINKING-BODY'},
            {'type': 'text', 'text': 'checking 10.2.3.4'},
            {'type': 'toolCall', 'id': 'c1', 'name': 'bash', 'arguments': {'command': 'ping 10.2.3.4'}},
        ], 'usage': {}, 'stopReason': 'toolUse', 'timestamp': 2}),
        message('e4', 'e3', {'role': 'toolResult', 'toolCallId': 'c1', 'toolName': 'bash',
                             'content': [{'type': 'text', 'text': 'synthetic output'}], 'isError': False, 'timestamp': 3}),
        # A second branch from e2: abandoned branches are still recorded.
        message('e5', 'e2', {'role': 'assistant', 'content': [{'type': 'text', 'text': 'alternate answer'}], 'timestamp': 4}),
        message('e6', 'e5', {'role': 'bashExecution', 'command': 'ls', 'output': 'file.txt', 'exitCode': 0,
                             'cancelled': False, 'truncated': False, 'timestamp': 5}),
        entry('compaction', 'e7', 'e6', summary='compacted summary', firstKeptEntryId='e2', tokensBefore=10),
        entry('session_info', 'e8', 'e7', name='Fixture title'),
        entry('label', 'e9', 'e8', targetId='e2', label='LABEL-BODY'),
        entry('future_entry', 'e10', 'e9', content='UNKNOWN-ENTRY-BODY'),
        message('e11', 'e10', {'role': 'futureRole', 'content': 'UNKNOWN-MESSAGE-BODY', 'timestamp': 6}),
    ]


def write_session(path: Path, records) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(''.join(json.dumps(record) + '\n' for record in records))
    return path


class PiSessionTests(unittest.TestCase):
    def test_header_schema(self):
        header = fixture_records()[0]
        self.assertTrue(is_pi_header(header))
        self.assertTrue(is_pi_header({key: value for key, value in header.items() if key != 'version'}))
        self.assertFalse(is_pi_header({**header, 'version': '3'}))
        self.assertFalse(is_pi_header({**header, 'type': 'session_meta'}))
        self.assertFalse(is_pi_header({key: value for key, value in header.items() if key != 'cwd'}))

    def test_tree_entries_are_normalized_and_unknown_types_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_session(Path(directory) / FILE_NAME, fixture_records())
            parsed = [record for _, record, error in iter_pi_records(path) if not error]
        self.assertEqual(
            [record['role'] for record in parsed],
            ['system', 'user', 'assistant', 'tool', 'tool', 'assistant', 'tool', 'context', 'system'],
        )
        self.assertEqual({record['session_id'] for record in parsed}, {SESSION_ID})
        self.assertEqual(parsed[0]['cwd'], '/work/fixture')
        self.assertEqual(parsed[-1]['title'], 'Fixture title')
        self.assertEqual(parsed[3]['content'], {'command': 'ping 10.2.3.4'})
        text = json.dumps(parsed)
        for hidden in ('UNKNOWN', 'THINKING-BODY', 'LABEL-BODY'):
            self.assertNotIn(hidden, text)

    def test_missing_header_falls_back_to_file_name_session_id(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_session(Path(directory) / FILE_NAME, fixture_records()[1:3])
            parsed = [record for _, record, error in iter_pi_records(path) if not error]
        self.assertEqual({record['session_id'] for record in parsed}, {SESSION_ID})

    def test_local_discovery_and_analysis(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            path = write_session(home / SESSION_DIR / FILE_NAME, fixture_records())
            legacy = write_session(home / '.pi/agent' / f'legacy_{SESSION_ID}0.jsonl',
                                   [{**fixture_records()[0], 'id': 'legacy'}] + fixture_records()[1:3])
            discovery = discover_local_session_inputs(home, tool='pi')
            self.assertEqual(sorted(source.path.name for source in discovery.sources), sorted([path.name, legacy.name]))
            self.assertEqual({source.detected_tool for source in discovery.sources}, {'Pi'})
            self.assertEqual({source.parser_name for source in discovery.sources}, {'pi_session_tree'})
            legacy.unlink()

            result = run_sessions_analysis(path, run_id='PI', output_directory=home / 'reports')
            self.assertEqual(result['summary']['sessions_recovered'], 1)
            report = json.loads(Path(result['reports']['session_report']['json']).read_text())
            self.assertEqual(len(report['top_sessions']), 1)
            session = report['top_sessions'][0]
            self.assertEqual(session['tool'], 'pi')
            self.assertEqual(session['session_id'], SESSION_ID)
            self.assertEqual(session['request_count'], 1)
            self.assertEqual(session['response_count'], 2)
            self.assertEqual(session['session_title'], 'Fixture title')
            self.assertEqual(session['project_worktree_path'], '/work/fixture')
            self.assertGreater(session['blacklight_score'], 0)
            self.assertNotIn('synthetic output', json.dumps(report))

    def test_renamed_file_is_detected_by_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_session(Path(directory) / 'download.jsonl', fixture_records())
            discovery = discover_session_inputs(path)
            self.assertEqual([source.detected_tool for source in discovery.sources], ['Pi'])
            self.assertEqual(discovery.sources[0].confidence, 'strong')

    def test_tool_hint_conflict_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_session(Path(directory) / 'download.jsonl', fixture_records())
            discovery = discover_session_inputs(path, tool_hint='codex')
            self.assertEqual(discovery.sources, [])
            self.assertEqual(discovery.issues[0].status, 'unsupported')


# Written by Pi's own AgentSession and SessionManager (badlogic/pi-mono, format version 3)
# with the faux provider and the real bash tool; only local paths were replaced.
# It covers a tool call, a ! command, a session name, a branch summary, and a compaction.
PI_WRITTEN_SESSION = Path(__file__).parent / 'fixtures' / 'pi_v3_session.jsonl'
PI_WRITTEN_SESSION_ID = '01a226b5-a60c-7251-abf9-4bd789d264b6'


class PiWrittenSessionTests(unittest.TestCase):
    def test_parser_reads_every_entry_type_pi_wrote(self):
        parsed = [record for _, record, error in iter_pi_records(PI_WRITTEN_SESSION) if not error]
        roles = [record['role'] for record in parsed]
        self.assertEqual(roles.count('user'), 4)
        self.assertEqual(roles.count('assistant'), 5)
        # Tool call arguments, the bash tool result, and the ! command.
        self.assertEqual(roles.count('tool'), 3)
        # Five system prompt sections, the branch summary, and the compaction summary.
        self.assertEqual(roles.count('context'), 7)
        self.assertNotIn('', [record.get('content') for record in parsed if record['role'] == 'context'])
        self.assertEqual({record['session_id'] for record in parsed}, {PI_WRITTEN_SESSION_ID})
        self.assertEqual(parsed[0]['cwd'], '/work/project')
        self.assertEqual([record['title'] for record in parsed if 'title' in record], ['Blacklight real-session check'])
        self.assertIn({'command': 'echo hello-from-pi'}, [record.get('content') for record in parsed])
        self.assertNotIn('THINKING-CANARY', json.dumps(parsed))

    def test_local_analysis_of_pi_written_session(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            target = home / '.pi/agent/sessions/--work-project--' / f'2026-11-29T09-49-28-461Z_{PI_WRITTEN_SESSION_ID}.jsonl'
            target.parent.mkdir(parents=True)
            target.write_bytes(PI_WRITTEN_SESSION.read_bytes())
            discovery = discover_local_session_inputs(home, tool='pi')
            self.assertEqual([(source.detected_tool, source.confidence) for source in discovery.sources], [('Pi', 'strong')])
            result = run_sessions_analysis(home, tool='pi', local_mode=True, run_id='PIREAL', output_directory=home / 'reports')
            self.assertEqual(result['summary']['sessions_recovered'], 1)
            report = json.loads(Path(result['reports']['session_report']['json']).read_text())
            session = report['top_sessions'][0]
            self.assertEqual(session['session_id'], PI_WRITTEN_SESSION_ID)
            self.assertEqual(session['session_title'], 'Blacklight real-session check')
            self.assertEqual(session['project_worktree_path'], '/work/project')
            self.assertEqual((session['request_count'], session['response_count']), (4, 5))
            self.assertEqual(session['parse_error_count'], 0)
            for hidden in ('THINKING-CANARY', 'hello-from-pi', '10.9.8.7', 'Second question'):
                self.assertNotIn(hidden, json.dumps(report))


if __name__ == '__main__':
    unittest.main()
