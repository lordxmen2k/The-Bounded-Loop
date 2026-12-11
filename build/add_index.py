#!/usr/bin/env python3
"""Insert index marks into the chapter sources.

One mark per term per chapter: the first occurrence of the term in each
chapter file gets an index mark immediately after it.

The script is idempotent and safe to re-run: it removes every mark it has
placed before it places any, so a mark can never end up nested inside
another one. A nested index is a runaway recursion, and the build dies with
a TeX capacity error that explains nothing.

Marks are not placed inside a label, a heading, a caption or an item
argument, because those are written to an auxiliary file and read back,
where the index expands again. Nor inside a verbatim region, where the mark
would be printed as literal text.

Usage:  python3 build/add_index.py
"""
import glob
import os
import re
import sys

TERMS = [
    ("Associated data", r"associated data"),
    ("Attestation", r"remote attestation|attestation"),
    ("Attester", r"attester"),
    ("Authenticated encryption", r"authenticated encryption|AEAD"),
    ("Binding, four-way", r"four-way binding|four way binding"),
    ("Canonicalisation", r"canonicali[sz]"),
    ("CBD, centred binomial", r"centred binomial|CBD"),
    ("Certificate", r"certificate"),
    ("Collision resistance", r"collision resistance|collision-resistant"),
    ("Compression", r"Compress_|compression"),
    ("Decapsulation", r"decapsulat"),
    ("DSSE", r"DSSE"),
    ("Entropy", r"entropy"),
    ("Explicit rejection", r"explicit rejection"),
    ("Fiat-Shamir with aborts", r"Fiat-Shamir"),
    ("FO transform", r"Fujisaki-Okamoto|FO transform"),
    ("GCM", r"GCM|Galois/Counter"),
    ("GHASH", r"GHASH"),
    ("HQC", r"HQC"),
    ("HKDF", r"HKDF"),
    ("HMAC", r"HMAC"),
    ("Implicit rejection", r"implicit rejection"),
    ("in-toto", r"in-toto"),
    ("KEM", r"key encapsulation|KEM"),
    ("Key derivation", r"key derivation|key schedule"),
    ("Key separation", r"key separation|separation of key"),
    ("K-PKE", r"K-PKE"),
    ("Lattice, module", r"module lattice"),
    ("Length extension", r"length extension|length-extension"),
    ("Manifest", r"manifest"),
    ("ML-DSA", r"ML-DSA"),
    ("ML-KEM", r"ML-KEM"),
    ("Nonce", r"nonce"),
    ("Nonce reuse", r"nonce reuse|reusing a nonce|nonce is reused"),
    ("NTT", r"number theoretic transform|NTT"),
    ("Omission", r"omission|omits|omitted"),
    ("Origin, transaction", r"\borigin\b"),
    ("PAE", r"pre-authentication encoding|PAE"),
    ("Preimage resistance", r"preimage"),
    ("Provenance", r"provenance"),
    ("Public key encryption", r"public key encryption"),
    ("Quantum resistance", r"quantum-resistant|quantum resistance"),
    ("Random oracle", r"random oracle"),
    ("Replay", r"replay"),
    ("Revocation", r"revocation|revoke"),
    ("Salt", r"\bsalt\b"),
    ("Security category", r"security category|category [1-5]"),
    ("SHA-384", r"SHA-384"),
    ("Signature", r"signature"),
    ("Signing oracle", r"signing oracle"),
    ("SLSA", r"SLSA"),
    ("Software provenance", r"software provenance|supply chain"),
    ("Subject", r"\bsubject"),
    ("Substitution", r"substitut"),
    ("Transparency log", r"transparency log"),
    ("Trust anchor", r"trust anchor"),
    ("Verifier", r"verifier"),
    ("Relying party", r"relying party"),
    ("X.509", r"X\.509"),
]

BLOCKED = re.compile(
    r"\\(label|caption|texttt|code|chapter|section|subsection|part|title|item)\["
    r"|\\(label|caption|texttt|code|chapter|section|subsection|part|title|"
    r"ref|eqref|pageref)\{")
MARK = re.compile(r"\\idx\{[^{}]*\}")
VERB_START = re.compile(r"\\begin\{(codeblock|verbatim|leanquote)\}")
VERB_END = re.compile(r"\\end\{(codeblock|verbatim|leanquote)\}")


def bounded(pattern):
    out = []
    for part in pattern.split("|"):
        if part.startswith("\\b") or part.endswith("\\b"):
            out.append(part)
        else:
            out.append(r"\b%s\b" % part)
    return "|".join(out)


def strip_marks(text):
    previous = None
    while previous != text:
        previous = text
        text = MARK.sub("", text)
    return text


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    files = sorted(glob.glob(os.path.join(root, "source", "chapters", "ch*.tex")))
    total = 0
    for path in files:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        text = strip_marks(text)
        lines = text.split("\n")
        verbatim = False
        for entry, pattern in TERMS:
            placed = False
            for n, line in enumerate(lines):
                if verbatim:
                    if VERB_END.search(line):
                        verbatim = False
                    continue
                if VERB_START.search(line):
                    verbatim = True
                    continue
                if line.lstrip().startswith("%"):
                    continue
                if BLOCKED.search(line):
                    continue
                spans = [m.span() for m in MARK.finditer(line)]
                match = None
                for candidate in re.finditer(bounded(pattern), line):
                    if any(a <= candidate.start() < b for a, b in spans):
                        continue
                    match = candidate
                    break
                if not match:
                    continue
                lines[n] = (line[:match.end()] + ("\\idx{%s}" % entry)
                            + line[match.end():])
                placed = True
                break
            if placed:
                total += 1
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))
    print("marks inserted:", total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
