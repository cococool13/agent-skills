use crate::secret::home_dir;
use regex::Regex;
use serde_json::{json, Map, Value};
use std::env;
use std::fs;
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::LazyLock;

const MAX_TRIES: u32 = 3;
const JUSTFILES: &[&str] = &["justfile", "Justfile", ".justfile"];
const GIT_ENV_STRIP: &[&str] = &[
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
];

static FILE_LINE_RE: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"[A-Za-z0-9_./-]+\.[A-Za-z]{1,6}:[0-9]+").unwrap());
static ERROR_RE: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"(?i)error|fail").unwrap());

fn clean_git_cmd() -> Command {
    let mut cmd = Command::new("git");
    for k in GIT_ENV_STRIP {
        cmd.env_remove(k);
    }
    cmd
}

fn detect_host(data: &Map<String, Value>) -> &'static str {
    if data.get("hookEventName").and_then(|v| v.as_str()) == Some("Stop")
        && (data.contains_key("terminationReason")
            || data.contains_key("executionNum")
            || data.contains_key("continuationActive"))
    {
        return "antigravity";
    }
    if data.get("hook_event_name").and_then(|v| v.as_str()) == Some("stop")
        || data.contains_key("cursor_version")
    {
        return "cursor";
    }
    "exit2"
}

fn allow_stop(host: &str, notice: &str) -> i32 {
    if host == "antigravity" {
        println!("{}", json!({"decision": "allow"}));
    } else if host == "cursor" {
        println!("{{}}");
    } else if !notice.is_empty() {
        println!("{}", json!({"systemMessage": notice}));
    }
    0
}

fn block_stop(host: &str, message: &str) -> i32 {
    if host == "antigravity" {
        println!("{}", json!({"decision": "continue", "reason": message}));
        return 0;
    }
    if host == "cursor" {
        println!("{}", json!({"followup_message": message}));
        return 0;
    }
    eprintln!("{}", message);
    2
}

fn state_file(sid: &str) -> PathBuf {
    let cache = env::var("XDG_CACHE_HOME")
        .ok()
        .filter(|s| !s.is_empty())
        .unwrap_or_else(|| format!("{}/.cache", home_dir()));
    let mut safe = String::new();
    let mut prev_bad = false;
    let src = if sid.is_empty() { "nosession" } else { sid };
    for ch in src.chars() {
        if ch.is_ascii_alphanumeric() || ch == '_' || ch == '.' || ch == '-' {
            safe.push(ch);
            prev_bad = false;
        } else if !prev_bad {
            safe.push('_');
            prev_bad = true;
        }
        if safe.len() >= 80 {
            break;
        }
    }
    if safe.is_empty() {
        safe.push_str("nosession");
    }
    PathBuf::from(cache).join("ci").join("stop").join(safe)
}

fn first_error_line(out: &str) -> String {
    let lines: Vec<&str> = out.lines().filter(|l| !l.trim().is_empty()).collect();
    for line in &lines {
        if FILE_LINE_RE.is_match(line) {
            return line.trim().to_string();
        }
    }
    for line in &lines {
        if ERROR_RE.is_match(line) {
            return line.trim().to_string();
        }
    }
    lines
        .last()
        .map(|s| s.trim().to_string())
        .unwrap_or_else(|| "just check-fast failed".to_string())
}

/// Fast in-process git root lookup (no `git rev-parse` fork).
fn find_git_root(cwd: &Path) -> Option<PathBuf> {
    let mut cur = cwd;
    loop {
        if fs::symlink_metadata(cur.join(".git")).is_ok() {
            return Some(cur.to_path_buf());
        }
        match cur.parent() {
            Some(p) if p != cur => cur = p,
            _ => return None,
        }
    }
}

fn which_just() -> Option<PathBuf> {
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        let candidate = dir.join("just");
        if candidate.is_file() {
            return Some(candidate);
        }
    }
    None
}

fn run_check(data: &Map<String, Value>) -> i32 {
    let host = detect_host(data);
    if host == "antigravity" {
        if let Some(reason) = data.get("terminationReason").and_then(|v| v.as_str()) {
            if !reason.is_empty() && reason != "NO_TOOL_CALL" {
                return allow_stop(host, "");
            }
        }
    }
    if host == "cursor" {
        if let Some(status) = data.get("status").and_then(|v| v.as_str()) {
            if status == "aborted" || status == "error" {
                return allow_stop(host, "");
            }
        }
    }

    let cwd_str = data
        .get("cwd")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
        .map(|s| s.to_string())
        .unwrap_or_else(|| {
            env::current_dir()
                .map(|p| p.to_string_lossy().into_owned())
                .unwrap_or_default()
        });
    let cwd = Path::new(&cwd_str);
    if !cwd.is_dir() {
        return allow_stop(host, "");
    }

    // Fast path: walk up for .git in-process (<0.05ms, zero subprocesses).
    let root = match find_git_root(cwd) {
        Some(r) => r,
        None => return allow_stop(host, ""),
    };

    // Fast path: if there's no justfile, we never need to run `git status` at all!
    if !JUSTFILES.iter().any(|name| root.join(name).is_file()) {
        return allow_stop(host, "");
    }

    let just_bin = match which_just() {
        Some(b) => b,
        None => return allow_stop(host, ""),
    };

    let sid = data
        .get("session_id")
        .or_else(|| data.get("sessionId"))
        .or_else(|| data.get("conversation_id"))
        .or_else(|| data.get("conversationId"))
        .and_then(|v| v.as_str())
        .unwrap_or("nosession");
    let st = state_file(sid);

    let dirty = match clean_git_cmd()
        .arg("-C")
        .arg(&root)
        .args(["status", "--porcelain"])
        .output()
    {
        Ok(o) => o,
        Err(_) => return allow_stop(host, ""),
    };
    if !dirty.status.success() || String::from_utf8_lossy(&dirty.stdout).trim().is_empty() {
        let _ = fs::remove_file(&st);
        return allow_stop(host, "");
    }

    let summary = match Command::new(&just_bin)
        .arg("--summary")
        .current_dir(&root)
        .output()
    {
        Ok(o) => o,
        Err(_) => return allow_stop(host, ""),
    };

    let out = if summary.status.success() {
        let stdout = String::from_utf8_lossy(&summary.stdout);
        if !stdout.split_whitespace().any(|r| r == "check-fast") {
            return allow_stop(host, "");
        }
        let res = match Command::new(&just_bin)
            .arg("check-fast")
            .current_dir(&root)
            .output()
        {
            Ok(o) => o,
            Err(_) => return allow_stop(host, ""),
        };
        if res.status.success() {
            let _ = fs::remove_file(&st);
            return allow_stop(host, "");
        }
        join_out(&res.stdout, &res.stderr)
    } else {
        join_out(&summary.stdout, &summary.stderr)
    };

    if let Some(parent) = st.parent() {
        let _ = fs::create_dir_all(parent);
    }
    let prev: u32 = fs::read_to_string(&st)
        .ok()
        .and_then(|s| s.trim().parse().ok())
        .unwrap_or(0);
    let tries = prev + 1;
    if tries >= MAX_TRIES {
        let _ = fs::remove_file(&st);
        return allow_stop(
            host,
            &format!(
                "UNVERIFIED: just check-fast still fails after {} tries. Say so plainly; do not claim done.",
                MAX_TRIES
            ),
        );
    }

    let _ = fs::write(&st, tries.to_string());
    let first = first_error_line(&out);
    let lines: Vec<&str> = out.lines().collect();
    let tail_start = lines.len().saturating_sub(30);
    let tail = lines[tail_start..].join("\n");
    let msg = format!(
        "just check-fast failed (try {} of {}). First error: {}\n\
         Fix it, then rerun: just check-fast\n\
         --- last 30 lines ---\n{}",
        tries, MAX_TRIES, first, tail
    );
    block_stop(host, &msg)
}

fn join_out(stdout: &[u8], stderr: &[u8]) -> String {
    let s1 = String::from_utf8_lossy(stdout);
    let s2 = String::from_utf8_lossy(stderr);
    let sep = if !s1.is_empty() && !s2.is_empty() {
        "\n"
    } else {
        ""
    };
    format!("{}{}{}", s1, sep, s2).trim().to_string()
}

fn selftest() -> i32 {
    if which_just().is_none() {
        println!("stop-check selftest: skipped (no just)");
        return 0;
    }
    let exe = env::current_exe().expect("current_exe");
    let tmp = env::temp_dir().join(format!("stop-check-selftest-{}", std::process::id()));
    let _ = fs::remove_dir_all(&tmp);
    let repo = tmp.join("repo");
    fs::create_dir_all(&repo).unwrap();
    let cache = tmp.join("cache");

    let run_git = |args: &[&str]| {
        let mut cmd = clean_git_cmd();
        cmd.arg("-C").arg(&repo).args(args);
        assert!(cmd.status().unwrap().success(), "git {:?} failed", args);
    };
    run_git(&["init", "-q", "-b", "main"]);
    fs::write(
        repo.join("justfile"),
        "check-fast:\n    echo \"x.ts:3: error: nope\"; false\n",
    )
    .unwrap();
    run_git(&["add", "-A"]);
    run_git(&[
        "-c",
        "user.email=t@t",
        "-c",
        "user.name=t",
        "commit",
        "-qm",
        "init",
    ]);

    let invoke = |payload: Value| {
        let mut cmd = Command::new(&exe);
        cmd.arg("stop-check");
        for k in GIT_ENV_STRIP {
            cmd.env_remove(k);
        }
        cmd.env("XDG_CACHE_HOME", &cache);
        cmd.stdin(std::process::Stdio::piped())
            .stdout(std::process::Stdio::piped())
            .stderr(std::process::Stdio::piped());
        let mut child = cmd.spawn().unwrap();
        use std::io::Write;
        child
            .stdin
            .take()
            .unwrap()
            .write_all(payload.to_string().as_bytes())
            .unwrap();
        child.wait_with_output().unwrap()
    };

    // Clean tree passes immediately
    let r = invoke(json!({"session_id": "s1", "cwd": repo}));
    assert!(r.status.success() && String::from_utf8_lossy(&r.stdout).trim().is_empty());

    // Dirty tree fails -> tries 1 and 2 exit 2, try 3 gives up with UNVERIFIED
    fs::write(repo.join("dirty.txt"), "x\n").unwrap();
    let r1 = invoke(json!({"session_id": "s1", "cwd": repo}));
    let err1 = String::from_utf8_lossy(&r1.stderr);
    assert_eq!(r1.status.code(), Some(2));
    assert!(err1.contains("try 1 of 3") && err1.contains("x.ts:3"));

    let r2 = invoke(json!({"session_id": "s1", "cwd": repo}));
    assert_eq!(r2.status.code(), Some(2));
    assert!(String::from_utf8_lossy(&r2.stderr).contains("try 2 of 3"));

    let r3 = invoke(json!({"session_id": "s1", "cwd": repo}));
    assert!(r3.status.success());
    assert!(String::from_utf8_lossy(&r3.stdout).contains("UNVERIFIED"));

    // Cursor format
    let rc = invoke(json!({"hook_event_name": "stop", "conversation_id": "c1", "cwd": repo}));
    let out_c: Value = serde_json::from_slice(&rc.stdout).unwrap();
    assert!(rc.status.success() && out_c.get("followup_message").is_some());

    // Antigravity format
    let ra = invoke(json!({"hookEventName": "Stop", "conversationId": "a1", "terminationReason": "NO_TOOL_CALL", "cwd": repo}));
    let out_a: Value = serde_json::from_slice(&ra.stdout).unwrap();
    assert!(ra.status.success() && out_a["decision"] == "continue" && out_a["reason"].as_str().unwrap_or("").contains("x.ts:3"));

    let ra_cancel = invoke(json!({"hookEventName": "Stop", "conversationId": "a1", "terminationReason": "USER_CANCELED", "cwd": repo}));
    let out_ac: Value = serde_json::from_slice(&ra_cancel.stdout).unwrap();
    assert!(ra_cancel.status.success() && out_ac == json!({"decision": "allow"}));

    // Passing check-fast allows stop
    fs::write(repo.join("justfile"), "check-fast:\n    true\n").unwrap();
    let rp = invoke(json!({"session_id": "s2", "cwd": repo}));
    assert!(rp.status.success() && String::from_utf8_lossy(&rp.stdout).trim().is_empty());

    // Broken justfile blocks
    fs::write(repo.join("justfile"), "broken: [\n").unwrap();
    let rb = invoke(json!({"session_id": "s3", "cwd": repo}));
    assert_eq!(rb.status.code(), Some(2));

    let _ = fs::remove_dir_all(&tmp);
    println!("stop-check selftest: ok");
    0
}

pub fn run(args: &[String]) -> i32 {
    if args.iter().any(|a| a == "--selftest") {
        return selftest();
    }
    let mut raw = String::new();
    let data = if io::stdin().read_to_string(&mut raw).is_ok() && !raw.trim().is_empty() {
        serde_json::from_str::<Value>(&raw)
            .ok()
            .and_then(|v| v.as_object().cloned())
            .unwrap_or_default()
    } else {
        Map::new()
    };
    run_check(&data)
}
