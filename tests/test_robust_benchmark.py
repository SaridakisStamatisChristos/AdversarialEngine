from fractions import Fraction
import json
import unittest
from adversarial_engine.robust_benchmark import diagnostics


def decode(x):
    return Fraction(int(x["numerator"]),int(x["denominator"]))


class BenchmarkTests(unittest.TestCase):
    def test_fixed_cases_and_replay(self):
        report=diagnostics()
        self.assertEqual(report,diagnostics())
        json.dumps(report,allow_nan=False)
        self.assertEqual(len(report["cases"]),5)
        for row in report["cases"]:
            self.assertEqual(len(row["estimates"]),5)
            for k,v in row["estimates"].items():
                self.assertEqual(decode(row["absolute_errors"][k]),abs(decode(v)-row["reference"]))
        self.assertTrue(all(decode(x)==0 for x in report["cases"][0]["absolute_errors"].values()))
        # A common offset is not corrected merely by robust location estimation.
        self.assertTrue(all(decode(x)==5 for x in report["cases"][3]["absolute_errors"].values()))
