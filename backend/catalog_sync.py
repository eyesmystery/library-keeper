"""Catalog sync between the library and Ibrahim's Mac (CATSYNC).

Ibrahim 2026-11-22: «المفروض الملف اليومي يكون فيه كل شيء … عشان يصير مزامنة بين جهازي وجهاز المكتبة»; 2026-12-03:
«ابدأ المزامنة». The library's daily inbox file (backend/inbox_send.py) carries a compact copy of its catalog —
every book with its Rewaa SKU, barcode, quantity, price and the few fields that say which book it is. On Ibrahim's
Mac, scripts/inbox_pull.py saves it beside the file and scripts/apply_library_catalog.py compares it with the
database here:

  - a book the library has and we do not (its SKU / barcode unknown here) → added here, marked for research
  - quantity / price / active differ → the library's values (Rewaa is the library's, Ibrahim 2026-09-28)
  - title / author / publisher differ → listed for Ibrahim only (the values decided here stay)
  - a book here the library no longer has → listed only (deleting is MGR's, with Ibrahim's approval — rule 11)

Standard library only. Nothing here writes; compare() is pure.
"""
import re

FORMAT = "manar-catalog-1"
FIELDS = ("book_id", "rewaa_sku", "barcode", "isbn", "title", "author", "publisher", "language", "genre",
          "price", "quantity", "active", "source", "last_synced_at")
STOCK = ("quantity", "price", "active")
NAMES = ("title", "author", "publisher")


def export_rows(conn):
    """-> {"format", "count", "books": [compact rows]} for the whole catalog of this computer."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(books)")}
    use = [c for c in FIELDS if c in cols]
    rows = []
    for r in conn.execute(f"SELECT {', '.join(use)} FROM books ORDER BY book_id"):
        rows.append({c: v for c, v in zip(use, r) if v is not None and v != ""})
    return {"format": FORMAT, "count": len(rows), "books": rows}


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def _num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return None


def _same_value(field, a, b):
    if field in ("price",):
        return _num(a) == _num(b)
    if field in ("quantity", "active"):
        try:
            return int(a or 0) == int(b or 0)
        except (TypeError, ValueError):
            return a == b
    return _norm(a) == _norm(b)


def compare(library_books, ours):
    """library_books: the rows of the library's file; ours: {book_id: row} of the database here.
    -> {"new": [lib rows], "stock": [(our_id, field, ours, theirs)], "names": [(our_id, field, ours, theirs)],
        "missing_there": [our ids in stock here that the library does not list], "matched": n}"""
    by_sku, by_bar = {}, {}
    for bid, r in ours.items():
        if r.get("rewaa_sku"):
            by_sku.setdefault(str(r["rewaa_sku"]).strip(), bid)
        if r.get("barcode"):
            by_bar.setdefault(str(r["barcode"]).strip(), bid)
    out = {"new": [], "stock": [], "names": [], "missing_there": [], "matched": 0}
    seen = set()
    for lb in library_books:
        bid = None
        if lb.get("rewaa_sku") and str(lb["rewaa_sku"]).strip() in by_sku:
            bid = by_sku[str(lb["rewaa_sku"]).strip()]
        elif lb.get("barcode") and str(lb["barcode"]).strip() in by_bar:
            bid = by_bar[str(lb["barcode"]).strip()]
        elif (lb.get("book_id") in ours and not lb.get("rewaa_sku") and not ours[lb["book_id"]].get("rewaa_sku")
              and _norm(ours[lb["book_id"]].get("title")) == _norm(lb.get("title"))):
            bid = lb["book_id"]   # a book with no SKU on either side: same id and same title
        if bid is None or bid in seen:
            if bid is None:
                out["new"].append(lb)
            continue
        seen.add(bid)
        out["matched"] += 1
        r = ours[bid]
        for f in STOCK:
            if f in lb or f in r:
                if not _same_value(f, r.get(f), lb.get(f)):
                    out["stock"].append((bid, f, r.get(f), lb.get(f)))
        for f in NAMES:
            if lb.get(f) and r.get(f) and not _same_value(f, r.get(f), lb.get(f)):
                out["names"].append((bid, f, r.get(f), lb.get(f)))
    out["missing_there"] = [bid for bid, r in ours.items()
                            if bid not in seen and int(r.get("quantity") or 0) > 0 and int(r.get("active") if r.get("active") is not None else 1)]
    return out
