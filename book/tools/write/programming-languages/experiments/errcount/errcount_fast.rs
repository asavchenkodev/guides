// Same task, tuned: one reused line buffer, no per-line Vec, lookup by &str before allocating a key.
use std::collections::HashMap;
use std::io::{BufRead, BufReader};

fn main() -> std::io::Result<()> {
    let file = std::fs::File::open(std::env::args().nth(1).expect("usage: errcount FILE"))?;
    let mut reader = BufReader::with_capacity(1 << 16, file);
    let mut errors: HashMap<String, u64> = HashMap::new();
    let mut line = String::new();
    while reader.read_line(&mut line)? != 0 {
        let mut f = line.split_ascii_whitespace().skip(2);
        if let (Some(path), Some(status)) = (f.next(), f.next()) {
            if status.as_bytes()[0] == b'5' {
                match errors.get_mut(path) {
                    Some(n) => *n += 1,
                    None => { errors.insert(path.to_owned(), 1); }
                }
            }
        }
        line.clear();
    }
    let mut top: Vec<_> = errors.into_iter().collect();
    top.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    for (path, n) in top.iter().take(3) { println!("{path} {n}"); }
    Ok(())
}
