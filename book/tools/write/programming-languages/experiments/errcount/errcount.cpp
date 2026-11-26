#include <algorithm>
#include <fstream>
#include <iostream>
#include <ranges>
#include <string>
#include <unordered_map>
#include <vector>

int main(int argc, char** argv) {
    std::ifstream in(argv[1]);
    std::unordered_map<std::string, long> errors;
    std::string line;
    while (std::getline(in, line)) {
        // fields: ts method path status latency
        auto p1 = line.find(' '), p2 = line.find(' ', p1 + 1), p3 = line.find(' ', p2 + 1);
        int status = std::stoi(line.substr(p3 + 1, 3));
        if (status >= 500) ++errors[line.substr(p2 + 1, p3 - p2 - 1)];
    }
    std::vector<std::pair<std::string, long>> top(errors.begin(), errors.end());
    std::ranges::sort(top, [](const auto& a, const auto& b) {
        return a.second != b.second ? a.second > b.second : a.first < b.first;
    });
    for (const auto& [path, n] : top | std::views::take(3))
        std::cout << path << ' ' << n << '\n';
}
