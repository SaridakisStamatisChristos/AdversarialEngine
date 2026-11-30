"""Exercise the actual opt-in native studio backend on all fixed fixtures."""
from pathlib import Path
import sys
import unittest

BINARY = Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from adversarial_engine.studio.service import Service


class NativeStudio(unittest.TestCase):
    def test_exact_fixtures(self):
        service = Service(BINARY)
        for case in range(4):
            request = {"schema":1,"operation":"measurement_summary","backend":"native","parameters":{"case":case}}
            native = service.execute(request)
            python = service.execute({**request,"backend":"python"})
            self.assertEqual(native.data,python.data)
            self.assertEqual(native.verification,"exact_reference")
            self.assertEqual(native.backend,"native")
            self.assertEqual(native.backend_version,"AE1")
            self.assertNotEqual(native.fingerprint,python.fingerprint)


if __name__ == "__main__":
    unittest.main()
