#pragma once
#include <boost/multiprecision/cpp_int.hpp>
#include <array>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace ae {
// Fixed storage and checked operations. 256 magnitude bits are ample for
// all supported grid kernels, including pairwise rational cross-products.
using Integer = boost::multiprecision::number<
    boost::multiprecision::cpp_int_backend<256, 256,
        boost::multiprecision::signed_magnitude,
        boost::multiprecision::checked, void>,
    boost::multiprecision::et_off>;
using Tick = std::int64_t;
inline constexpr Tick scale = 1'000'000;
inline constexpr Tick max_tick = 1'000'000'000'000'000'000;
inline constexpr std::size_t max_sample = 100'000;

// Construction canonicalizes sign, zero and gcd. No floating conversion.
class Rational {
public:
    Rational(Integer numerator, Integer denominator);
    [[nodiscard]] const Integer& numerator() const noexcept { return numerator_; }
    [[nodiscard]] const Integer& denominator() const noexcept { return denominator_; }
    [[nodiscard]] std::string str() const;
    bool operator==(const Rational&) const = default;
private:
    Integer numerator_;
    Integer denominator_;
};
[[nodiscard]] Tick parse_integer(std::string_view text);
[[nodiscard]] Tick parse_tick(std::string_view text);
void validate(std::span<const Tick> values);
// Ordered result: mean, midpoint median, raw MAD, type-7 IQR.
[[nodiscard]] std::array<Rational,4> summarize_four(std::span<const Tick> values);
[[nodiscard]] Rational mean(std::span<const Tick> values);
[[nodiscard]] Rational median(std::span<const Tick> values);
[[nodiscard]] Rational median_absolute_deviation(std::span<const Tick> values);
[[nodiscard]] Rational quantile(std::span<const Tick> values, Tick numerator, Tick denominator);
[[nodiscard]] Rational interquartile_range(std::span<const Tick> values);
[[nodiscard]] Rational trimmed_mean(std::span<const Tick> values, Tick trim);
[[nodiscard]] Rational winsorized_mean(std::span<const Tick> values, Tick trim);
[[nodiscard]] std::vector<Rational> block_means(std::span<const Tick> values, Tick blocks);
[[nodiscard]] Rational median_of_means(std::span<const Tick> values, Tick blocks);
[[nodiscard]] std::pair<Rational, Rational> median_retained_enclosure(std::span<const Tick> values, Tick deleted);
[[nodiscard]] std::pair<Rational, Rational> retained_mean_enclosure(std::span<const Tick> values, Tick deleted);
[[nodiscard]] bool majority_interval(std::span<const Tick> values, Tick lower, Tick upper);
}
