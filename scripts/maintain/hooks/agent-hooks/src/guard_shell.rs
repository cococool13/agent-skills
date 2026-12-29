use crate::secret::{
    home_dir, normalize_lexical, protected_path, realpath_like_python, search_leaks, secret_name,
    SearchPattern, SCOPE_REASON,
};
use fancy_regex::Regex as FancyRegex;
use regex::Regex;
use serde_json::{json, Map, Value};
use std::collections::HashSet;
use std::env;
use std::fs;
use std::io::{self, Read};
use std::path::Path;
use std::sync::LazyLock;

const R_SECRET: &str = "This would show a secret file. Without values you can check that it exists (ls, test -f), count lines (grep -c), \
     or list names (jq keys, or grep -oE '^[A-Z0-9_]+=' FILE).";
const R_ENV: &str = "Do not print environment values, Keychain items or tokens. For names only: env | grep -oE '^[A-Z0-9_]+='. \
     For one variable: [ -n \"$NAME\" ] && echo set.";
const R_NESTED: &str = "This command is nested too deeply to check for secrets. Split it up.";
const R_TRUNCATED: &str = "Tool input was truncated, so the guard cannot see the whole call.";

const TMP_MARK: &str = "/private/tmp/__tmpdir__";

const SHELLS: &[&str] = &["sh", "bash", "zsh", "dash", "ksh", "fish"];
const RUNNERS: &[&str] = &["sh", "bash", "zsh", "dash", "ksh", "fish", "eval", "source", ".", "parallel", "read"];
const PATTERN_TOOLS: &[&str] = &["grep", "egrep", "fgrep", "rg", "ag", "ack", "sed", "awk", "gawk", "jq", "yq"];
const PATTERN_VALUE_FLAGS: &[&str] = &[
    "-A", "-B", "-C", "-m", "-g", "--glob", "--iglob", "-t", "--type", "-T", "--type-not",
    "--max-count", "--arg", "--argjson", "-d", "--include", "--exclude", "--exclude-dir",
    "-M", "--max-columns", "--context", "--before-context", "--after-context",
];
const PREFIX: &[&str] = &[
    "sudo", "doas", "command", "builtin", "exec", "time", "nohup", "nice", "caffeinate", "stdbuf",
    "timeout", "gtimeout", "unbuffer", "if", "then", "else", "elif", "do", "while", "until", "!",
    "{", "}",
];
const OPS: &[&str] = &[
    "&&", "||", ";;", "|&", "&>>", "&>", ">>", "<<<", "<<", ">&", "<&", ">|",
    ";", "&", "|", "(", ")", ">", "<", "\n",
];
const FILE_COMMANDS: &[&str] = &[
    "cat", "head", "tail", "less", "more", "sed", "awk", "grep", "rg", "jq", "base64", "xxd", "strings", "od",
    "cp", "mv", "scp", "rsync", "tee", "source", "bat", "openssl", "diff", "cmp", "dd", "gpg", "curl", "open",
];
const REDIRS: &[&str] = &["&>>", "&>", ">>", "<<<", "<<", ">&", "<&", ">|", ">", "<"];
const FILE_TOOLS: &[&str] = &[
    "apply_patch", "Edit", "Write", "MultiEdit", "write", "search_replace", "StrReplace",
    "Delete", "edit_file", "write_file", "replace_file_content", "multi_replace_file_content",
    "write_to_file",
];
const PATH_KEYS: &[&str] = &[
    "file_path", "filePath", "path", "file", "target_file", "Path", "TargetFile", "AbsolutePath",
];
const TOKEN_EDGE: &str = " \t\r\n'\"`()=,;<>|&";
const TOKEN_META: &str = "{}*?[]$\\%!^~";
const RG_VALUE_FLAGS: &str = "ABCEefgjmMrtTd";

static HOME: LazyLock<String> = LazyLock::new(home_dir);

static SECRET_RE: LazyLock<FancyRegex> = LazyLock::new(|| {
    let not_example = r"(?!\.(example|sample|template)(?![\w.-]))";
    let pat = format!(
        r#"(?i)((?<![\w$.\\-])\.env{ne}(\.[\w-]+)*(?![\w(\[])|(?<=[\w-])(?<!process)(?<!\.meta)\.env{ne}(\.[\w-]+)*(?=$|[\s'"`;|&)>:,])|mcp_credentials|(?<![\w-])(?<!exclude=)(credentials|auth)\.json|\.netrc\b|\.npmrc\b|\.dev\.vars{ne}(?![\w])|hosts\.yml\b|AuthKey_|\.claude\.json|\.grok/config\.toml|\.cursor/mcp\.json|\.config/claude-auth/|\.config/secrets/|/home/box/agent-data/|\.zsh(rc|env|profile)\b|\.config/zsh/env\.zsh|[\w~*/-]\.(pem|p8|p12|pfx)(?=$|[\s'"`;|&)>:,])|[\w~*/-]\.key(?=$|[\s'"`|&>:])|id_rsa|id_ed25519|\.appstoreconnect/)"#,
        ne = not_example
    );
    FancyRegex::new(&pat).unwrap()
});

static PUBLIC_TOKEN: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?i)(\.pub$|(^|[-_./])pub(lic)?[-_.]?key\.pem$|(^|/)(cacert|ca-bundle|ca-certificates)\.pem$)").unwrap()
});
static HEREDOC: LazyLock<FancyRegex> = LazyLock::new(|| {
    FancyRegex::new(r"(?<!<)<<-?(?!<)\s*(['\x22]?)([A-Za-z_][\w-]*)\1").unwrap()
});
static GIT_COMMIT: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\bgit\b.*\bcommit\b").unwrap());
/// `e.key`, `$0.key`, `this.env.NAME`: a property in code, not a file called `e.key`.
static PROPERTY: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^[\w$.?!\[\]]+$").unwrap());
static PROPERTY_MATCH: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"(?i)^\w?\.(key|env(\.\w+)*)$").unwrap());
/// `^[A-Z0-9_]+=`: with `grep -o`, prints variable names and never a value.
static NAMES_PATTERN: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^\^[A-Z0-9_]*(\[(A-Z|0-9|_)+\][+*]?)*=$").unwrap());
static LIVE_KEY: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"(?i)\bsk_live_[0-9A-Za-z]").unwrap());
static SHELL_FED: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"\b(sh|bash|zsh|dash|ksh|ssh|eval|source|xargs)\b").unwrap()
});
static FILE_WRITE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\b(cat|tee)\b").unwrap());

const SECRET_HINTS: &[&str] = &[
    ".env",
    "mcp_credentials",
    "credentials.json",
    "auth.json",
    ".netrc",
    ".npmrc",
    ".dev.vars",
    "hosts.yml",
    "authkey_",
    ".claude.json",
    ".grok/config.toml",
    ".cursor/mcp.json",
    ".config/claude-auth/",
    ".config/secrets/",
    "/home/box/agent-data/",
    ".zshrc",
    ".zshenv",
    ".zprofile",
    ".config/zsh/env.zsh",
    ".pem",
    ".p8",
    ".p12",
    ".pfx",
    ".key",
    "id_rsa",
    "id_ed25519",
    ".appstoreconnect/",
];

fn has_secret_hint(text: &str) -> bool {
    if text.is_empty() {
        return false;
    }
    let lower = text.to_ascii_lowercase();
    SECRET_HINTS.iter().any(|h| lower.contains(h))
}

static VAR_ASSIGN: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^[A-Za-z_]\w*=").unwrap());
static VAR_NAME_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^\$\{?([A-Za-z_]\w*)\}?$").unwrap());
static PATCH_PATH: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?m)^\*\*\* (?:Add File|Update File|Delete File|Move to): *(.+?) *$").unwrap()
});
static JS_COMMAND: LazyLock<FancyRegex> = LazyLock::new(|| {
    FancyRegex::new(r"(?s)(?:\b(?:execSync|execFileSync|spawnSync|exec|execFile|spawn)\s*\(\s*|\bcmd\s*:\s*)([\x22'`])((?:\\.|(?!\1)[^\\])*)\1").unwrap()
});

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
enum Decision {
    Allow = 0,
    Deny = 1,
}

impl Decision {
    fn as_str(self) -> &'static str {
        match self {
            Decision::Allow => "allow",
            Decision::Deny => "deny",
        }
    }
}

struct Verdict {
    decision: Decision,
    reason: &'static str,
}

impl Verdict {
    fn new() -> Self {
        Self {
            decision: Decision::Allow,
            reason: "",
        }
    }
    fn add(&mut self, d: Decision, reason: &'static str) {
        if d > self.decision {
            self.decision = d;
            self.reason = reason;
        }
    }
    fn merge(&mut self, other: Verdict) {
        self.add(other.decision, other.reason);
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum TokKind {
    Word,
    Op,
}

struct Segment {
    argv: Vec<String>,
    redirs: Vec<(String, String)>,
    pipe: usize,
}

fn split_heredocs(cmd: &str) -> (String, String) {
    let lines: Vec<&str> = cmd.split('\n').collect();
    let mut shell: Vec<&str> = Vec::new();
    let mut code: Vec<&str> = Vec::new();
    let mut i = 0;
    while i < lines.len() {
        let line = lines[i];
        shell.push(line);
        i += 1;
        if !line.contains("<<") {
            continue;
        }
        let m = match HEREDOC.captures(line) {
            Ok(Some(c)) => c,
            _ => continue,
        };
        let full = m.get(0).unwrap();
        let tag = m.get(2).unwrap().as_str();
        let strip_tabs = line[full.start()..].starts_with("<<-");
        let mut body: Vec<&str> = Vec::new();
        while i < lines.len() {
            let candidate = if strip_tabs {
                lines[i].trim_start_matches('\t')
            } else {
                lines[i]
            };
            if candidate == tag {
                break;
            }
            body.push(lines[i]);
            i += 1;
        }
        if i < lines.len() {
            shell.push(lines[i]);
            i += 1;
        }
        let head = line[..full.start()]
            .rsplit('|')
            .next()
            .unwrap_or("")
            .rsplit("&&")
            .next()
            .unwrap_or("")
            .rsplit(';')
            .next()
            .unwrap_or("");
        let tail = &line[full.end()..];
        if SHELL_FED.is_match(tail) || (SHELL_FED.is_match(head) && !FILE_WRITE.is_match(head)) {
            shell.extend(body);
        } else if FILE_WRITE.is_match(head) || GIT_COMMIT.is_match(head) {
            continue; // text for a file or a commit message
        } else {
            code.extend(body);
        }
    }
    (shell.join("\n"), code.join("\n"))
}

fn extract_subst(text: &str) -> (String, Vec<String>) {
    let bytes = text.as_bytes();
    let n = bytes.len();
    let mut out = String::with_capacity(n);
    let mut inner = Vec::new();
    let mut i = 0;
    let mut sq = false;
    let mut dq = false;

    while i < n {
        let b = bytes[i];
        if sq {
            sq = b != b'\'';
            let ch = text[i..].chars().next().unwrap();
            out.push(ch);
            i += ch.len_utf8();
            continue;
        }
        if b == b'\\' && i + 1 < n {
            let next_ch = text[i + 1..].chars().next().unwrap();
            out.push('\\');
            out.push(next_ch);
            i += 1 + next_ch.len_utf8();
            continue;
        }
        if b == b'\'' && !dq {
            sq = true;
            out.push('\'');
            i += 1;
            continue;
        }
        if b == b'"' {
            dq = !dq;
            out.push('"');
            i += 1;
            continue;
        }
        if b == b'`' {
            let j = text[i + 1..].find('`').map(|p| i + 1 + p).unwrap_or(n);
            inner.push(text[i + 1..j].to_string());
            out.push_str("$SUBST");
            i = (j + 1).min(n);
            continue;
        }
        if i + 1 < n && bytes[i + 1] == b'(' && (b == b'$' || b == b'<' || b == b'>') {
            let mut depth = 1i32;
            let mut j = i + 2;
            while j < n && depth > 0 {
                if bytes[j] == b'(' {
                    depth += 1;
                } else if bytes[j] == b')' {
                    depth -= 1;
                }
                j += 1;
            }
            let slice = if depth == 0 {
                &text[i + 2..j - 1]
            } else {
                &text[i + 2..]
            };
            inner.push(slice.to_string());
            out.push_str("$SUBST");
            i = j;
            continue;
        }
        let ch = text[i..].chars().next().unwrap();
        out.push(ch);
        i += ch.len_utf8();
    }
    (out, inner)
}

fn lex(text: &str) -> Vec<(TokKind, String)> {
    let bytes = text.as_bytes();
    let n = bytes.len();
    let mut toks = Vec::new();
    let mut buf: Option<String> = None;
    let mut i = 0;

    while i < n {
        let b = bytes[i];
        if b == b' ' || b == b'\t' || b == b'\r' {
            if let Some(w) = buf.take() {
                toks.push((TokKind::Word, w));
            }
            i += 1;
            continue;
        }
        if b == b'#' && buf.is_none() {
            let j = text[i..].find('\n').map(|p| i + p).unwrap_or(n);
            i = j;
            continue;
        }
        if b == b'\\' {
            if i + 1 < n {
                if bytes[i + 1] != b'\n' {
                    let ch = text[i + 1..].chars().next().unwrap();
                    buf.get_or_insert_with(String::new).push(ch);
                    i += 1 + ch.len_utf8();
                } else {
                    i += 2;
                }
            } else {
                i += 1;
            }
            continue;
        }
        if b == b'\'' || (b == b'$' && i + 1 < n && bytes[i + 1] == b'\'') {
            let start = i + if b == b'$' { 2 } else { 1 };
            let j = text[start..].find('\'').map(|p| start + p).unwrap_or(n);
            buf.get_or_insert_with(String::new).push_str(&text[start..j]);
            i = (j + 1).min(n);
            continue;
        }
        if b == b'"' {
            let mut j = i + 1;
            let s = buf.get_or_insert_with(String::new);
            while j < n && bytes[j] != b'"' {
                if bytes[j] == b'\\'
                    && j + 1 < n
                    && matches!(bytes[j + 1], b'"' | b'\\' | b'$' | b'`' | b'\n')
                {
                    s.push(bytes[j + 1] as char);
                    j += 2;
                    continue;
                }
                let ch = text[j..].chars().next().unwrap();
                s.push(ch);
                j += ch.len_utf8();
            }
            i = (j + 1).min(n);
            continue;
        }
        let rest = &text[i..];
        if let Some(&op) = OPS.iter().find(|&&o| rest.starts_with(o)) {
            if REDIRS.contains(&op) {
                if let Some(ref w) = buf {
                    if !w.is_empty() && w.bytes().all(|c| c.is_ascii_digit()) {
                        buf = None;
                    }
                }
            }
            if let Some(w) = buf.take() {
                toks.push((TokKind::Word, w));
            }
            toks.push((TokKind::Op, op.to_string()));
            i += op.len();
            continue;
        }
        let ch = text[i..].chars().next().unwrap();
        buf.get_or_insert_with(String::new).push(ch);
        i += ch.len_utf8();
    }
    if let Some(w) = buf.take() {
        toks.push((TokKind::Word, w));
    }
    toks
}

fn segments(toks: Vec<(TokKind, String)>) -> Vec<Segment> {
    let mut segs = Vec::new();
    let mut pipe = 0usize;
    let mut pending: Option<String> = None;
    let mut cur = Segment {
        argv: Vec::new(),
        redirs: Vec::new(),
        pipe: 0,
    };

    for (kind, v) in toks {
        if kind == TokKind::Word {
            if let Some(op) = pending.take() {
                cur.redirs.push((op, v));
            } else {
                cur.argv.push(v);
            }
            continue;
        }
        if REDIRS.contains(&v.as_str()) {
            pending = Some(v);
            continue;
        }
        if !cur.argv.is_empty() || !cur.redirs.is_empty() {
            segs.push(cur);
        }
        if v != "|" && v != "|&" {
            pipe += 1;
        }
        cur = Segment {
            argv: Vec::new(),
            redirs: Vec::new(),
            pipe,
        };
    }
    if !cur.argv.is_empty() || !cur.redirs.is_empty() {
        segs.push(cur);
    }
    segs
}

fn cmd_name(token: &str) -> String {
    let trimmed = token.trim_end_matches('/');
    let b = Path::new(trimmed)
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or(token);
    let b = if b.starts_with('$') {
        if let Some(caps) = VAR_NAME_RE.captures(b) {
            caps.get(1).unwrap().as_str().to_string()
        } else {
            b.to_string()
        }
    } else {
        b.to_string()
    };
    let b = if !b.starts_with('@') {
        b.split_once('@').map(|(l, _)| l.to_string()).unwrap_or(b)
    } else {
        b
    };
    b.to_lowercase()
}

fn normalize(argv: &[String]) -> (Vec<String>, bool) {
    let mut a: Vec<String> = argv.to_vec();
    let mut xargs = false;
    while !a.is_empty() {
        let t = a[0].clone();
        let b = cmd_name(&t);
        if VAR_ASSIGN.is_match(&t) {
            a.remove(0);
            continue;
        }
        if PREFIX.contains(&b.as_str()) {
            a.remove(0);
            while !a.is_empty() && a[0].starts_with('-') && a[0] != "-" {
                let f = a.remove(0);
                if !a.is_empty()
                    && (((b == "sudo" || b == "doas")
                        && matches!(f.as_str(), "-u" | "-g" | "-C" | "-h" | "-p" | "-U" | "-r" | "-t"))
                        || (b == "nice" && f == "-n")
                        || ((b == "timeout" || b == "gtimeout")
                            && matches!(f.as_str(), "-s" | "-k" | "--signal" | "--kill-after")))
                {
                    a.remove(0);
                }
            }
            if (b == "timeout" || b == "gtimeout") && !a.is_empty() {
                a.remove(0);
            }
            continue;
        }
        if b == "env" && a.len() > 1 {
            a.remove(0);
            while !a.is_empty() && (a[0].starts_with('-') || VAR_ASSIGN.is_match(&a[0])) {
                let f = a.remove(0);
                if matches!(f.as_str(), "-u" | "-C" | "-S" | "-P") && !a.is_empty() {
                    a.remove(0);
                }
            }
            if a.is_empty() {
                a.push(t); // no command left: env prints everything
                break;
            }
            continue;
        }
        if b == "xargs" {
            xargs = true;
            a.remove(0);
            while !a.is_empty() && a[0].starts_with('-') {
                let f = a.remove(0);
                if matches!(
                    f.as_str(),
                    "-I" | "-J" | "-n" | "-P" | "-L" | "-s" | "-d" | "-E" | "-a" | "-R" | "-S"
                ) && !a.is_empty()
                {
                    a.remove(0);
                }
            }
            continue;
        }
        if matches!(b.as_str(), "npx" | "bunx" | "pnpx")
            || (matches!(b.as_str(), "pnpm" | "yarn" | "npm" | "bun")
                && a.len() > 1
                && matches!(a[1].as_str(), "dlx" | "exec" | "x"))
        {
            let drop_n = if matches!(b.as_str(), "npx" | "bunx" | "pnpx") {
                1
            } else {
                2
            };
            a.drain(0..drop_n);
            while !a.is_empty() && a[0].starts_with('-') {
                let f = a.remove(0);
                if matches!(f.as_str(), "-p" | "--package" | "-c" | "--call") && !a.is_empty() {
                    a.remove(0);
                }
            }
            continue;
        }
        break;
    }
    (a, xargs)
}

// ---------- paths ----------

fn expand_path(t: &str, cwd: Option<&str>) -> Option<String> {
    let mut s = if t == "~" || t.starts_with("~/") {
        format!("{}{}", *HOME, &t[1..])
    } else if t.starts_with('~') {
        return Some("/".to_string());
    } else {
        t.to_string()
    };
    s = s.replace("${HOME}", &HOME).replace("$HOME", &HOME);
    s = s.replace("${TMPDIR}", TMP_MARK).replace("$TMPDIR", TMP_MARK);
    if let Some(c) = cwd {
        if !c.is_empty() {
            s = s.replace("${PWD}", c).replace("$PWD", c);
        }
    }
    if s.contains('$') || s.contains('`') {
        return None;
    }
    if !s.starts_with('/') {
        let Some(c) = cwd.filter(|c| !c.is_empty()) else {
            return Some(s);
        };
        s = format!("{}/{}", c.trim_end_matches('/'), s);
    }
    let norm = normalize_lexical(Path::new(&s));
    let norm_s = norm.to_string_lossy();
    Some(format!("/{}", norm_s.trim_start_matches('/')))
}

// ---------- secrets ----------

fn scan_tokens(name: &str, args: &[String]) -> Vec<String> {
    if PATTERN_TOOLS.contains(&name) {
        let (mut out, mut pattern_given, mut positional, mut i) =
            (Vec::new(), false, Vec::new(), 0usize);
        while i < args.len() {
            let a = &args[i];
            if a == "--" {
                positional.extend_from_slice(&args[i + 1..]);
                break;
            }
            if a.starts_with('-') && a != "-" {
                if matches!(a.as_str(), "-e" | "--regexp" | "--expression") {
                    pattern_given = true;
                    i += 2;
                    continue;
                }
                if matches!(a.as_str(), "-f" | "--file") && i + 1 < args.len() {
                    pattern_given = true;
                    out.push(args[i + 1].clone());
                    i += 2;
                    continue;
                }
                if matches!(a.as_str(), "--rawfile" | "--slurpfile") && i + 2 < args.len() {
                    out.push(args[i + 2].clone());
                    i += 3;
                    continue;
                }
                if a.starts_with("--file=")
                    || a.starts_with("--rawfile=")
                    || a.starts_with("--slurpfile=")
                {
                    if let Some((_, val)) = a.split_once('=') {
                        out.push(val.to_string());
                    }
                } else if a.starts_with("--regexp=") || a.starts_with("--expression=") {
                    pattern_given = true;
                } else if matches!(name, "grep" | "egrep" | "fgrep" | "rg" | "sed")
                    && !a.starts_with("--")
                    && split_flag(name, a).1.strip_prefix('e').is_some_and(|value| !value.is_empty())
                {
                    pattern_given = true; // `-ePATTERN`
                } else if a == "-i" && name == "sed" && i + 1 < args.len() && args[i + 1].is_empty()
                {
                    i += 1;
                } else if PATTERN_VALUE_FLAGS.contains(&a.as_str()) {
                    i += 1;
                }
                i += 1;
                continue;
            }
            positional.push(a.clone());
            i += 1;
        }
        if pattern_given {
            out.extend(positional);
        } else if positional.len() > 1 {
            out.extend(positional.into_iter().skip(1));
        }
        return out;
    }
    if name == "git" {
        let (mut out, mut skip) = (Vec::new(), false);
        for a in args {
            if skip {
                skip = false;
            } else if a == "-m" || a == "--message" {
                skip = true;
            } else if !a.starts_with("--message=") {
                out.push(a.clone());
            }
        }
        return out;
    }
    args.iter()
        .filter(|a| !a.starts_with("--exclude") && !a.starts_with("--ignore"))
        .cloned()
        .collect()
}

fn mentions_secret(text: &str) -> bool {
    finds_secret(text, false)
}

/// Program text, where `event.key` and `this.env` are properties.
fn code_mentions_secret(text: &str) -> bool {
    finds_secret(text, true)
}

/// A file name in code is a string, so a quote follows it. Inside a longer string it can also
/// follow a command or a flag, as in `"openssl rsa -in server.key -text"`.
fn is_property(text: &str, found: &str, start: usize, end: usize) -> bool {
    if !PROPERTY_MATCH.is_match(found) || !PROPERTY.is_match(&text[start..end]) {
        return false;
    }
    if text[end..].starts_with(['\'', '"', '`']) {
        return false;
    }
    let line = text[..start].rsplit('\n').next().unwrap_or("");
    // `a.key < b.key` compares; `cmd < b.key` reads a file.
    if line.trim_end().strip_suffix('<').is_some_and(|l| l.trim_end().ends_with(found.trim_start_matches(|c| c != '.'))) {
        return true;
    }
    if !line.ends_with([' ', '\t']) {
        return !line.ends_with('<');
    }
    let word = line.trim_end().rsplit([' ', '\t', '\'', '"', '`', '(', ';', '|', '&']).next().unwrap_or("");
    let flag = word.len() > 1 && word.starts_with('-') && !word.starts_with("->");
    !flag && word != "<" && !FILE_COMMANDS.contains(&word)
}

fn finds_secret(text: &str, code: bool) -> bool {
    if !has_secret_hint(text) {
        return false;
    }
    let bytes = text.as_bytes();
    let mut pos = 0;
    while pos <= text.len() {
        let m = match SECRET_RE.find_from_pos(text, pos) {
            Ok(Some(m)) => m,
            _ => break,
        };
        let mut start = m.start();
        let mut end = m.end();
        while start > 0 && !TOKEN_EDGE.contains(bytes[start - 1] as char) {
            start -= 1;
        }
        while end < bytes.len() && !TOKEN_EDGE.contains(bytes[end] as char) {
            end += 1;
        }
        let token = &text[start..end];
        let check_meta = token.strip_prefix("~/").unwrap_or(token);
        let plain = !check_meta.chars().any(|c| TOKEN_META.contains(c));
        if plain && PUBLIC_TOKEN.is_match(token) && !token.to_lowercase().contains("priv") {
            pos = m.end().max(pos + 1);
            continue;
        }
        if code && is_property(text, m.as_str(), start, end) {
            pos = m.end().max(pos + 1);
            continue;
        }
        return true;
    }
    false
}

/// `python3 -c CODE`, `node -e CODE`: the position of the program text.
fn code_arg(name: &str, args: &[String]) -> Option<usize> {
    let flags: &[&str] = match name {
        _ if name.starts_with("python") => &["-c"],
        "node" | "bun" | "deno" => &["-e", "-p", "-pe", "--eval", "--print"],
        "perl" | "ruby" | "swift" => &["-e"],
        _ => return None,
    };
    args.iter().position(|a| flags.contains(&a.as_str())).map(|i| i + 1).filter(|&i| i < args.len())
}

/// `grep -oE '^[A-Z0-9_]+='` prints names only.
fn lists_names(args: &[String]) -> bool {
    let mut only = false;
    let mut pattern = None;
    for a in args {
        if a == "--only-matching" {
            only = true;
        } else if a.starts_with('-') {
            if a.starts_with("--") || a.len() < 2 || !a[1..].chars().all(|c| "oEhHns".contains(c)) {
                return false;
            }
            only |= a.contains('o');
        } else if pattern.is_none() {
            pattern = Some(a);
        }
    }
    only && pattern.is_some_and(|p| NAMES_PATTERN.is_match(p))
}

/// `grep -c`, `-l`, `-q`: no line is printed. In `-ecret` the letters after `e` are the pattern.
fn prints_no_lines(name: &str, flag: &str) -> bool {
    if matches!(flag, "--count" | "--files-with-matches" | "--files-without-match" | "--quiet") {
        return true;
    }
    let quiet = if name == "rg" { "clq" } else { "clLq" };
    flag.starts_with('-') && !flag.starts_with("--") && split_flag(name, flag).0.contains(|c| quiet.contains(c))
}

/// `-necret` is `-n` and `-e cret`: the plain letters, then the one that takes a value and the value.
fn split_flag<'a>(name: &str, flag: &'a str) -> (&'a str, &'a str) {
    let takes_value = match name {
        "rg" => "ABCEMTdefgjmrt",
        "sed" => "efil",
        _ => "ABCDdefm",
    };
    let letters = &flag[1..];
    letters.split_at(letters.find(|c| takes_value.contains(c)).unwrap_or(letters.len()))
}

/// The next command in the pipe keeps only names or a count, so no value is printed.
fn names_filter(next: Option<&(Vec<String>, bool)>) -> bool {
    let Some((argv, false)) = next else { return false };
    let Some(name) = argv.first().map(|a| cmd_name(a)) else { return false };
    if !matches!(name.as_str(), "grep" | "egrep") {
        return false;
    }
    let args = &argv[1..];
    lists_names(args) || args.iter().any(|a| prints_no_lines(&name, a))
}

fn sensitive_file(token: &str, cwd: Option<&str>) -> bool {
    let Some(path) = expand_path(token, cwd) else {
        return false;
    };
    let cwd_str = cwd.unwrap_or("");
    let real = realpath_like_python(Path::new(&path))
        .to_string_lossy()
        .into_owned();
    protected_path(&path, cwd_str) || secret_name(&path) || secret_name(&real)
}

fn inspector(name: &str, args: &[String], cwd: Option<&str>) -> bool {
    let flags: Vec<&String> = args.iter().filter(|a| a.starts_with('-') && a.as_str() != "-").collect();
    let pos: Vec<&String> = args.iter().filter(|a| !a.starts_with('-') || a.as_str() == "-").collect();

    if matches!(
        name,
        "ls" | "test" | "[" | "[[" | "stat" | "shasum" | "sha256sum" | "md5" | "chmod" | "echo" | "printf" | "touch"
    ) {
        return true;
    }
    if name == "find" {
        return !args
            .iter()
            .any(|a| matches!(a.as_str(), "-exec" | "-execdir" | "-ok" | "-okdir" | "-fprint" | "-fls"));
    }
    if name == "wc" {
        return !flags.is_empty() && flags.iter().all(|f| f.as_str() == "-c");
    }
    if name == "jq" {
        return !pos.is_empty() && matches!(pos[0].as_str(), "keys" | "keys[]" | "keys_unsorted");
    }
    if name == "openssl" {
        return pos.first().is_some_and(|s| s.as_str() == "x509"); // prints certificates, never a private key
    }
    if matches!(name, "grep" | "egrep") && lists_names(args) {
        return true;
    }
    if matches!(name, "grep" | "egrep" | "fgrep" | "rg") {
        return flags.iter().any(|f| prints_no_lines(name, f));
    }
    if name == "cp" || name == "mv" {
        let keeps = name == "mv"
            || flags
                .iter()
                .any(|f| !f.starts_with("--") && f[1..].contains('p'));
        if keeps
            && pos.len() >= 2
            && pos.iter().all(|p| {
                mentions_secret(p) && (secret_name(p) || sensitive_file(p, cwd))
            })
        {
            return true;
        }
        if name == "cp"
            && pos.len() == 2
            && cwd.is_some()
            && !mentions_secret(pos[0])
            && !sensitive_file(pos[0], cwd)
            && !pos[0].chars().chain(pos[1].chars()).any(|c| TOKEN_META.contains(c))
        {
            if let Some(target) = expand_path(pos[1], cwd) {
                return target.starts_with('/') && fs::symlink_metadata(&target).is_err();
            }
        }
        return false;
    }
    if name == "git" {
        let sub = pos.first().map(|s| s.as_str()).unwrap_or("");
        return matches!(sub, "check-ignore" | "ls-files" | "status")
            || (sub == "rm" && args.iter().any(|a| a == "--cached"));
    }
    false
}

fn search_options(name: &str, args: &[String], whole_cmd: &str) -> (bool, bool, Vec<String>) {
    let mut follow = false;
    let mut unrestricted =
        whole_cmd.contains("RIPGREP_CONFIG_PATH") || env::var_os("RIPGREP_CONFIG_PATH").is_some();
    let mut globs = Vec::new();
    let mut i = 0;
    while i < args.len() {
        let a = &args[i];
        let following = args.get(i + 1).map(|s| s.as_str()).unwrap_or("");
        if a.starts_with("--") {
            let (flag, eq_val) = match a.split_once('=') {
                Some((f, v)) => (f, Some(v)),
                None => (a.as_str(), None),
            };
            if matches!(flag, "--glob" | "--iglob" | "--include" | "--exclude" | "--exclude-dir") {
                let val = match eq_val {
                    Some(v) => v,
                    None => {
                        i += 1;
                        following
                    }
                };
                let prefix = if flag.starts_with("--exclude") { "!" } else { "" };
                globs.push(format!("{}{}", prefix, val));
            } else {
                follow |= matches!(flag, "--follow" | "--dereference-recursive");
                unrestricted |= flag.starts_with("--no-ignore")
                    || matches!(flag, "--unrestricted" | "--pre" | "--pre-glob" | "--ignore-file");
            }
        } else if a.starts_with('-') && a.len() > 1 {
            let cluster = &a[1..];
            for (k, ch) in cluster.char_indices() {
                if name != "rg" {
                    follow |= matches!(ch, 'R' | 'S') || (name == "ag" && ch == 'f');
                    continue;
                }
                if RG_VALUE_FLAGS.contains(ch) {
                    let rest = &cluster[k + ch.len_utf8()..];
                    let val = if rest.is_empty() {
                        i += 1;
                        following
                    } else {
                        rest
                    };
                    if ch == 'g' {
                        globs.push(val.to_string());
                    }
                    break;
                }
                unrestricted |= ch == 'u';
                follow |= ch == 'L';
            }
        }
        i += 1;
    }
    (name == "rg" && !unrestricted, follow, globs)
}

/// The text a recursive search looks for. Anything unclear matches everything.
fn search_pattern(name: &str, args: &[String]) -> SearchPattern {
    let (mut patterns, mut positional) = (Vec::new(), Vec::new());
    let (mut fixed, mut extended) = (name == "fgrep", !matches!(name, "grep" | "fgrep"));
    let mut i = 0;
    while i < args.len() {
        let a = args[i].as_str();
        let next = args.get(i + 1);
        if a == "--" {
            positional.extend(args[i + 1..].iter().cloned());
            break;
        }
        if let Some(long) = a.strip_prefix("--") {
            match long.split_once('=').unwrap_or((long, "")) {
                ("invert-match" | "file" | "passthru" | "passthrough" | "pre" | "replace", _) => {
                    return SearchPattern::everything()
                }
                ("regexp", value) if !value.is_empty() => patterns.push(value.to_string()),
                ("regexp", _) => {
                    patterns.extend(next.cloned());
                    i += 1;
                }
                ("fixed-strings", _) => fixed = true,
                ("extended-regexp" | "perl-regexp" | "pcre2", _) => extended = true,
                _ if PATTERN_VALUE_FLAGS.contains(&a) => i += 1,
                _ => {}
            }
        } else if a.starts_with('-') && a.len() > 1 {
            for (k, ch) in a.char_indices().skip(1) {
                let rest = &a[k + ch.len_utf8()..];
                match ch {
                    'v' | 'f' => return SearchPattern::everything(),
                    'r' if name == "rg" => return SearchPattern::everything(),
                    'F' => fixed = true,
                    'E' | 'P' if name != "rg" => extended = true,
                    'e' => {
                        if rest.is_empty() {
                            patterns.extend(next.cloned());
                            i += 1;
                        } else {
                            patterns.push(rest.to_string());
                        }
                        break;
                    }
                    _ if "ABCmgtTdMjD".contains(ch) || (name == "rg" && ch == 'E') => {
                        if rest.is_empty() {
                            i += 1;
                        }
                        break;
                    }
                    _ => {}
                }
            }
        } else {
            positional.push(a.to_string());
        }
        i += 1;
    }
    if patterns.is_empty() {
        patterns.extend(positional.into_iter().next());
    }
    SearchPattern::new(&patterns, fixed, extended)
}

// Only reuse successful walks within one parsed command. Never persist a verdict.
type SafeScopes = HashSet<(String, String, bool, bool, Vec<String>, String)>;

/// A named-file search whose text is not in the file prints nothing. Same rule as for folders.
fn finds_nothing(name: &str, args: &[String], token: &str, cwd: Option<&str>) -> bool {
    matches!(name, "grep" | "egrep" | "fgrep" | "rg")
        && cwd.is_some()
        && expand_path(token, cwd)
            .is_some_and(|p| search_pattern(name, args).misses(Path::new(&p)))
}

fn path_read_verdict(
    name: &str, args: &[String], cwd: Option<&str>, whole_cmd: &str, safe: &mut SafeScopes,
) -> &'static str {
    const READERS: &[&str] = &[
        "cat", "head", "tail", "less", "more", "sed", "awk", "gawk", "jq", "yq",
        "grep", "egrep", "fgrep", "rg", "ag", "ack", "base64", "xxd", "strings",
        "od", "hexdump", "diff", "cmp",
    ];
    if !READERS.contains(&name)
        || inspector(name, args, cwd)
        || (name == "rg" && args.iter().any(|a| a == "--files"))
    {
        return "";
    }
    let paths: Vec<String> = scan_tokens(name, args)
        .into_iter()
        .filter(|p| !p.starts_with('-'))
        .collect();
    for token in &paths {
        if sensitive_file(token, cwd) && !finds_nothing(name, args, token, cwd) {
            return R_SECRET;
        }
    }
    let recursive = matches!(name, "rg" | "ag" | "ack")
        || (matches!(name, "grep" | "egrep" | "fgrep")
            && args.iter().any(|a| {
                matches!(a.as_str(), "--recursive" | "--dereference-recursive")
                    || (a.starts_with('-')
                        && !a.starts_with("--")
                        && a[1..].chars().any(|c| c == 'r' || c == 'R'))
            }));
    if recursive {
        let (respect_ignore, follow, globs) = search_options(name, args, whole_cmd);
        let pattern = search_pattern(name, args);
        let mut scopes = if paths.is_empty() {
            vec![".".to_string()]
        } else {
            paths
        };
        let all_exist = scopes.iter().all(|t| {
            expand_path(t, cwd)
                .map(|p| p.starts_with('/') && fs::symlink_metadata(&p).is_ok())
                .unwrap_or(false)
        });
        if !all_exist {
            scopes.push(".".to_string());
        }
        let cwd_eff = cwd.filter(|c| !c.is_empty()).map(|s| s.to_string()).unwrap_or_else(|| {
            env::current_dir()
                .map(|p| p.to_string_lossy().into_owned())
                .unwrap_or_default()
        });
        for token in &scopes {
            let Some(path) = expand_path(token, cwd) else {
                continue; // an unset variable; the shell decides what it means
            };
            let key = (path, cwd_eff.clone(), respect_ignore, follow, globs.clone(), pattern.key());
            if safe.contains(&key) {
                continue;
            }
            if search_leaks(&key.0, &cwd_eff, respect_ignore, follow, &globs, &pattern) {
                return SCOPE_REASON;
            }
            safe.insert(key);
        }
    }
    ""
}

fn secret_verdict(
    argv0: &str,
    name: &str,
    args: &[String],
    redirs: &[(String, String)],
    in_subst: bool,
    pipe_has_runner: bool,
    safe: &mut SafeScopes,
    cwd: Option<&str>,
    whole_cmd: &str,
) -> &'static str {
    for (op, target) in redirs {
        if op != "<<"
            && op != ">>"
            && op != "&>>"
            && (mentions_secret(target) || sensitive_file(target, cwd))
        {
            return R_SECRET;
        }
    }
    let reason = path_read_verdict(name, args, cwd, whole_cmd, safe);
    if !reason.is_empty() {
        return reason;
    }
    let program = code_arg(name, args).map(|i| args[i].as_str());
    if program.is_some_and(code_mentions_secret) {
        return R_SECRET;
    }
    let tokens = scan_tokens(name, args);
    if !(mentions_secret(argv0)
        || tokens
            .iter()
            .any(|t| Some(t.as_str()) != program && mentions_secret(t) && !finds_nothing(name, args, t, cwd)))
    {
        return "";
    }
    if in_subst || pipe_has_runner || !inspector(name, args, cwd) {
        R_SECRET
    } else {
        ""
    }
}

/// Commands that print the environment, Keychain items or tokens.
fn prints_secret(name: &str, args: &[String]) -> bool {
    let words: Vec<&str> = args.iter().map(|a| a.as_str()).filter(|a| !a.starts_with('-')).collect();
    let short = |set: &str| {
        args.iter().any(|a| a.starts_with('-') && !a.starts_with("--") && a[1..].contains(|c| set.contains(c)))
    };
    let pair = |x: &str, ys: &[&str]| words.windows(2).any(|w| w[0] == x && ys.contains(&w[1]));
    match name {
        "printenv" => true,
        "env" | "export" => words.is_empty(),
        "declare" | "typeset" => words.is_empty() && short("px"),
        "set" => args.is_empty(),
        "launchctl" => words.first() == Some(&"getenv"),
        "security" => match words.first() {
            Some(&"find-certificate") => short("p"),
            Some(w) => matches!(
                *w,
                "find-generic-password" | "find-internet-password" | "export" | "dump-keychain" | "dump-trust-settings"
            ),
            None => false,
        },
        "gh" => {
            pair("auth", &["token"])
                || (pair("auth", &["status"]) && (short("t") || args.iter().any(|a| a.starts_with("--show-token"))))
        }
        "git" => pair("credential", &["fill", "get"]) || pair("credential-osxkeychain", &["get"]),
        "git-credential-osxkeychain" => words.first() == Some(&"get"),
        _ => false,
    }
}

fn nested_cmds(name: &str, args: &[String]) -> Vec<String> {
    if SHELLS.contains(&name) {
        for (i, a) in args.iter().enumerate() {
            if a.starts_with('-') && !a.starts_with("--") && a.contains('c') && i + 1 < args.len() {
                return vec![args[i + 1].clone()];
            }
        }
        return Vec::new();
    }
    if name == "eval" {
        return vec![args.join(" ")];
    }
    if name == "watch" {
        let joined: Vec<&str> = args
            .iter()
            .filter(|a| !a.starts_with('-'))
            .map(|s| s.as_str())
            .collect();
        return vec![joined.join(" ")];
    }
    if name == "ssh" {
        let pos: Vec<&str> = args
            .iter()
            .filter(|a| !a.starts_with('-'))
            .map(|s| s.as_str())
            .collect();
        return if pos.len() > 1 {
            vec![pos[1..].join(" ")]
        } else {
            Vec::new()
        };
    }
    if name == "tmux"
        && matches!(
            args.first().map(|s| s.as_str()),
            Some("send-keys") | Some("send")
        )
    {
        let joined: Vec<&str> = args[1..]
            .iter()
            .filter(|a| !a.starts_with('-'))
            .map(|s| s.as_str())
            .collect();
        return vec![joined.join(" ")];
    }
    Vec::new()
}

fn apply_cd(args: &[String], cwd: Option<&str>) -> Option<String> {
    let pos: Vec<&String> = args
        .iter()
        .filter(|a| !matches!(a.as_str(), "-P" | "-L" | "--"))
        .collect();
    if pos.is_empty() {
        return Some(HOME.clone());
    }
    if pos[0] == "-" {
        return None;
    }
    expand_path(pos[0], cwd).filter(|p| p.starts_with('/'))
}

fn analyze(text: &str, cwd: Option<&str>, depth: usize, in_subst: bool, whole_cmd: &str) -> Verdict {
    let mut v = Verdict::new();
    if depth > 6 {
        v.add(Decision::Deny, R_NESTED);
        return v;
    }
    let (cleaned, inner) = extract_subst(text);
    for sub in &inner {
        v.merge(analyze(sub, cwd, depth + 1, true, whole_cmd));
    }
    let segs = segments(lex(&cleaned));
    let norm: Vec<(Vec<String>, bool)> = segs.iter().map(|s| normalize(&s.argv)).collect();
    let mut safe = SafeScopes::new();
    // Count once per pipeline, excluding the current segment when consulting it.
    let is_runner = |(argv, xargs): &(Vec<String>, bool)| {
        *xargs || argv.first().is_some_and(|a| RUNNERS.contains(&cmd_name(a).as_str()))
    };
    let runner_flags: Vec<_> = norm.iter().map(is_runner).collect();
    let mut runners = vec![0usize; segs.last().map_or(0, |s| s.pipe + 1)];
    for (seg, &flag) in segs.iter().zip(&runner_flags) {
        runners[seg.pipe] += usize::from(flag);
    }
    let mut cur_cwd: Option<String> = cwd.map(|s| s.to_string());

    for (idx, seg) in segs.iter().enumerate() {
        let argv = &norm[idx].0;
        if argv.is_empty() {
            if seg.redirs.iter().any(|(op, t)| {
                op != "<<" && op != ">>" && op != "&>>" && mentions_secret(t)
            }) {
                v.add(Decision::Deny, R_SECRET);
            }
            continue;
        }
        let argv0 = &argv[0];
        let name = cmd_name(argv0);
        let args = &argv[1..];
        if matches!(name.as_str(), "cd" | "pushd" | "chdir") {
            if !in_subst {
                cur_cwd = apply_cd(args, cur_cwd.as_deref());
            }
            continue;
        }
        let runner = runners[seg.pipe] > usize::from(runner_flags[idx]);
        let sec_reason = secret_verdict(
            argv0,
            &name,
            args,
            &seg.redirs,
            in_subst,
            runner,
            &mut safe,
            cur_cwd.as_deref(),
            whole_cmd,
        );
        if !sec_reason.is_empty() {
            v.add(Decision::Deny, sec_reason);
        }
        let next = norm.get(idx + 1).filter(|_| segs[idx + 1].pipe == seg.pipe);
        let whole_env = name == "env" || (name == "printenv" && args.is_empty());
        if prints_secret(&name, args) && !(whole_env && names_filter(next)) {
            v.add(Decision::Deny, R_ENV);
        }
        for nested in nested_cmds(&name, args) {
            v.merge(analyze(&nested, cur_cwd.as_deref(), depth + 1, in_subst, whole_cmd));
        }
    }
    v
}

fn decide(cmd: &str, cwd: &str) -> (Decision, &'static str) {
    let cwd_opt = if cwd.is_empty() { None } else { Some(cwd) };
    if !cmd.contains(['$', '`', '\n', '\r']) {
        let toks = lex(cmd);
        if let Some((TokKind::Word, first)) = toks.first() {
            if (first == "echo" || first == "printf")
                && toks.iter().all(|(k, _)| *k == TokKind::Word)
            {
                return (Decision::Allow, "");
            }
        }
    }
    let (shell, code) = split_heredocs(cmd);
    if code_mentions_secret(&code) {
        return (Decision::Deny, R_SECRET);
    }
    if LIVE_KEY.is_match(cmd) {
        return (Decision::Deny, R_ENV);
    }
    let v = analyze(&shell, cwd_opt, 0, false, cmd);
    (v.decision, v.reason)
}

fn decide_patch(patch: &str) -> (Decision, &'static str) {
    for caps in PATCH_PATH.captures_iter(patch) {
        if let Some(m) = caps.get(1) {
            if mentions_secret(m.as_str()) {
                return (Decision::Deny, R_SECRET);
            }
        }
    }
    (Decision::Allow, "")
}

fn unescape_js(s: &str) -> String {
    let mut out = String::with_capacity(s.len());
    let mut chars = s.chars();
    while let Some(c) = chars.next() {
        if c == '\\' {
            match chars.next() {
                Some('n') => out.push('\n'),
                Some('r') => out.push('\r'),
                Some('t') => out.push('\t'),
                Some('\\') => out.push('\\'),
                Some('\'') => out.push('\''),
                Some('"') => out.push('"'),
                Some(other) => {
                    out.push('\\');
                    out.push(other);
                }
                None => out.push('\\'),
            }
        } else {
            out.push(c);
        }
    }
    out
}

fn decide_code(code: &str, cwd: &str) -> (Decision, &'static str) {
    if code_mentions_secret(code) {
        return (Decision::Deny, R_SECRET);
    }
    let mut v = Verdict::new();
    let mut pos = 0;
    while pos <= code.len() {
        let caps = match JS_COMMAND.captures_from_pos(code, pos) {
            Ok(Some(c)) => c,
            _ => break,
        };
        let full = caps.get(0).unwrap();
        if let Some(cmd_m) = caps.get(2) {
            let unesc = unescape_js(cmd_m.as_str());
            let (d, r) = decide(&unesc, cwd);
            v.add(d, r);
        }
        pos = full.end().max(pos + 1);
    }
    (v.decision, v.reason)
}

fn extract_command(data: &Map<String, Value>) -> String {
    if let Some(tc) = data.get("toolCall").and_then(|v| v.as_object()) {
        if let Some(args) = tc.get("args").and_then(|v| v.as_object()) {
            if let Some(s) = args
                .get("CommandLine")
                .or_else(|| args.get("command"))
                .and_then(|v| v.as_str())
            {
                return s.to_string();
            }
        }
        return String::new();
    }
    if let Some(s) = data.get("command").and_then(|v| v.as_str()) {
        if !s.is_empty() {
            return s.to_string();
        }
    }
    if let Some(ti) = data
        .get("toolInput")
        .or_else(|| data.get("tool_input"))
        .and_then(|v| v.as_object())
    {
        if let Some(s) = ti.get("command").and_then(|v| v.as_str()) {
            return s.to_string();
        }
    }
    String::new()
}

fn joined_paths(data: &Map<String, Value>, ti: &Map<String, Value>) -> String {
    let mut parts = Vec::new();
    for &key in PATH_KEYS {
        for src in [ti, data] {
            if let Some(v) = src.get(key) {
                if let Some(s) = v.as_str() {
                    if !s.is_empty() {
                        parts.push(s.to_string());
                    }
                }
            }
        }
    }
    parts.join(" ")
}

fn route(data: &Map<String, Value>) -> (Decision, &'static str) {
    if data.get("toolInputTruncated") == Some(&Value::Bool(true))
        || data.get("tool_input_truncated") == Some(&Value::Bool(true))
    {
        return (Decision::Deny, R_TRUNCATED);
    }
    let empty = Map::new();
    let (tool, ti): (&str, &Map<String, Value>) =
        if let Some(tc) = data.get("toolCall").and_then(|v| v.as_object()) {
            let t = tc.get("name").and_then(|v| v.as_str()).unwrap_or("");
            let a = tc.get("args").and_then(|v| v.as_object()).unwrap_or(&empty);
            (t, a)
        } else {
            let t = data
                .get("tool_name")
                .or_else(|| data.get("toolName"))
                .and_then(|v| v.as_str())
                .unwrap_or("");
            let a = data
                .get("toolInput")
                .or_else(|| data.get("tool_input"))
                .and_then(|v| v.as_object())
                .unwrap_or(&empty);
            (t, a)
        };

    let cwd = data.get("cwd").and_then(|v| v.as_str()).unwrap_or("");
    if FILE_TOOLS.contains(&tool) {
        let text = ti
            .get("command")
            .or_else(|| ti.get("patch"))
            .or_else(|| ti.get("input"))
            .or_else(|| data.get("input"))
            .map(|v| match v {
                Value::String(s) => s.clone(),
                Value::Array(arr) => arr
                    .iter()
                    .map(|x| x.as_str().unwrap_or_default())
                    .collect::<Vec<_>>()
                    .join("\n"),
                _ => String::new(),
            })
            .unwrap_or_default();
        let paths = joined_paths(data, ti);
        if !paths.trim().is_empty() && mentions_secret(&paths) {
            return (Decision::Deny, R_SECRET);
        }
        return decide_patch(&text);
    }
    let cmd = extract_command(data);
    if matches!(tool, "js" | "node_repl" | "js_repl") || (ti.contains_key("code") && cmd.is_empty()) {
        let code = ti.get("code").and_then(|v| v.as_str()).unwrap_or("");
        return decide_code(code, cwd);
    }
    decide(&cmd, cwd)
}

pub fn run(_args: &[String]) -> i32 {
    let mut raw = String::new();
    if io::stdin().read_to_string(&mut raw).is_err() {
        eprintln!("guard-shell: blocked, hook error: IOError");
        return 2;
    }
    let parsed: Value = match serde_json::from_str(&raw) {
        Ok(v) => v,
        Err(_) => {
            eprintln!("guard-shell: blocked, hook error: JSONDecodeError");
            return 2;
        }
    };
    let data = match parsed.as_object() {
        Some(m) => m,
        None => {
            eprintln!("guard-shell: blocked, hook error: ValueError");
            return 2;
        }
    };

    let (decision, reason) = route(data);

    // Antigravity contract
    if data.get("toolCall").and_then(|v| v.as_object()).is_some()
        && data.get("hookEventName").and_then(|v| v.as_str()) == Some("PreToolUse")
    {
        let out = if decision != Decision::Allow {
            json!({"decision": decision.as_str(), "reason": reason})
        } else {
            json!({"decision": decision.as_str()})
        };
        println!("{}", out);
        return 0;
    }

    // Claude / Codex / Grok contract
    if data.get("hook_event_name").and_then(|v| v.as_str()) == Some("PreToolUse")
        || data.get("hookEventName").and_then(|v| v.as_str()) == Some("PreToolUse")
    {
        if decision == Decision::Allow {
            return 0;
        }
        let out = json!({
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": decision.as_str(),
                "permissionDecisionReason": reason,
            }
        });
        println!("{}", out);
        return 0;
    }

    // Cursor contract
    let out = if decision != Decision::Allow {
        json!({
            "permission": decision.as_str(),
            "user_message": reason,
            "agent_message": reason,
        })
    } else {
        json!({"permission": decision.as_str()})
    };
    println!("{}", out);
    0
}
