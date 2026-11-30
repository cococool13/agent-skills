use crate::secret::{
    home_dir, normalize_lexical, protected_path, realpath_like_python, secret_name,
    unsafe_search_scope, SCOPE_REASON,
};
use fancy_regex::Regex as FancyRegex;
use regex::Regex;
use serde_json::{json, Map, Value};
use sha2::{Digest, Sha256};
use std::collections::HashSet;
use std::env;
use std::fs::{self, OpenOptions};
use std::io::{self, Read};
use std::os::unix::fs::OpenOptionsExt;
use std::path::{Path, PathBuf};
use std::process::{self, Command};
use std::sync::LazyLock;
use std::time::{SystemTime, UNIX_EPOCH};

#[cfg(target_os = "macos")]
const O_NOFOLLOW: i32 = 0x0100;
#[cfg(not(target_os = "macos"))]
const O_NOFOLLOW: i32 = 0x20000;

const R_SECRET: &str = "Do not read secret/credential files. Check key names in code or docs instead.";
const R_ENV: &str = "Do not print environment values, Keychain items, tokens, or use live Stripe.";
const R_FORCE: &str = "Force-push is blocked. On a branch other than main, --force-with-lease can be approved by Cohen; otherwise push a new branch.";
const R_PUSH_MAIN: &str = "Direct push to main/master is blocked. Work on a branch and use ship.";
const R_HOOKS: &str = "Disabling or changing git hooks (LEFTHOOK/LEFTHOOK_EXCLUDE, lefthook uninstall, core.hooksPath) is blocked. Fix the failure instead.";
const R_RM: &str = "Recursive delete is allowed only inside the working directory, ~/Projects/<repo> build dirs, or temp dirs.";
const R_RM_ASK: &str = "Recursive delete with an unresolved target. Wait for Cohen's approval.";
const R_ASK: &str = "Deploy, release, publish, submit, merge, remote write, or destructive git. State the exact target and wait for Cohen's approval.";
const R_TRUNCATED: &str = "Tool input was truncated, so the guard cannot see the whole call.";

const TEMP_ROOTS: &[&str] = &["/tmp/", "/private/tmp/", "/var/folders/", "/private/var/folders/"];
const TMP_MARK: &str = "/private/tmp/__tmpdir__";

const UNSAFE_CWD_ROOTS: &[&str] = &[
    "Library", "Documents", "Desktop", "Downloads", "Pictures", "Movies", "Music", "Projects",
    ".ssh", ".gnupg", ".aws",
];

const BUILD_DIRS: &[&str] = &[
    "node_modules", "dist", "build", ".build", "out", ".next", ".nuxt", ".svelte-kit", ".astro",
    ".turbo", ".cache", "coverage", "target", ".wrangler", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "DerivedData", ".swiftpm", ".expo",
];

const SHELLS: &[&str] = &["sh", "bash", "zsh", "dash", "ksh", "fish"];
const INTERPRETERS: &[&str] = &[
    "sh", "bash", "zsh", "dash", "ksh", "fish", "node", "python", "python3", "ruby", "perl",
    "bun", "deno", "tsx", "ts-node", "php",
];
const RUNNERS: &[&str] = &["sh", "bash", "zsh", "dash", "ksh", "fish", "eval", "source", ".", "parallel", "read"];
const PATTERN_TOOLS: &[&str] = &["grep", "egrep", "fgrep", "rg", "ag", "ack", "sed", "awk", "gawk", "jq", "yq"];
const TEXT_ONLY: &[&str] = &[
    "grep", "egrep", "fgrep", "rg", "ag", "ack", "sed", "awk", "gawk", "jq", "yq",
    "git", "gh", "echo", "printf", "ls", "cat", "open", "head", "tail", "wc", "sort", "uniq", "cut", "less",
];
const PARKED_HOSTS: &[&str] = &["vercel", "netlify", "netlify-cli", "vc", "ntl"];
const NAME_ONLY: &[&str] = &["which", "mkdir", "rm", "rmdir", "mv", "cp", "touch", "cd"];
const PACKAGE_EDITS: &[&str] = &[
    "install", "i", "add", "uninstall", "remove", "rm", "un", "ls", "list", "why", "view",
    "info", "outdated", "update", "up",
];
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
const SIMPLE_READERS: &[&str] = &[
    "cat", "head", "tail", "less", "ls", "wc", "diff", "jq", "sed", "grep", "rg",
    "code", "open", "touch", "mkdir", "git", "sort", "uniq",
];
const GIT_DIR_FLAGS: &[&str] = &[
    "-C", "-c", "--git-dir", "--work-tree", "--exec-path", "--namespace", "--config-env",
];
const OPS: &[&str] = &[
    "&&", "||", ";;", "|&", "&>>", "&>", ">>", "<<<", "<<", ">&", "<&", ">|",
    ";", "&", "|", "(", ")", ">", "<", "\n",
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
const WRANGLER_BOOL: &[&str] = &[
    "--remote", "--local", "--dry-run", "--minify", "--json", "--yes", "-y", "--preview", "--latest",
];
const GIT_ENV_STRIP: &[&str] = &[
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
];

const TOKEN_EDGE: &str = " \t\r\n'\"`()=,;<>|&";
const TOKEN_META: &str = "{}*?[]$\\%!^~";
const RG_VALUE_FLAGS: &str = "ABCEefgjmMrtTd";
const CURL_VALUE: &str = "ouHAebcxrmwKECDUYyztQP";

static HOME: LazyLock<String> = LazyLock::new(home_dir);
static PROJECTS: LazyLock<String> = LazyLock::new(|| format!("{}/Projects", *HOME));
static SCRATCH_ROOT: LazyLock<String> = LazyLock::new(|| {
    format!("{}/Library/Application Support/Claude/scratch-workspaces/", *HOME)
});

static SECRET_RE: LazyLock<FancyRegex> = LazyLock::new(|| {
    let not_example = r"(?!\.(example|sample|template)(?![\w.-]))";
    let pat = format!(
        r#"(?i)((?<![\w$.\\-])\.env{ne}(\.[\w-]+)*(?![\w(\[])|(?<=[\w-])(?<!process)(?<!\.meta)\.env{ne}(\.[\w-]+)*(?=$|[\s'"`;|&)>:,])|mcp_credentials|(?<![\w-])(?<!exclude=)(credentials|auth)\.json|\.netrc\b|\.npmrc\b|\.dev\.vars{ne}(?![\w])|hosts\.yml\b|AuthKey_|\.claude\.json|\.claude/settings\.json|\.grok/config\.toml|\.codex/config\.toml|\.cursor/mcp\.json|settings\.json\.bak|\.config/claude-auth/|\.config/secrets/|/home/box/agent-data/|\.zsh(rc|env|profile)\b|\.config/zsh/env\.zsh|[\w~*/-]\.(pem|p8|p12|pfx)(?=$|[\s'"`;|&)>:,])|[\w~*/-]\.key(?=$|[\s'"`|&>:])|id_rsa|id_ed25519|\.appstoreconnect/)"#,
        ne = not_example
    );
    FancyRegex::new(&pat).unwrap()
});

static PUBLIC_TOKEN: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?i)(\.pub$|(^|[-_./])pub(lic)?[-_.]?key\.pem$|(^|/)(cacert|ca-bundle|ca-certificates)\.pem$)").unwrap()
});
static PROJECT_SETTINGS: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"(?i)\.claude/settings\.json$").unwrap());
static HEREDOC: LazyLock<FancyRegex> = LazyLock::new(|| {
    FancyRegex::new(r"(?<!<)<<-?(?!<)\s*(['\x22]?)([A-Za-z_][\w-]*)\1").unwrap()
});
static SHELL_FED: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"\b(sh|bash|zsh|dash|ksh|ssh|eval|source|xargs)\b").unwrap()
});
static FILE_WRITE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\b(cat|tee)\b").unwrap());
static LEFTHOOK_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\bLEFTHOOK(_EXCLUDE)?=").unwrap());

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
    ".claude/settings.json",
    ".grok/config.toml",
    ".codex/config.toml",
    ".cursor/mcp.json",
    "settings.json.bak",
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

fn matches_secret_command(shell: &str) -> bool {
    let lower = shell.to_ascii_lowercase();
    const CMD: &str = r"(?:^|[;&|(\n]|\$\(|`|\s-c\s+['\x22]|\beval\s+['\x22]?)\s*(?:sudo\s+|command\s+|exec\s+|time\s+)*";
    const END: &str = r"\s*(?=$|[;&|)>\n`'\x22])";

    macro_rules! check_re {
        ($hint:expr, $pat:expr) => {{
            if lower.contains($hint) {
                static RE: LazyLock<FancyRegex> = LazyLock::new(|| FancyRegex::new($pat).unwrap());
                if RE.is_match(shell).unwrap_or(false) {
                    return true;
                }
            }
        }};
    }

    check_re!("printenv", &format!(r"(?i){}(?:/usr/bin/)?printenv\b", CMD));
    check_re!("env", &format!(r"(?i){}(?:/usr/bin/)?env(?:\s+-[-\w]+)*{}", CMD, END));
    if lower.contains("export") || lower.contains("declare") || lower.contains("typeset") {
        static RE_P: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(&format!(r"(?i){}(?:export|declare|typeset)\s+-[a-z]*p[a-z]*{}", CMD, END)).unwrap()
        });
        static RE_X: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(&format!(r"(?i){}(?:export|declare\s+-x|typeset\s+-x){}", CMD, END)).unwrap()
        });
        if RE_P.is_match(shell).unwrap_or(false) || RE_X.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    check_re!("set", &format!(r"(?i){}set{}", CMD, END));
    check_re!("launchctl", r"(?i)\blaunchctl\s+getenv\b");
    check_re!(
        "security",
        r"(?i)\bsecurity\s+(find-generic-password|find-internet-password|find-certificate\s+.*-p|export|dump-keychain|dump-trust-settings)\b"
    );
    if lower.contains("gh") && lower.contains("auth") {
        static RE_TOK: LazyLock<FancyRegex> =
            LazyLock::new(|| FancyRegex::new(r"(?i)\bgh\s+auth\s+token\b").unwrap());
        static RE_ST: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(r"(?i)\bgh\s+auth\s+status\b.*(--show-token|\s-t\b)").unwrap()
        });
        if RE_TOK.is_match(shell).unwrap_or(false) || RE_ST.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    if lower.contains("git") && lower.contains("credential") {
        static RE_CRED: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(r"(?i)\bgit\s+credential(-osxkeychain)?\s+(fill|get)\b").unwrap()
        });
        if RE_CRED.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    check_re!("sk_live_", r"(?i)\bsk_live_[0-9A-Za-z]");
    if lower.contains("stripe") && lower.contains("--live") {
        static RE_STRIPE: LazyLock<FancyRegex> =
            LazyLock::new(|| FancyRegex::new(r"(?i)\bstripe\b[^|;&\n]*\s--live\b").unwrap());
        if RE_STRIPE.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    false
}

fn matches_ask_pattern(shell: &str) -> bool {
    let lower = shell.to_ascii_lowercase();
    const CMD: &str = r"(?:^|[;&|(\n]|\$\(|`|\s-c\s+['\x22]|\beval\s+['\x22]?)\s*(?:sudo\s+|command\s+|exec\s+|time\s+)*";

    macro_rules! check_re {
        ($hint:expr, $pat:expr) => {{
            if lower.contains($hint) {
                static RE: LazyLock<FancyRegex> = LazyLock::new(|| FancyRegex::new($pat).unwrap());
                if RE.is_match(shell).unwrap_or(false) {
                    return true;
                }
            }
        }};
    }

    check_re!("mkfs", r"(?i)\bmkfs\b");
    check_re!("if=", r"(?i)\bdd\s+if=");
    check_re!("firebase", r"(?i)\bfirebase\s+(deploy|hosting)");
    if lower.contains("curl") || lower.contains("wget") {
        static RE_PIPE: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(r"(?i)\b(curl|wget)\b[^\n;&]*\|\s*(sudo\s+)?(sh|bash|zsh|dash|python3?)\b").unwrap()
        });
        static RE_SUB: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(r"(?i)\b(sh|bash|zsh|dash)\b[^\n;&|]*(<\(|\$\(|`)\s*(curl|wget)\b").unwrap()
        });
        if RE_PIPE.is_match(shell).unwrap_or(false) || RE_SUB.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    check_re!("cargo", r"(?i)\bcargo\s+publish\b");
    check_re!("twine", r"(?i)\btwine\s+upload\b");
    check_re!("asc.py", r"(?i)\basc\.py\b.*(--yes|review-send|submit)");
    if lower.contains("asc") && lower.contains("--submit") {
        static RE_ASC: LazyLock<FancyRegex> =
            LazyLock::new(|| FancyRegex::new(r"(?i)\basc\s+.*--submit\b").unwrap());
        if RE_ASC.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    check_re!("fastlane", r"(?i)\bfastlane\s+(deliver|pilot|upload_to)");
    if lower.contains("stripe") {
        static RE_STRIPE: LazyLock<FancyRegex> = LazyLock::new(|| {
            FancyRegex::new(&format!(
                r"(?i){}stripe\s(?![^;&|\n]*(--test\b|sk_test_|\blisten\b|\btrigger\b|--version\b|\bconfig\b|--help\b))",
                CMD
            ))
            .unwrap()
        });
        if RE_STRIPE.is_match(shell).unwrap_or(false) {
            return true;
        }
    }
    false
}

static SCRIPT_WORD: LazyLock<FancyRegex> =
    LazyLock::new(|| FancyRegex::new(r"(?i)(?<![a-z])(deploy|release|publish|ship)(?![a-z])").unwrap());
static SAFE_SCRIPT_WORD: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?i)(\.(test|spec)\.\w+$|^(tests?|check|lint|verify)[-_:.]|(deploy|release|publish|ship)[-_:]?(notes|status|plan|check|dry-?run)(\.\w+)?$)").unwrap()
});
static JOINED_SCRIPT_WORD: LazyLock<FancyRegex> =
    LazyLock::new(|| FancyRegex::new(r"(?i)(?<![a-z])(and|then)(?![a-z])").unwrap());
static SCRIPT_EXT: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\.(sh|bash|zsh|py|js|mjs|cjs|ts|rb|pl)$").unwrap());
static DROP_SQL: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"(?i)\bdrop\s+(database|table)\b").unwrap());
static LOCAL_URL: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?i)^(https?://)?(localhost|127\.0\.0\.1|\[::1\]|[\w.-]+\.localhost)(:\d+)?(/|$)").unwrap()
});
static VAR_ASSIGN: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^[A-Za-z_]\w*=").unwrap());
static VAR_NAME_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^\$\{?([A-Za-z_]\w*)\}?$").unwrap());
static RELATIVE_PATH: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"^(?:[A-Za-z0-9_.@+][A-Za-z0-9_.@+-]*/)*[A-Za-z0-9_.@+][A-Za-z0-9_.@+-]*$").unwrap()
});
static SPLIT_SIMPLE_CMD: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\|\||&&|[|;&]").unwrap());
static PATCH_PATH: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?m)^\*\*\* (?:Add File|Update File|Delete File|Move to): *(.+?) *$").unwrap()
});
static JS_COMMAND: LazyLock<FancyRegex> = LazyLock::new(|| {
    FancyRegex::new(r"(?s)(?:\b(?:execSync|execFileSync|spawnSync|exec|execFile|spawn)\s*\(\s*|\bcmd\s*:\s*)([\x22'`])((?:\\.|(?!\1)[^\\])*)\1").unwrap()
});

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
enum Decision {
    Allow = 0,
    Ask = 1,
    Deny = 2,
}

impl Decision {
    fn as_str(self) -> &'static str {
        match self {
            Decision::Allow => "allow",
            Decision::Ask => "ask",
            Decision::Deny => "deny",
        }
    }
}

struct Verdict {
    decision: Decision,
    reason: &'static str,
    names: HashSet<String>,
}

impl Verdict {
    fn new() -> Self {
        Self {
            decision: Decision::Allow,
            reason: "",
            names: HashSet::new(),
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
        self.names.extend(other.names);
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
        } else if FILE_WRITE.is_match(head) {
            continue;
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

// ---------- paths and deletes ----------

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

fn cwd_ok(cwd: Option<&str>) -> bool {
    let Some(c) = cwd.filter(|c| !c.is_empty()) else {
        return false;
    };
    if TEMP_ROOTS
        .iter()
        .chain(std::iter::once(&SCRATCH_ROOT.as_str()))
        .any(|r| c.starts_with(r) && c.len() > r.len())
    {
        return true;
    }
    let home_slash = format!("{}/", *HOME);
    if !c.starts_with(&home_slash) {
        return false;
    }
    let parts: Vec<&str> = c[home_slash.len()..].split('/').collect();
    if parts[0] == "Projects" {
        return parts.len() >= 2;
    }
    parts.len() >= 2 && !UNSAFE_CWD_ROOTS.contains(&parts[0])
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum DelVerdict {
    Ok = 0,
    Ask = 1,
    Deny = 2,
}

fn check_target(t: &str, cwd: Option<&str>, allow_cwd: bool) -> DelVerdict {
    if t.is_empty() {
        return DelVerdict::Ask;
    }
    if t.split('/').any(|seg| seg == "..") {
        return DelVerdict::Deny;
    }
    let Some(p) = expand_path(t, cwd) else {
        return DelVerdict::Ask;
    };
    if !p.starts_with('/') {
        return if p.split('/').any(|x| BUILD_DIRS.contains(&x)) {
            DelVerdict::Ok
        } else {
            DelVerdict::Ask
        };
    }
    let home_slash = format!("{}/", *HOME);
    if p == "/" || home_slash.starts_with(&format!("{}/", p.trim_end_matches('/'))) {
        return DelVerdict::Deny;
    }
    let parts: Vec<&str> = p.split('/').collect();
    if parts.contains(&".git") {
        return DelVerdict::Ask;
    }
    let last = *parts.last().unwrap_or(&"");
    let glob_only = !last.is_empty() && last.chars().all(|c| "*?.[]!".contains(c));
    let parent = if glob_only {
        Path::new(&p)
            .parent()
            .map(|x| x.to_string_lossy().into_owned())
            .unwrap_or_else(|| "/".to_string())
    } else {
        p.clone()
    };
    if p == TMP_MARK {
        return DelVerdict::Ask;
    }
    for &root in TEMP_ROOTS {
        if p.starts_with(root) && p.len() > root.len() {
            return if format!("{}/", parent) == root {
                DelVerdict::Ask
            } else {
                DelVerdict::Ok
            };
        }
    }
    let proj_slash = format!("{}/", *PROJECTS);
    if p.starts_with(&proj_slash) {
        let rel: Vec<&str> = p[proj_slash.len()..].split('/').collect();
        if rel.len() >= 2
            && !rel[0].contains('*')
            && rel[1..].iter().any(|x| BUILD_DIRS.contains(x))
        {
            return DelVerdict::Ok;
        }
    }
    let dev_prefix = format!("{}/Library/Developer/", *HOME);
    if p.starts_with(&dev_prefix) && parts.iter().any(|x| BUILD_DIRS.contains(x)) {
        return DelVerdict::Ok;
    }
    let cache_prefix = format!("{}/Library/Caches/", *HOME);
    if p.starts_with(&cache_prefix) && p.len() > cache_prefix.len() && !glob_only {
        return DelVerdict::Ok;
    }
    if cwd_ok(cwd) {
        let c_trim = cwd.unwrap().trim_end_matches('/');
        if p.starts_with(&format!("{}/", c_trim)) {
            return if glob_only && parent == c_trim {
                DelVerdict::Ask
            } else {
                DelVerdict::Ok
            };
        }
        if allow_cwd && p == c_trim {
            return DelVerdict::Ok;
        }
    }
    DelVerdict::Deny
}

fn rm_args(args: &[String]) -> (bool, Vec<String>) {
    let (mut rec, mut targets, mut end) = (false, Vec::new(), false);
    for a in args {
        if !end && a == "--" {
            end = true;
        } else if !end && a.starts_with("--") {
            rec |= a == "--recursive";
        } else if !end && a.starts_with('-') && a.len() > 1 {
            rec |= a.contains('r') || a.contains('R');
        } else {
            targets.push(a.clone());
        }
    }
    (rec, targets)
}

fn find_starts(args: &[String]) -> Vec<String> {
    let mut i = 0;
    while i < args.len()
        && matches!(
            args[i].as_str(),
            "-H" | "-L" | "-P" | "-E" | "-X" | "-d" | "-s" | "-x"
        )
    {
        i += 1;
    }
    let mut starts = Vec::new();
    while i < args.len() && !args[i].starts_with(['-', '(', '!']) {
        starts.push(args[i].clone());
        i += 1;
    }
    if starts.is_empty() {
        vec![".".to_string()]
    } else {
        starts
    }
}

fn find_deletes(args: &[String]) -> bool {
    args.iter().any(|a| a == "-delete")
        || args.iter().enumerate().any(|(i, a)| {
            matches!(a.as_str(), "-exec" | "-execdir" | "-ok" | "-okdir")
                && i + 1 < args.len()
                && cmd_name(&args[i + 1]) == "rm"
        })
}

fn delete_verdict(
    name: &str,
    args: &[String],
    xargs: bool,
    producer: Option<(&str, &[String])>,
    cwd: Option<&str>,
) -> DelVerdict {
    if name == "find" && find_deletes(args) {
        return find_starts(args)
            .iter()
            .map(|s| check_target(s, cwd, true))
            .max()
            .unwrap_or(DelVerdict::Ok);
    }
    if name != "rm" {
        return DelVerdict::Ok;
    }
    let (rec, targets) = rm_args(args);
    if !rec {
        return DelVerdict::Ok;
    }
    let mut verdicts: Vec<DelVerdict> = targets
        .iter()
        .filter(|t| t.as_str() != "{}")
        .map(|t| check_target(t, cwd, false))
        .collect();
    if xargs {
        match producer {
            Some(("echo", pargs)) => {
                let items: Vec<&String> = pargs.iter().filter(|x| !x.starts_with('-')).collect();
                if items.is_empty() {
                    verdicts.push(DelVerdict::Ask);
                } else {
                    verdicts.extend(items.iter().map(|x| check_target(x, cwd, false)));
                }
            }
            Some(("printf", pargs)) => {
                let items: Vec<&String> = pargs.iter().filter(|x| !x.starts_with('-')).skip(1).collect();
                if items.is_empty() {
                    verdicts.push(DelVerdict::Ask);
                } else {
                    verdicts.extend(items.iter().map(|x| check_target(x, cwd, false)));
                }
            }
            Some(("find", pargs)) => {
                verdicts.extend(find_starts(pargs).iter().map(|s| check_target(s, cwd, true)));
            }
            _ => verdicts.push(DelVerdict::Ask),
        }
    }
    verdicts.into_iter().max().unwrap_or(DelVerdict::Ok)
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

fn shlex_split(s: &str) -> Result<Vec<String>, ()> {
    let mut words = Vec::new();
    let mut cur: Option<String> = None;
    let mut chars = s.chars().peekable();
    while let Some(c) = chars.next() {
        if c == ' ' || c == '\t' || c == '\r' || c == '\n' {
            if let Some(w) = cur.take() {
                words.push(w);
            }
        } else if c == '\'' {
            let w = cur.get_or_insert_with(String::new);
            let mut closed = false;
            for ch in chars.by_ref() {
                if ch == '\'' {
                    closed = true;
                    break;
                }
                w.push(ch);
            }
            if !closed {
                return Err(());
            }
        } else if c == '"' {
            let w = cur.get_or_insert_with(String::new);
            let mut closed = false;
            while let Some(ch) = chars.next() {
                if ch == '"' {
                    closed = true;
                    break;
                }
                if ch == '\\' {
                    if let Some(&next) = chars.peek() {
                        if matches!(next, '"' | '\\' | '$' | '`' | '\n') {
                            w.push(chars.next().unwrap());
                            continue;
                        }
                    }
                }
                w.push(ch);
            }
            if !closed {
                return Err(());
            }
        } else if c == '\\' {
            if let Some(next) = chars.next() {
                cur.get_or_insert_with(String::new).push(next);
            } else {
                return Err(());
            }
        } else {
            cur.get_or_insert_with(String::new).push(c);
        }
    }
    if let Some(w) = cur.take() {
        words.push(w);
    }
    Ok(words)
}

fn simple_command(text: &str) -> bool {
    let cleaned = text.replace("2>/dev/null", " ").replace("2>&1", " ");
    if cleaned.trim().is_empty()
        || cleaned
            .chars()
            .any(|ch| matches!(ch, '`' | '$' | '\n' | '\r' | '<' | '>' | '(' | ')' | '{' | '}' | '\\'))
    {
        return false;
    }
    for part in SPLIT_SIMPLE_CMD.split(&cleaned) {
        let Ok(words) = shlex_split(part) else {
            return false;
        };
        if words.is_empty()
            || !SIMPLE_READERS.contains(&words[0].as_str())
            || words.iter().any(|w| w.split('/').any(|seg| seg == ".."))
        {
            return false;
        }
        if words[0] == "git"
            && words[1..].iter().any(|w| {
                GIT_DIR_FLAGS.iter().any(|f| w.starts_with(f))
                    || w.starts_with('!')
                    || w == "config"
                    || w.contains("alias.")
            })
        {
            return false;
        }
    }
    true
}

fn project_file(token: &str, cwd: Option<&str>, whole_cmd: &str) -> bool {
    let Some(c) = cwd.filter(|c| !c.is_empty()) else {
        return false;
    };
    if token.split('/').any(|seg| seg == "..") {
        return false;
    }
    let absolute = token.starts_with('/') || token.starts_with("~/");
    if !absolute && !(RELATIVE_PATH.is_match(token) && simple_command(whole_cmd)) {
        return false;
    }
    let Some(path) = expand_path(token, Some(c)) else {
        return false;
    };
    if !path.starts_with('/') {
        return false;
    }
    let real = realpath_like_python(Path::new(&path))
        .to_string_lossy()
        .into_owned();
    let proj_slash = format!("{}/", *PROJECTS);
    let in_roots = |p: &str| {
        p.starts_with(&proj_slash)
            || p.starts_with(SCRATCH_ROOT.as_str())
            || TEMP_ROOTS.iter().any(|r| p.starts_with(r))
    };
    if !(in_roots(&real) && in_roots(&path)) {
        return false;
    }
    !protected_path(&path, c)
}

fn mentions_secret(text: &str, cwd: Option<&str>, whole_cmd: &str) -> bool {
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
        if plain && PROJECT_SETTINGS.is_match(token) && project_file(token, cwd, whole_cmd) {
            pos = m.end().max(pos + 1);
            continue;
        }
        return true;
    }
    false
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

fn inspector(name: &str, args: &[String], cwd: Option<&str>, whole_cmd: &str) -> bool {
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
    if matches!(name, "grep" | "egrep" | "fgrep" | "rg") {
        let short_chars = if name == "rg" { "clq" } else { "clLq" };
        return flags.iter().any(|f| {
            matches!(
                f.as_str(),
                "--count" | "--files-with-matches" | "--files-without-match" | "--quiet"
            ) || (!f.starts_with("--") && f[1..].chars().any(|c| short_chars.contains(c)))
        });
    }
    if name == "cp" || name == "mv" {
        let keeps = name == "mv"
            || flags
                .iter()
                .any(|f| !f.starts_with("--") && f[1..].contains('p'));
        if keeps
            && pos.len() >= 2
            && pos.iter().all(|p| {
                mentions_secret(p, cwd, whole_cmd) && (secret_name(p) || sensitive_file(p, cwd))
            })
        {
            return true;
        }
        if name == "cp"
            && pos.len() == 2
            && cwd.is_some()
            && !mentions_secret(pos[0], cwd, whole_cmd)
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

fn path_read_verdict(name: &str, args: &[String], cwd: Option<&str>, whole_cmd: &str) -> &'static str {
    const READERS: &[&str] = &[
        "cat", "head", "tail", "less", "more", "sed", "awk", "gawk", "jq", "yq",
        "grep", "egrep", "fgrep", "rg", "ag", "ack", "base64", "xxd", "strings",
        "od", "hexdump", "diff", "cmp",
    ];
    if !READERS.contains(&name)
        || inspector(name, args, cwd, whole_cmd)
        || (name == "rg" && args.iter().any(|a| a == "--files"))
    {
        return "";
    }
    let paths: Vec<String> = scan_tokens(name, args)
        .into_iter()
        .filter(|p| !p.starts_with('-'))
        .collect();
    for token in &paths {
        if sensitive_file(token, cwd) {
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
            let expanded = expand_path(token, cwd);
            if expanded.is_none()
                || unsafe_search_scope(
                    expanded.as_deref().unwrap_or(""),
                    &cwd_eff,
                    respect_ignore,
                    follow,
                    &globs,
                )
            {
                return SCOPE_REASON;
            }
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
    cwd: Option<&str>,
    whole_cmd: &str,
) -> &'static str {
    for (op, target) in redirs {
        if op != "<<"
            && op != ">>"
            && op != "&>>"
            && (mentions_secret(target, cwd, whole_cmd) || sensitive_file(target, cwd))
        {
            return R_SECRET;
        }
    }
    let reason = path_read_verdict(name, args, cwd, whole_cmd);
    if !reason.is_empty() {
        return reason;
    }
    let tokens = scan_tokens(name, args);
    if !(mentions_secret(argv0, cwd, whole_cmd)
        || tokens.iter().any(|t| mentions_secret(t, cwd, whole_cmd)))
    {
        return "";
    }
    if in_subst || pipe_has_runner || !inspector(name, args, cwd, whole_cmd) {
        R_SECRET
    } else {
        ""
    }
}

// ---------- asks ----------

fn curl_local(args: &[String]) -> bool {
    let urls: Vec<&String> = args
        .iter()
        .filter(|a| a.contains("://") || LOCAL_URL.is_match(a))
        .collect();
    !urls.is_empty() && urls.iter().all(|a| LOCAL_URL.is_match(a))
}

fn curl_writes(args: &[String]) -> bool {
    let mut i = 0;
    while i < args.len() {
        let a = &args[i];
        if a.starts_with("--") {
            let (n, eq_val) = match a.split_once('=') {
                Some((k, v)) => (k, Some(v)),
                None => (a.as_str(), None),
            };
            if n == "--json"
                || n.starts_with("--data")
                || matches!(n, "--form" | "--form-string" | "--upload-file")
            {
                return true;
            }
            if n == "--request" {
                let method = eq_val.unwrap_or_else(|| args.get(i + 1).map(|s| s.as_str()).unwrap_or(""));
                if !matches!(method.to_uppercase().as_str(), "GET" | "HEAD" | "OPTIONS") {
                    return true;
                }
            }
        } else if a.starts_with('-') && a.len() > 1 {
            let bytes = a.as_bytes();
            let mut k = 1;
            while k < bytes.len() {
                let ch = bytes[k] as char;
                if matches!(ch, 'd' | 'F' | 'T') {
                    return true;
                }
                if ch == 'X' {
                    let rest = &a[k + 1..];
                    let method = if !rest.is_empty() {
                        rest
                    } else {
                        args.get(i + 1).map(|s| s.as_str()).unwrap_or("")
                    };
                    if !matches!(method.to_uppercase().as_str(), "GET" | "HEAD" | "OPTIONS") {
                        return true;
                    }
                    if rest.is_empty() {
                        i += 1;
                    }
                    break;
                }
                if CURL_VALUE.contains(ch) {
                    if k == bytes.len() - 1 {
                        i += 1;
                    }
                    break;
                }
                k += 1;
            }
        }
        i += 1;
    }
    false
}

fn wrangler_risky(args: &[String]) -> bool {
    let mut pos: Vec<&str> = Vec::new();
    let mut prev: Option<&str> = None;
    for a in args {
        if a.starts_with('-') {
            prev = Some(a.as_str());
            continue;
        }
        if let Some(p) = prev {
            if p.starts_with("--") && !p.contains('=') && !WRANGLER_BOOL.contains(&p) {
                prev = None;
                continue;
            }
        }
        prev = None;
        pos.push(a.as_str());
    }
    let p0 = *pos.first().unwrap_or(&"");
    let p1 = *pos.get(1).unwrap_or(&"");
    let p2 = *pos.get(2).unwrap_or(&"");
    let p = [p0, p1, p2];

    if args.iter().any(|a| a == "--dry-run") && matches!(p0, "deploy" | "publish" | "versions") {
        return false;
    }
    if matches!(p0, "deploy" | "publish" | "rollback" | "delete") || p0.starts_with("secret:") {
        return true;
    }
    if matches!(p0, "pages" | "versions" | "triggers") && (p1 == "deploy" || p2 == "deploy") {
        return true;
    }
    if p.contains(&"secret") && p.iter().any(|x| matches!(*x, "put" | "bulk" | "delete")) {
        return true;
    }
    if matches!(p0, "r2" | "kv") || p0.starts_with("kv:") || p0.starts_with("r2:") {
        return args.iter().any(|a| a == "--remote");
    }
    p0 == "d1" && matches!(p1, "execute" | "migrations") && args.iter().any(|a| a == "--remote")
}

fn gh_risky(args: &[String]) -> bool {
    let pos: Vec<&str> = args
        .iter()
        .filter(|a| !a.starts_with('-'))
        .map(|s| s.as_str())
        .collect();
    let sub = *pos.first().unwrap_or(&"");
    let sub2 = *pos.get(1).unwrap_or(&"");
    if sub == "api" {
        let (mut method, mut fields, mut i): (Option<String>, bool, usize) = (None, false, 0);
        while i < args.len() {
            let a = &args[i];
            if a == "-X" || a == "--method" {
                method = Some(args.get(i + 1).cloned().unwrap_or_default());
                i += 1;
            } else if let Some(v) = a.strip_prefix("--method=") {
                method = Some(v.to_string());
            } else if let Some(v) = a.strip_prefix("-X") {
                method = Some(v.to_string());
            } else if matches!(a.as_str(), "-f" | "-F" | "--field" | "--raw-field" | "--input")
                || a.starts_with("--field=")
                || a.starts_with("--raw-field=")
                || a.starts_with("--input=")
                || a.starts_with("-f")
                || a.starts_with("-F")
            {
                fields = true;
            }
            i += 1;
        }
        if let Some(m) = method {
            return !matches!(m.to_uppercase().as_str(), "GET" | "HEAD");
        }
        if fields {
            return !pos.contains(&"graphql")
                || args.iter().any(|a| a.to_lowercase().contains("mutation"));
        }
        return false;
    }
    (sub == "pr" && sub2 == "merge")
        || (sub == "release" && !matches!(sub2, "list" | "view" | "download" | ""))
        || (sub == "repo" && matches!(sub2, "delete" | "archive" | "unarchive" | "edit" | "rename"))
        || (sub == "workflow" && sub2 == "run")
        || (sub == "secret" && matches!(sub2, "set" | "delete" | "remove"))
}

fn git_config_read(rest: &[String]) -> bool {
    const READ_FLAGS: &[&str] = &["--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l"];
    const WRITE_FLAGS: &[&str] = &[
        "--unset", "--unset-all", "--add", "--replace-all", "--rename-section",
        "--remove-section", "--edit", "-e",
    ];
    const SCOPE_FLAGS: &[&str] = &[
        "--local", "--global", "--system", "--worktree", "--show-origin", "--show-scope",
        "--null", "-z", "--name-only", "--includes", "--no-includes", "--type", "--bool",
        "--int", "--path", "--expiry-date", "--bool-or-int",
    ];
    const TAKES_VALUE: &[&str] = &["--file", "-f", "--blob", "--type", "--default"];
    let mut words = Vec::new();
    let mut skip = false;
    for a in rest {
        if skip {
            skip = false;
            continue;
        }
        if READ_FLAGS.contains(&a.as_str()) {
            return true;
        }
        if WRITE_FLAGS.contains(&a.as_str()) {
            return false;
        }
        if TAKES_VALUE.contains(&a.as_str()) {
            skip = true;
            continue;
        }
        if a.starts_with('-') {
            let flag = a.split('=').next().unwrap_or("");
            if SCOPE_FLAGS.contains(&flag) || TAKES_VALUE.contains(&flag) {
                continue;
            }
            return false;
        }
        words.push(a.as_str());
    }
    if let Some(&first) = words.first() {
        if first == "get" || first == "list" {
            return true;
        }
    }
    words.len() == 1
        && !matches!(
            words[0],
            "set" | "unset" | "rename-section" | "remove-section" | "edit"
        )
}

/// Zero-fork `.git` directory resolver (handles normal repos & worktree gitdir files).
fn resolve_git_dir(cwd: &Path) -> Option<PathBuf> {
    let mut cur = cwd;
    loop {
        let dot_git = cur.join(".git");
        if dot_git.is_dir() {
            return Some(dot_git);
        }
        if dot_git.is_file() {
            if let Ok(content) = fs::read_to_string(&dot_git) {
                if let Some(rest) = content.trim().strip_prefix("gitdir:") {
                    let p = Path::new(rest.trim());
                    return Some(if p.is_absolute() {
                        p.to_path_buf()
                    } else {
                        cur.join(p)
                    });
                }
            }
        }
        match cur.parent() {
            Some(p) if p != cur => cur = p,
            _ => return None,
        }
    }
}

fn git_current_branch(cwd: Option<&str>) -> String {
    let Some(c) = cwd.filter(|c| !c.is_empty()) else {
        return String::new();
    };
    let p = Path::new(c);
    if !p.is_dir() {
        return String::new();
    }
    if let Some(git_dir) = resolve_git_dir(p) {
        if let Ok(head) = fs::read_to_string(git_dir.join("HEAD")) {
            let trimmed = head.trim();
            if let Some(r) = trimmed.strip_prefix("ref: refs/heads/") {
                return r.to_string();
            }
            return String::new(); // detached HEAD
        }
    }
    let mut cmd = Command::new("git");
    for k in GIT_ENV_STRIP {
        cmd.env_remove(k);
    }
    cmd.args(["symbolic-ref", "--short", "-q", "HEAD"])
        .current_dir(p)
        .output()
        .ok()
        .map(|o| String::from_utf8_lossy(&o.stdout).trim().to_string())
        .unwrap_or_default()
}

fn git_default_branch(cwd: Option<&str>) -> String {
    let Some(c) = cwd.filter(|c| !c.is_empty()) else {
        return "main".to_string();
    };
    let p = Path::new(c);
    if !p.is_dir() {
        return "main".to_string();
    }
    if let Some(git_dir) = resolve_git_dir(p) {
        // Check commondir for worktrees
        let common = fs::read_to_string(git_dir.join("commondir"))
            .ok()
            .map(|s| {
                let cp = Path::new(s.trim());
                if cp.is_absolute() { cp.to_path_buf() } else { git_dir.join(cp) }
            })
            .unwrap_or_else(|| git_dir.clone());
        if let Ok(origin_head) = fs::read_to_string(common.join("refs/remotes/origin/HEAD")) {
            let trimmed = origin_head.trim();
            if let Some(r) = trimmed.strip_prefix("ref: refs/remotes/origin/") {
                return r.to_string();
            }
        }
        return "main".to_string();
    }
    "main".to_string()
}

fn git_verdict(args: &[String], cwd: Option<&str>) -> (Decision, &'static str) {
    let mut i = 0;
    let mut cfg = Vec::new();
    let mut git_cwd: Option<String> = cwd.map(|s| s.to_string());
    while i < args.len() && args[i].starts_with('-') {
        let a = &args[i];
        if matches!(
            a.as_str(),
            "-C" | "-c" | "--git-dir" | "--work-tree" | "--namespace" | "--config-env" | "--exec-path"
        ) {
            if a == "-c" && i + 1 < args.len() {
                cfg.push(args[i + 1].as_str());
            } else if a == "-C" && i + 1 < args.len() {
                if let Some(exp) = expand_path(&args[i + 1], git_cwd.as_deref()) {
                    git_cwd = Some(exp);
                }
            }
            i += 2;
            continue;
        }
        if let Some(rest) = a.strip_prefix("-c") {
            cfg.push(rest);
        }
        i += 1;
    }
    let sub = args.get(i).map(|s| s.as_str()).unwrap_or("");
    let rest = if i + 1 <= args.len() { &args[i + 1..] } else { &[] };

    if sub == "config"
        && rest.iter().any(|a| a.to_lowercase().contains("core.hookspath"))
        && !git_config_read(rest)
    {
        return (Decision::Deny, R_HOOKS);
    }

    if sub == "push" {
        let (mut level, mut pos, mut j, mut lease, mut wide) =
            (Decision::Allow, Vec::new(), 0usize, false, false);
        while j < rest.len() {
            let a = &rest[j];
            if a == "--" {
                pos.extend(rest[j + 1..].iter().map(|s| s.as_str()));
                break;
            }
            if a.starts_with("--") {
                let n = a.split('=').next().unwrap_or("");
                if n == "--force" {
                    return (Decision::Deny, R_FORCE);
                }
                if n == "--force-with-lease" || n == "--force-if-includes" {
                    lease = true;
                }
                wide |= matches!(n, "--all" | "--mirror" | "--branches" | "--tags");
                if matches!(n, "--delete" | "--mirror" | "--prune") {
                    level = Decision::Ask;
                }
                if matches!(n, "--repo" | "--receive-pack" | "--exec" | "--push-option")
                    && !a.contains('=')
                {
                    j += 1;
                }
            } else if a.starts_with('-') && a.len() > 1 {
                let bytes = a.as_bytes();
                for (k, &b) in bytes[1..].iter().enumerate() {
                    let ch = b as char;
                    if ch == 'f' {
                        return (Decision::Deny, R_FORCE);
                    }
                    if ch == 'd' {
                        level = Decision::Ask;
                    }
                    if ch == 'o' {
                        if k + 1 == bytes.len() - 1 {
                            j += 1;
                        }
                        break;
                    }
                }
            } else {
                pos.push(a.as_str());
            }
            j += 1;
        }
        if pos.iter().any(|r| r.starts_with('+')) {
            return (Decision::Deny, R_FORCE);
        }
        if lease {
            let targets: Vec<String> = pos
                .iter()
                .skip(1)
                .map(|r| {
                    r.rsplit(':')
                        .next()
                        .unwrap_or("")
                        .rsplit('/')
                        .next()
                        .unwrap_or("")
                        .to_lowercase()
                })
                .collect();
            if wide
                || targets.is_empty()
                || targets.iter().any(|t| {
                    matches!(t.as_str(), "main" | "master" | "head" | "@" | "") || t.contains('*')
                })
            {
                return (Decision::Deny, R_FORCE);
            }
            level = Decision::Ask;
        }
        if pos.iter().any(|r| r.starts_with(':')) {
            level = Decision::Ask;
        }
        let default_b = git_default_branch(git_cwd.as_deref()).to_lowercase();
        let is_protected = |b: &str| b == default_b || b == "main" || b == "master";
        let push_refs: Vec<&&str> = pos.iter().skip(1).filter(|r| !r.starts_with(':')).collect();
        if !push_refs.is_empty() {
            if push_refs.iter().any(|r| {
                let rhs = r.rsplit(':').next().unwrap_or("");
                let stripped = rhs.strip_prefix("refs/heads/").unwrap_or(rhs).to_lowercase();
                is_protected(&stripped)
            }) {
                return (Decision::Deny, R_PUSH_MAIN);
            }
        } else if !wide && level == Decision::Allow {
            let cur_b = git_current_branch(git_cwd.as_deref()).to_lowercase();
            if is_protected(&cur_b) {
                return (Decision::Deny, R_PUSH_MAIN);
            }
        }
        if level == Decision::Ask {
            return (Decision::Ask, R_ASK);
        }
    }

    if cfg.iter().any(|c| c.to_lowercase().contains("core.hookspath"))
        || rest.iter().any(|a| a == "--no-verify")
    {
        return (Decision::Ask, R_ASK);
    }
    if sub == "reset" && rest.iter().any(|a| a == "--hard") {
        return (Decision::Ask, R_ASK);
    }
    if sub == "commit" {
        let mut j = 0;
        while j < rest.len() {
            let a = &rest[j];
            if a == "--" {
                break;
            }
            if a.starts_with("--") {
                if matches!(
                    a.as_str(),
                    "--message" | "--file" | "--reuse-message" | "--reedit-message"
                        | "--author" | "--date" | "--template" | "--fixup" | "--squash"
                        | "--trailer" | "--cleanup" | "--pathspec-from-file"
                ) {
                    j += 1;
                }
            } else if a.starts_with('-') && a.len() > 1 {
                let bytes = a.as_bytes();
                for (k, &b) in bytes[1..].iter().enumerate() {
                    let ch = b as char;
                    if ch == 'n' {
                        return (Decision::Ask, R_ASK);
                    }
                    if matches!(ch, 'm' | 'F' | 'C' | 'c' | 't') {
                        if k + 1 == bytes.len() - 1 {
                            j += 1;
                        }
                        break;
                    }
                    if matches!(ch, 'S' | 'u') {
                        break;
                    }
                }
            }
            j += 1;
        }
    }
    (Decision::Allow, "")
}

fn script_arg<'a>(name: &str, args: &'a [String]) -> Option<&'a str> {
    let slice = if (name == "bun" || name == "deno") && args.first().map(|s| s.as_str()) == Some("run") {
        &args[1..]
    } else {
        args
    };
    let mut i = 0;
    while i < slice.len() && slice[i].starts_with('-') {
        if matches!(slice[i].as_str(), "-c" | "-e" | "--eval" | "-p" | "--print") {
            return None;
        }
        if slice[i] == "-m" && i + 1 < slice.len() {
            return Some(slice[i + 1].as_str());
        }
        if matches!(slice[i].as_str(), "-r" | "--require" | "--import" | "--loader" | "-W" | "-X") {
            i += 1;
        }
        i += 1;
    }
    slice.get(i).map(|s| s.as_str())
}

fn deploy_named(text: &str) -> bool {
    let lower = text.to_ascii_lowercase();
    if !(lower.contains("deploy")
        || lower.contains("release")
        || lower.contains("publish")
        || lower.contains("ship"))
    {
        return false;
    }
    let parts: Vec<&str> = text
        .split('/')
        .filter(|p| !p.is_empty() && *p != "." && *p != "..")
        .collect();
    if parts.is_empty() {
        return false;
    }
    let base = *parts.last().unwrap();
    if SAFE_SCRIPT_WORD.is_match(base) && !JOINED_SCRIPT_WORD.is_match(base).unwrap_or(false) {
        return false;
    }
    if SCRIPT_WORD.is_match(base).unwrap_or(false) {
        return true;
    }
    SCRIPT_EXT.is_match(base)
        && parts[..parts.len() - 1]
            .iter()
            .any(|p| SCRIPT_WORD.is_match(p).unwrap_or(false))
        && !parts[..parts.len() - 1]
            .iter()
            .any(|p| BUILD_DIRS.contains(p) || *p == "Build" || *p == "Products")
}

fn ask_command(name: &str, argv0: &str, args: &[String]) -> bool {
    if PARKED_HOSTS.contains(&name) {
        return true;
    }
    if args.iter().any(|a| PARKED_HOSTS.contains(&a.as_str()))
        && !TEXT_ONLY.contains(&name)
        && !NAME_ONLY.contains(&name)
        && !(matches!(name, "npm" | "yarn" | "pnpm" | "bun")
            && args
                .first()
                .map(|a| PACKAGE_EDITS.contains(&a.as_str()))
                .unwrap_or(false))
    {
        return true;
    }
    if !TEXT_ONLY.contains(&name) && DROP_SQL.is_match(&args.join(" ")) {
        return true;
    }
    if name == "curl" {
        return curl_writes(args) && !curl_local(args);
    }
    if name == "wrangler" {
        return wrangler_risky(args);
    }
    if name == "gh" {
        return gh_risky(args);
    }
    if matches!(name, "npm" | "pnpm" | "yarn" | "bun") {
        let pos: Vec<&str> = args
            .iter()
            .filter(|a| !a.starts_with('-'))
            .map(|s| s.as_str())
            .collect();
        if pos.first() == Some(&"publish") {
            return true;
        }
        if matches!(pos.first(), Some(&"run") | Some(&"run-script"))
            && pos.len() > 1
            && deploy_named(pos[1])
        {
            return true;
        }
        if matches!(name, "pnpm" | "yarn" | "bun") && !pos.is_empty() && deploy_named(pos[0]) {
            return true;
        }
    }
    if matches!(name, "make" | "gmake" | "just" | "task" | "mise" | "rake") {
        let (mut pos, mut skip) = (Vec::new(), false);
        for a in args {
            if skip {
                skip = false;
            } else if matches!(
                a.as_str(),
                "-C" | "-f" | "-j" | "-I" | "-o" | "-W" | "--file" | "--directory"
            ) {
                skip = true;
            } else if !a.starts_with('-') && !a.contains('=') {
                pos.push(a.as_str());
            }
        }
        if pos.iter().any(|t| deploy_named(t)) {
            return true;
        }
    }

    let ci_ship_home = format!("{}/.agents/ci/bin/ship", *HOME);
    let is_ci_ship = |p: &str| {
        let exp = crate::secret::expand_user(p);
        matches!(
            exp.as_str(),
            ".ci/bin/ship" | "./.ci/bin/ship" | "ci/bin/ship" | "./ci/bin/ship"
        ) || exp == ci_ship_home
    };
    let is_ci_ship_flags = |fl: &[String]| {
        fl.iter()
            .all(|a| a == "--dry-run" || a == "--no-merge")
    };

    if INTERPRETERS.contains(&name) {
        let script = script_arg(name, args);
        if SHELLS.contains(&name) && !args.is_empty() && script == Some(args[0].as_str()) {
            if is_ci_ship(&args[0]) && is_ci_ship_flags(&args[1..]) {
                return false;
            }
        }
        if (name == "python" || name == "python3")
            && !args.is_empty()
            && script == Some(args[0].as_str())
        {
            let exp = crate::secret::expand_user(&args[0]);
            let plan1 = format!("{}/.agents/skills/ship/scripts/ship.py", *HOME);
            let plan2 = format!("{}/Projects/Agent Skills/skills/ship/scripts/ship.py", *HOME);
            if (exp == plan1 || exp == plan2)
                && args[1..].iter().all(|a| {
                    matches!(
                        a.as_str(),
                        "--plan-only" | "--skip-fetch" | "--json" | "--help" | "-h"
                            | "--verify-only" | "--cleanup-report" | "--all" | "--status"
                    )
                })
            {
                return false;
            }
        }
        if let Some(s) = script {
            if deploy_named(s) {
                return true;
            }
        }
    }
    if is_ci_ship(argv0) && is_ci_ship_flags(args) {
        return false;
    }
    if argv0.contains('/') && deploy_named(argv0) {
        return true;
    }
    if deploy_named(name) && SCRIPT_EXT.is_match(name) {
        return true;
    }
    if name == "xcrun" {
        let pos: Vec<&str> = args
            .iter()
            .filter(|a| !a.starts_with('-'))
            .map(|s| s.as_str())
            .collect();
        return pos.first() == Some(&"altool");
    }
    name == "altool"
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
        v.add(Decision::Ask, R_ASK);
        return v;
    }
    let (cleaned, inner) = extract_subst(text);
    for sub in &inner {
        v.merge(analyze(sub, cwd, depth + 1, true, whole_cmd));
    }
    let segs = segments(lex(&cleaned));
    let norm: Vec<(Vec<String>, bool)> = segs.iter().map(|s| normalize(&s.argv)).collect();
    let mut cur_cwd: Option<String> = cwd.map(|s| s.to_string());

    for (idx, seg) in segs.iter().enumerate() {
        let (ref argv, xargs) = norm[idx];
        if argv.is_empty() {
            if seg.redirs.iter().any(|(op, t)| {
                op != "<<" && op != ">>" && op != "&>>" && mentions_secret(t, cur_cwd.as_deref(), whole_cmd)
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
        v.names.insert(name.clone());
        let runner = segs.iter().enumerate().any(|(j, s)| {
            s.pipe == seg.pipe
                && j != idx
                && (norm[j].1
                    || (!norm[j].0.is_empty() && RUNNERS.contains(&cmd_name(&norm[j].0[0]).as_str())))
        });
        let sec_reason = secret_verdict(
            argv0,
            &name,
            args,
            &seg.redirs,
            in_subst,
            runner,
            cur_cwd.as_deref(),
            whole_cmd,
        );
        if !sec_reason.is_empty() {
            v.add(Decision::Deny, sec_reason);
        }
        let producer = if xargs
            && idx > 0
            && segs[idx - 1].pipe == seg.pipe
            && !norm[idx - 1].0.is_empty()
        {
            Some((cmd_name(&norm[idx - 1].0[0]), &norm[idx - 1].0[1..]))
        } else {
            None
        };
        let prod_ref = producer.as_ref().map(|(n, a)| (n.as_str(), *a));
        match delete_verdict(&name, args, xargs, prod_ref, cur_cwd.as_deref()) {
            DelVerdict::Deny => v.add(Decision::Deny, R_RM),
            DelVerdict::Ask => v.add(Decision::Ask, R_RM_ASK),
            DelVerdict::Ok => {}
        }
        if name == "git" {
            let (d, r) = git_verdict(args, cur_cwd.as_deref());
            v.add(d, r);
        } else if name == "lefthook"
            && args.iter().any(|a| !a.starts_with('-') && a == "uninstall")
        {
            v.add(Decision::Deny, R_HOOKS);
        } else if ask_command(&name, argv0, args) {
            v.add(Decision::Ask, R_ASK);
        }
        for nested in nested_cmds(&name, args) {
            v.merge(analyze(&nested, cur_cwd.as_deref(), depth + 1, in_subst, whole_cmd));
        }
    }
    v
}

fn consume_approval(cwd: &str, command: &str) -> bool {
    let cwd_eff = if cwd.is_empty() {
        env::current_dir()
            .map(|p| p.to_string_lossy().into_owned())
            .unwrap_or_default()
    } else {
        cwd.to_string()
    };
    let canonical = realpath_like_python(Path::new(&cwd_eff));
    let mut hasher = Sha256::new();
    hasher.update(canonical.to_string_lossy().as_bytes());
    hasher.update(b"\0");
    hasher.update(command.as_bytes());
    let key = hex::encode(hasher.finalize());

    let path = PathBuf::from(&*HOME)
        .join(".agents/hooks/approvals")
        .join(format!("{}.json", key));
    let claimed = PathBuf::from(format!("{}.used-{}", path.display(), process::id()));

    if fs::rename(&path, &claimed).is_err() {
        return false;
    }
    let result = (|| -> Option<bool> {
        let mut f = OpenOptions::new()
            .read(true)
            .custom_flags(O_NOFOLLOW)
            .open(&claimed)
            .ok()?;
        let mut buf = String::new();
        f.read_to_string(&mut buf).ok()?;
        let receipt: Value = serde_json::from_str(&buf).ok()?;
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs_f64())
            .unwrap_or(0.0);
        let hash_ok = receipt.get("command_hash").and_then(|v| v.as_str()) == Some(key.as_str());
        let exp_ok = receipt.get("expires_at").and_then(|v| v.as_f64()).unwrap_or(0.0) >= now;
        Some(hash_ok && exp_ok)
    })()
    .unwrap_or(false);

    let _ = fs::remove_file(&claimed);
    result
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
    if mentions_secret(&code, cwd_opt, cmd) {
        return (Decision::Deny, R_SECRET);
    }
    if matches_secret_command(&shell) {
        return (Decision::Deny, R_ENV);
    }
    if shell.contains("LEFTHOOK") && LEFTHOOK_RE.is_match(&shell) {
        return (Decision::Deny, R_HOOKS);
    }
    let mut v = analyze(&shell, cwd_opt, 0, false, cmd);
    if v.decision != Decision::Deny && matches_ask_pattern(&shell) {
        v.add(Decision::Ask, R_ASK);
    }
    if (shell.contains("drop") || shell.contains("DROP") || shell.to_ascii_lowercase().contains("drop"))
        && DROP_SQL.is_match(&shell)
        && !v.names.iter().all(|n| TEXT_ONLY.contains(&n.as_str()))
    {
        v.add(Decision::Ask, R_ASK);
    }
    if v.decision == Decision::Ask && consume_approval(cwd, cmd) {
        return (Decision::Allow, "");
    }
    (v.decision, v.reason)
}

fn decide_patch(patch: &str, cwd: &str) -> (Decision, &'static str) {
    let cwd_opt = if cwd.is_empty() { None } else { Some(cwd) };
    for caps in PATCH_PATH.captures_iter(patch) {
        if let Some(m) = caps.get(1) {
            if mentions_secret(m.as_str(), cwd_opt, "") {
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
    let cwd_opt = if cwd.is_empty() { None } else { Some(cwd) };
    if mentions_secret(code, cwd_opt, code) {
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
        let cwd_opt = if cwd.is_empty() { None } else { Some(cwd) };
        if !paths.trim().is_empty() && mentions_secret(&paths, cwd_opt, "") {
            return (Decision::Deny, R_SECRET);
        }
        return decide_patch(&text, cwd);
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

    let (mut decision, reason) = route(data);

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
        if decision == Decision::Ask && data.contains_key("model") {
            decision = Decision::Deny;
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
