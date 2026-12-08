#!/usr/bin/env python3
"""Run livecheck.bash (the original, unchanged) and the Rust build on the same snapshot lists and compare stdout
and exit status.  gen.py --check BINARY   (exit 1 on any difference)"""
import hashlib, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
def sha(b): return hashlib.sha256(b).hexdigest()
def build(d):
    files = {"a.txt": b"hello\n", "empty": b"", "big.bin": os.urandom(300000), "sp ace.txt": b"x", "back\\slash": b"y", "tab\tname": b"z", "ünï.txt": b"u"}
    for n, c in files.items(): open(f"{d}/{n}", "wb").write(c)
    os.symlink(f"{d}/a.txt", f"{d}/link"); os.mkdir(f"{d}/dir"); open(f"{d}/noperm", "w").write("secret"); os.chmod(f"{d}/noperm", 0)
    return files
def rel(p): return p.lstrip("/")
def cases(d, files):
    now = 2000000000
    L = []
    def line(h, sz, mt, p, sep="\t"): return sep.join([h, str(sz), str(mt), p])
    ok = lambda n: line(sha(files[n]), len(files[n]), 0, rel(f"{d}/{n}"))
    yield "all_match", "\n".join(ok(n) for n in files) + "\n"
    yield "changed_since", line("0" * 64, 1, 0, rel(f"{d}/a.txt")) + "\n"
    yield "unexplained", line("0" * 64, 1, 9999999999, rel(f"{d}/a.txt")) + "\n"
    yield "equal_mtime_unexplained", line("0" * 64, 1, int(os.stat(f"{d}/a.txt").st_mtime), rel(f"{d}/a.txt")) + "\n"
    yield "missing", line("0" * 64, 1, 0, rel(f"{d}/nope")) + "\n"
    yield "directory", line("0" * 64, 1, 0, rel(f"{d}/dir")) + "\n"
    yield "symlink", ok("a.txt").replace("a.txt", "link") + "\n"
    yield "unreadable", line("0" * 64, 1, 0, rel(f"{d}/noperm")) + "\n" + line("0" * 64, 1, 9999999999, rel(f"{d}/noperm")) + "\n"
    yield "empty_hash", line("", 1, 0, rel(f"{d}/a.txt")) + "\n"
    yield "empty_file", ok("empty") + "\n"
    yield "big", ok("big.bin") + "\n"
    yield "tab_in_path", line(sha(files["tab\tname"]), 1, 0, rel(f"{d}/tab\tname")) + "\n"
    yield "unterminated_last", ok("a.txt") + "\n" + ok("empty")
    yield "only_unterminated", ok("a.txt")
    yield "leading_tabs", "\t\t" + ok("a.txt") + "\n"
    yield "double_tabs", line(sha(files["a.txt"]), 1, 0, "", "\t\t").replace("\t\t\t\t", "\t\t") + rel(f"{d}/a.txt") + "\n"
    yield "trailing_tabs", ok("a.txt") + "\t\t\n"
    yield "few_fields", sha(files["a.txt"]) + "\t6\n"
    yield "three_fields", "\t".join([sha(files["a.txt"]), "6", "0"]) + "\n"
    yield "nonint_mtime", line("0" * 64, 1, "abc", rel(f"{d}/a.txt")) + "\n"
    yield "float_mtime", line("0" * 64, 1, "1.5", rel(f"{d}/a.txt")) + "\n"
    yield "neg_mtime", line("0" * 64, 1, "-5", rel(f"{d}/a.txt")) + "\n"
    yield "blank_lines", "\n\n" + ok("a.txt") + "\n\n"
    yield "spaces_backslash_unicode", "\n".join(ok(n) for n in ("sp ace.txt", "back\\slash", "ünï.txt")) + "\n"
    yield "crlf", ok("a.txt") + "\r\n"
    yield "upper_hash", line(sha(files["a.txt"]).upper(), 6, 0, rel(f"{d}/a.txt")) + "\n"
    yield "empty_input", ""
    yield "mixed", "\n".join([ok("a.txt"), line("0" * 64, 1, 0, rel(f"{d}/empty")), line("0" * 64, 1, 9999999999, rel(f"{d}/sp ace.txt")), line("0" * 64, 1, 0, "no/such")]) + "\n"
def run(cmd, data):
    p = subprocess.run(cmd, input=data.encode("utf-8", "surrogateescape"), capture_output=True)
    return p.returncode, p.stdout.decode("utf-8", "replace")
if __name__ == "__main__":
    binary = sys.argv[sys.argv.index("--check") + 1]; bad = 0; n = 0
    with tempfile.TemporaryDirectory(prefix="livecheck-") as d:
        files = build(d)
        for name, data in cases(d, files):
            n += 1
            a = run(["bash", f"{HERE}/livecheck.bash"], data); b = run([binary], data)
            if a != b: bad += 1; print("MISMATCH", name, "\n  bash", a, "\n  rust", b)
        os.chmod(f"{d}/noperm", 0o644)
    print(f"{n - bad}/{n} scenarios identical"); sys.exit(1 if bad else 0)
