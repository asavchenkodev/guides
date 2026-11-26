// Start N OS threads that all block on one barrier; report time (memory via /usr/bin/time).
use std::sync::{Arc, Barrier};
use std::time::Instant;
fn main() {
    let n: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    let barrier = Arc::new(Barrier::new(n + 1));
    let t0 = Instant::now();
    let handles: Vec<_> = (0..n).map(|_| {
        let b = Arc::clone(&barrier);
        std::thread::Builder::new().stack_size(64 * 1024).spawn(move || { b.wait(); }).unwrap()
    }).collect();
    println!("rust: {n} OS threads started in {:.0} ms", t0.elapsed().as_secs_f64() * 1e3);
    barrier.wait();
    for h in handles { h.join().unwrap(); }
}
