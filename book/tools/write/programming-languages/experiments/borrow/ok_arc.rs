use std::sync::{Arc, Mutex};
use std::thread;
fn main() {
    let count = Arc::new(Mutex::new(0u64));
    let handles: Vec<_> = (0..4).map(|_| {
        let count = Arc::clone(&count);
        thread::spawn(move || { for _ in 0..100_000 { *count.lock().unwrap() += 1; } })
    }).collect();
    for h in handles { h.join().unwrap(); }
    println!("{}", *count.lock().unwrap());
}
