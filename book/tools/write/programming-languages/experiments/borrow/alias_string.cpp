// String version: ASan stays silent because the reads happen inside prebuilt (uninstrumented) libstdc++ code; -O2 prints garbage.
#include <iostream>
#include <string>
#include <vector>
int main() {
    std::vector<std::string> paths{"/api/orders"};
    const std::string& first = paths[0];
    paths.push_back("/api/cart");    // reallocates: first now dangles
    std::cout << first << '\n';
}
