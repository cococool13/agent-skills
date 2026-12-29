use serde_json::{json, Value};
use std::collections::HashMap;
use std::env;
use std::fs;
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::process::{self, Command};

const MAX_FILES: usize = 40;
const MAX_LINES: usize = 15;
const BIOME_EXTS: &[&str] = &[
    "js", "jsx", "ts", "tsx", "mjs", "cjs", "json", "jsonc", "css",
];

fn has_config(path: &Path, root: &Path, names: &[&str]) -> bool {
    let mut cur = match path.parent() {
        Some(p) => p,
        None => return false,
    };
    loop {
        if names.iter().any(|n| cur.join(n).is_file()) {
            return true;
        }
        if cur == root {
            return false;
        }
        match cur.parent() {
            Some(p) if p != cur => cur = p,
            _ => return false,
        }
    }
}

fn find_in_path(bin: &str) -> Option<PathBuf> {
    let path_var = env::var_os("PATH")?;
    for dir in env::split_paths(&path_var) {
        let candidate = dir.join(bin);
        if candidate.is_file() {
            return Some(candidate);
        }
    }
    None
}

fn find_biome(root: &Path) -> Option<PathBuf> {
    let local = root.join("node_modules/.bin/biome");
    if local.is_file() {
        return Some(local);
    }
    find_in_path("biome")
}

fn find_ty() -> Option<PathBuf> {
    if let Some(p) = find_in_path("ty") {
        return Some(p);
    }
    let home = env::var_os("HOME")?;
    let local = PathBuf::from(home).join(".local/bin/ty");
    if local.is_file() {
        Some(local)
    } else {
        None
    }
}

#[derive(Default)]
struct Targets {
    ruff: Vec<PathBuf>,
    ty: Vec<PathBuf>,
    biome: Vec<PathBuf>,
}

fn dirty_files(cwd: &Path) -> Option<(PathBuf, Targets)> {
    let root = crate::secret::find_git_root(&cwd.canonicalize().ok()?)?;
    let status_out = crate::stop_check::clean_git_cmd()
        .args([
            "--no-optional-locks",
            "status",
            "--porcelain",
            "-z",
            "--untracked-files=all",
        ])
        .current_dir(&root)
        .output()
        .ok()?;
    if !status_out.status.success() {
        return None;
    }

    let mut entries = status_out.stdout.split(|&b| b == 0);
    let mut files = Targets::default();
    let mut configs = HashMap::new();
    let mut count = 0;
    while count < MAX_FILES {
        let Some(entry) = entries.next() else { break };
        if entry.len() < 4 {
            continue;
        }
        let status = &entry[..2];
        if status.contains(&b'R') || status.contains(&b'C') {
            entries.next(); // -z puts the old name next
        }
        if status[0] == b'D' || status[1] == b'D' {
            continue;
        }
        let Ok(name) = std::str::from_utf8(&entry[3..]) else {
            continue;
        };
        let path = Path::new(name);
        let Some(ext) = path.extension().and_then(|s| s.to_str()) else {
            continue;
        };
        let python = ext.eq_ignore_ascii_case("py");
        if !(python || BIOME_EXTS.contains(&ext.to_ascii_lowercase().as_str()))
            || path.components().any(|c| c.as_os_str() == "node_modules")
        {
            continue;
        }
        let dir = path.parent()?;
        let (ruff, ty, biome) = *configs.entry(dir).or_insert_with(|| {
            let file = root.join(path);
            (
                has_config(&file, &root, &["ruff.toml", ".ruff.toml", "pyproject.toml"]),
                has_config(&file, &root, &["ty.toml", "pyproject.toml"]),
                has_config(&file, &root, &["biome.json", "biome.jsonc"]),
            )
        });
        if !(if python { ruff || ty } else { biome }) {
            continue;
        }
        let file = root.join(path);
        if !file.is_file() {
            continue;
        }
        count += 1;
        if python {
            if ruff {
                files.ruff.push(file.clone());
            }
            if ty {
                files.ty.push(file);
            }
        } else {
            files.biome.push(file);
        }
    }
    Some((root, files))
}

fn lint(cwd: &Path) -> Vec<String> {
    let Some((root, files)) = dirty_files(cwd) else {
        return Vec::new();
    };
    let mut errors = Vec::new();
    if !files.ruff.is_empty() {
        if let Some(ruff) = find_in_path("ruff") {
            let mut cmd = Command::new(ruff);
            cmd.args(["check", "--output-format", "concise", "--no-fix"])
                .current_dir(&root);
            for f in &files.ruff {
                cmd.arg(f);
            }
            if let Ok(out) = cmd.output() {
                for line in String::from_utf8_lossy(&out.stdout).lines() {
                    let s = line.trim();
                    if !s.is_empty()
                        && !s.starts_with("Found ")
                        && !s.starts_with("[*]")
                        && !s.starts_with("help:")
                    {
                        errors.push(s.to_string());
                    }
                }
            }
        }
    }

    if !files.ty.is_empty() {
        if let Some(ty) = find_ty() {
            let mut cmd = Command::new(ty);
            cmd.args(["check", "--output-format", "concise"])
                .current_dir(&root);
            for f in &files.ty {
                cmd.arg(f);
            }
            if let Ok(out) = cmd.output() {
                if !out.status.success() {
                    for line in String::from_utf8_lossy(&out.stdout).lines() {
                        let s = line.trim();
                        if !s.is_empty()
                            && !s.starts_with("Found ")
                            && !s.starts_with("All checks passed")
                            && !s.starts_with("help:")
                        {
                            errors.push(s.to_string());
                        }
                    }
                }
            }
        }
    }

    if !files.biome.is_empty() {
        if let Some(biome) = find_biome(&root) {
            let mut cmd = Command::new(biome);
            cmd.args([
                "check",
                "--diagnostic-level=error",
                "--no-errors-on-unmatched",
            ])
            .current_dir(&root);
            for f in &files.biome {
                cmd.arg(f);
            }
            if let Ok(out) = cmd.output() {
                if !out.status.success() {
                    let combined = format!(
                        "{}\n{}",
                        String::from_utf8_lossy(&out.stdout),
                        String::from_utf8_lossy(&out.stderr)
                    );
                    for line in combined.lines() {
                        let s = line.trim();
                        if !s.is_empty()
                            && (s.to_ascii_lowercase().contains("error")
                                || s.contains("lint/")
                                || s.contains(':'))
                        {
                            errors.push(s.to_string());
                        }
                    }
                }
            }
        }
    }

    errors
}

fn selftest() -> i32 {
    if find_in_path("ruff").is_none() {
        println!("lint-dirty selftest: skipped (no ruff)");
        return 0;
    }
    let dir = env::temp_dir().join(format!("lint-dirty-selftest-{}", process::id()));
    let _ = fs::remove_dir_all(&dir);
    if fs::create_dir_all(&dir).is_err() {
        eprintln!("lint-dirty selftest: failed to create temp dir");
        return 1;
    }
    let ok = (|| -> Result<(), String> {
        let init = Command::new("git")
            .args(["init", "-q"])
            .arg(&dir)
            .status()
            .map_err(|e| format!("git init failed: {}", e))?;
        if !init.success() {
            return Err("git init returned nonzero".into());
        }
        for i in 0..MAX_FILES {
            for ext in ["txt", "ts"] {
                fs::write(dir.join(format!("a{i}.{ext}")), "").map_err(|e| e.to_string())?;
            }
        }
        fs::write(dir.join("ruff.toml"), "").map_err(|e| e.to_string())?;
        fs::write(dir.join("bad.py"), "import os\n").map_err(|e| e.to_string())?;
        fs::write(dir.join("good.py"), "print(1)\n").map_err(|e| e.to_string())?;
        let errors = lint(&dir);
        if errors.len() != 1 || !errors[0].contains("bad.py") || !errors[0].contains("F401") {
            return Err(format!("unexpected errors: {:?}", errors));
        }
        Ok(())
    })();
    let _ = fs::remove_dir_all(&dir);
    if ok.is_ok() && find_ty().is_some() {
        let ty_dir = env::temp_dir().join(format!("lint-dirty-ty-selftest-{}", process::id()));
        let _ = fs::remove_dir_all(&ty_dir);
        let ty_ok = (|| -> Result<(), String> {
            fs::create_dir_all(&ty_dir).map_err(|e| e.to_string())?;
            let init = Command::new("git")
                .args(["init", "-q"])
                .arg(&ty_dir)
                .status()
                .map_err(|e| format!("git init failed: {}", e))?;
            if !init.success() {
                return Err("git init returned nonzero".into());
            }
            fs::write(ty_dir.join("ty.toml"), "").map_err(|e| e.to_string())?;
            fs::write(ty_dir.join("bad.py"), "x: int = \"bad\"\n").map_err(|e| e.to_string())?;
            fs::write(ty_dir.join("good.py"), "y: int = 1\n").map_err(|e| e.to_string())?;
            let errors = lint(&ty_dir);
            if errors.len() != 1
                || !errors[0].contains("bad.py")
                || !errors[0].contains("invalid-assignment")
            {
                return Err(format!("unexpected ty errors: {:?}", errors));
            }
            Ok(())
        })();
        let _ = fs::remove_dir_all(&ty_dir);
        if let Err(msg) = ty_ok {
            eprintln!("lint-dirty selftest FAIL (ty): {}", msg);
            return 1;
        }
    }
    match ok {
        Ok(()) => {
            println!("lint-dirty selftest: ok");
            0
        }
        Err(msg) => {
            eprintln!("lint-dirty selftest FAIL: {}", msg);
            1
        }
    }
}

pub fn run(args: &[String]) -> i32 {
    if args.iter().any(|a| a == "--selftest") {
        return selftest();
    }
    let mut raw = String::new();
    if io::stdin().read_to_string(&mut raw).is_err() {
        return 0;
    }
    let data: Value = match serde_json::from_str(&raw) {
        Ok(v) => v,
        Err(_) => return 0,
    };
    if data
        .get("stop_hook_active")
        .and_then(|v| v.as_bool())
        .unwrap_or(false)
    {
        return 0;
    }
    let cwd = data
        .get("cwd")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty())
        .unwrap_or(".");
    let errors = lint(Path::new(cwd));
    if !errors.is_empty() {
        let mut shown: Vec<String> = errors.iter().take(MAX_LINES).cloned().collect();
        if errors.len() > MAX_LINES {
            shown.push(format!("... {} more", errors.len() - MAX_LINES));
        }
        println!(
            "{}",
            json!({"systemMessage": format!("Lint errors in changed files:\n{}", shown.join("\n"))})
        );
    }
    0
}
