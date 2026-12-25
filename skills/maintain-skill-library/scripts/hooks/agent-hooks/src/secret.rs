use fancy_regex::Regex as FancyRegex;
use ignore::gitignore::{Gitignore, GitignoreBuilder};
use regex::Regex;
use std::collections::HashSet;
use std::env;
use std::fs;
use std::io::Read;
use std::path::{Component, Path, PathBuf};
use std::sync::LazyLock;
use std::time::{Duration, Instant};

const SCOPE_WALK_LIMIT: usize = 300_000;
/// Clients stop a hook after 10 seconds and then block the command, so give up well before that.
static DEADLINE: LazyLock<Instant> = LazyLock::new(|| Instant::now() + Duration::from_secs(3));

fn past_limit(count: usize) -> bool {
    count > SCOPE_WALK_LIMIT || (count % 256 == 0 && Instant::now() > *DEADLINE)
}
pub const SCOPE_REASON: &str =
    "This search matches text inside a secret file. Leave those files out (rg -g '!.env*', grep --exclude='.env*') \
     or search a narrower folder.";

const IGNORE_OVERRIDES: &[&str] = &[".ignore", ".rgignore"];

const DENY_NAMES: &[&str] = &[
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    ".env.staging",
    ".env.test",
    "credentials.json",
    "service-account.json",
    "mcp.env",
    "mcp_credentials.json",
    "auth.json",
    ".netrc",
    ".npmrc",
    ".dev.vars",
];

const ALLOW_NAMES: &[&str] = &[".env.example", ".env.sample", ".env.template"];
const ALLOW_SUFFIXES: &[&str] = &[".example", ".sample", ".template"];
const DENY_SUFFIXES: &[&str] = &[".pem", ".key", ".p12", ".pfx", ".p8"];

const PROTECTED_FILES: &[&str] = &[
    "~/.claude.json",
    "~/.cursor/mcp.json",
    "~/.grok/config.toml",
    "~/Library/Application Support/Claude/claude_desktop_config.json",
    "~/.config/gh/hosts.yml",
    "~/.zshrc",
    "~/.zshenv",
    "~/.zprofile",
    "~/.config/zsh/env.zsh",
];

const PROTECTED_DIRS: &[&str] = &[
    "~/.config/claude-auth",
    "~/.config/secrets",
    "/home/box/.config/claude-auth",
    "/home/box/.config/secrets",
    "/home/box/agent-data",
];

static PUBLIC_NAME: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(
        r"(\.pub$|(^|[-_.])pub(lic)?[-_.]?key\.pem$|^(cacert|ca-bundle|ca-certificates)\.(pem|crt)$)",
    )
    .unwrap()
});

static BACKUP_SUFFIX_RE: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r"(?:\.(?:bak\w*|backup\w*|old|orig|save)(?:[.-].*)?|~)$").unwrap()
});

static SIMPLE_GLOB: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"^[a-z0-9._*?-]+$").unwrap());

static BRACE_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\{([^{}]*)\}").unwrap());

pub fn home_dir() -> String {
    env::var("HOME").unwrap_or_else(|_| "/".to_string())
}

pub fn expand_user(path: &str) -> String {
    if path == "~" {
        return home_dir();
    }
    if let Some(rest) = path.strip_prefix("~/") {
        let mut h = home_dir();
        if !h.ends_with('/') {
            h.push('/');
        }
        h.push_str(rest);
        return h;
    }
    path.to_string()
}

/// Lexical path normalization (like Python's os.path.normpath / os.path.abspath).
pub fn normalize_lexical(path: &Path) -> PathBuf {
    let mut parts: Vec<Component> = Vec::new();
    for comp in path.components() {
        match comp {
            Component::CurDir => {}
            Component::ParentDir => {
                if let Some(last) = parts.last() {
                    match last {
                        Component::Normal(_) => {
                            parts.pop();
                        }
                        Component::RootDir => {}
                        _ => parts.push(comp),
                    }
                } else {
                    parts.push(comp);
                }
            }
            c => parts.push(c),
        }
    }
    let mut out = PathBuf::new();
    for p in parts {
        out.push(p.as_os_str());
    }
    if out.as_os_str().is_empty() {
        out.push(".");
    }
    out
}

pub fn abspath_with_cwd(path: &str, cwd: &str) -> PathBuf {
    let expanded = expand_user(path);
    let p = Path::new(&expanded);
    let joined = if p.is_absolute() {
        p.to_path_buf()
    } else {
        let base = if cwd.is_empty() {
            env::current_dir().unwrap_or_else(|_| PathBuf::from("/"))
        } else {
            PathBuf::from(cwd)
        };
        base.join(p)
    };
    normalize_lexical(&joined)
}

/// Like Python's os.path.realpath: resolves existing symlink prefixes AND
/// dangling symlinks even when the final target does not exist yet.
/// On macOS, avoids probing `/home/...` because `/home` is an `autofs` mount
/// that stalls `automountd` for ~25-30ms per lookup.
pub fn realpath_like_python(path: &Path) -> PathBuf {
    #[cfg(target_os = "macos")]
    if path.starts_with("/home") {
        return normalize_lexical(path);
    }
    if let Ok(canon) = fs::canonicalize(path) {
        return canon;
    }
    let mut current = if path.is_absolute() {
        normalize_lexical(path)
    } else {
        let cwd = env::current_dir().unwrap_or_else(|_| PathBuf::from("/"));
        normalize_lexical(&cwd.join(path))
    };

    for _ in 0..40 {
        #[cfg(target_os = "macos")]
        if current.starts_with("/home") {
            return normalize_lexical(&current);
        }
        if let Ok(canon) = fs::canonicalize(&current) {
            return canon;
        }
        let mut tail = Vec::new();
        let mut cur = current.as_path();
        loop {
            if let Ok(target) = fs::read_link(cur) {
                let next_base = if target.is_absolute() {
                    target
                } else {
                    cur.parent().unwrap_or_else(|| Path::new("/")).join(target)
                };
                let mut rebuilt = next_base;
                for part in tail.into_iter().rev() {
                    rebuilt.push(part);
                }
                current = normalize_lexical(&rebuilt);
                break;
            }
            if let Ok(canon) = fs::canonicalize(cur) {
                let mut result = canon;
                for part in tail.into_iter().rev() {
                    result.push(part);
                }
                return result;
            }
            if let Some(name) = cur.file_name() {
                tail.push(name.to_os_string());
            }
            match cur.parent() {
                Some(parent) if parent != cur => cur = parent,
                _ => return current,
            }
        }
    }
    current
}

fn protected_locations() -> &'static (Vec<String>, Vec<String>) {
    // One event per process, with a fixed HOME.
    static CACHE: LazyLock<(Vec<String>, Vec<String>)> = LazyLock::new(|| {
        fn forms(paths: &[&str]) -> Vec<String> {
            let mut set = HashSet::new();
            for p in paths {
                let lexical = abspath_with_cwd(p, "");
                let lex_str = lexical.to_string_lossy().to_lowercase();
                let real_str = realpath_like_python(&lexical).to_string_lossy().to_lowercase();
                set.insert(lex_str);
                set.insert(real_str);
            }
            set.into_iter().collect()
        }
        (forms(PROTECTED_FILES), forms(PROTECTED_DIRS))
    });
    &CACHE
}

pub fn matches_protected(value_lower: &str) -> bool {
    let (files, dirs) = protected_locations();
    for target in files {
        if value_lower == target
            || (value_lower.starts_with(target.as_str())
                && value_lower.as_bytes().get(target.len()) == Some(&b'.'))
            || (value_lower.len() == target.len() + 1
                && value_lower.starts_with(target.as_str())
                && value_lower.ends_with('~'))
        {
            return true;
        }
    }
    for target in dirs {
        if value_lower == target
            || (value_lower.starts_with(target.as_str())
                && value_lower.as_bytes().get(target.len()) == Some(&b'/'))
        {
            return true;
        }
    }
    false
}

pub fn protected_path(path: &str, cwd: &str) -> bool {
    let lexical = abspath_with_cwd(path, cwd);
    let lex_lower = lexical.to_string_lossy().to_lowercase();
    if matches_protected(&lex_lower) {
        return true;
    }
    let real_lower = realpath_like_python(&lexical).to_string_lossy().to_lowercase();
    matches_protected(&real_lower)
}

pub fn secret_name(path: &str) -> bool {
    let base = Path::new(path)
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or("");
    let lower_orig = base.to_lowercase();
    let lower = BACKUP_SUFFIX_RE.replace(&lower_orig, "");
    let lower = lower.as_ref();

    if ALLOW_NAMES.contains(&lower) || ALLOW_SUFFIXES.iter().any(|s| lower.ends_with(s)) {
        return false;
    }
    let denied = DENY_NAMES.contains(&lower)
        || DENY_SUFFIXES.iter().any(|s| lower.ends_with(s))
        || lower.ends_with(".env")
        || lower.contains(".env.")
        || lower == "id_rsa"
        || lower == "id_ed25519";
    denied && (lower.contains("priv") || !PUBLIC_NAME.is_match(lower))
}

fn brace_expand(glob: &str) -> Vec<String> {
    if let Some(m) = BRACE_RE.captures(glob) {
        let full = m.get(0).unwrap();
        let inner = m.get(1).unwrap().as_str();
        let prefix = &glob[..full.start()];
        let suffix = &glob[full.end()..];
        let mut out = Vec::new();
        for opt in inner.split(',') {
            let mut next = String::with_capacity(prefix.len() + opt.len() + suffix.len());
            next.push_str(prefix);
            next.push_str(opt);
            next.push_str(suffix);
            out.extend(brace_expand(&next));
        }
        out
    } else {
        vec![glob.to_string()]
    }
}

/// Exact fnmatchcase for simple globs containing only [a-z0-9._*?-].
fn fnmatch_simple(text: &str, pat: &str) -> bool {
    let t = text.as_bytes();
    let p = pat.as_bytes();
    let (mut ti, mut pi) = (0usize, 0usize);
    let (mut star_p, mut star_t) = (None, 0usize);
    while ti < t.len() {
        if pi < p.len() && (p[pi] == b'?' || p[pi] == t[ti]) {
            ti += 1;
            pi += 1;
        } else if pi < p.len() && p[pi] == b'*' {
            star_p = Some(pi);
            star_t = ti;
            pi += 1;
        } else if let Some(sp) = star_p {
            star_t += 1;
            ti = star_t;
            pi = sp + 1;
        } else {
            return false;
        }
    }
    while pi < p.len() && p[pi] == b'*' {
        pi += 1;
    }
    pi == p.len()
}

pub fn glob_hits(relative: &str, globs: &[String]) -> bool {
    let rel_lower = relative.to_lowercase();
    let parts: Vec<&str> = rel_lower.split('/').filter(|s| !s.is_empty()).collect();
    for glob in globs {
        if glob.len() > 200
            || glob.bytes().filter(|&b| b == b'{').count() > 2
            || glob.bytes().filter(|&b| b == b',').count() > 12
        {
            return true;
        }
        for candidate in brace_expand(glob) {
            let trimmed = candidate.trim_end_matches('/');
            let base = trimmed
                .rsplit('/')
                .next()
                .unwrap_or("")
                .to_lowercase()
                .replace("**", "*");
            if base.is_empty() || base == "*" || !SIMPLE_GLOB.is_match(&base) {
                return true;
            }
            if parts.iter().any(|part| fnmatch_simple(part, &base)) {
                return true;
            }
        }
    }
    false
}

/// What a search looks for. Too broad is safe, too narrow is not, so matching ignores case
/// and anything unclear matches every line.
#[derive(Clone)]
pub struct SearchPattern(Option<(String, FancyRegex)>);

impl SearchPattern {
    pub fn everything() -> Self {
        Self(None)
    }

    pub fn new(patterns: &[String], fixed: bool, extended: bool) -> Self {
        let mut parts = Vec::new();
        for pattern in patterns.iter().flat_map(|p| p.split('\n')) {
            // A shell variable: its value is unknown here.
            let unknown = pattern
                .split('$')
                .skip(1)
                .any(|rest| rest.starts_with(|c: char| c.is_alphanumeric() || matches!(c, '_' | '{' | '(')));
            if unknown {
                return Self(None);
            }
            parts.push(if fixed {
                regex::escape(pattern)
            } else if extended {
                pattern.to_string()
            } else {
                basic_to_extended(pattern)
            });
        }
        if parts.is_empty() {
            return Self(None);
        }
        let source = format!("(?im)(?:{})", parts.join(")|(?:"));
        Self(FancyRegex::new(&source).ok().map(|re| (source, re)))
    }

    pub fn key(&self) -> String {
        self.0.as_ref().map(|(source, _)| source.clone()).unwrap_or_default()
    }

    /// True when this is a readable file and the search prints nothing from it.
    pub fn misses(&self, path: &Path) -> bool {
        const MAX_BYTES: u64 = 4 * 1024 * 1024;
        self.0.is_some()
            && fs::metadata(path).is_ok_and(|m| m.is_file() && m.len() < MAX_BYTES)
            && fs::File::open(path).is_ok()
            && !self.hits(path)
    }

    /// True when the search would print something from this file. Its text is never shown.
    fn hits(&self, path: &Path) -> bool {
        const MAX_BYTES: u64 = 4 * 1024 * 1024;
        if !path.is_file() {
            return false;
        }
        let mut bytes = Vec::new();
        let read = fs::File::open(path).and_then(|f| f.take(MAX_BYTES).read_to_end(&mut bytes));
        if read.is_err() || bytes.contains(&0) {
            return false; // unreadable for the search too, or binary: no text is printed
        }
        match &self.0 {
            None => !bytes.is_empty(),
            Some((_, re)) => String::from_utf8_lossy(&bytes)
                .lines()
                .any(|line| re.is_match(line).unwrap_or(true)),
        }
    }
}

/// grep's basic syntax: `\|` is an operator and a bare `|` is text.
fn basic_to_extended(pattern: &str) -> String {
    let mut out = String::new();
    let mut chars = pattern.chars();
    let mut in_class = false;
    while let Some(c) = chars.next() {
        match c {
            '[' if !in_class => in_class = true,
            ']' if in_class => in_class = false,
            _ => {}
        }
        if in_class {
            out.push(c);
            continue;
        }
        match c {
            '\\' => match chars.next() {
                Some(n) if "|+?(){}".contains(n) => out.push(n),
                Some('<' | '>') => out.push_str(r"\b"),
                Some(n) => out.extend(['\\', n]),
                None => out.push_str(r"\\"),
            },
            '|' | '+' | '?' | '(' | ')' | '{' | '}' => out.extend(['\\', c]),
            _ => out.push(c),
        }
    }
    out
}

/// Whether the include and exclude globs leave a file in the search. The last match wins.
fn selected(relative: &str, globs: &[String]) -> bool {
    let lower = relative.to_lowercase();
    let mut verdict = None;
    for glob in globs.iter().filter(|g| !g.is_empty()) {
        let Some(exclude) = glob.strip_prefix('!') else {
            if glob_hits(relative, std::slice::from_ref(glob)) {
                verdict = Some(true);
            }
            continue;
        };
        // Trust an exclusion only when it names one path component exactly.
        let excluded = brace_expand(exclude).iter().any(|candidate| {
            let name = candidate.trim_start_matches("**/").trim_end_matches("/**").trim_end_matches('/').to_lowercase();
            SIMPLE_GLOB.is_match(&name) && lower.split('/').any(|part| fnmatch_simple(part, &name))
        });
        if excluded {
            verdict = Some(false);
        }
    }
    verdict.unwrap_or_else(|| globs.iter().all(|g| g.is_empty() || g.starts_with('!')))
}

/// One search, checked against the secret files it would open.
struct Search<'a> {
    scope: &'a Path,
    globs: &'a [String],
    pattern: &'a SearchPattern,
}

impl Search<'_> {
    fn leaks(&self, file: &Path) -> bool {
        let relative = file.strip_prefix(self.scope).unwrap_or(file).to_string_lossy();
        selected(&relative, self.globs) && self.pattern.hits(file)
    }
}

fn lexists(p: &Path) -> bool {
    fs::symlink_metadata(p).is_ok()
}

fn has_ignore_override(dir: &Path) -> bool {
    IGNORE_OVERRIDES.iter().any(|m| lexists(&dir.join(m)))
}

pub fn find_git_root(scope: &Path) -> Option<PathBuf> {
    let mut cur = scope;
    loop {
        if lexists(&cur.join(".git")) {
            return Some(cur.to_path_buf());
        }
        match cur.parent() {
            Some(p) if p != cur => cur = p,
            _ => return None,
        }
    }
}

/// Walk every file. A folder this cannot list, the search cannot read either.
fn walk_leaks(search: &Search, start: &Path, follow_links: bool, all_secret: bool) -> bool {
    let mut count = 0usize;
    let mut seen = HashSet::new();
    let mut stack = vec![start.to_path_buf()];
    while let Some(dir) = stack.pop() {
        if follow_links && !seen.insert(realpath_like_python(&dir)) {
            continue;
        }
        let Ok(entries) = fs::read_dir(&dir) else { continue };
        for entry in entries.flatten() {
            count += 1;
            if past_limit(count) {
                return false;
            }
            let child = entry.path();
            let Ok(ft) = entry.file_type() else { continue };
            if ft.is_symlink() && !follow_links {
                continue;
            }
            let is_dir = if ft.is_symlink() { child.is_dir() } else { ft.is_dir() };
            if is_dir {
                stack.push(child);
                continue;
            }
            let target = if ft.is_symlink() { realpath_like_python(&child) } else { child.clone() };
            let secret = |p: &Path| {
                let text = p.to_string_lossy();
                secret_name(&text) || matches_protected(&text.to_lowercase())
            };
            if (all_secret || secret(&child) || secret(&target)) && search.leaks(&child) {
                return true;
            }
        }
    }
    false
}

/// Fast, in-process gitignore-respecting scope validator (zero `git` subprocesses).
/// Uses ripgrep's own `ignore::gitignore::Gitignore` engine (case-sensitive).
/// Returns `Some(leaks)` if gitignore rules could be reliably evaluated, or `None`
/// to fall back to `walk_leaks`.
fn git_scope_leaks(search: &Search) -> Option<bool> {
    let scope = search.scope;
    let toplevel = find_git_root(scope)?;

    // Check ancestors above scope for .ignore / .rgignore (which override .gitignore in ripgrep).
    let mut anc = scope.parent();
    while let Some(a) = anc {
        if has_ignore_override(a) {
            return None;
        }
        anc = a.parent();
    }
    if has_ignore_override(scope) {
        return None;
    }

    // Build gitignore stack from toplevel down to scope (including .git/info/exclude and global gitignore).
    let mut ignore_stack: Vec<Gitignore> = Vec::new();

    // Global gitignore (if any)
    let (global_gi, _) = Gitignore::global();
    if !global_gi.is_empty() {
        ignore_stack.push(global_gi);
    }

    // .git/info/exclude
    let exclude_file = toplevel.join(".git/info/exclude");
    if exclude_file.is_file() {
        let mut b = GitignoreBuilder::new(&toplevel);
        b.case_insensitive(false).ok()?;
        b.add(&exclude_file);
        if let Ok(gi) = b.build() {
            if !gi.is_empty() {
                ignore_stack.push(gi);
            }
        }
    }

    // Walk path components from toplevel to scope, loading each .gitignore along the way
    // and checking if scope itself (or any intermediate directory) is ignored!
    let rel_to_top = scope.strip_prefix(&toplevel).ok()?;
    let mut cur = toplevel.clone();
    let add_dir_gitignore = |dir: &Path, stack: &mut Vec<Gitignore>| {
        let gi_path = dir.join(".gitignore");
        if gi_path.is_file() {
            let mut b = GitignoreBuilder::new(dir);
            let _ = b.case_insensitive(false);
            b.add(&gi_path);
            if let Ok(gi) = b.build() {
                if !gi.is_empty() {
                    stack.push(gi);
                }
            }
        }
    };
    add_dir_gitignore(&cur, &mut ignore_stack);

    for comp in rel_to_top.components() {
        cur.push(comp);
        if is_ignored(&ignore_stack, &cur, true) {
            // The scope itself is ignored: ripgrep searches it in full!
            return None;
        }
        add_dir_gitignore(&cur, &mut ignore_stack);
    }

    // DFS walk of scope respecting case-sensitive gitignore rules.
    let mut count = 0usize;
    fn dfs(
        search: &Search,
        dir: &Path,
        toplevel: &Path,
        stack: &mut Vec<Gitignore>,
        count: &mut usize,
    ) -> Option<bool> {
        if has_ignore_override(dir) {
            return None;
        }
        // Check for nested .git repository: ends the parent repo's ignore rules.
        if dir != toplevel && lexists(&dir.join(".git")) {
            return None;
        }

        let entries = fs::read_dir(dir).ok()?;
        let mut subdirs = Vec::new();

        for entry_res in entries {
            let entry = entry_res.ok()?;
            *count += 1;
            if past_limit(*count) {
                return Some(false);
            }
            let name = entry.file_name();
            let name_str = name.to_string_lossy();
            if name_str == ".git" {
                continue;
            }
            let child = entry.path();
            let ft = entry.file_type().ok()?;
            let is_dir = ft.is_dir() && !ft.is_symlink();

            if is_ignored(stack, &child, is_dir) {
                // Even in ignored directories, check if an immediate .ignore/.rgignore exists?
                // No: git ls-files --ignored --directory stops at the ignored directory itself.
                continue;
            }

            let child_str = child.to_string_lossy();
            if ft.is_symlink() {
                continue; // the search does not follow it
            }
            if is_dir {
                subdirs.push(child);
            } else if (secret_name(&child_str) || matches_protected(&child_str.to_lowercase()))
                && search.leaks(&child)
            {
                return Some(true);
            }
        }

        for sub in subdirs {
            let mut pushed = false;
            let gi_path = sub.join(".gitignore");
            if gi_path.is_file() {
                let mut b = GitignoreBuilder::new(&sub);
                let _ = b.case_insensitive(false);
                b.add(&gi_path);
                if let Ok(gi) = b.build() {
                    if !gi.is_empty() {
                        stack.push(gi);
                        pushed = true;
                    }
                }
            }
            let res = dfs(search, &sub, toplevel, stack, count);
            if pushed {
                stack.pop();
            }
            match res {
                Some(true) => return Some(true),
                None => return None,
                Some(false) => {}
            }
        }
        Some(false)
    }

    dfs(search, scope, &toplevel, &mut ignore_stack, &mut count)
}

fn is_ignored(stack: &[Gitignore], path: &Path, is_dir: bool) -> bool {
    // Check from innermost .gitignore outward (last match wins, matching git/ripgrep).
    for gi in stack.iter().rev() {
        let m = gi.matched(path, is_dir);
        if m.is_ignore() {
            return true;
        }
        if m.is_whitelist() {
            return false;
        }
    }
    false
}

/// Would this recursive search print text from a credential file?
pub fn search_leaks(
    path: &str,
    cwd: &str,
    respect_ignore: bool,
    follow_links: bool,
    globs: &[String],
    pattern: &SearchPattern,
) -> bool {
    let target_arg = if path.is_empty() { "." } else { path };
    let scope = realpath_like_python(&abspath_with_cwd(target_arg, cwd));
    if !scope.is_dir() {
        return false; // single files are checked by name
    }
    LazyLock::force(&DEADLINE);
    let search = Search { scope: &scope, globs, pattern };

    // Known credential files first, so a walk that hits its limit cannot miss them.
    let prefix = format!("{}/", scope.to_string_lossy().trim_end_matches('/').to_lowercase());
    let (files, dirs) = protected_locations();
    if files.iter().any(|f| f.starts_with(&prefix) && search.leaks(Path::new(f))) {
        return true;
    }
    let scope_dir = prefix.trim_end_matches('/');
    for dir in dirs {
        let inside = scope_dir == dir || scope_dir.starts_with(&format!("{dir}/"));
        let start = if inside { scope.as_path() } else { Path::new(dir) };
        if (inside || dir.starts_with(&prefix)) && walk_leaks(&search, start, follow_links, true) {
            return true;
        }
    }

    // An include glob makes ripgrep read files git ignores.
    let includes = globs.iter().any(|g| !g.is_empty() && !g.starts_with('!'));
    if respect_ignore && !follow_links && !includes {
        if let Some(verdict) = git_scope_leaks(&search) {
            return verdict;
        }
    }
    walk_leaks(&search, &scope, follow_links, false)
}
