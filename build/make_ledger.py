#!/usr/bin/env python3
"""
Build the book's single source ledger from the three verification ledgers.

research/source_ledger.md is the book's only source of truth. It is
generated, not hand-written, so that it cannot drift from the ledgers
the verification passes produced.
"""
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
RESEARCH = ROOT / "research"

HEADERS = {
    "nist": ("NIST standards and NIST publications", "NIST"),
    "ietf": ("IETF specifications and attestation standards",
             "IETF and the attestation community"),
    "policy": ("United States policy, and the quantum-threat and attestation "
               "literature", "Policy and literature"),
}

OUT = [
    "# Source ledger",
    "",
    "This is the book's only source of truth. Every row was checked against a",
    "primary record --- the issuing agency's own publication page, the RFC",
    "Editor, the Federal Register, or the publisher --- and the HTTP status",
    "observed on the retrieval date is recorded in the per-domain ledger named",
    "in the last column.",
    "",
    "Retrieval date for every check: **11 December 2026 (UTC)**.",
    "",
    "Prose in the manuscript is written from this ledger, not the other way",
    "round. Where a claim could not be verified it is marked **UNVERIFIED** in",
    "the manuscript and listed in corrections.md.",
    "",
    "Identifiers are never cited from memory. Three identifiers that a prior",
    "draft of this book would have carried were found to be wrong by this pass",
    "and are recorded in corrections.md: there is no published FIPS 206, RFC",
    "9711 is the Entity Attestation Token rather than the attestation-phrases",
    "document, and NIST IR 8547 is a final report of October 2026 rather than",
    "the November 2024 draft.",
    "",
]


def rows_of(text):
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        if cells[0].lower() in ("#", "no.", "id", "item"):
            continue
        if not re.match(r"^[A-Z0-9]", cells[0]):
            continue
        out.append(cells)
    return out


for key in ("nist", "ietf", "policy"):
    path = RESEARCH / ("source_ledger_%s.md" % key)
    if not path.exists():
        continue
    title, subtitle = HEADERS[key]
    OUT.append("## " + title)
    OUT.append("")
    OUT.append("Domain: **%s**. Full ledger, with the status code observed for "
               "every URL: source_ledger_%s.md." % (subtitle, key))
    OUT.append("")
    OUT.append("| # | Source | Identifier / locator | What it supports in the book |")
    OUT.append("|---|--------|----------------------|------------------------------|")
    for cells in rows_of(path.read_text(encoding="utf-8")):
        c = (cells + ["", "", "", ""])[:4]
        c = [x.replace("\\|", "/").replace("\\n", " ") for x in c]
        if not c[1]:
            continue
        OUT.append("| " + " | ".join(c) + " |")
    OUT.append("")

OUT.append("## Corrections and non-findings")
OUT.append("")
OUT.append("The verification passes also produced a list of things that a")
OUT.append("manuscript might plausibly have asserted and that the primary")
OUT.append("record contradicts. Those are recorded in corrections.md, together")
OUT.append("with the correction that was made and the source that establishes")
OUT.append("it.")
OUT.append("")

(RESEARCH / "source_ledger.md").write_text("\n".join(OUT), encoding="utf-8")
print("wrote research/source_ledger.md")
