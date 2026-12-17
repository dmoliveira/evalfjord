use serde_json::Value;
use sha2::{Digest, Sha256};
use std::{
    env, fs,
    io::{self, Write},
    path::Path,
    process::Command,
};
fn valid(b: &[u8], lock: &Value) -> bool {
    Some(b.len() as u64) == lock["bytes"].as_u64()
        && format!("{:x}", Sha256::digest(b)) == lock["sha256"]
}
fn fetch(id: &str, l: &Value, check: bool) -> io::Result<()> {
    let dir = Path::new("cache");
    let dest = dir.join(id);
    if dest.exists() || check {
        if valid(&fs::read(dest)?, l) {
            println!("{id} verified");
            return Ok(());
        }
        return Err(io::Error::other(
            "invalid local file, move aside before retrying",
        ));
    }
    let url = l["url"].as_str().unwrap();
    if !url.starts_with("https://raw.githubusercontent.com/") {
        return Err(io::Error::other("unexpected host"));
    }
    let r = Command::new("curl")
        .args([
            "-q",
            "-fsS",
            "--proto",
            "=https",
            "--max-time",
            "90",
            "--retry",
            "2",
            "--max-filesize",
            &l["bytes"].to_string(),
            url,
        ])
        .output()?;
    if !r.status.success() || !valid(&r.stdout, l) {
        return Err(io::Error::other("download or checksum failed"));
    }
    fs::create_dir_all(dir)?;
    let tmp = dir.join(format!(".{id}.{}", std::process::id()));
    let mut f = fs::File::create_new(&tmp)?;
    let result = (|| {
        f.write_all(&r.stdout)?;
        f.sync_all()?;
        fs::hard_link(&tmp, dest)
    })();
    fs::remove_file(tmp)?;
    result?;
    println!("{id} downloaded and verified");
    Ok(())
}
fn main() {
    let locks: Value = serde_json::from_str(include_str!("../registry/locks.json")).unwrap();
    let args: Vec<_> = env::args().skip(1).collect();
    let cmd = args.first().map(String::as_str).unwrap_or("help");
    let arg = args.get(1).map(String::as_str).unwrap_or("");
    if cmd == "list" {
        for (id, l) in locks.as_object().unwrap() {
            println!(
                "{id:16} {} cases  {} bytes  {}",
                l["rows"], l["bytes"], l["split"]
            )
        }
        return;
    }
    if !matches!(cmd, "get" | "verify") || (arg != "all" && locks.get(arg).is_none()) {
        eprintln!("fjord list | get <id|all> | verify <id|all>");
        std::process::exit(2)
    }
    let mut failed = false;
    for (id, l) in locks.as_object().unwrap() {
        if arg == "all" || arg == id {
            if let Err(e) = fetch(id, l, cmd == "verify") {
                eprintln!("{id}: {e}");
                failed = true
            }
        }
    }
    if failed {
        std::process::exit(1)
    }
}
#[test]
fn rejects_changed_content() {
    let l = serde_json::json!({"bytes":3,"sha256":"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"});
    assert!(valid(b"abc", &l));
    assert!(!valid(b"abd", &l));
    assert!(!valid(b"ab", &l));
}
