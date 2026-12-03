"""Bring the library's catalog into this computer's (CATSYNC; Ibrahim 2026-11-22, 2026-12-03 «ابدأ المزامنة»).

Reads data/inbox_received/<name>_catalog.json (saved by scripts/inbox_pull.py from a daily file of 0.9.24 or later) and
compares it with data/library.db (backend/catalog_sync.compare):

  NEW     a book the library has and this computer does not (SKU / barcode unknown here) → added here with the library's
          SKU, barcode, title, author, publisher, ISBN, language, genre, price, quantity; research_status «pending» so
          the research tracks pick it up; source «library_sync». The next update joins it with the library's own record
          by SKU / barcode (scripts/apply_update.py same_book), so no copy is made there.
  STOCK   quantity / price / active differ → the library's value (Rewaa is the library's)
  NAMES   title / author / publisher differ → listed only, for Ibrahim (the values decided here stay)
  GONE    in stock here, not in the library's list → listed only (deleting is MGR's, with Ibrahim's approval)

  backend/venv/bin/python scripts/apply_library_catalog.py data/inbox_received/<name>_catalog.json           dry run
  backend/venv/bin/python scripts/apply_library_catalog.py data/inbox_received/<name>_catalog.json --apply   backup + write
Every write is in audit_log «library.catalog_sync» with the file name (rule 12: the source).
"""
import argparse
import json
import os
import sqlite3
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "backend"))
import catalog_sync  # noqa: E402
import models  # noqa: E402

NEW_COLS = ("rewaa_sku", "barcode", "title", "author", "publisher", "isbn", "language", "genre", "price", "quantity", "active")


def load_ours(conn):
    cols = [r[1] for r in conn.execute("PRAGMA table_info(books)")]
    use = [c for c in catalog_sync.FIELDS if c in cols]
    return {r[0]: dict(zip(use, r)) for r in conn.execute(f"SELECT {', '.join(use)} FROM books")}


def run(path, apply=False, db=None, say=print):
    name = os.path.basename(path)
    data = json.load(open(path, encoding="utf-8"))
    if data.get("format") != catalog_sync.FORMAT:
        raise SystemExit(f"{name}: not a {catalog_sync.FORMAT} file")
    conn = sqlite3.connect(db or models.DB_PATH)
    ours = load_ours(conn)
    res = catalog_sync.compare(data.get("books") or [], ours)
    title = lambda bid: (ours.get(bid) or {}).get("title") or "?"
    say(f"{name}: library {len(data.get('books') or [])} books · here {len(ours)} · matched {res['matched']} · new {len(res['new'])}"
        f" · stock/price changes {len(res['stock'])} · name differences {len(res['names'])} · in stock here, not there {len(res['missing_there'])}")
    for b in res["new"]:
        say(f"  NEW «{b.get('title')}» — {b.get('author') or '—'} · SKU {b.get('rewaa_sku') or '—'} · qty {b.get('quantity')} · {b.get('price')}")
    for bid, f, here, there in res["stock"]:
        say(f"  STOCK {bid} «{title(bid)}» {f}: {here!r} → {there!r}")
    for bid, f, here, there in res["names"]:
        say(f"  NAME (kept here) {bid} «{title(bid)}» {f}: here {here!r} · library {there!r}")
    for bid in res["missing_there"]:
        say(f"  NOT THERE {bid} «{title(bid)}» (qty {ours[bid].get('quantity')})")
    if not apply:
        say("(dry run: nothing written)")
        return res
    if not (res["new"] or res["stock"]):
        say("nothing to write")
        return res
    bdir = os.path.join(ROOT, "backups")
    os.makedirs(bdir, exist_ok=True)
    if db is None:
        bk = os.path.join(bdir, f"library-before-catalog-sync-{time.strftime('%Y%m%d-%H%M%S')}.db")
        b = sqlite3.connect(bk)
        conn.backup(b)
        b.close()
        say(f"backup {bk}")
    now = time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
    added = 0
    with conn:
        for bid, f, here, there in res["stock"]:
            conn.execute(f"UPDATE books SET {f} = ?, last_synced_at = ? WHERE book_id = ?", (there, now, bid))
            conn.execute("INSERT INTO audit_log (at, username, action, target, details) VALUES (?, ?, ?, ?, ?)",
                         (now, "MGR (Claude)", "library.catalog_sync", str(bid),
                          json.dumps({f: [here, there], "source": f"library catalog {name}"}, ensure_ascii=False)))
        for b in res["new"]:
            row = {c: b.get(c) for c in NEW_COLS if b.get(c) is not None}
            row.setdefault("author", "")
            row.setdefault("active", 1)
            row.update(source="library_sync", last_synced_at=now, research_status="pending")
            cur = conn.execute(f"INSERT INTO books ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})", list(row.values()))
            conn.execute("INSERT INTO audit_log (at, username, action, target, details) VALUES (?, ?, ?, ?, ?)",
                         (now, "MGR (Claude)", "library.catalog_sync", str(cur.lastrowid),
                          json.dumps({"added": row, "library_book_id": b.get("book_id"), "source": f"library catalog {name}"},
                                     ensure_ascii=False)))
            added += 1
    say(f"applied: {len(res['stock'])} stock/price changes · {added} books added (research pending)")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog_json")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    run(a.catalog_json, a.apply)


if __name__ == "__main__":
    main()
