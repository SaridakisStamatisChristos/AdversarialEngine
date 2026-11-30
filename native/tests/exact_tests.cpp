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
        const std::array<Tick,4> sample{100,0,4,2};
        require(median_absolute_deviation(sample) == Rational(2,scale));
        require(quantile(sample,1,4) == Rational(3,2*scale));
        require(quantile(sample,0,1) == Rational(0,1));
        require(quantile(sample,1,1) == Rational(100,scale));
        require(quantile(sample,2000000,4000000) == Rational(3,scale));
        require(interquartile_range(sample) == Rational(53,2*scale));
        require(trimmed_mean(sample,1) == Rational(3,scale));
        require(winsorized_mean(sample,1) == Rational(3,scale));
        require(block_means(sample,2) == std::vector<Rational>{Rational(50,scale),Rational(3,scale)});
        require(median_of_means(sample,2) == Rational(53,2*scale));
        require(median_retained_enclosure(sample,1) ==
                std::pair{Rational(2,scale),Rational(4,scale)});
        require(retained_mean_enclosure(sample,1) ==
                std::pair{Rational(2,scale),Rational(106,3*scale)});
        require(majority_interval(sample,0,4));
        require(!majority_interval(sample,2,4));
        const std::array<Tick,5> order1{0,0,9,9,9}, order2{0,9,0,9,9};
        require(median_of_means(order1,3) == Rational(9,scale));
        require(median_of_means(order2,3) == Rational(9,2*scale));
        const std::array<Tick,2> extreme{-max_tick,max_tick};
        require(median_absolute_deviation(extreme) == Rational(max_tick,scale));
        require(interquartile_range(extreme) == Rational(max_tick,scale));
        require(median_absolute_deviation(adjacent) == Rational(1,2*scale));
        require(median_absolute_deviation(single) == Rational(0,1));
        require(interquartile_range(single) == Rational(0,1));
        require(block_means(single,1) == std::vector<Rational>{Rational(-1,scale)});
        rejects([&] { (void)quantile(sample,1,1000001); });
        rejects([&] { (void)quantile(sample,-1,1); });
        rejects([&] { (void)quantile(sample,1,0); });
        rejects([&] { (void)trimmed_mean(sample,2); });
        rejects([&] { (void)winsorized_mean(sample,-1); });
        rejects([&] { (void)block_means(sample,0); });
        rejects([&] { (void)median_of_means(sample,5); });
        rejects([&] { (void)median_retained_enclosure(sample,4); });
        rejects([&] { (void)retained_mean_enclosure(sample,-1); });
        rejects([&] { (void)majority_interval(sample,4,0); });
        rejects([&] { (void)majority_interval(sample,-max_tick-1,0); });
        require(sample == std::array<Tick,4>{100,0,4,2});
        big.assign(max_sample,max_tick);
        require(median_absolute_deviation(big) == Rational(0,1));
        require(quantile(big,999999,1000000) == Rational(max_tick,scale));
        require(interquartile_range(big) == Rational(0,1));
        require(trimmed_mean(big,49999) == Rational(max_tick,scale));
        require(winsorized_mean(big,49999) == Rational(max_tick,scale));
        require(median_of_means(big,99999) == Rational(max_tick,scale));
        require(median_retained_enclosure(big,99999) ==
                std::pair{Rational(max_tick,scale),Rational(max_tick,scale)});
        require(retained_mean_enclosure(big,0) ==
                std::pair{Rational(max_tick,scale),Rational(max_tick,scale)});
        require(majority_interval(big,max_tick,max_tick));
        auto check_summary = [](std::span<const Tick> xs) {
            require(summarize_four(xs) == std::array{mean(xs),median(xs),
                median_absolute_deviation(xs),interquartile_range(xs)});
        };
        check_summary(sample);
        check_summary(single);
        check_summary(adjacent);
        check_summary(extreme);
        check_summary(big);
        rejects([] { (void)summarize_four({}); });
        rejects([&] { (void)summarize_four(outside); });
        // Exhaustive ordered grids, including repeated central deviations.
        for (std::size_t n=1; n<=6; ++n) {
            std::vector<Tick> xs(n);
            std::size_t count = 1;
            for (std::size_t i=0; i<n; ++i) count *= 3;
            for (std::size_t k=0; k<count; ++k) {
                auto code = k;
                for (Tick& x : xs) {
                    x = std::array<Tick,3>{-max_tick,1,max_tick}[code%3];
                    code /= 3;
                }
                const auto original = xs;
                check_summary(xs);
                require(xs == original);
            }
        }
        std::cout << "exact contract passed\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
