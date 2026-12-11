"""Compare every sentence of a tailored CV or letter markdown with its closest sentence in the CV library (data/*.md).

check_claims.py only catches claims you have already retired. This catches new, unsourced wording:
a line retyped from memory that the library never had, or a library sentence with one figure or award
quietly changed ("a 400-page report" becoming "a 900-page report", "Silver" becoming "Gold").

A sentence passes only if it appears word for word in the library, or it scores 0.97+ AND adds no word
or number its closest library sentence lacks. Cutting words from a library sentence is still fine.

Usage: python scripts/check_against_library.py <file.md> [<file.md> ...]
Every line printed must be justified from verified_facts.md or cut BEFORE upload. Exit 1 if any line is printed.
Source notes below "---

## Source notes" are ignored. Files with STALE in the name are not used as library.
"""
import difflib
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def norm(s):
    return re.sub(r"\s+", " ", s.replace("*", "")).strip().lower()


def words(s):
    return set(re.findall(r"\w+", norm(s)))


def library():
    sentences, text = [], []
    for f in glob.glob(os.path.join(ROOT, "data", "*.md")):
        name = os.path.basename(f)
        if "STALE" in name:
            continue
        for line in open(f, encoding="utf-8").read().split("\n"):
            line = re.sub(r"^[-*>\s]+", "", line).replace("*", "")
            text.append(norm(line))
            for s in re.split(r"(?<=[.!?])\s+", line):
                if len(s) > 20:
                    sentences.append((s.strip(), name))
    return sentences, "\n".join(text)


def main(files):
    libs, lib_text = library()
    flagged = 0
    for f in files:
        body = open(f, encoding="utf-8").read().split("\n---\n\n## Source notes")[0]
        print("=====", os.path.basename(f))
        seen = set()
        for line in body.split("\n"):
            if not line.strip() or line.startswith("#"):
                continue
            t = re.sub(r"^[-*]\s*", "", line.strip()).replace("*", "")
            for s in re.split(r"(?<=[.!?])\s+", t):
                if len(s) < 4 or s in seen:
                    continue
                seen.add(s)
                if norm(s) in lib_text:
                    continue
                best = max(libs, key=lambda x: difflib.SequenceMatcher(None, norm(s), norm(x[0])).ratio())
                r = difflib.SequenceMatcher(None, norm(s), norm(best[0])).ratio()
                new = sorted(words(s) - words(best[0]))
                if r < 0.97 or new:
                    flagged += 1
                    extra = f"\n     NEW: {', '.join(new)}" if new else ""
                    print(f"{r:.2f} CV : {s}\n     LIB: {best[0][:220]}  [{best[1]}]{extra}\n")
    print(f"{flagged} line(s) to justify or cut")
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
