use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::env;
use std::fs::{self, OpenOptions};
use std::io::{self, Read, Write};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt};
use std::path::PathBuf;
use std::process;

const CALL_LIMIT: u64 = 300;
const COMPACT_LIMIT: u64 = 2;

#[derive(Default, Serialize, Deserialize)]
struct State {
    #[serde(default)]
    calls: u64,
    #[serde(default)]
    compactions: u64,
    #[serde(default)]
    warned_calls: bool,
    #[serde(default)]
    warned_compact: bool,
}

fn format_line(why: &str) -> String {
    format!(
        "Session budget: {} so far. This is a resource signal, not a stop: compaction carries \
         the work forward, so keep going until the task is done. Hand off to a fresh session only when \
         the user asks or the remaining work no longer needs this context.",
        why
    )
}

fn state_path(session_id: &str) -> PathBuf {
    let safe: String = session_id
        .chars()
        .map(|c| {
            if c.is_ascii_alphanumeric() || c == '_' || c == '-' {
                c
            } else {
                '_'
            }
        })
        .take(80)
        .collect();
    let safe = if safe.is_empty() {
        "unknown".to_string()
    } else {
        safe
    };
    let root = env::temp_dir().join("claude-session-budget");
    let _ = fs::DirBuilder::new().recursive(true).mode(0o700).create(&root);
    root.join(format!("{}.json", safe))
}

fn atomic_write(path: &PathBuf, content: &[u8]) -> io::Result<()> {
    let parent = path.parent().unwrap_or_else(|| std::path::Path::new("/tmp"));
    let fname = path
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or("state.json");
    let tmp = parent.join(format!(".{}.{}.tmp", fname, process::id()));
    let mut f = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(true)
        .mode(0o600)
        .open(&tmp)?;
    f.write_all(content)?;
    drop(f);
    fs::rename(&tmp, path)
}

fn handle(data: &Value) -> Option<Value> {
    let event = data.get("hook_event_name")?.as_str()?;
    if !matches!(event, "PreCompact" | "PostToolUse") {
        return None;
    }
    let sid = data
        .get("session_id")
        .and_then(|v| v.as_str())
        .unwrap_or("");
    let path = state_path(sid);
    // Lock a stable sibling: atomic rename replaces the state inode.
    let lock = OpenOptions::new().create(true).truncate(false).write(true)
        .mode(0o600).open(path.with_extension("lock")).ok()?;
    lock.lock().ok()?;
    let mut state: State = fs::read_to_string(&path)
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default();

    let mut message: Option<String> = None;

    if event == "PreCompact" {
        state.compactions += 1;
    } else {
        state.calls += 1;
        if state.calls > CALL_LIMIT && !state.warned_calls {
            state.warned_calls = true;
            message = Some(format_line(&format!("{} tool calls", state.calls)));
        } else if state.compactions >= COMPACT_LIMIT && !state.warned_compact {
            state.warned_compact = true;
            message = Some(format_line(&format!("{} compactions", state.compactions)));
        }
    }

    if let Ok(bytes) = serde_json::to_vec(&state) {
        let _ = atomic_write(&path, &bytes);
    }

    message.map(|m| {
        json!({
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": m,
            }
        })
    })
}

fn selftest() -> i32 {
    let sid = format!("selftest-{}", process::id());
    for i in 0..CALL_LIMIT {
        let out = handle(&json!({"session_id": sid, "hook_event_name": "PostToolUse"}));
        assert!(out.is_none(), "warned too early at {}", i);
    }
    let out301 = handle(&json!({"session_id": sid, "hook_event_name": "PostToolUse"}))
        .expect("should warn at 301");
    let ctx = out301["hookSpecificOutput"]["additionalContext"]
        .as_str()
        .unwrap_or("");
    assert!(ctx.starts_with("Session budget: 301 tool calls"), "got {}", ctx);
    let out302 = handle(&json!({"session_id": sid, "hook_event_name": "PostToolUse"}));
    assert!(out302.is_none(), "warned twice");

    let sid2 = format!("{}-c", sid);
    handle(&json!({"session_id": sid2, "hook_event_name": "PreCompact"}));
    assert!(handle(&json!({"session_id": sid2, "hook_event_name": "PostToolUse"})).is_none());
    handle(&json!({"session_id": sid2, "hook_event_name": "PreCompact"}));
    let out_c = handle(&json!({"session_id": sid2, "hook_event_name": "PostToolUse"}))
        .expect("should warn at 2 compactions");
    assert!(out_c["hookSpecificOutput"]["additionalContext"]
        .as_str()
        .unwrap_or("")
        .contains("2 compactions"));

    for id in [&sid, &sid2] {
        let path = state_path(id);
        let _ = fs::remove_file(path.with_extension("lock"));
        let _ = fs::remove_file(path);
    }
    println!("session-budget selftest: ok");
    0
}

pub fn run(args: &[String]) -> i32 {
    if args.iter().any(|a| a == "--selftest") {
        return selftest();
    }
    let mut raw = String::new();
    if io::stdin().read_to_string(&mut raw).is_ok() {
        if let Ok(val) = serde_json::from_str::<Value>(&raw) {
            if val.is_object() {
                if let Some(out) = handle(&val) {
                    println!("{}", out);
                }
            }
        }
    }
    0 // non-blocking by design
}
