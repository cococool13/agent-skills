use crate::secret::{home_dir, realpath_like_python};
use serde_json::json;
use sha2::{Digest, Sha256};
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt};
use std::path::{Path, PathBuf};
use std::process;
use std::time::{SystemTime, UNIX_EPOCH};

pub fn run(args: &[String]) -> i32 {
    let mut cwd: Option<String> = None;
    let mut command: Option<String> = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--cwd" if i + 1 < args.len() => {
                cwd = Some(args[i + 1].clone());
                i += 2;
            }
            "--command" if i + 1 < args.len() => {
                command = Some(args[i + 1].clone());
                i += 2;
            }
            s if s.starts_with("--cwd=") => {
                cwd = Some(s["--cwd=".len()..].to_string());
                i += 1;
            }
            s if s.starts_with("--command=") => {
                command = Some(s["--command=".len()..].to_string());
                i += 1;
            }
            _ => i += 1,
        }
    }

    let (cwd, command) = match (cwd, command) {
        (Some(c), Some(cmd)) => (c, cmd),
        _ => {
            eprintln!("error: --cwd and --command are required");
            return 2;
        }
    };

    if !Path::new(&cwd).is_absolute() || command.trim().is_empty() {
        eprintln!("error: cwd must be absolute and command must be non-empty");
        return 2;
    }

    let canonical = realpath_like_python(Path::new(&cwd));
    let mut hasher = Sha256::new();
    hasher.update(canonical.to_string_lossy().as_bytes());
    hasher.update(b"\0");
    hasher.update(command.as_bytes());
    let key = hex::encode(hasher.finalize());

    let dir = PathBuf::from(home_dir()).join(".agents/hooks/approvals");
    if let Err(e) = fs::DirBuilder::new().recursive(true).mode(0o700).create(&dir) {
        eprintln!("error: {}", e);
        return 2;
    }
    let _ = fs::set_permissions(&dir, fs::Permissions::from_mode(0o700));

    let target = dir.join(format!("{}.json", key));
    let tmp = dir.join(format!(".{}.{}.tmp", key, process::id()));

    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0);
    let data = json!({
        "command_hash": key,
        "expires_at": now + 600.0,
    })
    .to_string();

    let res = (|| -> std::io::Result<()> {
        let mut f = OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(&tmp)?;
        f.write_all(data.as_bytes())?;
        drop(f);
        fs::rename(&tmp, &target)?;
        fs::set_permissions(&target, fs::Permissions::from_mode(0o600))?;
        Ok(())
    })();

    if let Err(e) = res {
        let _ = fs::remove_file(&tmp);
        eprintln!("error: {}", e);
        return 2;
    }

    println!("One-use approval recorded for this exact command and directory (10 minutes).");
    0
}
