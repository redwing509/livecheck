//! livecheck: verify files against a snapshot list.
//!
//! stdin: `sha256 <TAB> size <TAB> mtime <TAB> path-relative-to-/`, one per line. For each file:
//! missing now (not a regular file) -> `missing-now`; same sha256 -> `match`; different but modified
//! after the snapshot's mtime -> `changed-since-snapshot`; different and not newer -> printed as
//! `MISMATCH /path` and counted `unexplained-mismatch`. Last line printed:
//! `match=N changed-since-snapshot=N missing-now=N unexplained-mismatch=N`.

pub mod sha256;

use std::fs::{self, File};
use std::io::{Read, Write};
use std::os::unix::fs::MetadataExt;

/// What `IFS=$'\t' read -r h sz mt p` leaves in the four variables.
pub fn split_fields(line: &str) -> [String; 4] {
    let mut rest = line.trim_start_matches('\t');
    let mut out: [String; 4] = Default::default();
    for slot in out.iter_mut().take(3) {
        match rest.find('\t') {
            Some(i) => {
                *slot = rest[..i].to_string();
                rest = rest[i..].trim_start_matches('\t');
            }
            None => {
                *slot = rest.to_string();
                rest = "";
            }
        }
    }
    out[3] = rest.trim_end_matches('\t').to_string();
    out
}

fn file_sha(path: &str) -> Option<String> {
    let mut f = File::open(path).ok()?;
    let mut s = sha256::Sha256::new();
    let mut buf = vec![0u8; 1 << 16];
    loop {
        let n = f.read(&mut buf).ok()?;
        if n == 0 {
            break;
        }
        s.update(&buf[..n]);
    }
    Some(s.hex())
}

/// bash `[ A -gt B ]` with integer operands; None when either is not an integer (the test fails).
fn gt(a: i64, b: &str) -> Option<bool> {
    Some(a > b.trim().parse::<i64>().ok()?)
}

pub fn run(input: &[u8], out: &mut impl Write) -> i32 {
    let text = String::from_utf8_lossy(input);
    let mut parts: Vec<&str> = text.split('\n').collect();
    parts.pop(); // `read` fails on an unterminated last line, so its body never runs
    let (mut m, mut c, mut miss, mut bad) = (0, 0, 0, 0);
    for line in parts {
        let [h, _sz, mt, p] = split_fields(line);
        let f = format!("/{p}");
        let Ok(meta) = fs::metadata(&f) else {
            miss += 1;
            continue;
        };
        if !meta.is_file() {
            miss += 1;
            continue;
        }
        // sha256sum prefixes the digest with a backslash when the file name contains one, so the
        // Bash (which cuts the first field) never matched such files; kept
        let l = file_sha(&f)
            .map(|x| {
                if f.contains('\\') {
                    format!("\\{x}")
                } else {
                    x
                }
            })
            .unwrap_or_default();
        if l == h {
            m += 1;
        } else if gt(meta.mtime(), &mt) == Some(true) {
            c += 1;
        } else {
            bad += 1;
            let _ = writeln!(out, "MISMATCH {f}");
        }
    }
    let _ = writeln!(
        out,
        "match={m} changed-since-snapshot={c} missing-now={miss} unexplained-mismatch={bad}"
    );
    0
}
