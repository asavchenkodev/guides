// The C++ twin of e2_alias.rs: compiles without a warning, then reads freed memory.
#include <iostream>
#include <vector>
int main() {
    std::vector<int> latencies{12, 87};
    const int& first = latencies[0];
    latencies.push_back(40);         // reallocates: first now dangles
    std::cout << first << '\n';
}
