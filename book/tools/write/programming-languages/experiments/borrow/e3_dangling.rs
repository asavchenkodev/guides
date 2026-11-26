fn longest_path() -> &str {
    let p = String::from("/api/orders");
    &p                               // p is freed when the function returns
}
fn main() { println!("{}", longest_path()); }
