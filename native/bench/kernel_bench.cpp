// Benchmark-only driver; the production CLI remains unchanged.
#include "ae/exact.hpp"
#include <array>
#include <chrono>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using Clock = std::chrono::steady_clock;
constexpr int repetitions = 5;
constexpr std::size_t input_cap = 2'200'000;
using Result = std::array<ae::Rational,4>;
Result serial(std::span<const ae::Tick> x) {
    return {ae::mean(x), ae::median(x), ae::median_absolute_deviation(x),
            ae::interquartile_range(x)};
}
template<class F> void measure(const char* operation, int trial, F run) {
    const auto start = Clock::now();
    const auto result = run();
    const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(
        Clock::now() - start).count();
    // Consume every exact result, outside the measured interval.
    std::cout << operation << ' ' << trial << ' ' << elapsed;
    for (const auto& q : result) std::cout << ' ' << q.str();
    std::cout << '\n';
}
std::vector<ae::Tick> input() {
    // All bytes are bounded, including whitespace; no allocation from untrusted count.
    std::string raw(input_cap+1, '\0');
    std::cin.read(raw.data(), static_cast<std::streamsize>(raw.size()));
    const auto count = std::cin.gcount();
    if (std::cin.bad() || !std::cin.eof() || count < 0 ||
        count > static_cast<std::streamsize>(input_cap))
        throw std::invalid_argument("invalid benchmark input length");
    raw.resize(static_cast<std::size_t>(count));
    std::istringstream stream(raw);
    std::string token;
    if (!(stream >> std::setw(21) >> token)) throw std::invalid_argument("missing count");
    const auto n = ae::parse_integer(token);
    if (n < 1 || n > static_cast<ae::Tick>(ae::max_sample))
        throw std::invalid_argument("invalid count");
    std::vector<ae::Tick> values;
    values.reserve(static_cast<std::size_t>(n));
    for (ae::Tick i=0; i<n; ++i) {
        if (!(stream >> std::setw(21) >> token)) throw std::invalid_argument("missing tick");
        values.push_back(ae::parse_tick(token));
    }
    char extra{};
    if (stream >> extra) throw std::invalid_argument("trailing data");
    return values;
}
}
int main() {
    try {
        const auto values = input();
        const std::span<const ae::Tick> x(values);
        for (int trial=-1; trial<repetitions; ++trial) {
            measure("mean",trial,[&] { return std::array{ae::mean(x)}; });
            measure("median",trial,[&] { return std::array{ae::median(x)}; });
            measure("mad",trial,[&] { return std::array{ae::median_absolute_deviation(x)}; });
            measure("iqr",trial,[&] { return std::array{ae::interquartile_range(x)}; });
            // Alternate order to limit systematic first/second-position effects.
            if (trial%2 == 0) {
                measure("serial",trial,[&] { return serial(x); });
                measure("summary",trial,[&] { return ae::summarize_four(x); });
            } else {
                measure("summary",trial,[&] { return ae::summarize_four(x); });
                measure("serial",trial,[&] { return serial(x); });
            }
        }
        return std::cout ? 0 : 1;
    } catch (const std::exception& e) {
        std::cerr << "benchmark failure: " << e.what() << '\n';
        return 1;
    }
}
