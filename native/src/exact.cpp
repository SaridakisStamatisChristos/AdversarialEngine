#include "ae/exact.hpp"
#include <algorithm>
#include <charconv>
#include <stdexcept>
#include <utility>
#include <vector>

namespace ae {
Rational::Rational(Integer numerator, Integer denominator) {
    if (denominator == 0) throw std::invalid_argument("zero denominator");
    if (denominator < 0) { numerator = -numerator; denominator = -denominator; }
    Integer a = numerator < 0 ? Integer(-numerator) : numerator;
    Integer b = denominator;
    while (b != 0) {
        Integer remainder = a % b;
        a = std::move(b);
        b = std::move(remainder);
    }
    numerator_ = numerator / a;
    denominator_ = denominator / a;
}
std::string Rational::str() const {
    return numerator_.str() + "/" + denominator_.str();
}
Tick parse_integer(std::string_view text) {
    if (text.empty() || text.size() > 20) throw std::invalid_argument("invalid integer");
    const auto digits = text.front() == '-' ? text.substr(1) : text;
    if (digits.empty() || (digits.front() == '0' && (digits.size() != 1 || text.front() == '-')))
        throw std::invalid_argument("noncanonical integer");
    for (char c : digits)
        if (c < '0' || c > '9') throw std::invalid_argument("invalid integer");
    Tick result{};
    const auto parsed = std::from_chars(text.data(), text.data() + text.size(), result);
    if (parsed.ec != std::errc{} || parsed.ptr != text.data() + text.size())
        throw std::invalid_argument("integer outside signed 64-bit range");
    return result;
}
Tick parse_tick(std::string_view text) {
    const auto value = parse_integer(text);
    if (value < -max_tick || value > max_tick) throw std::invalid_argument("tick out of range");
    return value;
}
void validate(std::span<const Tick> values) {
    if (values.empty() || values.size() > max_sample) throw std::invalid_argument("invalid sample size");
    for (auto v : values)
        if (v < -max_tick || v > max_tick) throw std::invalid_argument("tick out of range");
}
Rational mean(std::span<const Tick> values) {
    validate(values);
    Integer total = 0;
    for (auto v : values) total += v;
    return {total, Integer(scale) * values.size()};
}
Rational median(std::span<const Tick> values) {
    validate(values);
    std::vector<Tick> sorted(values.begin(), values.end());
    std::sort(sorted.begin(), sorted.end());
    const auto n = sorted.size();
    return {Integer(sorted[(n - 1) / 2]) + sorted[n / 2], Integer(2) * scale};
}
}
