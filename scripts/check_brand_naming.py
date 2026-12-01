#!/usr/bin/env python3
"""
Fail if a retired brand name appears in the docs.

Public material names the Off Hours brand, with OJOS, LLC as the operator and
vendor of record (matching the marketing footer). Two things are retired from
the docs:

- "TCN Group" is the parent holding company; it is the vendor of nothing here
  and is only named when the parent relationship is stated deliberately (zero
  such cases today).
- The vendor line "Valli Creative product": the vendor of record is OJOS, LLC,
  so the imprint must not read "A Valli Creative product". ("Valli Creative" as
  heritage/story copy is fine and is not blocked.)

WHY THIS EXISTS. The docs footer read "A TCN Group product" on every generated
page, sourced from the single `_src/docs.html`; a later rename swept it to
"A Valli Creative product". Both are retired. A rename that is done once drifts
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
BAD = re.compile(r"TCN\s+Group|Valli\s+Creative\s+product", re.I)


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
        print(f"OK: {checked} docs file(s) checked, no retired name or vendor line.")
        return

    total = sum(len(v) for v in hits.values())
    print(f"FAIL: retired name/vendor line in {total} place(s) across {len(hits)} file(s).")
    print("Docs name the Off Hours brand with OJOS, LLC as operator.")
    print("Edit _src/docs.html and regenerate with scripts/build_pages.py.\n")
    for f, lines in hits.items():
        print(f"  {f}: lines {', '.join(map(str, lines))}")
    sys.exit(1)


if __name__ == "__main__":
    main()
