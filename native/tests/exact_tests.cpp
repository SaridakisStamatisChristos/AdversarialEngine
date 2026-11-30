#include "ae/exact.hpp"
#include <array>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <vector>

namespace {
void require(bool condition) {
    if (!condition) throw std::runtime_error("contract assertion failed");
}
template<class F> void rejects(F operation) {
    try { operation(); } catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid input accepted");
}
}
int main() {
    using namespace ae;
    try {
        bool overflow = false;
        try {
            Integer limit = 1;
            limit <<= 255;
            limit *= 2;
        } catch (const std::overflow_error&) { overflow = true; }
        require(overflow);
        require(Rational(0, -7).str() == "0/1");
        require(Rational(-12, -8).str() == "3/2");
        rejects([] { (void)Rational(1, 0); });
        require(parse_tick("1000000000000000000") == max_tick);
        require(parse_tick("-1000000000000000000") == -max_tick);
        require(parse_integer("-9223372036854775808") == std::numeric_limits<Tick>::min());
        for (auto s : {"", "-", "+1", "00", "-0", "1.0", "1x", " 1", "9223372036854775808", "-9223372036854775809"})
            rejects([&] { (void)parse_integer(s); });
        rejects([] { (void)parse_tick("1000000000000000001"); });
        rejects([] { (void)parse_tick("-1000000000000000001"); });
        const std::array<Tick, 2> adjacent{max_tick, max_tick - 1};
        require(mean(adjacent).str() == "1999999999999999999/2000000");
        require(median(adjacent) == mean(adjacent));
        const std::array<Tick, 3> odd{9, -5, 2};
        require(mean(odd).str() == "1/500000");
        require(median(odd).str() == "1/500000");
        const std::array<Tick, 1> single{-1};
        require(mean(single).str() == "-1/1000000");
        require(median(single) == mean(single));
        std::vector<Tick> big(max_sample, max_tick);
        require(mean(big).str() == "1000000000000/1");
        require(median(big) == mean(big));
        big.assign(max_sample, -max_tick);
        require(mean(big).str() == "-1000000000000/1");
        big.push_back(0);
        rejects([&] { (void)mean(big); });
        rejects([&] { (void)median(big); });
        rejects([] { (void)mean({}); });
        const std::array<Tick, 1> outside{std::numeric_limits<Tick>::min()};
        rejects([&] { (void)median(outside); });
        require(odd == std::array<Tick, 3>{9, -5, 2});
        std::cout << "exact contract passed\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
