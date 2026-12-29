use crate::secret::{
    abspath_with_cwd, protected_path, realpath_like_python, search_leaks, secret_name,
    SearchPattern, SCOPE_REASON,
};
use serde_json::{json, Map, Value};
use std::env;
use std::io::{self, Read};
use std::path::Path;

const SEARCH_TOOLS: &[&str] = &["grep", "search", "grep_search", "find_by_name"];

const PATH_KEYS: &[&str] = &[
    "filePath",
    "file_path",
    "path",
    "file",
    "target_file",
    "Path",
    "AbsolutePath",
    "SearchPath",
    "SearchDirectory",
];

fn tool_input(data: &Map<String, Value>) -> Result<&Map<String, Value>, &'static str> {
    if let Some(tc) = data.get("toolCall").and_then(|v| v.as_object()) {
        match tc.get("args") {
            Some(Value::Object(m)) => return Ok(m),
            None => return Ok(empty_map()),
            _ => return Err("tool input is not an object"),
        }
    }
    let raw = data.get("toolInput").or_else(|| data.get("tool_input"));
    match raw {
        Some(Value::Object(m)) => Ok(m),
        None => Ok(empty_map()),
        _ => Err("tool input is not an object"),
    }
}

fn empty_map() -> &'static Map<String, Value> {
    static EMPTY: std::sync::LazyLock<Map<String, Value>> = std::sync::LazyLock::new(Map::new);
    &EMPTY
}

fn extract_path(data: &Map<String, Value>, ti: &Map<String, Value>) -> Result<String, &'static str> {
    for &key in PATH_KEYS {
        let val = data.get(key).filter(|v| !is_falsy(v)).or_else(|| ti.get(key).filter(|v| !is_falsy(v)));
        if let Some(v) = val {
            match v.as_str() {
                Some(s) => return Ok(s.to_string()),
                None => return Err("path is not a string"),
            }
        }
    }
    Ok(String::new())
}

fn is_falsy(v: &Value) -> bool {
    match v {
        Value::Null => true,
        Value::Bool(b) => !b,
        Value::String(s) => s.is_empty(),
        Value::Array(a) => a.is_empty(),
        Value::Object(m) => m.is_empty(),
        Value::Number(n) => n.as_f64() == Some(0.0),
    }
}

fn emit(decision: &str, reason: &str, user_msg: &str, structured: bool, antigravity: bool) {
    if antigravity {
        let out = if decision != "allow" {
            json!({"decision": decision, "reason": reason})
        } else {
            json!({"decision": decision})
        };
        println!("{}", out);
        return;
    }
    if structured {
        if decision != "allow" {
            let out = json!({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": reason,
                }
            });
            println!("{}", out);
        }
        return;
    }
    let out = if decision != "allow" {
        json!({
            "permission": decision,
            "user_message": user_msg,
            "agent_message": reason,
        })
    } else {
        json!({"permission": decision})
    };
    println!("{}", out);
}

pub fn run(_args: &[String]) -> i32 {
    let mut raw = String::new();
    if io::stdin().read_to_string(&mut raw).is_err() {
        eprintln!("deny-env-read: blocked, hook error: IOError");
        return 2;
    }
    let parsed: Value = match serde_json::from_str(&raw) {
        Ok(v) => v,
        Err(_) => {
            eprintln!("deny-env-read: blocked, hook error: JSONDecodeError");
            return 2;
        }
    };
    let data = match parsed.as_object() {
        Some(m) => m,
        None => {
            eprintln!("deny-env-read: blocked, hook error: ValueError");
            return 2;
        }
    };

    let antigravity = data.get("toolCall").and_then(|v| v.as_object()).is_some()
        && data.get("hookEventName").and_then(|v| v.as_str()) == Some("PreToolUse");
    let structured = data.get("hook_event_name").and_then(|v| v.as_str()) == Some("PreToolUse")
        || (data.get("hookEventName").and_then(|v| v.as_str()) == Some("PreToolUse")
            && !antigravity);

    if data.get("toolInputTruncated") == Some(&Value::Bool(true))
        || data.get("tool_input_truncated") == Some(&Value::Bool(true))
    {
        let reason = "Tool input was truncated, so the guard cannot see the whole path.";
        emit("deny", reason, reason, structured, antigravity);
        return 0;
    }

    let tool = if antigravity {
        data.get("toolCall")
            .and_then(|v| v.get("name"))
            .and_then(|v| v.as_str())
    } else {
        None
    }
    .or_else(|| data.get("tool_name").and_then(|v| v.as_str()))
    .or_else(|| data.get("toolName").and_then(|v| v.as_str()))
    .unwrap_or("")
    .to_lowercase();

    let ti = match tool_input(data) {
        Ok(m) => m,
        Err(_) => {
            eprintln!("deny-env-read: blocked, invalid read input");
            return 2;
        }
    };

    let path = match extract_path(data, ti) {
        Ok(p) => p,
        Err(_) => {
            eprintln!("deny-env-read: blocked, invalid read input");
            return 2;
        }
    };
    if path.is_empty() && !SEARCH_TOOLS.contains(&tool.as_str()) {
        eprintln!("deny-env-read: blocked, invalid read input");
        return 2;
    }

    let cwd = match data.get("cwd") {
        None => env::current_dir()
            .map(|p| p.to_string_lossy().into_owned())
            .unwrap_or_default(),
        Some(Value::String(s)) => {
            if s.is_empty() {
                env::current_dir()
                    .map(|p| p.to_string_lossy().into_owned())
                    .unwrap_or_default()
            } else {
                s.clone()
            }
        }
        _ => {
            eprintln!("deny-env-read: blocked, invalid read input");
            return 2;
        }
    };

    let base = Path::new(&path)
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or("");
    let resolved = realpath_like_python(&abspath_with_cwd(&path, &cwd));
    let resolved_str = resolved.to_string_lossy();

    let mut deny = protected_path(&path, &cwd) || secret_name(&path) || secret_name(&resolved_str);
    let mut reason = "This would show a secret file. Check that it exists, or its key names (jq keys, grep -c), without printing values.";

    if !deny && SEARCH_TOOLS.contains(&tool.as_str()) {
        let mut globs = Vec::new();
        for key in &["glob", "include", "Includes"] {
            if let Some(v) = ti.get(*key) {
                if !is_falsy(v) {
                    if let Some(s) = v.as_str() {
                        globs.push(s.to_string());
                    } else {
                        globs.push(v.to_string());
                    }
                }
            }
        }
        let pattern = match ["pattern", "query", "Query"].iter().find_map(|k| ti.get(*k)).and_then(|v| v.as_str()) {
            _ if tool == "find_by_name" => None, // lists names, never contents
            Some(text) => Some(SearchPattern::new(&[text.to_string()], false, true)),
            None => Some(SearchPattern::everything()),
        };
        if pattern.is_some_and(|p| search_leaks(&path, &cwd, true, false, &globs, &p)) {
            deny = true;
            reason = SCOPE_REASON;
        }
    }

    if deny {
        let user_msg = format!("Blocked read of secret-like file: {}", base);
        emit("deny", reason, &user_msg, structured, antigravity);
    } else {
        emit("allow", "", "", structured, antigravity);
    }
    0
}
