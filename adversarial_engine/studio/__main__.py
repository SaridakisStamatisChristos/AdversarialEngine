"""Local CLI adapter for the same validated studio service."""
import argparse
import json
import sys
from .registry import CAPABILITIES
from .service import Service
from .contracts import JobError


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=tuple(CAPABILITIES))
    p.add_argument("--parameters",default="{}",help="JSON object of bounded operation parameters")
    p.add_argument("--backend",choices=("python","native"),default="python")
    p.add_argument("--native-binary",help="Trusted locally installed executable, not request data")
    a = p.parse_args()
    try:
        if len(a.parameters)>4096:
            raise ValueError("parameters too large")
        r = Service(a.native_binary).execute({"schema":1,"operation":a.operation,
                                               "backend":a.backend,"parameters":json.loads(a.parameters)})
        sys.stdout.buffer.write(r.data)
        return 0
    except (ValueError,JobError,OSError) as exc:
        p.exit(2,"error: "+str(exc)+"\n")


if __name__ == "__main__":
    raise SystemExit(main())
