/*
 * Blacklight Scout - shared AI path scout core
 */

#include "ai_path_scout_core.h"

static int bl_ascii_lower(int value) {
    if (value >= 'A' && value <= 'Z') {
        return value + ('a' - 'A');
    }
    return value;
}

static int bl_ascii_equal_n(const char *left, int left_len, const char *right) {
    int i = 0;
    if (!left || left_len < 0 || !right) {
        return 0;
    }
    while (i < left_len && right[i]) {
        if (bl_ascii_lower((unsigned char)left[i]) != bl_ascii_lower((unsigned char)right[i])) {
            return 0;
        }
        i++;
    }
    return i == left_len && right[i] == '\0';
}

static int bl_csv_contains_token(const char *csv, int csv_len, const char *value) {
    int start = 0;
    int end;
    if (!csv || csv_len <= 0 || !value) {
        return 1;
    }
    while (start < csv_len) {
        while (start < csv_len && (csv[start] == ',' || csv[start] == ' ' || csv[start] == '\t')) {
            start++;
        }
        end = start;
        while (end < csv_len && csv[end] != ',') {
            end++;
        }
        while (end > start && (csv[end - 1] == ' ' || csv[end - 1] == '\t')) {
            end--;
        }
        if (end > start && bl_ascii_equal_n(csv + start, end - start, value)) {
            return 1;
        }
        start = end + 1;
    }
    return 0;
}

static int bl_ascii_equals(const char *left, const char *right) {
    int len = 0;
    if (!left || !right) {
        return 0;
    }
    while (left[len]) {
        len++;
    }
    return bl_ascii_equal_n(left, len, right);
}

int bl_ascii_equals_ci(const char *left, const char *right) {
    int i = 0;
    if (!left || !right) {
        return 0;
    }
    while (left[i] && right[i]) {
        if (bl_ascii_lower((unsigned char)left[i]) != bl_ascii_lower((unsigned char)right[i])) {
            return 0;
        }
        i++;
    }
    return left[i] == '\0' && right[i] == '\0';
}

const bl_env_relative_target_t BL_DEVIN_SESSIONS_DIR_TARGETS[] = {
    { "sessions", "" },
    { "sessions", "sessions.db" },
    { "sessions", "sessions.db-wal" },
    { "sessions", "sessions.db-shm" },
};
const size_t BL_DEVIN_SESSIONS_DIR_TARGETS_COUNT =
    sizeof(BL_DEVIN_SESSIONS_DIR_TARGETS) / sizeof(BL_DEVIN_SESSIONS_DIR_TARGETS[0]);

const bl_env_relative_target_t BL_KIRO_HOME_TARGETS[] = {
    { "root", "" },
    { "config", "settings" },
    { "config", "settings/cli.json" },
    { "mcp", "settings/mcp.json" },
    { "config", "agents" },
    { "skills", "skills" },
    { "rules", "steering" },
    { "config", "hooks" },
    { "sessions", "sessions" },
    { "sessions", "sessions/cli" },
    { "history", "memories" },
};
const size_t BL_KIRO_HOME_TARGETS_COUNT =
    sizeof(BL_KIRO_HOME_TARGETS) / sizeof(BL_KIRO_HOME_TARGETS[0]);

const bl_env_relative_target_t BL_KIRO_SESSIONS_DIR_TARGETS[] = {
    { "sessions", "" },
    { "sessions", "cli" },
};
const size_t BL_KIRO_SESSIONS_DIR_TARGETS_COUNT =
    sizeof(BL_KIRO_SESSIONS_DIR_TARGETS) / sizeof(BL_KIRO_SESSIONS_DIR_TARGETS[0]);

/* Mirrors the ~/.pi/agent catalog rows under a PI_CODING_AGENT_DIR root. */
const bl_env_relative_target_t BL_PI_CODING_AGENT_DIR_TARGETS[] = {
    { "root", "" },
    { "config", "settings.json" },
    { "auth", "auth.json" },
    { "auth", "mcp-auth.json" },
    { "auth", "oauth.json" },
    { "config", "models.json" },
    { "config", "keybindings.json" },
    { "mcp", "mcp.json" },
    { "sessions", "sessions" },
    { "skills", "skills" },
    { "skills", "prompts" },
    { "extensions", "extensions" },
    { "plugins", "tools" },
    { "cache", "models-store.json" },
    { "cache", "bin" },
    { "logs", "mcp.log" },
    { "logs", "pi-debug.log" },
    { "logs", "crashes.json" },
    { "auth", "oauth.json.migrated" },
};
const size_t BL_PI_CODING_AGENT_DIR_TARGETS_COUNT =
    sizeof(BL_PI_CODING_AGENT_DIR_TARGETS) / sizeof(BL_PI_CODING_AGENT_DIR_TARGETS[0]);

/* PI_CODING_AGENT_SESSION_DIR holds session files directly, without per-cwd subfolders. */
const bl_env_relative_target_t BL_PI_CODING_AGENT_SESSION_DIR_TARGETS[] = {
    { "sessions", "" },
};
const size_t BL_PI_CODING_AGENT_SESSION_DIR_TARGETS_COUNT =
    sizeof(BL_PI_CODING_AGENT_SESSION_DIR_TARGETS) / sizeof(BL_PI_CODING_AGENT_SESSION_DIR_TARGETS[0]);

const char *const BL_DEVIN_DEFAULT_SESSION_ROOTS[] = {
    ".local/share/devin/cli",
    "AppData/Local/devin/cli",
};
const size_t BL_DEVIN_DEFAULT_SESSION_ROOTS_COUNT =
    sizeof(BL_DEVIN_DEFAULT_SESSION_ROOTS) / sizeof(BL_DEVIN_DEFAULT_SESSION_ROOTS[0]);

/* Pi env-root normalization (mirrors normalizePath in Pi 1.7.0 utils/paths.js:
 * Windows shell drive paths, then "~", then file:// URLs). No CRT calls so the
 * BOF can link it. Wide strings use Windows semantics; narrow use POSIX. */
typedef struct {
    void *buffer;
    size_t capacity;
    size_t length;
    int wide;
    int ok;
} bl_path_writer_t;

static unsigned int bl_path_unit(const void *text, int wide, size_t index) {
    if (wide) {
        return (unsigned int)((const wchar_t *)text)[index];
    }
    return (unsigned int)((const unsigned char *)text)[index];
}

static size_t bl_path_length(const void *text, int wide) {
    size_t length = 0;
    if (!text) {
        return 0;
    }
    while (bl_path_unit(text, wide, length) != 0) {
        length++;
    }
    return length;
}

static void bl_path_put_unit(bl_path_writer_t *writer, unsigned int unit) {
    if (!writer->ok || writer->length + 1 >= writer->capacity) {
        writer->ok = 0;
        return;
    }
    if (writer->wide) {
        ((wchar_t *)writer->buffer)[writer->length] = (wchar_t)unit;
    } else {
        ((char *)writer->buffer)[writer->length] = (char)unit;
    }
    writer->length++;
}

static void bl_path_put_code_point(bl_path_writer_t *writer, unsigned long cp) {
    if (writer->wide) {
        if (cp >= 0x10000UL) {
            cp -= 0x10000UL;
            bl_path_put_unit(writer, (unsigned int)(0xD800UL + (cp >> 10)));
            bl_path_put_unit(writer, (unsigned int)(0xDC00UL + (cp & 0x3FFUL)));
        } else {
            bl_path_put_unit(writer, (unsigned int)cp);
        }
        return;
    }
    if (cp < 0x80UL) {
        bl_path_put_unit(writer, (unsigned int)cp);
    } else if (cp < 0x800UL) {
        bl_path_put_unit(writer, (unsigned int)(0xC0UL | (cp >> 6)));
        bl_path_put_unit(writer, (unsigned int)(0x80UL | (cp & 0x3FUL)));
    } else if (cp < 0x10000UL) {
        bl_path_put_unit(writer, (unsigned int)(0xE0UL | (cp >> 12)));
        bl_path_put_unit(writer, (unsigned int)(0x80UL | ((cp >> 6) & 0x3FUL)));
        bl_path_put_unit(writer, (unsigned int)(0x80UL | (cp & 0x3FUL)));
    } else {
        bl_path_put_unit(writer, (unsigned int)(0xF0UL | (cp >> 18)));
        bl_path_put_unit(writer, (unsigned int)(0x80UL | ((cp >> 12) & 0x3FUL)));
        bl_path_put_unit(writer, (unsigned int)(0x80UL | ((cp >> 6) & 0x3FUL)));
        bl_path_put_unit(writer, (unsigned int)(0x80UL | (cp & 0x3FUL)));
    }
}

static int bl_hex_digit(unsigned int c) {
    if (c >= '0' && c <= '9') return (int)(c - '0');
    if (c >= 'a' && c <= 'f') return (int)(c - 'a' + 10);
    if (c >= 'A' && c <= 'F') return (int)(c - 'A' + 10);
    return -1;
}

static int bl_ascii_alpha(unsigned int c) {
    return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z');
}

static int bl_percent_byte(const void *text, int wide, size_t end, size_t index) {
    int hi;
    int lo;
    if (index + 2 >= end) {
        return -1;
    }
    if (bl_path_unit(text, wide, index) != '%') {
        return -1;
    }
    hi = bl_hex_digit(bl_path_unit(text, wide, index + 1));
    lo = bl_hex_digit(bl_path_unit(text, wide, index + 2));
    if (hi < 0 || lo < 0) {
        return -1;
    }
    return hi * 16 + lo;
}

/* One percent-encoded UTF-8 sequence, as decodeURIComponent accepts it. */
static long bl_percent_code_point(const void *text, int wide, size_t end, size_t *index) {
    int lead = bl_percent_byte(text, wide, end, *index);
    int need;
    int k;
    unsigned long cp;
    if (lead < 0) {
        return -1;
    }
    *index += 3;
    if (lead < 0x80) {
        return lead;
    } else if ((lead & 0xE0) == 0xC0) {
        cp = (unsigned long)(lead & 0x1F);
        need = 1;
    } else if ((lead & 0xF0) == 0xE0) {
        cp = (unsigned long)(lead & 0x0F);
        need = 2;
    } else if ((lead & 0xF8) == 0xF0) {
        cp = (unsigned long)(lead & 0x07);
        need = 3;
    } else {
        return -1;
    }
    for (k = 0; k < need; k++) {
        int next = bl_percent_byte(text, wide, end, *index);
        if (next < 0 || (next & 0xC0) != 0x80) {
            return -1;
        }
        cp = (cp << 6) | (unsigned long)(next & 0x3F);
        *index += 3;
    }
    if ((need == 1 && cp < 0x80UL) || (need == 2 && cp < 0x800UL) || (need == 3 && cp < 0x10000UL) ||
        cp > 0x10FFFFUL || (cp >= 0xD800UL && cp <= 0xDFFFUL)) {
        return -1;
    }
    return (long)cp;
}

/* fileURLToPath for the URL text after "file://". */
static int bl_file_url_to_path(const void *text, int wide, size_t start, size_t end, bl_path_writer_t *writer) {
    size_t host_end = start;
    size_t path_start;
    size_t i;
    int drive_in_host = 0;
    int has_host;
    size_t written_start;

    for (i = start; i < end; i++) {
        unsigned int unit = bl_path_unit(text, wide, i);
        if (unit == '?' || unit == '#') {
            end = i;
            break;
        }
    }
    while (host_end < end && bl_path_unit(text, wide, host_end) != '/') {
        host_end++;
    }
    if (host_end - start == 2 && bl_ascii_alpha(bl_path_unit(text, wide, start)) &&
        (bl_path_unit(text, wide, start + 1) == ':' || bl_path_unit(text, wide, start + 1) == '|')) {
        drive_in_host = 1;
    }
    has_host = !drive_in_host && host_end > start;
    if (has_host && host_end - start == 9) {
        static const char localhost[] = "localhost";
        int same = 1;
        for (i = 0; i < 9; i++) {
            unsigned int unit = bl_path_unit(text, wide, start + i);
            if (unit >= 'A' && unit <= 'Z') unit += 'a' - 'A';
            if (unit != (unsigned int)localhost[i]) {
                same = 0;
                break;
            }
        }
        if (same) {
            has_host = 0;
        }
    }
    if (has_host && !wide) {
        return 0;
    }
    path_start = drive_in_host ? start : host_end;
    if (has_host) {
        bl_path_put_unit(writer, '\\');
        bl_path_put_unit(writer, '\\');
        for (i = start; i < host_end; i++) {
            unsigned int unit = bl_path_unit(text, wide, i);
            bl_path_put_unit(writer, (unit >= 'A' && unit <= 'Z') ? unit + ('a' - 'A') : unit);
        }
    }
    written_start = writer->length;
    if (drive_in_host || path_start == end) {
        bl_path_put_unit(writer, wide ? '\\' : '/');
    }
    i = path_start;
    while (i < end) {
        unsigned int unit = bl_path_unit(text, wide, i);
        if (unit == '%') {
            long cp = bl_percent_code_point(text, wide, end, &i);
            if (cp <= 0 || cp == '/' || (wide && cp == '\\')) {
                return 0;
            }
            bl_path_put_code_point(writer, (unsigned long)cp);
            continue;
        }
        bl_path_put_unit(writer, (wide && unit == '/') ? '\\' : unit);
        i++;
    }
    if (!writer->ok) {
        return 0;
    }
    if (wide && !has_host) {
        wchar_t *out = (wchar_t *)writer->buffer;
        size_t n = writer->length - written_start;
        if (n < 3 || !bl_ascii_alpha((unsigned int)out[written_start + 1]) ||
            (out[written_start + 2] != L':' && out[written_start + 2] != L'|')) {
            return 0;
        }
        out[written_start + 2] = L':';
        for (i = written_start; i + 1 < writer->length; i++) {
            out[i] = out[i + 1];
        }
        writer->length--;
    }
    return 1;
}

static int bl_path_is_absolute(const void *path, int wide, size_t length) {
    unsigned int first;
    if (length == 0) {
        return 0;
    }
    first = bl_path_unit(path, wide, 0);
    if (!wide) {
        return first == '/';
    }
    if (first == '\\' || first == '/') {
        return 1;
    }
    return length >= 3 && bl_ascii_alpha(first) && bl_path_unit(path, wide, 1) == ':' &&
        (bl_path_unit(path, wide, 2) == '\\' || bl_path_unit(path, wide, 2) == '/');
}

static int bl_normalize_pi_env_root_impl(const void *value, const void *home, int wide, void *out, size_t out_capacity) {
    bl_path_writer_t writer;
    size_t length = bl_path_length(value, wide);
    size_t i;
    unsigned int sep = wide ? '\\' : '/';

    if (!out || out_capacity == 0) {
        return 0;
    }
    writer.buffer = out;
    writer.capacity = out_capacity;
    writer.length = 0;
    writer.wide = wide;
    writer.ok = 1;
    if (wide) {
        ((wchar_t *)out)[0] = L'\0';
    } else {
        ((char *)out)[0] = '\0';
    }
    if (length == 0) {
        return 0;
    }

    /* normalizeWindowsShellPath: /c/x, /mnt/c/x, /cygdrive/c/x -> C:\x */
    if (wide && bl_path_unit(value, wide, 0) == '/' && !(length > 1 && bl_path_unit(value, wide, 1) == '/')) {
        int has_backslash = 0;
        size_t pos = 1;
        for (i = 0; i < length; i++) {
            if (bl_path_unit(value, wide, i) == '\\') {
                has_backslash = 1;
                break;
            }
        }
        if (!has_backslash) {
            static const char *const prefixes[] = { "mnt/", "cygdrive/" };
            size_t p;
            for (p = 0; p < 2; p++) {
                size_t k = 0;
                while (prefixes[p][k]) {
                    unsigned int unit = pos + k < length ? bl_path_unit(value, wide, pos + k) : 0;
                    if (unit >= 'A' && unit <= 'Z') unit += 'a' - 'A';
                    if (unit != (unsigned int)prefixes[p][k]) break;
                    k++;
                }
                if (!prefixes[p][k]) {
                    pos += k;
                    break;
                }
            }
            if (pos < length && bl_ascii_alpha(bl_path_unit(value, wide, pos)) &&
                (pos + 1 == length || bl_path_unit(value, wide, pos + 1) == '/')) {
                unsigned int letter = bl_path_unit(value, wide, pos);
                if (letter >= 'a' && letter <= 'z') letter -= 'a' - 'A';
                bl_path_put_unit(&writer, letter);
                bl_path_put_unit(&writer, ':');
                bl_path_put_unit(&writer, '\\');
                for (i = pos + 2; i < length; i++) {
                    unsigned int unit = bl_path_unit(value, wide, i);
                    bl_path_put_unit(&writer, unit == '/' ? '\\' : unit);
                }
                goto finish;
            }
        }
    }

    /* Tilde: "~", "~/rest" (and "~\rest" on Windows) against the user's home. */
    if (bl_path_unit(value, wide, 0) == '~' &&
        (length == 1 || bl_path_unit(value, wide, 1) == '/' || (wide && bl_path_unit(value, wide, 1) == '\\'))) {
        size_t home_length = bl_path_length(home, wide);
        if (home_length == 0) {
            return 0;
        }
        for (i = 0; i < home_length; i++) {
            bl_path_put_unit(&writer, bl_path_unit(home, wide, i));
        }
        if (length > 2) {
            unsigned int last = bl_path_unit(home, wide, home_length - 1);
            if (last != '/' && last != '\\') {
                bl_path_put_unit(&writer, sep);
            }
            for (i = 2; i < length; i++) {
                unsigned int unit = bl_path_unit(value, wide, i);
                bl_path_put_unit(&writer, (wide && unit == '/') ? '\\' : unit);
            }
        }
        goto finish;
    }

    if (length >= 7) {
        static const char scheme[] = "file://";
        int match = 1;
        for (i = 0; i < 7; i++) {
            if (bl_path_unit(value, wide, i) != (unsigned int)scheme[i]) {
                match = 0;
                break;
            }
        }
        if (match) {
            if (!bl_file_url_to_path(value, wide, 7, length, &writer)) {
                return 0;
            }
            goto finish;
        }
    }

    for (i = 0; i < length; i++) {
        bl_path_put_unit(&writer, bl_path_unit(value, wide, i));
    }

finish:
    if (!writer.ok || !bl_path_is_absolute(out, wide, writer.length)) {
        if (wide) {
            ((wchar_t *)out)[0] = L'\0';
        } else {
            ((char *)out)[0] = '\0';
        }
        return 0;
    }
    if (wide) {
        ((wchar_t *)out)[writer.length] = L'\0';
    } else {
        ((char *)out)[writer.length] = '\0';
    }
    return 1;
}

int bl_normalize_pi_env_root(const char *value, const char *home, char *out, size_t out_size) {
    return bl_normalize_pi_env_root_impl(value, home ? home : "", 0, out, out_size);
}

int bl_normalize_pi_env_root_w(const wchar_t *value, const wchar_t *home, wchar_t *out, size_t out_chars) {
    return bl_normalize_pi_env_root_impl(value, home ? (const void *)home : (const void *)L"", 1, out, out_chars);
}

int bl_relocatable_env_summary(unsigned int flags, char *buffer, size_t buffer_size) {
    size_t used = 0;
    int first = 1;
    const char *names[6];
    unsigned int bits[6];
    int i;
    int count = 0;

    if (!buffer || buffer_size == 0) {
        return 0;
    }
    buffer[0] = '\0';
    names[0] = "DEVIN_SESSIONS_DIR";
    bits[0] = BL_RELOC_DEVIN_SESSIONS_DIR;
    names[1] = "DEVIN_SESSION_STORE=files";
    bits[1] = BL_RELOC_DEVIN_SESSION_STORE_FILES;
    names[2] = "KIRO_HOME";
    bits[2] = BL_RELOC_KIRO_HOME;
    names[3] = "KIRO_SESSIONS_DIR";
    bits[3] = BL_RELOC_KIRO_SESSIONS_DIR;
    names[4] = "PI_CODING_AGENT_DIR";
    bits[4] = BL_RELOC_PI_CODING_AGENT_DIR;
    names[5] = "PI_CODING_AGENT_SESSION_DIR";
    bits[5] = BL_RELOC_PI_CODING_AGENT_SESSION_DIR;

    for (i = 0; i < 6; i++) {
        size_t name_len;
        if ((flags & bits[i]) == 0) {
            continue;
        }
        name_len = 0;
        while (names[i][name_len]) {
            name_len++;
        }
        if (!first) {
            if (used + 2 >= buffer_size) {
                buffer[0] = '\0';
                return 0;
            }
            buffer[used++] = ',';
            buffer[used++] = ' ';
            buffer[used] = '\0';
        }
        if (used + name_len >= buffer_size) {
            buffer[0] = '\0';
            return 0;
        }
        {
            size_t j;
            for (j = 0; j < name_len; j++) {
                buffer[used + j] = names[i][j];
            }
            used += name_len;
            buffer[used] = '\0';
        }
        first = 0;
        count++;
    }
    return count > 0 ? 1 : 0;
}

int bl_loader_filter_tool(const char *value, int value_len, const char **canonical) {
    if (canonical) {
        *canonical = 0;
    }
    if (!value || value_len <= 0) {
        return 0;
    }
    if (bl_ascii_equal_n(value, value_len, "codex")) {
        if (canonical) {
            *canonical = "codex";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "claude") ||
        bl_ascii_equal_n(value, value_len, "claude_code") ||
        bl_ascii_equal_n(value, value_len, "claude-code")) {
        if (canonical) {
            *canonical = "claude_code";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "cursor")) {
        if (canonical) {
            *canonical = "cursor";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "grok") ||
        bl_ascii_equal_n(value, value_len, "grok-cli")) {
        if (canonical) {
            *canonical = "grok";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "devin") ||
        bl_ascii_equal_n(value, value_len, "devin-cli")) {
        if (canonical) {
            *canonical = "devin";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "strands") ||
        bl_ascii_equal_n(value, value_len, "strands-cli") ||
        bl_ascii_equal_n(value, value_len, "strands-agents")) {
        if (canonical) {
            *canonical = "strands";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "kiro") ||
        bl_ascii_equal_n(value, value_len, "kiro-cli")) {
        if (canonical) {
            *canonical = "kiro";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "opencode") ||
        bl_ascii_equal_n(value, value_len, "opencode-ai")) {
        if (canonical) {
            *canonical = "opencode";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "muse_code") ||
        bl_ascii_equal_n(value, value_len, "muse") ||
        bl_ascii_equal_n(value, value_len, "muse-code")) {
        if (canonical) {
            *canonical = "muse_code";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "pi") ||
        bl_ascii_equal_n(value, value_len, "pi-coding-agent") ||
        bl_ascii_equal_n(value, value_len, "pi-agent")) {
        if (canonical) {
            *canonical = "pi";
        }
        return 1;
    }
    if (bl_ascii_equal_n(value, value_len, "antigravity") ||
        bl_ascii_equal_n(value, value_len, "antigravity_cli") ||
        bl_ascii_equal_n(value, value_len, "antigravity-cli") ||
        bl_ascii_equal_n(value, value_len, "gemini-antigravity-cli")) {
        if (canonical) {
            *canonical = "antigravity_cli";
        }
        return 1;
    }
    return 0;
}

static int bl_tool_filter_matches(const char *csv, int csv_len, const char *tool) {
    if (!csv || csv_len <= 0 || !tool) {
        return 1;
    }
    if (bl_csv_contains_token(csv, csv_len, tool)) {
        return 1;
    }
    if (bl_ascii_equals(tool, "claude_code") &&
        (bl_csv_contains_token(csv, csv_len, "claude") ||
         bl_csv_contains_token(csv, csv_len, "claude-code"))) {
        return 1;
    }
    if (bl_ascii_equals(tool, "antigravity_cli") &&
        (bl_csv_contains_token(csv, csv_len, "antigravity") ||
         bl_csv_contains_token(csv, csv_len, "antigravity-cli") ||
         bl_csv_contains_token(csv, csv_len, "gemini-antigravity-cli"))) {
        return 1;
    }
    if (bl_ascii_equals(tool, "grok") &&
        bl_csv_contains_token(csv, csv_len, "grok-cli")) {
        return 1;
    }
    if (bl_ascii_equals(tool, "devin") &&
        bl_csv_contains_token(csv, csv_len, "devin-cli")) {
        return 1;
    }
    if (bl_ascii_equals(tool, "strands") &&
        (bl_csv_contains_token(csv, csv_len, "strands-cli") ||
         bl_csv_contains_token(csv, csv_len, "strands-agents"))) {
        return 1;
    }
    if (bl_ascii_equals(tool, "kiro") &&
        bl_csv_contains_token(csv, csv_len, "kiro-cli")) {
        return 1;
    }
    if (bl_ascii_equals(tool, "opencode") &&
        bl_csv_contains_token(csv, csv_len, "opencode-ai")) {
        return 1;
    }
    if (bl_ascii_equals(tool, "muse_code") &&
        (bl_csv_contains_token(csv, csv_len, "muse") ||
         bl_csv_contains_token(csv, csv_len, "muse-code"))) {
        return 1;
    }
    if (bl_ascii_equals(tool, "pi") &&
        (bl_csv_contains_token(csv, csv_len, "pi-coding-agent") ||
         bl_csv_contains_token(csv, csv_len, "pi-agent"))) {
        return 1;
    }
    return 0;
}

int bl_target_allowed(const char *tool, const bl_scan_filters_t *filters) {
    if (!filters) {
        return 1;
    }
    if (!bl_tool_filter_matches(filters->tools, filters->tools_len, tool)) {
        return 0;
    }
    if (filters->exclude_tools_len > 0 &&
        bl_tool_filter_matches(filters->exclude_tools, filters->exclude_tools_len, tool)) {
        return 0;
    }
    return 1;
}

const char *bl_parser_hint_for_family(const char *family) {
    if (!family) {
        return "unknown";
    }
    if (bl_ascii_equals(family, "auth") || bl_ascii_equals(family, "credential_metadata")) {
        return "credential-session-metadata";
    }
    if (bl_ascii_equals(family, "sessions") || bl_ascii_equals(family, "history") ||
        bl_ascii_equals(family, "transcripts")) {
        return "session-detail";
    }
    if (bl_ascii_equals(family, "config") || bl_ascii_equals(family, "mcp") || bl_ascii_equals(family, "mcp_config") ||
        bl_ascii_equals(family, "project_config") || bl_ascii_equals(family, "project_mcp_config") ||
        bl_ascii_equals(family, "rules") || bl_ascii_equals(family, "sandbox") ||
        bl_ascii_equals(family, "permissions") || bl_ascii_equals(family, "plugins") ||
        bl_ascii_equals(family, "extensions") || bl_ascii_equals(family, "skills")) {
        return "config-rules";
    }
    if (bl_ascii_equals(family, "state") || bl_ascii_equals(family, "telemetry")) {
        return "sqlite-metadata";
    }
    if (bl_ascii_equals(family, "workspace")) {
        return "inventory-only";
    }
    return "unknown";
}

int bl_triage_priority_tier(const char *family, int secret_like_path) {
    if (bl_ascii_equals(family, "auth") || bl_ascii_equals(family, "credential_metadata") ||
        secret_like_path) {
        return 1;
    }
    if (bl_ascii_equals(family, "config") || bl_ascii_equals(family, "mcp") || bl_ascii_equals(family, "mcp_config") ||
        bl_ascii_equals(family, "project_config") || bl_ascii_equals(family, "project_mcp_config") ||
        bl_ascii_equals(family, "rules") || bl_ascii_equals(family, "sandbox") ||
        bl_ascii_equals(family, "permissions") || bl_ascii_equals(family, "plugins") ||
        bl_ascii_equals(family, "extensions") || bl_ascii_equals(family, "skills")) {
        return 2;
    }
    if (bl_ascii_equals(family, "sessions") || bl_ascii_equals(family, "history") ||
        bl_ascii_equals(family, "transcripts")) {
        return 3;
    }
    if (bl_ascii_equals(family, "workspace") || bl_ascii_equals(family, "state") ||
        bl_ascii_equals(family, "telemetry") || bl_ascii_equals(family, "plans") ||
        bl_ascii_equals(family, "worktrees") || bl_ascii_equals(family, "snapshots")) {
        return 4;
    }
    return 5;
}

const char *bl_triage_parser_hint(const char *family, int sqlite_path) {
    if (sqlite_path || bl_ascii_equals(family, "state") || bl_ascii_equals(family, "telemetry")) {
        return "sqlite-metadata";
    }
    return bl_parser_hint_for_family(family);
}

void bl_scan_static_targets(
    const bl_path_target_t *targets,
    size_t target_count,
    bl_scan_results_t *results,
    const bl_scan_filters_t *filters,
    int (*expand_path)(const void *pattern, void *expanded, size_t expanded_size),
    int (*report_path_if_exists)(
        const char *tool,
        const char *family,
        const void *path,
        bl_scan_results_t *results,
        const bl_scan_filters_t *filters,
        bl_emit_fn emit
    ),
    bl_emit_fn emit
) {
    size_t i;
    unsigned char expanded[BL_MAX_PATH_LEN * sizeof(unsigned short)];

    if (!targets || !results || !expand_path || !report_path_if_exists || !emit) {
        return;
    }

    for (i = 0; i < target_count; i++) {
        if (!expand_path(targets[i].pattern, expanded, BL_MAX_PATH_LEN)) {
            continue;
        }
        report_path_if_exists(targets[i].tool, targets[i].family, expanded, results, filters, emit);
    }
}
