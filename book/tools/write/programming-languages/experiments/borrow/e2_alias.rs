fn main() {
    let mut latencies = vec![12, 87];
    let first = &latencies[0];       // shared borrow into the vector's buffer
    latencies.push(40);              // may reallocate the buffer
    println!("{first}");
}
