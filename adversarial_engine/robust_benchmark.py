"""Fixed fictional instrument comparison; no adaptive perturbation generation."""
from fractions import Fraction
from .robust import mean, median
from .estimators import trimmed_mean, winsorized_mean, median_of_means
from .bounds import median_retained_enclosure, retained_mean_enclosure


def exact(value: Fraction) -> dict:
    return {"numerator":str(value.numerator), "denominator":str(value.denominator),
            "approx":float(value)}


# Frozen, hand-authored readings in abstract units, with reference values
# specified separately. Not samples from any online system.
FIXTURES = (
    ("constant", (10,10,10,10,10,10,10,10,10), 10),
    ("balanced", (9,10,11,9,10,11,9,10,11), 10),
    ("instrument_spike", (9,10,11,9,10,11,9,10,40), 10),
    ("instrument_offset", (14,15,16,14,15,16,14,15,16), 10),
    ("asymmetric_readings", (8,8,9,9,10,10,11,12,16), 10),
)


def diagnostics() -> dict:
    rows = []
    for name, xs, reference in FIXTURES:
        estimates = {"mean":mean(xs), "median":median(xs),
                     "trimmed_mean":trimmed_mean(xs,1),
                     "winsorized_mean":winsorized_mean(xs,1),
                     "median_of_means":median_of_means(xs,3)}
        rows.append({"case":name,"readings":list(xs),"reference":reference,
                     "estimates":{key:exact(value) for key,value in estimates.items()},
                     "absolute_errors":{key:exact(abs(value-reference)) for key,value in estimates.items()},
                     "retained_median_enclosure_one_missing":
                        [exact(x) for x in median_retained_enclosure(xs,1)],
                     "retained_mean_enclosure_one_missing":
                        [exact(x) for x in retained_mean_enclosure(xs,1)]})
    return {"robust_benchmark_schema":1,
            "scope":"Fixed fictional instrument examples; descriptive diagnostics only",
            "parameters":{"trim_per_tail":1,"consecutive_blocks":3,"deleted_measurements":1},
            "cases":rows,
            "limitations":["No random sampling or population-level inference.",
                           "Fixed reference values are illustrative, not empirical truth.",
                           "No universal estimator superiority is claimed."]}


def main():
    import json
    print(json.dumps(diagnostics(),sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
