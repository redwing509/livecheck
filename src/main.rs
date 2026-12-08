use std::io::Read;

fn main() {
    let mut input = Vec::new();
    let _ = std::io::stdin().read_to_end(&mut input);
    let out = std::io::stdout();
    std::process::exit(livecheck::run(&input, &mut out.lock()));
}
