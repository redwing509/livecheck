# livecheck

Check that files still match a snapshot list. Rust port (std only, no crates, own SHA-256) of an 8-line Bash tool.

```
printf 'SHA256\tSIZE\tMTIME\tpath/relative/to/root\n' | livecheck
```

stdin has one tab-separated line per file: sha256, size, mtime (epoch seconds), path relative to `/`. For each file:
not a regular file now: `missing-now`; same digest: `match`; different digest but modified after the snapshot's mtime:
`changed-since-snapshot`; different and not newer: prints `MISMATCH /path` and counts `unexplained-mismatch`. The last line
is `match=N changed-since-snapshot=N missing-now=N unexplained-mismatch=N`.

Quirks of the Bash kept on purpose: an unterminated last input line is ignored; fields are split like
`IFS=$'\t' read -r` (runs of tabs collapse, the path is the remainder); a non-integer mtime counts the file as
unexplained when the digest differs; files whose name contains a backslash never match (`sha256sum` prefixes the digest
with a backslash and the script compared that).

## Tests

`cargo test --release`: SHA-256 known vectors (including one million `a`), and 28 input lists (matches, changed,
unexplained, equal mtime, missing, directory, symlink, unreadable file, empty hash, empty and 300 kB files, tabs, spaces,
backslash and non-ASCII in names, unterminated last line, leading, double and trailing tabs, too few fields, odd mtimes,
blank lines, CRLF, upper-case digest, empty input, a mix) run through the original Bash (`tests/golden/livecheck.bash`,
unchanged) and this build; stdout and exit status must be identical (`tests/golden/gen.py`).

Rust 1.89, Linux. MIT licence.
