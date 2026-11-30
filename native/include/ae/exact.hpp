#pragma once
#include <boost/multiprecision/cpp_int.hpp>
#include <cstddef>
#include <cstdint>
#include <span>
#include <string>
#include <string_view>

namespace ae {
using Integer = boost::multiprecision::cpp_int;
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
[[nodiscard]] Rational mean(std::span<const Tick> values);
[[nodiscard]] Rational median(std::span<const Tick> values);
}
