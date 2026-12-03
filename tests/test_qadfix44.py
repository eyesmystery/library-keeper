"""[QADFIX44] Fixes for the QAD round 2026-11-19 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 1.1 "Looking for something by Kafka or Hesse, English copies only." → "We have no Kafka books": «Kafka» ends two author records
    (Franz, Cynthia); the one clearly most in stock is the person meant, comparable ones are each of them (never «we have none»);
(2) grave 2.1 «القائمة القصيرة للبوكر العربية ٢٠٢٤ بدون الرواية الفايزة» → «ما لقينا»: the winner named as a book after «بدون / غير / ما
    عدا / باستثناء …» is the list without it, and «بدون الرواية …» is no refusal of novels;
(3) grave 7.2 «شي عن النمل أو النحل؟» (boy of 7) → «ما لقينا … ولا قريبًا» while «نملة سليمان» is in stock: a collective noun ~ its one;
(4) grave 43.1 «كتب عربية من عصر النهضة، أوائل القرن العشرين» → «ما لقينا»: the Arabic Nahda / a part of a century are years of writing;
(5) medium 13 «عندكم شي عن عمر المختار؟» → «ألبومات عمر طاهر»: a person's name is its words side by side, never cut to «عمر»;
(6) medium 16.1 «ملحمة عائلية … وكل ما طالت أحسن» → the longest novels off the subject: the longest among the books on the subject;
(7) medium 18.3 «قصة غموض وتحقيق» for a girl of 11 → no mystery: «لغز» in a young readers' title or kinds is the mystery;
(8) medium 35.2 / 41.2 «بأسلوب قصصي» / «سرد قصصي مو دراسات»: a way of telling, never a title word; novels on the subject first.
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import authors
import author_flow
import topics
import honors
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_lf = getattr(author_flow, "latin_family_all44", lambda n, r: [])
_nahda = getattr(A, "nahda_said44", lambda t: None)
_story = getattr(A, "story_style44", lambda t: False)
_person = getattr(topics, "person44", lambda p: None)
N = lambda s: " ".join(normalize(s).split())

# ---------------------------------------------------------------- word readers
# (2) 2.1
for _q in ("القائمة القصيرة للبوكر العربية ٢٠٢٤ بدون الرواية الفايزة، وش موجود عندكم؟", "القائمة القصيرة ٢٠٢٤ غير الرواية الفائزة",
           "روايات القائمة القصيرة ما عدا الفائزة", "وش عندكم من القائمة القصيرة للبوكر ٢٠٢٤ باستثناء اللي فازت؟", "استبعد الرواية الفائزة",
           "Which IPAF 2024 shortlisted novels do you have, other than the winner?", "the 2024 shortlist excluding the winning novel"):
    ok(A.not_won40(_q), f"2.1: «{_q[:48]}» is a list without the winner")
for _q in ("القائمة القصيرة للبوكر العربية ٢٠٢٤", "وش الرواية الفايزة بالبوكر ٢٠٢٤؟", "أبي الرواية الفائزة وبعدها القائمة القصيرة",
           "the winner and the shortlist of 2024", "روايات فائزة بدون ترجمة"):
    ok(not A.not_won40(_q), f"2.1 negative: «{_q[:48]}» is not «without the winner»")
ok(A.award_results_said("القائمة القصيرة للبوكر العربية ٢٠٢٤ بدون الرواية الفايزة") == ["shortlist"],
   "2.1: the shortlist without the winner is the shortlist only")
ok(not A._NONFIC26.search(" " + N("القائمة القصيرة بدون الرواية الفايزة") + " ") and A._NONFIC26.search(" " + N("ابي كتاب بدون روايات") + " ")
   and A._NONFIC26.search(" " + N("مو رواية اصلا") + " "), "2.1: «بدون الرواية الفايزة» is no refusal of novels; «بدون روايات» still is")
# (3) 7.2
_t = lambda w: topics.stems(N(w))
ok(_t("النمل") & _t("نملة") and _t("النحل") & _t("نحلة") and _t("الشجر") & _t("شجرة") and _t("النحلات") & _t("النحل"),
   "7.2: «النمل» ~ «نملة»، «النحل» ~ «نحلة»، «الشجر» ~ «شجرة»، «النحلات» ~ «النحل»")
ok(not (_t("الغربة") & _t("الغرب")) and not (_t("الجزر") & _t("جزرة")) and not (_t("الحمام") & _t("حمامة")),
   "7.2 negative: «الغربة» is not «الغرب»; «الجزر» and «الحمام» are left out of the list")
# (4) 43.1
ok(A.era_said("كتب عربية من عصر النهضة، أوائل القرن العشرين") == (1901, 1935), "43.1: the Nahda + the early 20th century → 1901–1935")
ok(A.era_said("ودي بشي من أدب النهضة العربية") == (1850, 1940) and A.era_said("Arabic books from the Nahda") == (1850, 1940),
   "fresh: «أدب النهضة العربية»، 'the Nahda' → 1850–1940")
ok(A.era_said("روايات من أواخر القرن التاسع عشر") == (1866, 1900) and A.era_said("early 20th-century novels") == (1901, 1935)
   and A.era_said("روايات القرن العشرين") == (1901, 2000), "fresh: a part of a century narrows it; the whole century stays")
ok(A.era_said("أبي كتاب عن عصر النهضة") is None and A.era_said("كتاب عن عصر النهضة الأوروبية") is None and _nahda("عصر النهضة في إيطاليا") is None,
   "43.1 negative: the (European) Renaissance as a subject stays a subject")
# (5) 13
ok(_person("عمر المختار") is not None and _person("محمد الفاتح") is not None and _person("صلاح الدين الأيوبي") is None
   and _person("عمر بن عبد العزيز") is None and _person("الحرب العالمية") is None, "13: «عمر المختار» is a person's name; other phrases are not")
# (7) 18.3
_kid = {"title": "الفارس الحالم 2 - لغز الرجل الحديدي", "genre": "يافعين", "subgenres": None, "keywords": ""}
ok(A.matching_subgenres(_kid, {"subgenres": ["غموض", "تحقيق"]}) and A.matching_subgenres(
    {"title": "لغز عملية السلمندر", "genre": "يافعين", "subgenres": '["لغز", "للناشئة"]'}, {"subgenres": ["غموض"]}),
   "18.3: «لغز» in a young readers' title or kinds is the mystery asked")
ok(not A.matching_subgenres({"title": "لغز الحياة", "genre": "فكر", "subgenres": None}, {"subgenres": ["غموض"]})
   and not A.matching_subgenres(_kid, {"subgenres": ["فانتازيا"]}), "18.3 negative: a book of ideas titled «لغز», another kind asked")
ok("يافعين" in A.wanted_genres({"genres": ["رواية"]}, {"audience": "children", "reader_age": 11})
   and "يافعين" not in A.wanted_genres({"genres": ["رواية"]}, {"audience": "children", "reader_age": 6}),
   "18.3: a novel for a child of 11 may be on the young readers' shelf; not for a child of 6")
# (8) 35.2 / 41.2
ok(_story("شي أخف من كذا، بأسلوب قصصي؟") and _story("شي أخف، سرد قصصي مو دراسات") and _story("أبيه على شكل قصة")
   and _story("something in a storytelling style"), "35.2 / 41.2: «بأسلوب قصصي»، «سرد قصصي»، «على شكل قصة», 'storytelling'")
ok(not _story("أبي مجموعة قصصية") and not _story("قصص قصيرة") and not _story("قصة واقعية"), "35.2 negative: a story collection is a kind, not a way of telling")

# ---------------------------------------------------------------- whole path on synthetic books
base = [dict(b) for b in A.list_books(only_active=False)][:240]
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
SPEC = [
    dict(title="التحول", author="فرانز كافكا"), dict(title="المحاكمة", author="فرانز كافكا"), dict(title="القلعة", author="فرانتس كافكا"),  # 0-2
    dict(title="رواية عن الحياة", author="سينثيا كافكا"),                                                                          # 3
    dict(title="سدهارتا", author="هرمان هسه"),                                                                                      # 4
    dict(title="جين إير", author="شارلوت برونتي"), dict(title="فيليت", author="شارلوت برونتي"),                                       # 5-6
    dict(title="مرتفعات وذرينغ", author="إميلي برونتي"),                                                                           # 7
    dict(title="رواية فارغة 8"),                                                                                                  # 8
    dict(title="الفسيفسائي", summary="وليلي"), dict(title="باهبل", summary="مكة"),                                                  # 9-10 shortlist 2024
    dict(title="قناع بلون السماء", summary="السجن"),                                                                               # 11 shortlist + winner 2024
    dict(title="الأصنام", summary="الجزائر"),                                                                                      # 12 longlist 2024
    dict(title="رواية فارغة 13"),                                                                                                 # 13
    dict(title="نملة سليمان علية السلام", genre="أطفال", keywords='["سليمان", "نملة", "حذر"]', summary="قصة للأطفال عن النملة التي حذرت قومها"),  # 14
    dict(title="النمل", summary="رواية عن مستعمرة نمل وعلماء"),                                                                    # 15 (an adult novel)
    dict(title="الأيام", genre="سيرة ذاتية", original_year=1927, summary="سيرة طه حسين في طفولته"),                                 # 16
    dict(title="العبرات", genre="قصص قصيرة", original_year=1915, summary="قصص المنفلوطي الحزينة"),                                   # 17
    dict(title="مبادئ تاريخ الفن", genre="فنون وسينما", original_year=1923, original_language="de",
         summary="يقارن فن عصر النهضة بفن الباروك"),                                                                                # 18
    dict(title="رواية من التسعينات", original_year=1995, summary="رواية عن المدينة"),                                               # 19
    dict(title="ألبومات عمر طاهر الساخرة", author="عمر طاهر", genre="تاريخ", summary="مختارات من مقالات ساخرة عن الحياة اليومية"),     # 20
    dict(title="شيخ الخطاطين", genre="تاريخ", summary="سيرة خطاط عمل في فيلم عمر المختار مع العقاد"),                                 # 21
    dict(title="شؤون عائلية", page_count=712, summary="ملحمة عائلة تمتد على أجيال في الهند"),                                        # 22
    dict(title="ملحمة آل فورسايت", page_count=602, summary="عائلة إنجليزية ثرية وصراع الأجيال"),                                     # 23
    dict(title="العائلة التي ابتلعت رجالها", page_count=182, summary="العائلة وأجيالها في دمشق"),                                     # 24
    dict(title="آدا أو الوهج", page_count=950, summary="حب في عالم مواز"),                                                         # 25
    dict(title="الفارس الحالم 2 - لغز الرجل الحديدي", genre="يافعين", age_min=9, age_max=12, summary="مغامرة فارس صغير"),             # 26
    dict(title="حصان الريح", genre="أطفال", age_min=9, age_max=12, summary="بنت تحب الخيل والفروسية"),                               # 27
    dict(title="الحضارة الإسلامية", genre="تاريخ", keywords='["إسلام", "حضارة"]', summary="دراسة في التاريخ الإسلامي وحضارته"),       # 28
    dict(title="عذراء قريش", genre="رواية", keywords='["إسلام", "تاريخ", "فتنة"]', subgenres='["رواية تاريخية"]',
         summary="رواية عن الفتنة في صدر الإسلام"),                                                                                  # 29
    dict(title="قصصي / المجموعة القصصية الكاملة", genre="قصص قصيرة", summary="قصص"),                                                # 30
    dict(title="التعثر في السعادة", genre="علم نفس", keywords='["الاقتصاد السلوكي"]', summary="كيف يخدعنا عقلنا في القرارات"),       # 31
    dict(title="عادات المال", genre="أعمال", keywords='["الاقتصاد السلوكي", "المال"]', summary="لماذا نصرف المال غلطا"),            # 32
] + [dict(title=f"رواية عادية {n}", summary="رواية عن الحياة اليومية في المدينة") for n in range(200)]
books = []
for b, sp in zip([dict(x) for x in base], SPEC):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="", hook="", keywords="", subjects="",
             subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
             publisher=None, price=50, original_language="ar")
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
for b in books[:40]:
    conn.execute("UPDATE books SET quantity = 3, active = 1, author = ? WHERE book_id = ?", (b["author"], b["book_id"]))
for _ar, _la, _al, _ks in (("فرانز كافكا", "Franz Kafka", ["فرانتس كافكا", "كافكا"], (0, 1, 2)), ("سينثيا كافكا", "Cynthia Kafka", [], (3,)),
                           ("هرمان هسه", "Hermann Hesse", ["هيرمان هسه"], (4,)), ("شارلوت برونتي", "Charlotte Brontë", [], (5, 6)),
                           ("إميلي برونتي", "Emily Brontë", [], (7,))):
    _rec = authors.lookup(_ar, conn=conn, spelling=False)
    if _rec is None:
        _id = conn.execute("INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
                           (_ar, _la, json.dumps(_al, ensure_ascii=False))).lastrowid
    else:
        _id = _rec["author_id"]
        conn.execute("UPDATE authors SET name_latin = ?, aliases = ? WHERE author_id = ?", (_la, json.dumps(_al, ensure_ascii=False), _id))
    for _k in _ks:
        conn.execute("INSERT OR IGNORE INTO book_authors (book_id, author_id, role, position, source) VALUES (?, ?, 'author', 0, 'research')",
                     (I[_k], _id))
honors.ensure_table(conn)
conn.execute("DELETE FROM book_awards"); conn.execute("DELETE FROM book_adaptations")
for k, res in ((9, "shortlist"), (10, "shortlist"), (11, "shortlist"), (11, "winner"), (12, "longlist")):
    conn.execute("INSERT INTO book_awards (book_id, award_key, result, year, source, created_at) VALUES (?, 'ipaf', ?, 2024, 'test', 'now')",
                 (I[k], res))
conn.commit(); conn.close()
honors.clear_cache()
getattr(A, "_author_spellings42", None) and A._author_spellings42.cache_clear()


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


ST = {"known": False, "formats": [], "subgenres": [], "moods": [], "pace": "unknown", "length": "unknown", "themes": []}
def AR(name, full="", aliases=(), mode="works"):
    return {"name_as_written": name, "full_name": full, "aliases": list(aliases), "mode": mode, "style": ST}

# (1) 1.1 grave
_rk = [(r["name_ar"], k) for r, k in _lf("Kafka", authors)]
ok(_rk[:1] == [("فرانز كافكا", 3)] and len(_rk) == 2, f"1.1: «Kafka» ends two records, Franz Kafka's with the books in stock ({_rk})")
ok((author_flow.latin_family42("Kafka", authors) or {}).get("name_ar") == "فرانز كافكا", "1.1: «Kafka» alone is Franz Kafka")
ok(author_flow.latin_family42("Brontë", authors) is None and len(_lf("Bronte", authors)) == 2,
   "1.1 negative: «Brontë» (Charlotte 2, Emily 1) is neither alone")
_r, _f, _g, _d = run(["Looking for something by Kafka or Hesse, English copies only."], language="en", prefs={"authors": []},
                     author_request=AR("Kafka or Hesse"))
ok(set(_f) & {I[0], I[1], I[2]} and I[4] in _f, f"1.1: Kafka's and Hesse's books are both there ({ix(_f[:6])})")
ok("We have no books in stock now by: Kafka" not in _g and "Kafka" in str((_d.get("author_request") or {}).get("people")),
   "1.1: never «we have no Kafka books»")
_r, _f, _g, _d = run(["Anything by Kafka?"], language="en", prefs={"authors": []}, author_request=AR("Kafka"))
ok(not (_r.get("reply") or "").startswith("Do you mean") and {I[0], I[1]} <= set(_f), f"fresh: 'Anything by Kafka?' → his books, no question ({ix(_f[:4])})")
_r, _f, _g, _d = run(["Anything by Hesse?"], language="en", prefs={"authors": []}, author_request=AR("Hesse"))
ok(I[4] in _f and not (_r.get("reply") or "").startswith("Do you mean"), "fresh: 'Anything by Hesse?' (one record) → his book, no question")
_r, _f, _g, _d = run(["Something by Brontë"], language="en", prefs={"authors": []}, author_request=AR("Brontë"))
_rep = _r.get("reply") or ""
ok(("Do you mean" in _rep or "Which one" in _rep) and "برونتي" in _rep, f"1.1 negative: «Brontë» alone asks which sister ({_rep[:70]})")
_r, _f, _g, _d = run(["Do you have Kafka or Brontë?"], language="en", prefs={"authors": []}, author_request=AR("Kafka or Brontë"))
ok("no books in stock now by" not in _g and {I[5], I[7]} & set(_f), f"1.1 negative: «Brontë» among two names is the sisters' books ({ix(_f[:6])})")

# (2) 2.1 grave
P21 = {"genres": ["رواية"], "unsupported_requests": ["القائمة القصيرة", "استبعاد الرواية الفائزة"], "awards": ["ipaf"], "award_year": 2024}
_r, _f, _g, _d = run(["القائمة القصيرة للبوكر العربية ٢٠٢٤ بدون الرواية الفايزة، وش موجود عندكم؟"], prefs=P21)
ok({I[9], I[10]} <= set(_f) and I[11] not in _f and I[12] not in _f, f"2.1: the shortlist without the winner ({ix(_f[:5])})")
_P = dict(P21, unsupported_requests=[])
_r, _f, _g, _d = run(["وش عندكم من القائمة القصيرة للبوكر ٢٠٢٤ باستثناء اللي فازت؟"], prefs=dict(_P))
ok({I[9], I[10]} <= set(_f) and I[11] not in _f, f"fresh: «باستثناء اللي فازت» → the same ({ix(_f[:5])})")
_r, _f, _g, _d = run(["Which IPAF 2024 shortlisted novels do you have, other than the winner?"], language="en", prefs=dict(_P))
ok({I[9], I[10]} <= set(_f) and I[11] not in _f, f"fresh (en): 'other than the winner' → the same ({ix(_f[:5])})")
_r, _f, _g, _d = run(["القائمة القصيرة للبوكر العربية ٢٠٢٤ وش موجود منها؟"], prefs=dict(_P))
ok(I[11] in _f and I[9] in _f, f"2.1 negative: the shortlist asked plainly keeps the winner ({ix(_f[:5])})")

# (3) 7.2 grave
_a7 = {"role": "assistant", "content": "ما لقينا كتابًا عن الحشرات", "book_ids": []}
P7 = {"genres": ["أطفال"], "unsupported_requests": ["النمل", "النحل"], "audience": "children"}
_r, _f, _g, _d = run(["ولدي عمره ٧ ومهووس بالحشرات، عندكم كتب له؟", _a7, "طيب شي عن النمل أو النحل؟"], prefs=P7, reader_age=7)
ok(_f[:1] == [I[14]] and I[15] not in _f, f"7.2: «نملة سليمان» for the boy, not the adult novel «النمل» ({ix(_f[:4])})")
_r, _f, _g, _d = run(["بنتي عمرها ٦ وتحب النمل، فيه قصة لها؟"], prefs={"genres": ["أطفال"], "unsupported_requests": ["النمل"], "audience": "children"},
                     reader_age=6)
ok(_f[:1] == [I[14]], f"fresh: «تحب النمل» → «نملة سليمان» ({ix(_f[:3])})")

# (4) 43.1 grave
_r, _f, _g, _d = run(["كتب عربية من عصر النهضة، أوائل القرن العشرين"], prefs={"unsupported_requests": ["عصر النهضة"], "original_languages": ["ar"]})
ok({I[16], I[17]} <= set(_f) and I[18] not in _f and I[19] not in _f, f"43.1: «الأيام» 1927 and «العبرات» 1915, no translation, no 1995 ({ix(_f[:5])})")
ok("عصر النهضة" not in str((_d.get("reference") or {}).get("topic_phrases")), "43.1: «عصر النهضة» is no subject searched")
_r, _f, _g, _d = run(["ودي بشي من أدب النهضة العربية"], prefs={"unsupported_requests": ["أدب النهضة العربية"]})
ok({I[16], I[17]} <= set(_f) and I[18] not in _f, f"fresh: «أدب النهضة العربية» → the same, Arabic only ({ix(_f[:5])})")
_r, _f, _g, _d = run(["أبي كتاب عن عصر النهضة"], prefs={"unsupported_requests": ["عصر النهضة"]})
ok(I[18] in _f and I[16] not in _f, f"43.1 negative: a book ABOUT the Renaissance is a subject ({ix(_f[:4])})")

# (5) 13 medium
_tix = topics.index({b["book_id"]: b for b in books})
ok(topics.match(["عمر المختار"], I[20], _tix)[0] == 0 and topics.match(["عمر المختار"], I[21], _tix)[2] == ["عمر المختار"],
   "13.1: «عمر المختار» is not «عمر طاهر» + «مختارات»; a summary naming him mentions him")
ok(topics.match(["عمر طاهر"], I[20], _tix)[0] > 0 and topics.core_word("عمر المختار", _tix) is None,
   "13 negative: «عمر طاهر» still finds his book; «عمر المختار» is never cut to «عمر»")
_r, _f, _g, _d = run(["عندكم شي عن عمر المختار؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["عمر المختار", "سيرة"]})
ok(I[20] not in _f, f"13.1: no «ألبومات عمر طاهر» ({ix(_f[:4])})")
_a13 = {"role": "assistant", "content": "ما لقيت عندنا كتابًا عن عمر المختار", "book_ids": [I[21]]}
_r, _f, _g, _d = run(["عندكم شي عن عمر المختار؟", _a13, "طيب فيه شي عنه أو عن الجهاد الليبي سعره ما يتعدى ٣٠؟"],
                     prefs={"genres": ["تاريخ"], "unsupported_requests": ["عمر المختار", "الجهاد الليبي"]})
ok(I[20] not in _f, f"13.2: no «ألبومات عمر طاهر» again ({ix(_f[:4])})")

# (6) 16.1 medium
_r, _f, _g, _d = run(["ودي بملحمة عائلية تمتد على أجيال، وكل ما طالت أحسن"],
                     prefs={"genres": ["رواية"], "length": "long", "unsupported_requests": ["العائلة", "الأجيال"]}, order_by="longest")
ok(set(_f[:3]) == {I[22], I[23], I[24]} and I[25] not in _f and "وأطولها «شؤون عائلية»" in _g,
   f"16.1: the longest family sagas, «شؤون عائلية» (712) first, not the longest novel off the subject ({ix(_f[:4])})")
_r, _f, _g, _d = run(["أطول رواية عن عائلة وأجيالها عندكم؟"], prefs={"genres": ["رواية"], "unsupported_requests": ["عائلة", "أجيال"]},
                     order_by="longest")
ok("وأطولها «شؤون عائلية»" in _g and I[25] not in _f, f"fresh: «أطول رواية عن عائلة وأجيالها» → «شؤون عائلية» ({ix(_f[:3])})")
_r, _f, _g, _d = run(["وش أطول رواية عندكم؟"], prefs={"genres": ["رواية"]}, order_by="longest")
ok(_f[:1] == [I[25]] and "وأطولها «آدا أو الوهج»" in _g, f"16.1 negative: no subject → the longest novel ({ix(_f[:3])})")

# (7) 18.3 medium
_a18 = {"role": "assistant", "content": "كم عمرها؟", "book_ids": []}
_b18 = {"role": "assistant", "content": "«حصان الريح»", "book_ids": [I[27]]}
P18 = {"genres": ["رواية"], "subgenres": ["غموض", "تحقيق"], "audience": "children"}
_r, _f, _g, _d = run(["بنتي تعشق الخيل والفروسية", _a18, "عمرها ١١", _b18, "لا خليها قصة غموض وتحقيق بدل الخيل"], prefs=P18, reader_age=11)
ok(_f[:1] == [I[26]], f"18.3: «الفارس الحالم 2 - لغز الرجل الحديدي» (9–12) first ({ix(_f[:3])})")
_r, _f, _g, _d = run(["ولد أخوي عمره ١٠ يبي قصة ألغاز"], prefs={"genres": ["رواية"], "subgenres": ["ألغاز"], "audience": "children"}, reader_age=10)
ok(_f[:1] == [I[26]], f"fresh: «قصة ألغاز» for a boy of 10 → the same ({ix(_f[:3])})")
_r, _f, _g, _d = run(["بنتي عمرها ٦، أبي لها قصة غموض"], prefs=P18, reader_age=6)
ok(I[26] not in _f, f"18.3 negative: the 9–12 mystery is not for a girl of 6 ({ix(_f[:3])})")

# (8) 35.2 / 41.2 medium
_a41 = {"role": "assistant", "content": "«الحضارة الإسلامية»", "book_ids": [I[28]]}
P41 = {"genres": ["تاريخ"], "unsupported_requests": ["التاريخ الإسلامي"], "weight_include": ["light"]}
_r, _f, _g, _d = run(["أبويا يحب التاريخ الإسلامي، أبغى له هدية حلوة", _a41, "شي أخف، سرد قصصي مو دراسات"], prefs=P41, wants_new_options=True)
ok(_f[:1] == [I[29]] and "بأسلوب قصصي" in _g, f"41.2: «عذراء قريش» (a novel of early Islam) first ({ix(_f[:3])})")
_r, _f, _g, _d = run(["أبويا يحب التاريخ الإسلامي، أبغى له هدية حلوة", _a41, "أبيه على شكل قصة"], prefs=P41, wants_new_options=True)
ok(_f[:1] == [I[29]], f"fresh: «على شكل قصة» → the same ({ix(_f[:3])})")
_r, _f, _g, _d = run(["أبويا يحب التاريخ الإسلامي، أبغى له هدية حلوة", _a41, "شي أخف"], prefs=P41, wants_new_options=True)
ok(I[29] not in _f and not _d.get("story_style44"), f"41.2 negative: «شي أخف» alone keeps the history shelf ({ix(_f[:3])})")
_a35 = {"role": "assistant", "content": "«التعثر في السعادة»", "book_ids": [I[31]]}
_r, _f, _g, _d = run(["كتاب يشرح الاقتصاد السلوكي ببساطة، ليش نصرف فلوسنا غلط", _a35, "شي أخف من كذا، بأسلوب قصصي؟"],
                     prefs={"unsupported_requests": ["الاقتصاد السلوكي", "أسلوب قصصي"]}, wants_new_options=True)
ok(I[30] not in _f and "أسلوب قصصي" not in str((_d.get("reference") or {}).get("topic_phrases")) and I[32] in _f,
   f"35.2: «قصصي» is no title asked; the subject stays ({ix(_f[:4])})")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
