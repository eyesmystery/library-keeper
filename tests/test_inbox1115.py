"""[INBOX1115] Library inbox 2026-11-15 (20261115-212435-daily) §8.1, test conversation 2026-11-14 21:44 (0.9.21):
«فاجئيني بكتب جديدة» → «أنا الآن أقرأ كتاب مودة الغرباء لمحمد عبدالعزيز الهجين، رشح لي كتاب مشابه» → «من الكتب الصادرة من ٢٠٢٣ أرشّح لك …»
→ «جميل، رشح لي روايةلنجيب محفوظ» → «من الكتب الصادرة من ٢٠٢٣، أرشّح لك …». The «جديدة» of the first message held new requests that
name a book to be like or an author. Such a request ends the carried year; a new kind or subject (CHATFIX31 (3), Ibrahim
2026-11-01) and the follow-ups of the same request («شي ثاني»، «أقصر»، «غيرها»، «مشابه له») keep it.
Checks without the model (its answers are faked): the inbox wording, fresh wordings (Arabic, English), and negatives."""
import json, os, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import llm as L, chat as C, app as A, authors as AU, author_flow as AF
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

src = open(A.__file__, encoding="utf-8").read()
W = A.new_release_wished
START = "فاجئيني بكتب جديدة"

# ---------------------------------------------------------------- new_release_wished with an anchor
cut = lambda *idx: (lambda i: i in idx)
ok(W([START, "أي شي"], anchored=cut(1)) is None, "a new anchored request right after the wish ends it")
ok(W([START, "رواية لفلان", "شي ثاني"], anchored=cut(1)) is None, "… and «شي ثاني» after that request does not bring it back")
ok(W([START, "رواية لفلان", "كم أسعارها؟"], anchored=cut(1)) is None, "… nor «كم أسعارها؟»")
ok(W([START, "شي ثاني"], anchored=cut()) == "carried", "negative: «شي ثاني» with no anchor keeps it")
ok(W([START, "أقصر", "غيرها"], anchored=cut()) == "carried", "negative: «أقصر» then «غيرها» keep it")
ok(W(["رواية لفلان", START, "شي ثاني"], anchored=cut(0)) == "carried", "an author named before the wish does not end it")
ok(W([START, "رواية لفلان", "ابي كتب جديدة له"], anchored=cut(1, 2)) == "said", "«جديدة» said again with the author is said, not ended")
ok(W([START, "رواية لفلان", "هذي مو جديدة"], anchored=cut(1)) == "said", "«هذي مو جديدة» insists on it")
ok(W([START, "رواية لفلان"], anchored=cut(1)) is None and W([START, "رواية لفلان"]) == "carried",
   "without anchored (the badge check, older callers) the result is as before")
calls = []
W([START, "a", "b", "c"], anchored=lambda i: calls.append(i) or False)
ok(sorted(calls) == [1, 2, 3], f"only the messages after the wish are asked about ({calls})")
calls.clear()
W(["رواية", "شي ثاني"], anchored=lambda i: calls.append(i) or False)
ok(calls == [], "no wish: no anchor is looked for")

# ---------------------------------------------------------------- new_request_anchor on the catalog
books = {b["book_id"]: dict(b) for b in A.list_books(only_active=False)}
avail = [b for b in books.values() if A.is_available(b)]
by_author = {}
for b in avail:
    if b.get("genre") != "رواية":
        continue
    d = AF.display(b.get("author"))
    if len(AU.key(d).split()) >= 2 and not A.generic_author(d):
        by_author.setdefault(d, []).append(b)
AUTH = next((d for d, bs in sorted(by_author.items(), key=lambda kv: -len(kv[1]))
             if len(bs) >= 2 and A.fallback_author("رشح لي رواية ل" + d, books)), None)
ok(AUTH is not None, f"fixture: a catalog author with two books in stock ({AUTH})")
AUTH_IDS = [b["book_id"] for b in by_author.get(AUTH, [])]
OTHER = next(b for b in avail if b["book_id"] not in AUTH_IDS and len(A.chat_rules.title_key(A.normalize(b["title"])).split()) >= 2
             and len(A.chat_rules.title_key(A.normalize(b["title"]))) >= 8 and not A._fb_reading_words(A.chat_rules.title_key(A.normalize(b["title"]))))
REQ = lambda name, mode="works", aliases=(): {"mode": mode, "name_as_written": name, "full_name": name, "aliases": list(aliases)}
def anchored(msgs, prev=None, ar=None, refs=None, i=None):
    f = A.new_request_anchor(msgs, prev or [[] for _ in msgs], books, ar, refs)
    return f(len(msgs) - 1 if i is None else i)

ok(anchored([START, "جميل، رشح لي روايةلنجيب محفوظ"], ar=REQ("نجيب محفوظ", aliases=["Naguib Mahfouz"])),
   "inbox: «روايةلنجيب محفوظ» (no space) names the author the model read")
ok(anchored([START, "طيب ابي رواية لأحلام مستغانمي"], ar=REQ("أحلام مستغانمي", "similar")),
   "fresh: «طيب ابي رواية لأحلام مستغانمي» (an author we hold none of: «similar») names an author")
ok(anchored(["Surprise me with new books", "nice, recommend a novel by Naguib Mahfouz"],
            ar=REQ("نجيب محفوظ", aliases=["Naguib Mahfouz"])), "English: \"a novel by Naguib Mahfouz\"")
ok(not anchored([START, "رواية لنجيب محفوظ", "شي ثاني"], ar=REQ("نجيب محفوظ")),
   "negative: the model's author carried into «شي ثاني» is not written there — that message opens nothing")
ok(not anchored([START, "شي ثاني"], ar={"mode": "none"}), "negative: «شي ثاني»")
for t in ("رواية", "شي في علم النفس", "ابي أقصر", "غيرها", "ابا روايه رومنسيه", "something shorter", "كم أسعارها؟"):
    ok(not anchored([START, t]), f"negative: «{t}» is no new anchored request (CHATFIX31 keeps the year)")
ok(anchored([START, "رشح لي رواية ل" + AUTH]), f"a catalog author's full name, without the model (earlier messages): «{AUTH}»")
ok(not anchored([START, "ابي رواية ثانية ل" + AUTH], prev=[[], AUTH_IDS[:1]], ar=REQ(AUTH)),
   "negative: more by the author of the book just shown is the same request")
ok(not anchored([START, "ابي شي فيه x"], ar={"mode": "works", "full_name": "x"}), "negative: a one-letter name is no author named")
T = OTHER["title"]
ok(anchored([START, f"أنا الآن أقرأ كتاب {T}، رشح لي كتاب مشابه"]), f"inbox wording: a book of ours named to be like («{T}»)")
ok(anchored([START, f"قرأت {T} وابي شي يشبهه"]), "fresh: «قرأت X وابي شي يشبهه»")
ok(not anchored([START, f"ابي شي مشابه لـ{T}"], prev=[[], [OTHER["book_id"]]]),
   "negative: likeness to a book just shown is a follow-up of the same request")
ok(not anchored([START, "ابي شي مشابه له"], prev=[[], [OTHER["book_id"]]]), "negative: «مشابه له» (the book just shown)")
KITE = [{"title": "The Kite Runner", "relation": "similar"}]
ok(anchored(["Surprise me with new books", "I'm reading The Kite Runner by Khaled Hosseini, recommend something similar"], refs=KITE),
   "English: the model's reference book, its title written in the latest message")
ok(not anchored(["Surprise me with new books", "something similar please"], refs=KITE),
   "negative: a reference the model carried, not written in the message")
ok(not anchored([START, "about The Kite Runner"], refs=[{"title": "The Kite Runner", "relation": "same_book"}]),
   "negative: a question about one book (same_book) is not a likeness request")
ok(not anchored([START]), "the first message is never an anchor")

# ---------------------------------------------------------------- the whole chat with a faked model
con = models.get_connection()
YEAR = A.time.localtime().tm_year
LO = YEAR - A.NEW_RELEASE_YEARS
con.execute("UPDATE books SET original_year=NULL")
con.execute("UPDATE books SET publication_year=1995")
NEW = [b["book_id"] for b in avail if b.get("genre") == "رواية" and b["book_id"] not in AUTH_IDS and b["book_id"] != OTHER["book_id"]][:6]
for bid in NEW:
    con.execute("UPDATE books SET publication_year=? WHERE book_id=?", (YEAR - 1, bid))
con.commit()
for fn in ("clear_cache", "invalidate_cache"):
    if hasattr(A, fn):
        getattr(A, fn)()

BASE = {"intent": "recommend", "preferences": {}, "mentioned_titles": [], "title_variants": [], "wants_new_options": False,
        "reference_books": [], "author_request": {}, "avoid_topics": [], "order_by": "none", "reader_is_visitor": False,
        "reply_language": "ar", "whole_series": [], "first_publication": False, "publication_years": {"from": 0, "to": 0},
        "reader_age": 0, "physical_wishes": [], "author_countries": [], "about_shown": False, "copy_language": "any",
        "about_raising_child": False, "avoid_author_countries": [], "visitor_female": False}
def raw(**kw):
    r = json.loads(json.dumps(BASE)); r.update(kw); return r
_orig_cj, _interp, _resp = L.complete_json, C.interpret, C.respond
_rec, _readings = A.open_questions.record, A.second_look.readings
seen = {}
def _fake_resp(conv, facts, guidance, active, *a, **k):
    seen["facts"], seen["guidance"] = json.loads(facts), guidance
    return {"reply": "رد تجربة.", "show_book_ids": [f["id"] for f in seen["facts"]][:3], "suggestions": [], "unanswered": "",
            "excluded_book_ids": []}
def run(r, users, shown=None, language="ar"):
    try:
        L.complete_json = lambda *a, **k: json.loads(json.dumps(r))
        it = _interp([{"role": "user", "content": "x"}], active=("fake", "fake"), language=language)
    finally:
        L.complete_json = _orig_cj
    C.interpret = lambda conv, active, *a, **k: json.loads(json.dumps(it, default=list))
    C.respond = _fake_resp
    seen.clear()
    msgs = []
    for k, u in enumerate(users):
        if msgs:
            msgs.append({"role": "assistant", "content": "تفضل.", "book_ids": list((shown or {}).get(k, NEW[:2]))})
        msgs.append({"role": "user", "content": u})
    out = A.run_chat(msgs, active=("fake", "m"), language=language)
    return out, [f["id"] for f in seen.get("facts") or []]
def badge(out):
    return next((x["label"] for x in out.get("context") or [] if x["key"] == "pubyear"), None)
def ended(out):
    return bool(((out.get("_debug") or {}).get("interpreted") or {}).get("new_wish_ended1115")) or "new_wish_ended1115" in json.dumps(
        out.get("_debug") or {}, ensure_ascii=False, default=str)

A.open_questions.record = lambda *a, **k: None
A.second_look.readings = lambda *a, **k: []
try:
    AR_ = raw(author_request=REQ(AUTH), preferences={"genres": ["رواية"]})
    out, facts = run(AR_, [START, "جميل، رشح لي رواية ل" + AUTH])
    ok(badge(out) is None, f"inbox: after «فاجئيني بكتب جديدة», «رواية لـ{AUTH}» has no «صادرة من» badge ({badge(out)})")
    ok(facts and set(facts) <= set(AUTH_IDS), f"… and his own (older) books are the facts ({facts[:4]})")
    ok("ما زال قائمًا" not in (seen.get("guidance") or "") and "الصادرة من" not in (seen.get("guidance") or ""),
       "… and the reply is not told to say «من الكتب الصادرة من ٢٠٢٣»")
    out, facts = run(AR_, [START, "رشح لي رواية ل" + AUTH, "كم أسعارها؟"])
    ok(badge(out) is None, "… «كم أسعارها؟» after it does not bring the badge back")
    out, facts = run(raw(preferences={"genres": ["رواية"]}), [START, "رشح لي رواية ل" + AUTH, "شي ثاني"])
    ok(badge(out) is None, "… nor «شي ثاني» when the model no longer names the author (the catalog name in the earlier message)")
    out, facts = run(raw(reference_books=[{"title": OTHER["title"], "known": False, "relation": "similar"}]),
                     [START, f"أنا الآن أقرأ كتاب {OTHER['title']}، رشح لي كتاب مشابه"])
    ok(badge(out) is None, f"inbox: a book named to be like ends the carried year too ({badge(out)})")
    out, facts = run(raw(preferences={"genres": ["رواية"]}), [START, "شي ثاني"])
    ok(badge(out) == "صادرة من " + A.fmt_num(LO) and facts and set(facts) <= set(NEW),
       f"negative: «شي ثاني» keeps the new books and the badge ({badge(out)}, {facts[:4]})")
    out, facts = run(raw(preferences={"genres": ["رواية"], "length": "short"}), ["ابي روايات جديدة", "ابي أقصر"])
    ok(badge(out) and set(facts) <= set(NEW), f"negative: «أقصر» keeps them ({badge(out)})")
    out, facts = run(raw(preferences={"genres": ["رواية"]}), [START, "رواية"])
    ok(badge(out) and set(facts) <= set(NEW), "negative: «رواية» after the start button keeps them (Ibrahim 2026-10-11)")
    out, facts = run(raw(author_request=REQ(AUTH), preferences={"genres": ["رواية"]}), [START, "ابي رواية ثانية ل" + AUTH],
                     shown={1: AUTH_IDS[:1]})
    ok(badge(out), "negative: more by the author just shown keeps the wish (the same request)")
    out, facts = run(raw(preferences={"genres": ["رواية"]}), ["Surprise me with new books", "something shorter"], language="en")
    ok(badge(out) == "published from " + str(LO), f"negative (English): \"something shorter\" keeps it ({badge(out)})")
    out, facts = run(raw(author_request=REQ(AUTH), preferences={"genres": ["رواية"]}),
                     ["Surprise me with new books", "nice, recommend a novel by " + AUTH], language="en")
    ok(badge(out) is None, "English: a novel by an author named ends it")
finally:
    L.complete_json, C.interpret, C.respond = _orig_cj, _interp, _resp
    A.open_questions.record, A.second_look.readings = _rec, _readings

ok("anchored=new_request_anchor(" in src and 'it["new_wish_ended1115"] = True' in src, "source: _run_chat_once asks for the anchor when the wish is carried")
ok("user_prev_ids.append(list(last_reply_ids))" in src, "source: the books shown before each visitor message are kept")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
