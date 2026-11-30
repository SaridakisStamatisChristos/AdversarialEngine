"""Black-box native request boundary checks; no dependency beyond Python."""
import subprocess
import sys
import unittest

BINARY = sys.argv.pop(1)


class Protocol(unittest.TestCase):
    def run_request(self, data):
        return subprocess.run([BINARY], input=data, capture_output=True, timeout=30)

    def test_exact(self):
        for op in (b"mean", b"median"):
            result = self.run_request(b"AE1 " + op + b" 2 -1000000000000000000 999999999999999999")
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, b"OK -1/2000000\n", b""))

    def test_extended(self):
        cases = {
            b"summary 2 -1 0": b"-1/2000000 -1/2000000 1/2000000 1/2000000",
            b"mad 2 -1 0": b"1/2000000",
            b"quantile 2 1 4 0 4": b"1/1000000",
            b"iqr 2 0 4": b"1/500000",
            b"trimmed_mean 3 1 -9 2 99": b"1/500000",
            b"winsorized_mean 3 1 -9 2 99": b"1/500000",
            b"block_means 3 2 0 2 9": b"1/1000000 9/1000000",
            b"median_of_means 3 2 0 2 9": b"1/200000",
            b"median_retained 3 1 0 2 4": b"1/1000000 3/1000000",
            b"mean_retained 3 1 0 2 4": b"1/1000000 3/1000000",
            b"majority_interval 3 0 2 0 2 4": b"true",
            b"majority_interval 2 0 0 0 4": b"false",
        }
        for request, expected in cases.items():
            with self.subTest(request=request):
                r = self.run_request(b"AE1 " + request)
                self.assertEqual((r.returncode, r.stdout, r.stderr),
                                 (0, b"OK " + expected + b"\n", b""))

    def test_invalid(self):
        for data in (b"", b"AE2 mean 1 1", b"AE1 mean 0", b"AE1 median 100001",
                     b"AE1 mean 2 1", b"AE1 mean 1 1 extra", b"AE1 mean 1 +1",
                     b"AE1 mean 1 1000000000000000001", b"AE1 mean 1 -0",
                     b"AE1 sum 1 1", b"AE1 summary 0", b"AE1 summary 1 0 extra", b"AE1 quantile 1 1 0 0",
                     b"AE1 trimmed_mean 1 1 0", b"AE1 block_means 1 2 0",
                     b"AE1 mean_retained 1 1 0", b"AE1 majority_interval 1 1 0 0", b"AE1 mean 1 " + b"9" * 100,
                     b" " * 2_200_001, b"AE1 mean 1 1\x00", b"AE1 mean 1 1\x1a"):
            with self.subTest(data=data[:60]):
                r = self.run_request(data)
                self.assertEqual((r.returncode, r.stdout, r.stderr),
                                 (2, b"", b"ERR invalid_request\n"))


if __name__ == "__main__":
    unittest.main()
