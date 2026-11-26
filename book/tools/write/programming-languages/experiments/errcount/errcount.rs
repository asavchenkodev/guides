use std::collections::HashMap;
use std::fs::File;
use std::io::{BufRead, BufReader};

fn main() -> std::io::Result<()> {
    let path = std::env::args().nth(1).expect("usage: errcount FILE");
    let mut errors: HashMap<String, u64> = HashMap::new();
    for line in BufReader::new(File::open(path)?).lines() {
        let line = line?;
        let f: Vec<&str> = line.split_whitespace().collect();   // ts method path status latency
        if let [_, _, path, status, ..] = f[..] {
            if status.parse::<u16>().map_or(false, |s| s >= 500) {
                *errors.entry(path.to_string()).or_insert(0) += 1;
            }
        }
    }
    let mut top: Vec<(String, u64)> = errors.into_iter().collect();
    top.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    for (path, n) in top.iter().take(3) {
        println!("{path} {n}");
    }
    Ok(())
}
