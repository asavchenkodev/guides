fn consume(v: Vec<String>) -> usize { v.len() }
fn main() {
    let paths = vec![String::from("/api/orders")];
    let n = consume(paths);          // ownership moves into consume
    println!("{n} {}", paths[0]);    // use after move
}
