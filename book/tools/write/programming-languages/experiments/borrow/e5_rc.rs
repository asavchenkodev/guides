use std::rc::Rc;
use std::thread;
fn main() {
    let shared = Rc::new(vec![1, 2, 3]);
    let s2 = Rc::clone(&shared);
    thread::spawn(move || println!("{}", s2.len())).join().unwrap();
}
