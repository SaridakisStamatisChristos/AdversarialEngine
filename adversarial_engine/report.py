"""Generate a self-contained offline HTML summary of a local JSON report."""
import argparse
import html
import json
import math
from pathlib import Path

def render(data):
    if data["schema_version"] != 1:
        raise ValueError("unsupported schema")
    rows = []
    for condition, methods in (("Lexical", {"BM25": data["lexical_baseline"]}),
                               ("Clean", data["clean"]),
                               ("Contaminated", data["contaminated"])):
        for name, metrics in methods.items():
            n, a = metrics["ndcg_at_5"], metrics["top1_accuracy"]
            if any(type(v) not in (int,float) or not math.isfinite(v) or not 0 <= v <= 1
                   for v in (n,a)):
                raise ValueError("invalid metric")
            rows.append(f"<tr><td>{condition}</td><td>{html.escape(name)}</td>"
                        f"<td>{n:.4f}</td><td>{a:.4f}</td></tr>")
    return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; style-src 'unsafe-inline'\">"
            "<title>AdversarialEngine report</title><style>body{font:16px system-ui;"
            "max-width:900px;margin:3rem auto;padding:1rem}table{border-collapse:collapse}"
            "td,th{padding:.75rem;border:1px solid #999;text-align:left}</style>"
            "<h1>AdversarialEngine</h1><p>Fictional offline benchmark; not a real search service.</p>"
            f"<p>Observations: {html.escape(str(data['sessions']))}; seed: {html.escape(str(data['seed']))}</p>"
            "<table><thead><tr><th>Condition</th><th>Estimator</th><th>NDCG@5</th>"
            "<th>Top-1 accuracy</th></tr></thead><tbody>" + "".join(rows)
            + "</tbody></table></html>")

def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    a = p.parse_args(argv)
    try:
        with a.input.open("rb") as f:
            raw = f.read(1_048_577)
        if len(raw) > 1_048_576:
            raise ValueError("report exceeds 1 MiB")
        document = render(json.loads(raw))
        with a.output.open("x",encoding="utf-8") as f:
            f.write(document)
    except (OSError,ValueError,TypeError,KeyError,AttributeError,RecursionError) as e:
        p.exit(2,f"error: {e}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
