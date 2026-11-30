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

    def test_invalid(self):
        for data in (b"", b"AE2 mean 1 1", b"AE1 mean 0", b"AE1 median 100001",
                     b"AE1 mean 2 1", b"AE1 mean 1 1 extra", b"AE1 mean 1 +1",
                     b"AE1 mean 1 1000000000000000001", b"AE1 mean 1 -0",
                     b"AE1 sum 1 1", b"AE1 mean 1 " + b"9" * 100,
                     b" " * 2_200_001, b"AE1 mean 1 1\x00", b"AE1 mean 1 1\x1a"):
            with self.subTest(data=data[:60]):
                r = self.run_request(data)
                self.assertEqual((r.returncode, r.stdout, r.stderr),
                                 (2, b"", b"ERR invalid_request\n"))


if __name__ == "__main__":
    unittest.main()
