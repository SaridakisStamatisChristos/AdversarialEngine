#include "ae/exact.hpp"
#include <iostream>
#include <cstdio>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include <stdexcept>
#include <vector>

namespace {
bool space(int c) { return c == ' ' || c == '\t' || c == '\n' || c == '\r'; }
// Single bounded request; even whitespace is charged to the byte budget.
class Reader {
public:
    explicit Reader(std::istream& input) : input_(input) {}
    std::string token() {
        int c;
        do { c = next(); } while (space(c));
        if (c == EOF) throw std::invalid_argument("missing token");
        std::string out;
        do {
            if (out.size() == 32) throw std::invalid_argument("token too long");
            out.push_back(static_cast<char>(c));
            c = next();
        } while (c != EOF && !space(c));
        return out;
    }
    void finish() {
        int c;
        do { c = next(); } while (space(c));
        if (c != EOF) throw std::invalid_argument("trailing data");
    }
private:
    int next() {
        const int c = input_.get();
        if (c == EOF) {
            if (!input_.eof() || input_.bad()) throw std::runtime_error("input failure");
        } else if (++bytes_ > 2'200'000) {
            throw std::invalid_argument("request too large");
        }
        return c;
    }
    std::istream& input_;
    std::size_t bytes_ = 0;
};
}
int main(int argc, char**) {
    try {
#ifdef _WIN32
        // Preserve wire bytes: CRLF conversion and Ctrl-Z EOF are not protocol rules.
        if (_setmode(_fileno(stdin), _O_BINARY) == -1 ||
            _setmode(_fileno(stdout), _O_BINARY) == -1 ||
            _setmode(_fileno(stderr), _O_BINARY) == -1)
            throw std::runtime_error("binary stream setup failed");
#endif
        if (argc != 1) throw std::invalid_argument("unexpected arguments");
        Reader reader(std::cin);
        if (reader.token() != "AE1") throw std::invalid_argument("unsupported protocol");
        const auto operation = reader.token();
        const bool scalar = operation == "mean" || operation == "median" ||
                            operation == "mad" || operation == "iqr" || operation == "summary";
        const bool one = operation == "trimmed_mean" || operation == "winsorized_mean" ||
                         operation == "block_means" || operation == "median_of_means" ||
                         operation == "median_retained" || operation == "mean_retained";
        const bool two = operation == "quantile" || operation == "majority_interval";
        if (!scalar && !one && !two) throw std::invalid_argument("unsupported operation");
        const auto n = ae::parse_integer(reader.token());
        if (n < 1 || n > static_cast<ae::Tick>(ae::max_sample)) throw std::invalid_argument("invalid sample size");
        ae::Tick a = 0, b = 0;
        if (one || two) a = ae::parse_integer(reader.token());
        if (two) b = ae::parse_integer(reader.token());
        std::vector<ae::Tick> values;
        values.reserve(static_cast<std::size_t>(n));
        for (ae::Tick i = 0; i < n; ++i) values.push_back(ae::parse_tick(reader.token()));
        reader.finish();
        std::string result;
        if (operation == "mean") result = ae::mean(values).str();
        else if (operation == "median") result = ae::median(values).str();
        else if (operation == "mad") result = ae::median_absolute_deviation(values).str();
        else if (operation == "iqr") result = ae::interquartile_range(values).str();
        else if (operation == "quantile") result = ae::quantile(values,a,b).str();
        else if (operation == "trimmed_mean") result = ae::trimmed_mean(values,a).str();
        else if (operation == "winsorized_mean") result = ae::winsorized_mean(values,a).str();
        else if (operation == "median_of_means") result = ae::median_of_means(values,a).str();
        else if (operation == "summary") {
            for (const auto& q : ae::summarize_four(values)) {
                if (!result.empty()) result += ' ';
                result += q.str();
            }
        }
        else if (operation == "block_means") {
            for (const auto& q : ae::block_means(values,a)) {
                if (!result.empty()) result += ' ';
                result += q.str();
            }
        } else if (operation == "majority_interval") {
            result = ae::majority_interval(values,a,b) ? "true" : "false";
        } else {
            const auto pair = operation == "median_retained"
                ? ae::median_retained_enclosure(values,a) : ae::retained_mean_enclosure(values,a);
            result = pair.first.str() + " " + pair.second.str();
        }
        std::cout << "OK " << result << '\n';
        return std::cout ? 0 : 3;
    } catch (const std::invalid_argument&) {
        std::cerr << "ERR invalid_request\n";
        return 2;
    } catch (const std::exception&) {
        std::cerr << "ERR internal_failure\n";
        return 3;
    }
}
