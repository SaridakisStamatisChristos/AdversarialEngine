#include "ae/exact.hpp"
#include <algorithm>
#include <charconv>
#include <numeric>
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

namespace {
std::vector<Tick> sorted_sample(std::span<const Tick> values) {
    validate(values);
    std::vector<Tick> xs(values.begin(), values.end());
    std::sort(xs.begin(), xs.end());
    return xs;
}
Integer sum_range(std::span<const Tick> xs) {
    Integer result = 0;
    for (Tick x : xs) result += x;
    return result;
}
Rational average_range(std::span<const Tick> xs) {
    return {sum_range(xs), Integer(scale) * xs.size()};
}
Rational midpoint(Tick a, Tick b) {
    return {Integer(a) + b, Integer(2) * scale};
}
Rational quantile_sorted(std::span<const Tick> xs, Tick a, Tick b) {
    // n<=100000, a<=b<=1000000; position numerator <10^11.
    const Tick pos = static_cast<Tick>(xs.size() - 1) * a;
    const auto i = static_cast<std::size_t>(pos / b);
    const Tick r = pos % b;
    if (r == 0) return {xs[i], scale};
    return {Integer(xs[i]) * (b-r) + Integer(xs[i+1]) * r, Integer(scale) * b};
}
std::size_t trim_count(std::size_t n, Tick trim) {
    if (trim < 0 || trim > static_cast<Tick>((n-1)/2))
        throw std::invalid_argument("invalid trim");
    return static_cast<std::size_t>(trim);
}
std::size_t retained_count(std::size_t n, Tick deleted) {
    if (deleted < 0 || deleted >= static_cast<Tick>(n))
        throw std::invalid_argument("invalid deletion count");
    return n-static_cast<std::size_t>(deleted);
}
bool less(const Rational& a, const Rational& b) {
    return a.numerator()*b.denominator() < b.numerator()*a.denominator();
}
}
std::array<Rational,4> summarize_four(std::span<const Tick> values) {
    auto xs = sorted_sample(values);
    const auto n = xs.size();
    const auto average = average_range(xs);
    const auto center = midpoint(xs[(n-1)/2],xs[n/2]);
    const auto q1 = quantile_sorted(xs,1,4);
    const auto q3 = quantile_sorted(xs,3,4);
    const Rational iqr(q3.numerator()*q1.denominator()-q1.numerator()*q3.denominator(),
                       q1.denominator()*q3.denominator());
    const Tick center2 = xs[(n-1)/2]+xs[n/2];
    // All order statistics have been consumed. Reuse scratch for doubled deviations.
    for (Tick& x : xs) {
        const Tick d = 2*x-center2;
        x = d < 0 ? -d : d;
    }
    const auto middle = xs.begin()+static_cast<std::ptrdiff_t>(n/2);
    std::nth_element(xs.begin(),middle,xs.end());
    const Tick upper = *middle;
    const Tick lower = n%2 == 0 ? *std::max_element(xs.begin(),middle) : upper;
    const Rational mad(Integer(lower)+upper,Integer(4)*scale);
    return {average,center,mad,iqr};
}
Rational median_absolute_deviation(std::span<const Tick> values) {
    const auto xs = sorted_sample(values);
    const auto n = xs.size();
    // Twice the center is bounded by 2e18; deviations by 4e18.
    const Tick center2 = xs[(n-1)/2] + xs[n/2];
    std::vector<Tick> deviations;
    deviations.reserve(n);
    for (Tick x : xs) {
        const Tick d = 2*x-center2;
        deviations.push_back(d < 0 ? -d : d);
    }
    std::sort(deviations.begin(), deviations.end());
    return {Integer(deviations[(n-1)/2]) + deviations[n/2], Integer(4)*scale};
}
Rational quantile(std::span<const Tick> values, Tick a, Tick b) {
    if (b < 1 || a < 0 || a > b)
        throw std::invalid_argument("invalid quantile");
    // Match Fraction normalization before the denominator-domain check.
    const Tick g = std::gcd(a,b);
    a /= g;
    b /= g;
    if (b > scale) throw std::invalid_argument("invalid quantile denominator");
    const auto xs = sorted_sample(values);
    return quantile_sorted(xs,a,b);
}
Rational interquartile_range(std::span<const Tick> values) {
    const auto xs = sorted_sample(values);
    const auto a = quantile_sorted(xs,1,4);
    const auto b = quantile_sorted(xs,3,4);
    return {b.numerator()*a.denominator()-a.numerator()*b.denominator(),
            a.denominator()*b.denominator()};
}
Rational trimmed_mean(std::span<const Tick> values, Tick trim) {
    validate(values);
    const auto t = trim_count(values.size(),trim);
    const auto xs = sorted_sample(values);
    return average_range(std::span<const Tick>(xs).subspan(t,xs.size()-2*t));
}
Rational winsorized_mean(std::span<const Tick> values, Tick trim) {
    validate(values);
    const auto t = trim_count(values.size(),trim);
    const auto xs = sorted_sample(values);
    const auto interior = std::span<const Tick>(xs).subspan(t,xs.size()-2*t);
    return {sum_range(interior)+Integer(t)*(Integer(interior.front())+interior.back()),
            Integer(scale)*xs.size()};
}
std::vector<Rational> block_means(std::span<const Tick> values, Tick blocks) {
    validate(values);
    const auto n = values.size();
    if (blocks < 1 || blocks > static_cast<Tick>(n))
        throw std::invalid_argument("invalid blocks");
    const auto b = static_cast<std::size_t>(blocks);
    const auto q = n/b, r = n%b;
    std::vector<Rational> result;
    result.reserve(b);
    std::size_t pos = 0;
    for (std::size_t i=0; i<b; ++i) {
        const auto size = q + (i<r ? 1U : 0U);
        result.push_back(average_range(values.subspan(pos,size)));
        pos += size;
    }
    return result;
}
Rational median_of_means(std::span<const Tick> values, Tick blocks) {
    auto xs = block_means(values,blocks);
    std::sort(xs.begin(),xs.end(),less);
    const auto n = xs.size();
    if (n%2 != 0) return xs[n/2];
    const auto& a = xs[n/2-1];
    const auto& b = xs[n/2];
    return {a.numerator()*b.denominator()+b.numerator()*a.denominator(),
            Integer(2)*a.denominator()*b.denominator()};
}
std::pair<Rational,Rational> median_retained_enclosure(std::span<const Tick> values, Tick deleted) {
    validate(values);
    const auto m = retained_count(values.size(),deleted);
    const auto xs = sorted_sample(values);
    const auto d = xs.size()-m;
    const auto j = (m-1)/2, k = m/2;
    return {midpoint(xs[j],xs[k]),midpoint(xs[j+d],xs[k+d])};
}
std::pair<Rational,Rational> retained_mean_enclosure(std::span<const Tick> values, Tick deleted) {
    validate(values);
    const auto m = retained_count(values.size(),deleted);
    const auto xs = sorted_sample(values);
    const std::span<const Tick> view(xs);
    return {average_range(view.first(m)),average_range(view.last(m))};
}
bool majority_interval(std::span<const Tick> values, Tick lower, Tick upper) {
    validate(values);
    if (lower < -max_tick || upper > max_tick || lower > upper)
        throw std::invalid_argument("invalid interval");
    std::size_t count = 0;
    for (Tick x : values) if (lower <= x && x <= upper) ++count;
    return count > values.size()/2;
}
}
