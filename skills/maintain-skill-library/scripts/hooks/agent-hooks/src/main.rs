mod approve_once;
mod deny_read;
mod guard_shell;
mod lint_dirty;
mod secret;
mod session_budget;
mod stop_check;

use std::env;
use std::path::Path;
use std::process;

fn dispatch_name() -> (String, Vec<String>) {
    let args: Vec<String> = env::args().collect();
    let argv0 = args.first().map(|s| s.as_str()).unwrap_or("agent-hooks");
    let base = Path::new(argv0)
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or("agent-hooks");

    match base {
        "guard-shell" | "guard-shell.py" => ("guard-shell".to_string(), args[1..].to_vec()),
        "deny-env-read" | "deny-env-read.py" => ("deny-env-read".to_string(), args[1..].to_vec()),
        "stop-check" | "stop-check.py" => ("stop-check".to_string(), args[1..].to_vec()),
        "session-budget" | "session-budget.py" => {
            ("session-budget".to_string(), args[1..].to_vec())
        }
        "approve-once" | "approve-once.py" => ("approve-once".to_string(), args[1..].to_vec()),
        "lint-dirty" | "lint-dirty.py" => ("lint-dirty".to_string(), args[1..].to_vec()),
        _ => {
            if let Some(sub) = args.get(1) {
                (sub.clone(), args[2..].to_vec())
            } else {
                ("help".to_string(), Vec::new())
            }
        }
    }
}

fn main() {
    let (cmd, rest) = dispatch_name();
    let code = match cmd.as_str() {
        "guard-shell" | "guard-shell.py" => guard_shell::run(&rest),
        "deny-env-read" | "deny-env-read.py" => deny_read::run(&rest),
        "stop-check" | "stop-check.py" => stop_check::run(&rest),
        "session-budget" | "session-budget.py" => session_budget::run(&rest),
        "approve-once" | "approve-once.py" => approve_once::run(&rest),
        "lint-dirty" | "lint-dirty.py" => lint_dirty::run(&rest),
        "--version" | "-V" | "version" => {
            println!("agent-hooks {}", env!("CARGO_PKG_VERSION"));
            0
        }
        _ => {
            eprintln!(
                "Usage: agent-hooks <guard-shell|deny-env-read|stop-check|session-budget|approve-once|lint-dirty> [args...]"
            );
            2
        }
    };
    process::exit(code);
}
