"""Frozen fictional retrieval fixtures and independently authored judgments.

No sampled clicks, real domains, user identities, or external data.
Document IDs are local to each collection. Unlisted judgments are zero.
"""
from dataclasses import dataclass
from .core import Document

@dataclass(frozen=True)
class Judgment:
    query_id: str
    tokens: tuple[str, ...]
    grades: tuple[tuple[int, int], ...]

@dataclass(frozen=True)
class Collection:
    name: str
    split: str
    documents: tuple[Document, ...]
    judgments: tuple[Judgment, ...]

def _docs(rows):
    return tuple(Document(i, tuple(text.split())) for i, text in rows)

def collections() -> tuple[Collection, ...]:
    return (
        Collection("fictional-workshop", "development", _docs((
            (10, "lathe spindle bearing alignment maintenance"),
            (20, "lathe spindle vibration troubleshooting bearing"),
            (30, "lathe lathe lathe decorative miniature catalog"),
            (40, "mill cutter feed calibration"),
            (50, "mill cutter replacement maintenance"),
            (60, "wooden cabinet finish decorative"),
            (70, "bearing lubrication reference"),
            (80, "calibration instrument reference"),
        )), (
            Judgment("w1", ("lathe","bearing"), ((10,3),(20,2),(70,1))),
            Judgment("w2", ("mill","cutter"), ((40,3),(50,2))),
            Judgment("w3", ("instrument","calibration"), ((80,3),(40,1))),
        )),
        Collection("fictional-archive", "holdout", _docs((
            (10, "harbor ledger cargo inventory manifest"),
            (20, "harbor harbor harbor painting illustration"),
            (30, "shipping manifest cargo record"),
            (40, "orchard cultivation irrigation manual"),
            (50, "orchard irrigation soil moisture report"),
            (60, "water storage reservoir engineering"),
            (70, "archive index manuscripts catalog"),
            (80, "inventory accounting ledger guide"),
            (90, "manuscript preservation paper conservation"),
        )), (
            Judgment("a1", ("harbor","cargo","manifest"), ((10,3),(30,2),(80,1))),
            Judgment("a2", ("orchard","irrigation"), ((40,3),(50,2),(60,1))),
            Judgment("a3", ("manuscript","preservation"), ((90,3),(70,1))),
            Judgment("a4", ("unknown","topic"), ()),
        )),
        Collection("fictional-observatory", "holdout", _docs((
            (10, "telescope mirror optical alignment procedure"),
            (20, "telescope mirror cleaning guide"),
            (30, "telescope telescope telescope toy catalog"),
            (40, "spectrometer wavelength calibration reference"),
            (50, "spectral measurement wavelength error report"),
            (60, "clock synchronization timing reference"),
            (70, "timing clock drift measurement"),
            (80, "optical lens assembly alignment"),
            (90, "weather cloud observation log"),
            (100, "calibration reference instrument guide"),
        )), (
            Judgment("o1", ("telescope","alignment"), ((10,3),(20,1),(80,2))),
            Judgment("o2", ("wavelength","calibration"), ((40,3),(50,2),(100,1))),
            Judgment("o3", ("clock","timing"), ((60,3),(70,2))),
        )),
    )
