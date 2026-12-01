#!/usr/bin/env python3
"""
Fail if the retired brand name "TCN Group" appears in the docs.

Public material names "Valli Creative". TCN Group is the parent company and is
named only when the parent relationship is stated deliberately (zero such cases
in the docs; the legal entity on Privacy/Terms is OJOS, LLC and lives in the app,
not here).

WHY THIS EXISTS. The docs footer read "A TCN Group product" on every generated
page, sourced from the single `_src/docs.html`. A rename that is done once drifts
back the same way the marketing footer did. This guard closes that class.

Scope: the source of truth (`_src/docs.html`) AND every generated output
(root *.html, llms.txt, llms-full.txt). Internal markdown is not scanned.

Usage:
  python3 scripts/check_brand_naming.py            # check, exit 1 on any hit
  python3 scripts/check_brand_naming.py [file ...] # check only these
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAD = re.compile(r"TCN\s+Group", re.I)


def iter_files(explicit: list[str]) -> list[Path]:
    if explicit:
        return [ROOT / a for a in explicit]
    files = list(ROOT.glob("*.html")) + list(ROOT.glob("*.txt"))
    src = ROOT / "_src" / "docs.html"
    if src.exists():
        files.append(src)
    return sorted(set(files))


def main() -> None:
    files = iter_files([a for a in sys.argv[1:] if not a.startswith("-")])
    hits: dict[str, list[int]] = {}
    checked = 0
    for path in files:
        if not path.exists():
            continue
        checked += 1
        for i, line in enumerate(path.read_text(errors="ignore").splitlines(), 1):
            if BAD.search(line):
                hits.setdefault(str(path.relative_to(ROOT)), []).append(i)

    if not hits:
        print(f"OK: {checked} docs file(s) checked, no retired 'TCN Group' name.")
        return

    total = sum(len(v) for v in hits.values())
    print(f"FAIL: 'TCN Group' in {total} place(s) across {len(hits)} file(s).")
    print("Docs name 'Valli Creative'. Edit _src/docs.html and regenerate.\n")
    for f, lines in hits.items():
        print(f"  {f}: lines {', '.join(map(str, lines))}")
    sys.exit(1)


if __name__ == "__main__":
    main()
