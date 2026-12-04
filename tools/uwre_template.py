#!/usr/bin/env python3
"""Template factory and component library (UWRE-19/20).
  uwre_template.py split SITE_DIR
  uwre_template.py reskin SRC DEST [--tokens JSON] [--text JSON] [--title T]
  uwre_template.py register LIB COMPONENT_DIR
  uwre_template.py compose LIB SPEC.json OUT
Exit 0 ok, 1 refused, 2 usage."""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
from modules.uwre import library as L, template as T  # noqa: E402


def main(argv=None):
    a = list(sys.argv[1:] if argv is None else argv)
    if not a:
        print(__doc__)
        return 2
    cmd, rest = a[0], a[1:]

    def opt(name):
        if name in rest:
            i = rest.index(name)
            v = rest[i + 1]
            del rest[i:i + 2]
            return v
        return None
    try:
        if cmd == "split" and len(rest) == 1:
            r = T.split_report(rest[0])
        elif cmd == "reskin":
            tk, tx, ti = opt("--tokens"), opt("--text"), opt("--title")
            if len(rest) != 2:
                print(__doc__)
                return 2
            r = T.reskin(rest[0], rest[1], json.loads(tk) if tk else None, json.loads(tx) if tx else None, ti)
        elif cmd == "register" and len(rest) == 2:
            r = L.register(*rest)
        elif cmd == "compose" and len(rest) == 3:
            r = L.compose(rest[0], json.load(open(rest[1], encoding="utf-8")), rest[2])
        else:
            print(__doc__)
            return 2
    except (T.TemplateRefused, L.LibraryRefused) as e:
        print("REFUSED: %s" % e)
        return 1
    print(json.dumps(r, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
