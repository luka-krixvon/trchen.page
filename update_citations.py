#!/usr/bin/env python3
"""Set the citation figures that the page quotes from Google Scholar.

    python3 update_citations.py              # show the profile link and what is on file
    python3 update_citations.py 112 6 5      # citations, h-index, i10-index

Google Scholar has no API and blocks automated clients outright, so these three
numbers cannot be fetched: open the profile, read the "Cited by" box, and pass
the "All" column here. Everything else on the page that moves is fetched by
refresh_metrics.py; this script is the one place hand-copied figures enter.

It stamps site.metrics_updated with today's date, because that date is printed
on the page beside the figures, and it rebuilds the pages so the change does
not sit unbuilt in content.json.
"""
import json
import pathlib
import subprocess
import sys
from datetime import date

HERE = pathlib.Path(__file__).parent
CJ = HERE / "content.json"
KEYS = ("citations", "h_index", "i10_index")


def load():
    raw = CJ.read_text(encoding="utf-8")
    c = json.loads(raw)
    if json.dumps(c, indent=2, ensure_ascii=False) + "\n" != raw:
        sys.exit("content.json does not round-trip; refusing to rewrite and reformat it.")
    return c


def main(argv):
    c = load()
    cur = {k: c["counts"].get(k) for k in KEYS}
    url = (c.get("metrics") or {}).get("source_url", "(no source_url on file)")

    if len(argv) != 3:
        print("profile : %s" % url)
        print("on file : citations %s, h-index %s, i10 %s  (as of %s)"
              % (cur["citations"], cur["h_index"], cur["i10_index"],
                 c["site"].get("metrics_updated")))
        print("\nRead the 'All' column of the Cited by box, then:")
        print("    python3 %s <citations> <h-index> <i10-index>" % pathlib.Path(__file__).name)
        return 0 if len(argv) == 0 else 2

    try:
        new = dict(zip(KEYS, (int(a) for a in argv)))
    except ValueError:
        sys.exit("All three arguments must be whole numbers: citations h-index i10-index")

    # Scholar's own figures can only sit in this order; anything else is a typo
    # or a misread column, and silently publishing it would be worse than stopping.
    if min(new.values()) < 0:
        sys.exit("Negative figure; nothing written.")
    if new["h_index"] > new["citations"]:
        sys.exit("h-index %(h_index)s exceeds citations %(citations)s; nothing written." % new)
    if new["i10_index"] > len(c["publications"]):
        sys.exit("i10-index %d exceeds the %d publications on file; nothing written."
                 % (new["i10_index"], len(c["publications"])))

    if new == cur:
        print("Figures unchanged (%s); content.json left alone." % new["citations"])
        return 0

    drop = cur["citations"] - new["citations"]
    if cur["citations"] and drop > max(5, cur["citations"] // 10):
        print("NOTE: citations fall %d, from %s to %s. Scholar does revise downward,"
              % (drop, cur["citations"], new["citations"]))
        print("      but check you read the 'All' column and not 'Since 20xx'.\n")

    c["counts"].update(new)
    c["site"]["metrics_updated"] = date.today().isoformat()
    CJ.write_text(json.dumps(c, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for k in KEYS:
        if cur[k] != new[k]:
            print("  %-10s %s -> %s" % (k, cur[k], new[k]))
    print("  %-10s %s" % ("as of", c["site"]["metrics_updated"]))

    subprocess.run([sys.executable, str(HERE / "build.py")], check=True)
    print("\nTo publish:\n    git add -A && git commit -m 'Refresh the Google Scholar figures' && git push")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
