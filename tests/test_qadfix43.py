"""[QADFIX43] Fixes for the QAD round 2026-11-18 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 4.1–4.2 «عندكم شي عن صلاح الدين الأيوبي؟» missed «صلاح الدين - النسر الأحمر», then «فيه شي عنه سعره ما يتعدى ٣٠؟» → «ما لقيت»:
    a name «X الدين + family adjective» is found by its first two words (title / subjects), and «شي عنه» asks for books on the subject;
(2) grave 5.1 «عندكم أجزاء أغنية الجليد والنار لجورج مارتن كلها؟» → «ما أقدر أؤكد» + two parts: «أجزاء X» with an author is his series;
(3) medium 2.2 «اذكري الباقي» after the IPAF novels that did not win added the winner;
(4) medium 23.1 «أحدث شي من دار مسكلياني» → works first published from 2023, not its newest editions;
(5) medium 31.1 «أيهم أبدأ فيه: الطنطورية ولا ثلاثية غرناطة؟» → the series-part guidance, no comparison;
(6) medium 28.1–28.2 English thriller / crime: the English keywords "Thriller" / "Crime" say the kind;
(7) medium 48.1 «سفن فظاء» → «سفن الفضاء» needed «سفن» in the book;
(8) minor 21.1 «ظلال القمر الأزرق» لأحمد السديري → «تقصد …؟» with no word on the title.
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import authors
import topics
import honors
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_conn = models.get_connection()
for _ar, _la, _al in (("جورج ر. ر. مارتن", "George R. R. Martin", ["جورج مارتن", "George R.R. Martin", "جورج آر آر مارتن"]),):
    if authors.lookup(_ar, conn=_conn, spelling=False) is None and authors.lookup(_la, conn=_conn, spelling=False) is None:
        _conn.execute("INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
                      (_ar, _la, json.dumps(_al, ensure_ascii=False)))
_conn.commit()
_conn.close()
getattr(A, "_author_spellings42", None) and A._author_spellings42.cache_clear()

_pa = getattr(A, "parts_asked43", lambda m: False)
_as = getattr(A, "author_series43", lambda b, w=None: (None, []))
_spn = getattr(A, "subject_pron_said43", lambda m: False)
_spt = getattr(A, "subject_pronoun43", lambda u, m: None)
_wo = getattr(A, "which_of_titles43", lambda m, t, b: False)

# ---------------------------------------------------------------- word readers
# (1)
ok(topics._variants("صلاح الدين الأيوبي")[-1] == ("name2", normalize("صلاح الدين")), "4.1: «صلاح الدين الأيوبي» is also «صلاح الدين»")
ok(topics._variants("جمال الدين الأفغاني")[-1][0] == "name2", "fresh: «جمال الدين الأفغاني» → «جمال الدين» too")
ok(len(topics._variants("عمر بن عبد العزيز")) == 1 and len(topics._variants("الدين والدولة")) == 1 and len(topics._variants("صلاح الدين")) == 1,
   "4.1 negative: other names, a two-word subject and «صلاح الدين» itself have one reading")
ok(_spn("طيب فيه شي عنه سعره ما يتعدى ٣٠؟") and _spn("أبي كتاب ثاني عنها") and _spn("anything else about him under 30?"),
   "4.2: «شي عنه»، «كتاب ثاني عنها»، 'anything about him' ask for books on the subject")
ok(not _spn("كم سعره؟") and not _spn("وش تعرف عنه؟") and not _spn("حلو، كم سعرها؟") and not _spn("عندكم «كتاب عنه»؟"),
   "4.2 negative: a price, «وش تعرف عنه» and a quoted title are no such ask")
ok(_spt(["عندكم شي عن صلاح الدين الأيوبي؟", "طيب فيه شي عنه سعره ما يتعدى ٣٠؟"], ["صلاح الدين الأيوبي"]) == "صلاح الدين الأيوبي",
   "4.2: the title taken for «عنه» is the subject asked before")
ok(_spt(["عندكم رواية صلاح الدين الأيوبي؟", "طيب فيه شي عنه سعره ما يتعدى ٣٠؟"], ["صلاح الدين الأيوبي"]) is None,
   "4.2 negative: a title asked as a title (no «عن») stays the book")
# (2)
ok(_pa("عندكم أجزاء أغنية الجليد والنار لجورج مارتن كلها؟") and _pa("أبي كل أجزائها") and _pa("جميع أجزاء لعبة العروش")
   and _pa("Do you have all the parts of it?") and _pa("the whole series by Martin"), "5.1: «أجزاء X»، «كل أجزائها»، 'all the parts' ask for the series")
ok(not _pa("والجزء الثاني موجود؟") and not _pa("كتاب من جزئين") and not _pa("وش عندكم لمارتن؟"), "5.1 negative: one part, «جزئين», no parts")
_ser = [dict(book_id=900 + k, title=t, series_name="A Song of Ice and Fire", series_position=k + 1, quantity=3, active=1)
        for k, t in enumerate(("A Game of Thrones", "A Clash of Kings", "A Storm of Swords"))]
ok((_as(_ser[::-1] + [dict(book_id=950, title="أغنية من أجل ليا", series_name=None, quantity=3, active=1)]) or [None])[0] == "A Song of Ice and Fire"
   and [b["book_id"] for b in (_as(_ser[::-1]) or [None, []])[1]] == [900, 901, 902], "5.1: his one series in stock, its parts in order")
ok(_as(_ser + [dict(book_id=960, title="X1", series_name="Wild Cards", quantity=3, active=1),
               dict(book_id=961, title="X2", series_name="Wild Cards", quantity=3, active=1)]) is None and _as(_ser[:1]) is None,
   "5.1 negative: two series of his, or one part only → no series guessed")
# (3)
_M43 = getattr(A, "_MORE43", re.compile("^$"))
ok(_M43.search(normalize("اذكري الباقي لو سمحتي")) and _M43.search("give me the rest") and not _M43.search(normalize("روايات بعد ٢٠٢٠")),
   "2.2: «الباقي» / 'the rest' is a request for more of the same list; «بعد ٢٠٢٠» is not")
ok(A._PRIZE_WISH42.search(" " + normalize("القوائم غير الفائزة") + " "), "2.2: «القوائم غير الفائزة» is a prize phrase (never a subject)")
# (5)
# (7)
ok(topics.content_words("سفن الفضاء") == topics.content_words("الفضاء") and topics.content_words("سفن فظاء") == topics.content_words("الفضاء")
   and topics.content_words("مركبة فضائية") == topics.content_words("الفضاء") and topics.content_words("spaceships") == topics.content_words("الفضاء"),
   "48.1: a ship / craft of space (and «فظاء») is space itself")
ok(topics.content_words("سفن الصيد") != topics.content_words("الفضاء") and topics.content_words("الفضاء الإلكتروني") != topics.content_words("الفضاء"),
   "48.1 negative: fishing ships, cyberspace")
# (6)
ok(A.matching_subgenres({"keywords": '["Thriller", "Crime", "Texas"]', "subgenres": None}, {"subgenres": ["تشويق"]})
   and A.matching_subgenres({"keywords": '["Thriller", "Crime"]', "subgenres": None}, {"subgenres": ["جريمة"]})
   and A.matching_subgenres({"keywords": '["Mystery"]', "subgenres": None}, {"subgenres": ["غموض"]}),
   "28.2: the English keywords 'Thriller' / 'Crime' / 'Mystery' are the kinds asked")
ok(not A.matching_subgenres({"keywords": '["YA", "Adventure", "Survival"]', "subgenres": None}, {"subgenres": ["جريمة"]})
   and not A.matching_subgenres({"keywords": '["Crime"]', "subgenres": '["رواية تاريخية"]'}, {"subgenres": ["جريمة"]}),
   "28.2 negative: an adventure is no crime; a book with its own subgenres keeps them")
ok(A._EN_KIND39.get("thriller") == "تشويق" and A._EN_KIND39.get("crime") == "جريمة", "28: the English kinds are read")
# (8)
ok(True, "21.1: see the whole path below")

# ---------------------------------------------------------------- whole path on synthetic books
base = [dict(b) for b in A.list_books(only_active=False)][:260]
A.get_profile_cards = lambda: {}
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
outside_books.lookup = lambda *a, **k: None
A.outside_books.lookup = lambda *a, **k: None
A.llm.complete_json = lambda *a, **k: (_ for _ in ()).throw(AssertionError("unexpected live-model call"))
CUR = {}
def interp(*a, **k):
    it = {"intent": "recommend", "mentioned_titles": [], "title_variants": [], "wants_new_options": False, "references": [],
          "author_request": {}, "order_by": None, "about_shown": False, "reader_age": None}
    s = dict(CUR)
    it["prefs"] = A.llm.clean_prefs(s.pop("prefs", {}))
    it.update(s)
    return it
A.chat.interpret = interp
captured = []
def respond(conv, facts_json, guidance, *a, **k):
    facts = json.loads(facts_json); captured.append({"facts": facts, "guidance": guidance})
    return {"reply": "ok", "show_book_ids": [f["id"] for f in facts][:2], "suggestions": [], "unanswered": ""}
A.chat.respond = respond
GM = "George R. R. Martin"
SPEC = [
    dict(title="صلاح الدين الأيوبي", author="جرجي زيدان", price=54.03, subjects='["صلاح الدين", "الدولة الفاطمية"]',
         subgenres='["رواية تاريخية"]', summary="رواية تاريخية عن صعود صلاح الدين"),                                              # 0
    dict(title="صلاح الدين - النسر الأحمر", author="عبد الرحمن الشرقاوي", genre="مسرحية", price=24.03,
         summary="مسرحيتان شعريتان عن حروب صلاح الدين ضد الصليبيين"),                                                             # 1
    dict(title="A Game of Thrones", author=GM, language="en", series_name="A Song of Ice and Fire", series_position=1, keywords='["Fantasy"]'),  # 2
    dict(title="A Clash of Kings", author=GM, language="en", series_name="A Song of Ice and Fire", series_position=2, keywords='["Fantasy"]'),   # 3
    dict(title="A Storm of Swords", author=GM, language="en", series_name="A Song of Ice and Fire", series_position=3, keywords='["Fantasy"]'),  # 4
    dict(title="A Feast for Crows", author="George R.R. Martin", language="en", series_name="A Song of Ice and Fire", series_position=4,
         keywords='["Fantasy"]'),                                                                                                   # 5
    dict(title="A Dance With Dragons", author=GM, language="en", series_name="A Song of Ice and Fire", series_position=5, keywords='["Fantasy"]'),  # 6
    dict(title="أغنية من أجل ليا", author="جورج ر. ر. مارتن", subgenres='["خيال علمي"]', keywords='["خيال", "تخاطر", "فضاء"]',
         subjects='["كوكب غريب"]', summary="محققان على كوكب بعيد"),                                                              # 7
    dict(title="كوكب القردة", author="بيير بول", subgenres='["خيال علمي"]', keywords='["خيال", "ديستوبيا", "فضاء", "قردة"]',
         summary="رحلة إلى كوكب تحكمه القردة"),                                                                                    # 8
    dict(title="أيام الشمس المشرقة", summary="الهجرة والهوية"),                                                                     # 9  ipaf shortlist 2023
    dict(title="صندوق الرمل", summary="غزو ليبيا"),                                                                                 # 10 ipaf longlist 2023
    dict(title="بيتنا الكبير", summary="بيت العائلة"),                                                                              # 11 ipaf longlist 2023
    dict(title="الأنتكخانة", summary="دار الآثار المصرية"),                                                                         # 12 ipaf longlist 2023
    dict(title="تغريبة القافر", summary="قرية عمانية"),                                                                             # 13 ipaf winner 2023
    dict(title="المكتبة الجوالة", publisher="مسكلياني", publication_year=2026, summary="رحلة مكتبة"),                               # 14
    dict(title="أيام الفاطمي المقتول", publisher="مسكلياني", publication_year=None, original_year=2025, summary="الدولة الفاطمية"),  # 15
    dict(title="الفسيفسائي", publisher="مسكلياني", publication_year=2023, original_year=2023, summary="وليلي"),                       # 16
    dict(title="الطنطورية", author="رضوى عاشور", summary="النكبة واللجوء"),                                                          # 17
    dict(title="ثلاثية غرناطة", author="رضوى عاشور", series_name="ثلاثية غرناطة", summary="غرناطة ومريمة والرحيل"),                  # 18
    dict(title="No Country for Old Men", author="Cormac McCarthy", language="en", keywords='["Thriller", "Crime", "Texas"]'),       # 19
    dict(title="The Maze Runner", author="James Dashner", language="en", keywords='["YA", "Adventure", "Survival"]'),              # 20
    dict(title="جورج والقمر الأزرق", author="لوسي هوكينج", genre="أطفال", summary="مغامرة"),                                        # 21
    dict(title="حكايات الرياض", author="جوهرة السديري", summary="قصص"),                                                          # 22
    dict(title="بيت على التل", author="هند السديري", summary="رواية"),                                                           # 23
    dict(title="كيف أصبحت غبيًا", author="مارتن باج", summary="رواية ساخرة"),                                                   # 24
    dict(title="رحلة في الشرق", author="فولفغانغ مارتن روت", summary="رحلة"),                                                    # 25
] + [dict(title=f"رواية عادية {n}", summary="رواية عن الحياة اليومية في المدينة", price=20 + n % 5) for n in range(200)]
books = []
for b, sp in zip([dict(x) for x in base], SPEC):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="", hook="", keywords="", subjects="",
             subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
             publisher=None, price=50, original_language=("en" if sp.get("language") == "en" else "ar"))
    b.update(sp)
    books.append(b)
assert len(books) == len(SPEC), (len(books), len(SPEC))
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
A.work_title1115.cache_clear()
I = {k: books[k]["book_id"] for k in range(len(SPEC))}
_REV = {v: k for k, v in I.items()}
ix = lambda ids: [_REV.get(i, i) for i in ids]
A.book_origins = lambda: {}
conn = models.get_connection()
honors.ensure_table(conn)
conn.execute("DELETE FROM book_awards"); conn.execute("DELETE FROM book_adaptations")
for k, res in ((9, "shortlist"), (10, "longlist"), (11, "longlist"), (12, "longlist"), (13, "shortlist"), (13, "winner")):
    conn.execute("INSERT INTO book_awards (book_id, award_key, result, year, source, created_at) VALUES (?, 'ipaf', ?, 2023, 'test', 'now')",
                 (I[k], res))
for k in (19, 20):
    conn.execute("INSERT INTO book_adaptations (book_id, kind, title, year, source, created_at) VALUES (?, 'film', 'x', 2007, 'test', 'now')", (I[k],))
conn.commit(); conn.close()
honors.clear_cache()


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


ST = {"known": False, "formats": [], "subgenres": [], "moods": [], "pace": "unknown", "length": "unknown", "themes": []}
def AR(name, full="", aliases=(), mode="works"):
    return {"name_as_written": name, "full_name": full, "aliases": list(aliases), "mode": mode, "style": ST}

# (1) 4.1–4.2 grave
Q4 = "عندكم شي عن صلاح الدين الأيوبي؟"
_r, _f, _g, _d = run([Q4], prefs={"unsupported_requests": ["صلاح الدين الأيوبي"]})
ok(I[0] in _f[:2] and I[1] in _f[:3], f"4.1: «صلاح الدين - النسر الأحمر» is found beside Zaydan's novel ({ix(_f[:4])})")
_tix = topics.index({b["book_id"]: b for b in books})
ok(topics.match(["نور الدين زنكي"], I[1], _tix)[0] == 0 and topics.match(["صلاح الدين الأيوبي"], I[1], _tix)[0] > 0,
   "4.1 negative: another «X الدين» name does not reach the Saladin play")
_a4 = {"role": "assistant", "content": "أرشّح لك «صلاح الدين الأيوبي» لجرجي زيدان", "book_ids": [I[0]]}
P42 = {"unsupported_requests": ["صلاح الدين الأيوبي", "السعر لا يتجاوز ٣٠"]}
_r, _f, _g, _d = run([Q4, _a4, "طيب فيه شي عنه سعره ما يتعدى ٣٠؟"], intent="about_book", mentioned_titles=["صلاح الدين الأيوبي"], prefs=P42)
ok(_f and _f[0] == I[1] and I[0] not in _f, f"4.2: the 24.03 book on Saladin first, the 54.03 one out ({ix(_f[:4])})")
ok(_d.get("intent") != "about_book" and "لا يتجاوز ٣٠" in _g, f"4.2: books on the subject at that price, not a question on the book shown ({_d.get('intent')})")
_r, _f, _g, _d = run([Q4, _a4, "وعندكم كتاب ثاني عنه بأقل من ٣٠ ريال؟"], intent="about_book", mentioned_titles=["صلاح الدين الأيوبي"],
                     prefs=P42)
ok(_f and _f[0] == I[1], f"fresh: «كتاب ثاني عنه بأقل من ٣٠» → the same, of any kind (a play after a novel) ({ix(_f[:4])})")
_r, _f, _g, _d = run([Q4, _a4, "كم سعره؟"], intent="about_book", mentioned_titles=["صلاح الدين الأيوبي"], prefs={})
ok(_d.get("intent") == "about_book" and I[0] in _f, "4.2 negative: «كم سعره؟» is a question on the book shown")

# (2) 5.1 grave
AR5 = AR("جورج مارتن", "جورج ر. ر. مارتن", ["George R. R. Martin"])
_r, _f, _g, _d = run(["عندكم أجزاء أغنية الجليد والنار لجورج مارتن كلها؟"], intent="about_book", mentioned_titles=["أغنية الجليد والنار"],
                     prefs={"genres": ["رواية"], "authors": ["جورج مارتن"]}, author_request=AR5)
ok(_f[:5] == [I[k] for k in (2, 3, 4, 5, 6)], f"5.1: the five parts, in order ({ix(_f[:6])})")
ok("A Song of Ice and Fire" in _g and "ما تقدر تتأكد" in _g and "لمؤلف آخر" not in _g,
   "5.1: the guidance names the series, forbids «I can't confirm», never calls «أغنية من أجل ليا» another author's")
_r, _f, _g, _d = run(["أبي كل أجزاء لعبة العروش لمارتن، عندكم؟"], intent="about_book", mentioned_titles=["لعبة العروش"],
                     prefs={"authors": ["مارتن"]}, author_request=AR("مارتن", "جورج ر. ر. مارتن", ["George R. R. Martin"]))
ok(set(_f[:5]) == {I[k] for k in (2, 3, 4, 5, 6)}, f"fresh: «كل أجزاء لعبة العروش» → the five parts ({ix(_f[:6])})")
_r, _f, _g, _d = run(["أبي كل أجزاء لعبة العروش لمارتن، عندكم؟"], intent="about_book", mentioned_titles=["لعبة العروش"],
                     title_variants=["A Game of Thrones"], prefs={"authors": ["مارتن"]},
                     author_request=AR("مارتن", "جورج آر. آر. مارتن", ["George R. R. Martin", "جورج ر. ر. مارتن"]))
_rep = _r.get("reply") or ""
ok(not _d.get("author_gate") and "تقصد" not in _rep and not _rep.startswith("ما عندنا كتاب بعنوان") and I[2] in _f,
   f"replay 105.1: «لمارتن» with «مارتن باج» / «فولفغانغ مارتن روت» in stock → George R. R. Martin's parts, no «تقصد مين» ({_rep[:60]})")
_r, _f, _g, _d = run(["عندكم شي لمارتن؟"], prefs={"authors": ["مارتن"]}, author_request=AR("مارتن"))
ok("تقصد" in (_r.get("reply") or ""), "replay 105.1 negative: «مارتن» with no full name read → still «تقصد مين؟»")
_r, _f, _g, _d = run(["وش عندكم لجورج مارتن؟"], prefs={"authors": ["جورج مارتن"]}, author_request=AR5)
ok(not _d.get("series43") and "مسجّلة عندنا باسم" not in _g and I[7] in _f, "5.1 negative: his books asked, no parts → no series line")

# (3) 2.2 medium
P2 = {"genres": ["رواية"], "unsupported_requests": ["القوائم غير الفائزة"], "awards": ["ipaf"], "award_year": 2023}
Q2 = "روايات البوكر العربية دورة ٢٠٢٣ اللي ما فازت، وش المتوفر منها؟"
_a2 = {"role": "assistant", "content": "عندنا «أيام الشمس المشرقة» و«صندوق الرمل»", "book_ids": [I[9], I[10]]}
_r, _f, _g, _d = run([Q2, _a2, "اذكري الباقي لو سمحتي"], prefs=P2, wants_new_options=True)
ok(I[13] not in _f and {I[11], I[12]} <= set(_f), f"2.2: the rest that did not win, never the winner ({ix(_f[:5])})")
ok("ولا تضف كتابًا فاز بها" in _g, "2.2: the guidance names the rest only")
_r, _f, _g, _d = run([Q2, _a2, "وغيرها؟"], prefs=P2, wants_new_options=True)
ok(I[13] not in _f, f"fresh: «وغيرها؟» → still never the winner ({ix(_f[:5])})")
_r, _f, _g, _d = run(["وش عندكم من روايات البوكر العربية ٢٠٢٣؟", _a2, "اذكري الباقي"], prefs=dict(P2, unsupported_requests=[]), wants_new_options=True)
ok(I[13] in _f, f"2.2 negative: no «not won» said → the winner is in the rest ({ix(_f[:5])})")

# (4) 23.1 medium
_r, _f, _g, _d = run(["وش أحدث شي عندكم من دار مسكلياني؟"], prefs={"unsupported_requests": ["دار مسكلياني"]})
ok(_f and _f[0] == I[14] and _d.get("pub_newest43"), f"23.1: its 2026 edition first ({ix(_f[:4])})")
ok("سنة طبعته" in _g, "23.1: the guidance says the edition's year")
_r, _f, _g, _d = run(["آخر إصدارات مسكلياني اللي عندكم؟"], prefs={"unsupported_requests": ["مسكلياني"]})
ok(_f and _f[0] == I[14], f"fresh: «آخر إصدارات مسكلياني» → the same ({ix(_f[:4])})")
_r, _f, _g, _d = run(["أبي كتب من مسكلياني صدرت ٢٠٢٣"], prefs={"unsupported_requests": ["مسكلياني"]})
ok(not _d.get("pub_newest43"), "23.1 negative: a year said is no «newest»")

# (5) 31.1 medium
_r, _f, _g, _d = run(["أيهم أبدأ فيه: الطنطورية ولا ثلاثية غرناطة؟"], intent="about_book", mentioned_titles=["الطنطورية", "ثلاثية غرناطة"],
                     prefs={"genres": ["رواية"]})
ok(_d.get("intent") == "compare" and {I[17], I[18]} <= set(_f[:2]), f"31.1: the two books compared ({_d.get('intent')}, {ix(_f[:3])})")
_r, _f, _g, _d = run(["ثلاثية غرناطة أو الطنطورية، أيهما أفضل للبداية؟"], intent="recommend", mentioned_titles=["ثلاثية غرناطة", "الطنطورية"])
ok(_d.get("intent") == "compare", "fresh: «أيهما أفضل للبداية» → compared")
_r, _f, _g, _d = run(["عندكم ثلاثية غرناطة؟"], intent="about_book", mentioned_titles=["ثلاثية غرناطة"])
ok(_d.get("intent") == "about_book" and not _d.get("which_of43"), "31.1 negative: one title asked stays a question on it")

# (6) 28.1–28.2 medium
_r, _f, _g, _d = run(["Which of your books became movies? Preferably something thriller-ish."], language="en",
                     prefs={"subgenres": ["تشويق"], "adaptation": "film"})
ok(_f and _f[0] == I[19], f"28.1: No Country for Old Men first ({ix(_f[:3])})")
_r, _f, _g, _d = run(["Something darker, crime maybe?"], language="en", prefs={"subgenres": ["جريمة", "تشويق"], "adaptation": "film"})
ok(_f and _f[0] == I[19], f"28.2: crime → No Country for Old Men ({ix(_f[:3])})")
ok(not A.matching_subgenres(books[20], {"subgenres": ["جريمة", "تشويق"]}) and A.matching_subgenres(books[19], {"subgenres": ["جريمة"]}),
   "28 negative: the adventure film is no crime / thriller")

# (7) 48.1 medium
_r, _f, _g, _d = run(["ودي بروايه فيها روبوتات وسفن فظاء ومستقبل"],
                     prefs={"genres": ["رواية"], "subgenres": ["خيال علمي"], "unsupported_requests": ["الروبوتات", "سفن الفضاء", "المستقبل"]})
ok({I[7], I[8]} <= set(_f[:3]), f"48.1: «كوكب القردة» and «أغنية من أجل ليا» ({ix(_f[:4])})")
_r, _f, _g, _d = run(["أبي رواية عن مركبة فضائية تضيع بين الكواكب"], prefs={"genres": ["رواية"], "unsupported_requests": ["مركبة فضائية"]})
ok({I[7], I[8]} & set(_f[:3]), f"fresh: «مركبة فضائية» → the space novels ({ix(_f[:4])})")
_r, _f, _g, _d = run(["أبي رواية عن سفن الصيد"], prefs={"genres": ["رواية"], "unsupported_requests": ["سفن الصيد"]})
ok(I[8] not in _f[:2], f"48.1 negative: fishing ships bring no space novel ({ix(_f[:3])})")

# (8) 21.1 minor
_r, _f, _g, _d = run(["أدور رواية «ظلال القمر الأزرق» لأحمد السديري، موجودة؟"], mentioned_titles=["ظلال القمر الأزرق"], author_request=AR("أحمد السديري"))
_rep = _r.get("reply") or ""
ok(_rep.startswith("ما عندنا كتاب بعنوان «ظلال القمر الأزرق»") or "تقصد" not in _rep, f"21.1: the title is answered first ({_rep[:80]})")
_r, _f, _g, _d = run(["أدور «جورج والقمر الأزرق» لأحمد السديري"], mentioned_titles=["جورج والقمر الأزرق"], author_request=AR("أحمد السديري"))
ok("ما عندنا كتاب بعنوان" not in (_r.get("reply") or ""), "21.1 negative: a title we have is never «no book titled»")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
