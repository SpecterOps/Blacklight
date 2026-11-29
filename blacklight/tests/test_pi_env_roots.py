"""Pi directory overrides: one set of vectors for the Python, native and managed resolvers.

The vectors in fixtures/pi_env_root_vectors.json were checked against Pi 1.7.0's own
normalizePath (Windows) and Node's fileURLToPath (POSIX).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from blacklight.pi_sessions import normalize_pi_env_root
from blacklight.session_input import discover_local_session_inputs

REPO = Path(__file__).resolve().parents[2]
VECTORS = json.loads((Path(__file__).parent / "fixtures" / "pi_env_root_vectors.json").read_text(encoding="utf-8"))["vectors"]
FIXTURE = (Path(__file__).parent / "fixtures" / "pi_v3_session.jsonl").read_text(encoding="utf-8")


def _utf16_units(text: str) -> list[int]:
    data = text.encode("utf-16-le")
    return [int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2)]


def _c_array(ctype: str, name: str, units: list[int]) -> str:
    return f"static const {ctype} {name}[] = {{{', '.join(str(u) for u in units + [0])}}};"


class PiEnvRootResolverTests(unittest.TestCase):
    def test_python_resolver_matches_vectors(self) -> None:
        for vector in VECTORS:
            with self.subTest(**vector):
                self.assertEqual(
                    normalize_pi_env_root(vector["value"], vector["home"], windows=vector["windows"]),
                    vector["expected"],
                )

    def test_native_resolver_matches_vectors(self) -> None:
        compiler = shutil.which("cc") or shutil.which("gcc")
        if not compiler:
            self.skipTest("native resolver test requires a C compiler")
        native = REPO / "blacklight-scout" / "native"
        lines = ["#include <stdio.h>", '#include "ai_path_scout_core.h"', ""]
        calls = []
        for index, vector in enumerate(VECTORS):
            if vector["windows"]:
                # Windows strings are UTF-16; build them as unit arrays so wchar_t width does not matter.
                lines.append(_c_array("wchar_t", f"v{index}", _utf16_units(vector["value"])))
                lines.append(_c_array("wchar_t", f"h{index}", _utf16_units(vector["home"])))
                calls.append(f"    emit_w({index}, v{index}, h{index});")
            else:
                lines.append(_c_array("char", f"v{index}", [b if b < 128 else b - 256 for b in vector["value"].encode()]))
                lines.append(_c_array("char", f"h{index}", [b if b < 128 else b - 256 for b in vector["home"].encode()]))
                calls.append(f"    emit_a({index}, v{index}, h{index});")
        lines += [
            "static void emit_a(int index, const char *value, const char *home) {",
            "    char out[BL_MAX_PATH_LEN]; size_t i;",
            "    if (!bl_normalize_pi_env_root(value, home, out, sizeof(out))) { printf(\"%d none\\n\", index); return; }",
            "    printf(\"%d ok\", index);",
            "    for (i = 0; out[i]; i++) printf(\" %u\", (unsigned)(unsigned char)out[i]);",
            "    printf(\"\\n\");",
            "}",
            "static void emit_w(int index, const wchar_t *value, const wchar_t *home) {",
            "    wchar_t out[BL_MAX_PATH_LEN]; size_t i;",
            "    if (!bl_normalize_pi_env_root_w(value, home, out, BL_MAX_PATH_LEN)) { printf(\"%d none\\n\", index); return; }",
            "    printf(\"%d ok\", index);",
            "    for (i = 0; out[i]; i++) printf(\" %u\", (unsigned)out[i]);",
            "    printf(\"\\n\");",
            "}",
            "int main(void) {",
            *calls,
            "    return 0;",
            "}",
        ]
        with tempfile.TemporaryDirectory(prefix="blacklight-pi-root-") as temp:
            source = Path(temp) / "driver.c"
            binary = Path(temp) / ("driver.exe" if os.name == "nt" else "driver")
            source.write_text("\n".join(lines) + "\n", encoding="utf-8")
            build = subprocess.run(
                [compiler, "-std=c99", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter",
                 "-I" + str(native), "-I" + str(native.parent / "catalog"),
                 "-o", str(binary), str(source), str(native / "ai_path_scout_core.c")],
                capture_output=True, text=True,
            )
            self.assertEqual(build.returncode, 0, build.stderr)
            output = subprocess.run([str(binary)], check=True, capture_output=True, text=True, timeout=30).stdout
        results = {}
        for line in output.splitlines():
            index, status, *units = line.split()
            results[int(index)] = None if status == "none" else [int(unit) for unit in units]
        self.assertEqual(len(results), len(VECTORS))
        for index, vector in enumerate(VECTORS):
            expected = vector["expected"]
            if expected is not None:
                expected = _utf16_units(expected) if vector["windows"] else list(expected.encode())
            with self.subTest(**vector):
                self.assertEqual(results[index], expected)

    def test_managed_resolver_is_a_copy_of_the_native_rules(self) -> None:
        managed = (REPO / "blacklight-scout" / "managed" / "Program.cs").read_text(encoding="utf-8")
        for marker in ("NormalizePiEnvRoot", '"mnt/", "cygdrive/"', '"localhost"', "PercentCodePoint", "cp == '/'"):
            self.assertIn(marker, managed)


class PiLocalRelocationTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="blacklight-pi-reloc-")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()

    def _session(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(FIXTURE, encoding="utf-8")
        return path

    def _discover(self, environ: dict[str, str]):
        return discover_local_session_inputs(self.home, tool="pi", environ=environ)

    def test_agent_and_session_dir_variables_are_followed(self) -> None:
        default = self._session(self.home / ".pi/agent/sessions/--work--/2026-01-01_default.jsonl")
        moved_agent = self._session(self.base / "moved agent/sessions/--work--/2026-01-02_agent.jsonl")
        legacy = self._session(self.base / "moved agent/2026-01-03_legacy.jsonl")
        flat = self._session(self.base / "flat/2026-01-04_flat.jsonl")
        self._session(self.base / "flat/nested/2026-01-05_not_pi_layout.jsonl")
        result = self._discover({
            "PI_CODING_AGENT_DIR": str(self.base / "moved agent"),
            "PI_CODING_AGENT_SESSION_DIR": str(self.base / "flat"),
        })
        found = {source.path.resolve() for source in result.sources}
        self.assertEqual(found, {default, moved_agent, legacy, flat})
        self.assertTrue(all(source.detected_tool == "Pi" for source in result.sources))
        self.assertEqual(result.local_roots["Pi (PI_CODING_AGENT_DIR)"]["status"], "present")
        self.assertEqual(result.local_roots["Pi (PI_CODING_AGENT_DIR)"]["candidate_count"], 2)
        self.assertEqual(result.local_roots["Pi (PI_CODING_AGENT_SESSION_DIR)"]["candidate_count"], 1)

    def test_tilde_and_file_url_values_resolve_against_the_scanned_home(self) -> None:
        moved = self._session(self.home / "pi-data/2026-01-01_x.jsonl")
        url = (self.base / "url dir").as_uri()
        by_url = self._session(self.base / "url dir/2026-01-02_y.jsonl")
        result = self._discover({"PI_CODING_AGENT_SESSION_DIR": "~/pi-data", "PI_CODING_AGENT_DIR": url})
        self.assertEqual({source.path.resolve() for source in result.sources}, {moved, by_url})

    def test_session_dir_setting_is_followed_in_default_and_moved_agent_dirs(self) -> None:
        settings = self.home / ".pi/agent/settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text("\ufeff" + json.dumps({"sessionDir": "~/from-default-settings", "theme": "dark"}), encoding="utf-8")
        first = self._session(self.home / "from-default-settings/2026-01-01_a.jsonl")
        moved = self.base / "agent"
        moved.mkdir()
        (moved / "settings.json").write_text(json.dumps({"sessionDir": str(self.base / "from-moved-settings")}), encoding="utf-8")
        second = self._session(self.base / "from-moved-settings/2026-01-02_b.jsonl")
        result = self._discover({"PI_CODING_AGENT_DIR": str(moved)})
        self.assertEqual({source.path.resolve() for source in result.sources}, {first, second})
        self.assertEqual(result.local_roots["Pi (sessionDir setting)"]["status"], "present")
        self.assertEqual(result.local_roots["Pi (PI_CODING_AGENT_DIR sessionDir setting)"]["status"], "present")

    def test_unresolvable_missing_and_duplicate_roots_are_reported_not_guessed(self) -> None:
        self._session(self.home / ".pi/agent/sessions/--w--/2026-01-01_a.jsonl")
        result = self._discover({
            "PI_CODING_AGENT_DIR": str(self.home / ".pi" / "agent"),
            "PI_CODING_AGENT_SESSION_DIR": "relative/sessions",
        })
        self.assertEqual(len(result.sources), 1)
        self.assertNotIn("Pi (PI_CODING_AGENT_DIR)", result.local_roots)
        self.assertEqual(result.local_roots["Pi (PI_CODING_AGENT_SESSION_DIR)"],
                         {"path": "relative/sessions", "status": "unresolved", "candidate_count": 0, "examined_count": 0})
        missing = self._discover({"PI_CODING_AGENT_SESSION_DIR": str(self.base / "gone")})
        self.assertEqual(missing.local_roots["Pi (PI_CODING_AGENT_SESSION_DIR)"]["status"], "absent")

    def test_bad_settings_are_ignored(self) -> None:
        settings = self.home / ".pi/agent/settings.json"
        settings.parent.mkdir(parents=True)
        for content in ("{", "[]", json.dumps({"sessionDir": 5}), json.dumps({"sessionDir": ""})):
            settings.write_text(content, encoding="utf-8")
            with self.subTest(content=content):
                self.assertFalse(any("sessionDir" in label for label in self._discover({}).local_roots))
        settings.write_bytes(b" " * (1024 * 1024 + 1))
        self.assertFalse(any("sessionDir" in label for label in self._discover({}).local_roots))

    def test_other_homes_do_not_use_this_process_environment(self) -> None:
        moved = self._session(self.base / "moved/2026-01-01_a.jsonl")
        previous = os.environ.get("PI_CODING_AGENT_SESSION_DIR")
        os.environ["PI_CODING_AGENT_SESSION_DIR"] = str(moved.parent)
        try:
            result = discover_local_session_inputs(self.home, tool="pi")
        finally:
            if previous is None:
                del os.environ["PI_CODING_AGENT_SESSION_DIR"]
            else:
                os.environ["PI_CODING_AGENT_SESSION_DIR"] = previous
        self.assertEqual(result.sources, [])
        self.assertEqual(set(result.local_roots), {"Pi"})

    def test_symlinked_relocated_root_and_files_are_skipped(self) -> None:
        real = self.base / "real"
        self._session(real / "2026-01-01_a.jsonl")
        link = self.base / "link"
        try:
            link.symlink_to(real, target_is_directory=True)
        except OSError as exc:
            self.skipTest(f"symlinks unavailable: {exc}")
        result = self._discover({"PI_CODING_AGENT_SESSION_DIR": str(link)})
        self.assertEqual(result.sources, [])
        self.assertEqual(result.local_roots["Pi (PI_CODING_AGENT_SESSION_DIR)"]["status"], "symlink_skipped")
        (real / "2026-01-02_b.jsonl").symlink_to(real / "2026-01-01_a.jsonl")
        result = self._discover({"PI_CODING_AGENT_SESSION_DIR": str(real)})
        self.assertEqual([source.path.name for source in result.sources], ["2026-01-01_a.jsonl"])


if __name__ == "__main__":
    unittest.main()
