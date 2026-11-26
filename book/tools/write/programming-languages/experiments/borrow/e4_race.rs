use std::thread;
fn main() {
    let mut count = 0;
    let handles: Vec<_> = (0..4).map(|_| thread::spawn(|| { count += 1; })).collect();
    for h in handles { h.join().unwrap(); }
    println!("{count}");
}
