"""[CATSYNC] The library's catalog in the daily file, compared and applied here (Ibrahim 2026-11-22 / 2026-12-03 «ابدأ المزامنة»)."""
import json, os, sqlite3, sys, tempfile
sys.path.insert(0, os.getcwd())
import models; models.init_db()
import catalog_sync
sys.path.insert(0, os.path.join(os.path.dirname(os.getcwd()), "scripts"))
import apply_library_catalog as ALC
P = F = 0
def ok(c, m):
    global P, F
    print(("PASS " if c else "FAIL ") + m); P += bool(c); F += (not c)

conn = models.get_connection()
ex = catalog_sync.export_rows(conn)
ok(ex["format"] == catalog_sync.FORMAT and ex["count"] == len(ex["books"]) > 0, f"export: {ex['count']} books")
ok(all("book_id" in b and "title" in b for b in ex["books"]) and not any("summary" in b for b in ex["books"]), "export: compact rows only")
ok(len(json.dumps(ex, ensure_ascii=False)) < 40 * 1024 * 1024, "export fits the inbox file limit")
conn.close()

# a library copy: one stock change, one price change, one name change, one new book, one gone
tmp = tempfile.mkdtemp()
db = os.path.join(tmp, "here.db")
src = sqlite3.connect(models.DB_PATH); dst = sqlite3.connect(db); src.backup(dst); src.close()
dst.execute("UPDATE books SET rewaa_sku = 'SKU-' || book_id")
dst.commit()
rows = catalog_sync.export_rows(dst)["books"]
dst.close()
a, b, c, d = rows[0], rows[1], rows[2], rows[3]
a["quantity"] = int(a.get("quantity") or 0) + 5
b["price"] = float(b.get("price") or 0) + 7.5
c["title"] = (c.get("title") or "") + " (طبعة المكتبة)"
gone = rows.pop(3)
rows.append({"book_id": 999999, "rewaa_sku": "SKU-NEW-1", "barcode": "9780000000001", "title": "كتاب جديد من رواء", "author": "مؤلف جديد",
             "publisher": "دار جديدة", "price": 42.0, "quantity": 3, "active": 1, "language": "ar"})
path = os.path.join(tmp, "x_catalog.json")
json.dump({"format": catalog_sync.FORMAT, "count": len(rows), "books": rows}, open(path, "w", encoding="utf-8"), ensure_ascii=False)
out = []
res = ALC.run(path, apply=False, db=db, say=out.append)
ok(len(res["new"]) == 1 and res["new"][0]["rewaa_sku"] == "SKU-NEW-1", "compare: the new book found by its SKU")
ok({(x[0], x[1]) for x in res["stock"]} == {(a["book_id"], "quantity"), (b["book_id"], "price")}, f"compare: stock / price changes {res['stock']}")
ok([(x[0], x[1]) for x in res["names"]] == [(c["book_id"], "title")], "compare: the title difference listed only")
ok((gone["book_id"] in res["missing_there"]) == (int(gone.get("quantity") or 0) > 0), "compare: a book in stock here, not there, listed")
ALC.run(path, apply=True, db=db, say=out.append)
h = sqlite3.connect(db)
q = lambda s, *p: h.execute(s, p).fetchone()
ok(q("SELECT quantity FROM books WHERE book_id=?", a["book_id"])[0] == a["quantity"], "apply: the library's quantity")
ok(abs(q("SELECT price FROM books WHERE book_id=?", b["book_id"])[0] - b["price"]) < 0.01, "apply: the library's price")
ok(q("SELECT title FROM books WHERE book_id=?", c["book_id"])[0] != c["title"], "apply: the title decided here stays")
nb = q("SELECT book_id, title, research_status, source FROM books WHERE rewaa_sku='SKU-NEW-1'")
ok(nb and nb[1] == "كتاب جديد من رواء" and nb[2] == "pending" and nb[3] == "library_sync", f"apply: new book added for research {nb}")
ok(q("SELECT COUNT(*) FROM audit_log WHERE action='library.catalog_sync'")[0] == 3, "apply: every write in audit_log with its source")
ok(q("SELECT COUNT(*) FROM books WHERE book_id=?", gone["book_id"])[0] == 1, "apply: nothing deleted")
res2 = ALC.run(path, apply=False, db=db, say=out.append)
ok(not res2["new"] and not res2["stock"], "second run: nothing left to apply")
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
