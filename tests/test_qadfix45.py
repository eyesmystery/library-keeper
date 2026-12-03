"""[QADFIX45] Fixes for the QAD round 2026-11-20 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 5.1 «ادب من جيل النهضة العربية، شي من اواخر القرن التاسع عشر ومطلع العشرين» → Chekhov / Conan Doyle (translated, with
    original_languages ar): both parts of the centuries are read, the Nahda kind is no subject, the language wish is never opened;
(2) grave 9.1 «كل أجزاء مقبرة الكتب المنسية لزافون» → «ما عندنا كتاب بعنوان … تقصد كارلوس زافون ولا كارلوس ثافون؟»: a series of ours
    named with its author says who he is, and is no title we lack;
(3) medium 2.1 / 2.2 "Zweig or Orwell, preferably in English" → "I don't have a Zweig title": an author with no copy in that language
    keeps his other copies; an English rendering of an Arabic title is word for word;
(4) medium 6.1 «أطول رواية عندكم عن الحرب» → «أطلس متململًا» second: the longest about a too-common subject word;
(5) medium 14.1 «معركة ستالينغراد … الحرب الكونية الثانية» → no WWII novel: never cut to «معركه»; a shelf never named hides no novel
    recorded on the subject;
(6) medium 23.2 "Anything else by Coelho then?" → "Do you mean «باولو كويلو»?": no one-option question for a Latin family name;
(7) medium 25.2 «أبي أحدث شي نزل منها» (دار الآداب اللبنانية) → 2024 / 2023: the publisher's country is no author country, the newest
    editions without years read;
(8) medium 28.1 / 37.2 ChatGPT → «اللغويه»، «تاريخ الكورة» → «قدم العالم»: a chatbot is AI; compounds / nisba adjectives never cut;
(9) medium 40.2 «لا، خلها كتب تاريخ بداله» for a known 13-year-old → «للطفل ولا للكبار؟»: a kind asked «instead» is for him;
(10) minor 1.1 Dumas père / fils, 26.1 the prize count named, 27.2 the adaptation under the book's own title first.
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

_spans = getattr(A, "_century_spans45", lambda t: [])
_sn45 = getattr(A, "series_named45", lambda m, b: None)
_pc45 = getattr(A, "pub_country45", lambda t, b: False)
_lf45 = getattr(author_flow, "_latin_family45", lambda n: "")
_ec45 = getattr(A, "event_cut45", lambda c, p: False)

# ---------------------------------------------------------------- word readers
# (1) 5.1
ok(A.era_said("ابغى ادب من جيل النهضة العربية، شي من اواخر القرن التاسع عشر ومطلع العشرين") == (1866, 1935),
   "5.1: the end of the 19th century and the start of the 20th, with the Nahda → 1866–1935")
ok(A.era_said("روايات من نهاية القرن التاسع عشر وبداية القرن العشرين") == (1866, 1935)
   and A.era_said("late 19th and early 20th century Arabic literature") == (1866, 1935)
   and A.era_said("novels from the late nineteenth and early twentieth centuries") == (1866, 1935)
   and A.era_said("بين القرن 19 والقرن 20") == (1801, 2000), "fresh: two parts of two centuries, in Arabic and English")
ok(A.era_said("روايات من أواخر القرن التاسع عشر") == (1866, 1900) and A.era_said("early 20th-century novels") == (1901, 1935)
   and A.era_said("روايات القرن العشرين") == (1901, 2000) and A.era_said("كتب عربية من عصر النهضة، أوائل القرن العشرين") == (1901, 1935),
   "5.1 negative: one century (with or without its part) as before")
ok(A.era_said("رواية عن شاب في مطلع العشرين") is None and A.era_said("the 1920s and 1930s") is None
   and A.era_said("أبي كتاب عن عصر النهضة") is None, "5.1 negative: «مطلع العشرين» alone is an age; decades are no century")
# (2) 9.1 (unit, below on the synthetic books)
# (5) 14.1 / (8) 28.1 / 37.2 — the cut to one word
_cw = lambda p: topics.core_word(p, topics.index({1: {"book_id": 1, "title": "قدم", "summary": "اللغويه معركه انديه", "subjects": ""}}))
ok(_cw("النماذج اللغوية") is None and _cw("كرة القدم") is None and _cw("معركة ستالينغراد") is None,
   "28.1 / 37.2 / 14.1: «النماذج اللغوية»، «كرة القدم»، «معركة ستالينغراد» are never cut to «اللغويه»، «القدم»، «معركه»")
ok(_ec45("معركه", "معركة ستالينغراد") and not _ec45("ستالينغراد", "معركة ستالينغراد")
   and not _ec45("غرناطه", "سقوط غرناطة"), "14.1: the event noun at the head is no cut; the name after it is")
# (6) 1.1
ok(_lf45("Alexandre Dumas fils") == "dumas" and _lf45("Franz Kafka") == "kafka" and _lf45("Martin Luther King Jr.") == "king",
   "1.1: «Dumas fils» ends in the family name «Dumas»; "
   "«Jr.» is no family name")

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
WAR = "رواية عن الحرب وأهوالها في قرية"
SPEC = [
    dict(title="العبرات", genre="قصص قصيرة", original_year=1915, author="مصطفى لطفي المنفلوطي", summary="قصص حزينة مؤثرة"),          # 0
    dict(title="الأيام", genre="سيرة ذاتية", original_year=1927, author="طه حسين", summary="سيرة طفولته في الريف"),                   # 1
    dict(title="قادة الفكر", genre="فكر", original_year=1925, author="طه حسين", summary="تطور الفكر الإنساني"),                       # 2
    dict(title="دراسة في القرمزي", original_year=1887, original_language="en", translator="مترجم", author="آرثر كونان دويل",
         summary="أول قضية لشرلوك هولمز"),                                                                                        # 3
    dict(title="حياتي", original_year=1896, original_language="ru", translator="مترجم", author="أنطون تشيخوف", summary="شاب يغير حياته"),  # 4
    dict(title="ظل الريح", author="كارلوس زافون", series_name="مقبرة الكتب المنسية", series_position=1, summary="برشلونة والكتب"),    # 5
    dict(title="لعبة الملاك", author="كارلوس زافون", series_name="مقبرة الكتب المنسية", series_position=2, summary="كاتب في برشلونة"),  # 6
    dict(title="سجين السماء", author="كارلوس زافون", series_name="مقبرة الكتب المنسية", series_position=3, summary="سجن مونتجويك"),     # 7
    dict(title="أمير الضباب", author="كارلوس ثافون", series_name="ثلاثية الضباب", series_position=1, genre="يافعين", summary="ساحر"),  # 8
    dict(title="رحلة إلى الماضي", author="ستيفان زفايغ", summary="حب وفراق"),                                                       # 9
    dict(title="التباس الأحاسيس", author="ستيفان زفايغ", summary="أستاذ وطالب"),                                                    # 10
    dict(title="1984", author="George Orwell", language="en", original_language="en", summary="مراقبة"),                            # 11
    dict(title="Animal Farm", author="George Orwell", language="en", original_language="en", summary="هجاء"),                       # 12
    dict(title="الدون الهادئ", page_count=2141, hook="القوزاق بين الحرب العالمية والثورة", summary="ملحمة أهل الدون"),               # 13
    dict(title="أطلس متململًا", page_count=2050, summary="فلسفة وصناعة وحرية"),                                                    # 14
    dict(title="حرب نهاية العالم", page_count=888, summary="نبي في البرازيل يصطدم بالجمهورية في حرب مدمرة"),                       # 15
    dict(title="الحضارة في الحرب الثانية", genre="تاريخ", subjects='["الحرب العالمية الثانية"]', summary="دراسة"),                   # 16
    dict(title="وقت للحب ووقت للموت", subjects='["جندي ألماني في إجازة", "الحرب العالمية الثانية"]', summary="جندي في إجازة"),     # 17
    dict(title="دور الصدفة في التاريخ", genre="تاريخ", summary="معركة غيرت التاريخ ومعركة أخرى"),                                 # 18
    dict(title="بريد الليل", author="هدى بركات", publisher="دار الآداب", publication_year=2024, summary="رسائل"),                   # 19
    dict(title="هند", author="هدى بركات", publisher="دار الآداب", publication_year=2023, summary="رحلة هند"),                      # 20
    dict(title="خلوة النقص", author="عبد الإله بن عرفة", publisher="دار الآداب", publication_year=2026, summary="رواية صوفية"),       # 21
    dict(title="الريح تعرف اسمي", author="إيزابيل الليندي", publisher="دار الآداب", publication_year=2026, summary="هجرة"),          # 22
    dict(title="الذكاء الإصطناعي", genre="علوم", summary="مدخل مبسط"),                                                               # 23
    dict(title="الحميمية الخوارزمية", genre="علم اجتماع", subjects='["الذكاء الاصطناعي", "العلاقات"]', summary="الخوارزميات وحياتنا"),  # 24
    dict(title="تحرير المجاز: جهود لطفي عبد البديع اللغوية", genre="علوم", summary="بلاغة"),                                         # 25
    dict(title="فلسفة كرة القدم", genre="فكر", summary="معنى اللعبة"),                                                             # 26
    dict(title="قدم العالم لأرسطوطاليس", genre="تاريخ", summary="قدم العالم عند أرسطو"),                                            # 27
    dict(title="أنت والكون", genre="يافعين", age_min=11, age_max=15, summary="الفضاء والكون"),                                      # 28
    dict(title="تاريخ العالم للناشئة", genre="يافعين", age_min=11, age_max=16, summary="تاريخ الحضارات للصغار"),                     # 29
    dict(title="كونت مونت كريستو", author="ألكسندر دوما", summary="انتقام"),                                                       # 30
    dict(title="الزنبقة السوداء", author="ألكسندر دوما", summary="زهرة"),                                                          # 31
    dict(title="غادة الكاميليا", author="ألكسندر دوما الابن", summary="حب"),                                                       # 32
    dict(title="مدام بوفاري", author="غوستاف فلوبير", original_language="fr", translator="مترجم", summary="زوجة حالمة"),             # 33
] + [dict(title=f"رواية عادية {n}", summary=(WAR if n < 24 else "رواية عن الحياة اليومية في المدينة")) for n in range(220)]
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
for _ar, _la, _al, _ks in (("كارلوس زافون", "Carlos Ruiz Zafón", ["كارلوس رويث زافون", "زافون"], (5, 6, 7)), ("كارلوس ثافون", None, [], (8,)),
                           ("ستيفان زفايغ", "Stefan Zweig", ["ستيفان تسفايغ"], (9, 10)), ("جورج أورويل", "George Orwell", ["George Orwell"], (11, 12)),
                           ("باولو كويلو", "Paulo Coelho", ["باولو كويلهو"], ()),
                           ("ألكسندر دوما", "Alexandre Dumas", [], (30, 31)), ("ألكسندر دوما الابن", "Alexandre Dumas fils", [], (32,))):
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
conn.execute("DELETE FROM book_adaptations")
for _t, _y in (("ابنة رايان", 1970), ("مدام بوفاري", 2015)):
    conn.execute("INSERT INTO book_adaptations (book_id, kind, title, year, source, created_at) VALUES (?, 'film', ?, ?, 'test', 'now')",
                 (I[33], _t, _y))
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

# (1) 5.1 grave
P5 = {"genres": ["أدب"], "subgenres": ["أدب النهضة"], "unsupported_requests": ["النهضة العربية"], "original_languages": ["ar"]}
_r, _f, _g, _d = run(["ابغى ادب من جيل النهضة العربية، شي من اواخر القرن التاسع عشر ومطلع العشرين"], prefs=P5)
ok({I[0], I[1]} <= set(_f) and I[3] not in _f and I[4] not in _f, f"5.1: «العبرات» 1915 and «الأيام» 1927, no translation ({ix(_f[:6])})")
ok("أدب النهضة" not in str((_d.get("reference") or {}).get("topic_phrases")) and "1866 إلى 1935" in _g,
   "5.1: «أدب النهضة» is no subject; the years asked are 1866–1935")
ok(ix(_f[:2]) != [2] and _f and _f[0] in (I[0], I[1]), f"5.1: the literature of those years first ({ix(_f[:3])})")
_r, _f, _g, _d = run(["أبي روايات عربية من أواخر القرن التاسع عشر وبداية القرن العشرين"],
                     prefs={"genres": ["شعر"], "original_languages": ["ar"]})
ok(I[3] not in _f and I[4] not in _f, f"fresh: no book of the kind in those years → the wishes opened, the language kept ({ix(_f[:5])})")
_r, _f, _g, _d = run(["روايات مترجمة من أواخر القرن التاسع عشر"], prefs={"genres": ["رواية"], "translated": "yes"})
ok(I[3] in _f or I[4] in _f, f"5.1 negative: translated novels of the 19th century asked → translations ({ix(_f[:5])})")

# (2) 9.1 grave
_AB = {b["book_id"]: b for b in books}
ok((_sn45("كل أجزاء مقبرة الكتب المنسية لزافون موجودة عندكم؟", _AB) or (None,))[0] == "مقبرة الكتب المنسية"
   and _sn45("عندكم روايات زافون؟", _AB) is None, "9.1: «مقبرة الكتب المنسية» is a series of ours named in the message")
_r, _f, _g, _d = run(["كل أجزاء مقبرة الكتب المنسية لزافون موجودة عندكم؟"], prefs={},
                     author_request=AR("زافون", "كارلوس رويث زافون", ["كارلوس زافون", "Carlos Ruiz Zafón"]))
_rep = _r.get("reply") or ""
ok("تقصد" not in _rep and "ما عندنا كتاب بعنوان" not in _rep and ix(_f[:3]) == [5, 6, 7], f"9.1: the three parts in order, no question ({_rep[:60]} {ix(_f[:4])})")
_r, _f, _g, _d = run(["أبي سلسلة مقبرة الكتب المنسية كاملة لكارلوس زافون"], prefs={}, author_request=AR("كارلوس زافون", "كارلوس زافون"))
ok("تقصد" not in (_r.get("reply") or "") and ix(_f[:3]) == [5, 6, 7], f"fresh: «سلسلة مقبرة الكتب المنسية كاملة» → the same ({ix(_f[:4])})")
_r, _f, _g, _d = run(["عندكم شي لزافون؟"], prefs={}, author_request=AR("زافون", "كارلوس رويث زافون", ["كارلوس زافون"]))
ok("ما عندنا كتاب بعنوان" not in (_r.get("reply") or ""), "9.1 negative: no title said lacking when none was named")

# (3) 2.1 / 2.2 medium
_r, _f, _g, _d = run(["I want Zweig or Orwell, preferably in English."], language="en", prefs={"authors": ["ستيفان زفايغ", "جورج أورويل"]},
                     author_request=AR("Zweig or Orwell"))
ok({I[11], I[12]} & set(_f) and {I[9], I[10]} & set(_f) and "none of our copies by Zweig" in _g,
   f"2.1: Orwell in English and Zweig's Arabic copies, said so ({ix(_f[:6])})")
_r, _f, _g, _d = run(["Something by Orwell or Zweig, English copies only please"], language="en", prefs={"authors": []},
                     author_request=AR("Orwell or Zweig"))
ok({I[9], I[10]} & set(_f) and "never say we have no title by them" in _g, f"fresh: the same in another order ({ix(_f[:6])})")
_r, _f, _g, _d = run(["Anything by Orwell in English?"], language="en", prefs={"authors": []}, author_request=AR("Orwell"))
ok(not ({I[9], I[10]} & set(_f)) and "none of our copies by" not in _g, "2.1 negative: one author in English → his English copies only")
_a2 = {"role": "assistant", "content": "Zweig we do have: «رحلة إلى الماضي» and «التباس الأحاسيس», in Arabic.", "book_ids": [I[9], I[10]]}
_r, _f, _g, _d = run(["I want Zweig or Orwell, preferably in English.", {"role": "assistant", "content": "1984", "book_ids": [I[11]]},
                      "So no Zweig at all?", _a2, "Which of those two is shorter?"], language="en", intent="compare",
                     mentioned_titles=["رحلة إلى الماضي", "التباس الأحاسيس"], prefs={"authors": ["ستيفان زفايغ"]},
                     author_request=AR("ستيفان زفايغ", "ستيفان زفايغ", ["Stefan Zweig", "جورج أورويل", "George Orwell"]))
ok("Do you mean" not in (_r.get("reply") or ""), f"2.3 (replay): Orwell's names among Zweig's aliases ask no which-one ({(_r.get('reply') or '')[:50]})")
_r, _f, _g, _d = run(["So no Zweig at all? Arabic copies are fine then."], language="en", prefs={"authors": ["Zweig"]},
                     author_request=AR("Zweig", "Stefan Zweig", ["ستيفان زفايغ"]))
ok("word for word" in _g and "never a different or invented title" in _g, "2.2: an English rendering of an Arabic title is word for word")

# (4) 6.1 medium
P6 = {"genres": ["رواية"], "length": "long", "unsupported_requests": ["الحرب"]}
_r, _f, _g, _d = run(["أطول رواية عندكم عن الحرب، كل ما كانت أضخم كان أحسن"], prefs=P6, order_by="longest")
ok(_f[:1] == [I[13]] and I[14] not in _f and I[15] in _f and _d.get("longest_common45"),
   f"6.1: «الدون الهادئ» then «حرب نهاية العالم», not «أطلس متململًا» ({ix(_f[:4])})")
ok("البحث لا يستطيع تطبيق هذه الرغبات بدقة: الحرب" not in _g, "6.1: the war is not said unanswered beside them")
_r, _f, _g, _d = run(["أبي أضخم رواية حول الحرب"], prefs=P6)
ok(_f[:1] == [I[13]] and I[14] not in _f, f"fresh: «أضخم رواية حول الحرب» → the same ({ix(_f[:3])})")
_r, _f, _g, _d = run(["وش أطول رواية عندكم؟"], prefs={"genres": ["رواية"]}, order_by="longest")
ok(ix(_f[:2]) == [13, 14], f"6.1 negative: no subject → the longest novels ({ix(_f[:3])})")

# (5) 14.1 medium
P14 = {"genres": ["تاريخ"], "unsupported_requests": ["معركة ستالينغراد", "الحرب العالمية الثانية"]}
_r, _f, _g, _d = run(["مهتم بمعركة ستالينغراد وأحداث الحرب الكونية الثانية"], prefs=P14)
ok(I[17] in _f and I[18] not in _f and "معركه" not in str((_d.get("reference") or {}).get("topic_phrases"))
   and I[17] in [b.get("book_id") for b in _r.get("books") or []],
   f"14.1: «وقت للحب ووقت للموت» (subjects WWII) in and a card, no battle book by «معركه» ({ix(_f[:6])})")
_r, _f, _g, _d = run(["مهتم بمعركة ستالينغراد وأحداث الحرب الكونية الثانية"],
                     prefs={"genres": ["تاريخ"], "unsupported_requests": ["الحرب العالمية الثانية", "احداث"]})
ok(I[17] in _f and "احداث" not in str((_d.get("reference") or {}).get("topic_phrases")), f"14.1 (replay): «احداث» is no subject of its own ({ix(_f[:6])})")
_r, _f, _g, _d = run(["عندكم شي عن الحرب العالمية الثانية؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["الحرب العالمية الثانية"]})
ok(I[17] in _f and I[16] in _f, f"fresh: «شي عن الحرب العالمية الثانية» → the study and the novel ({ix(_f[:6])})")
_r, _f, _g, _d = run(["أبي كتب تاريخ عن الحرب العالمية الثانية"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["الحرب العالمية الثانية"]})
ok(I[17] not in _f and I[16] in _f, f"14.1 negative: the history shelf named → no novel added ({ix(_f[:6])})")

# (6) 23.2 medium
_a23 = {"role": "assistant", "content": "The Alchemist by Paulo Coelho isn't available here.", "book_ids": []}
_r, _f, _g, _d = run(["Got Coelho's book about the shepherd boy?", _a23, "Anything else by Coelho then?"], language="en", prefs={},
                     author_request=AR("Coelho", "باولو كويلو", ["Paulo Coelho"]))
ok(not (_r.get("reply") or "").startswith("Do you mean"), f"23.2: no «Do you mean «باولو كويلو»?» ({(_r.get('reply') or '')[:50]})")
_r, _f, _g, _d = run(["Do you carry Coelho?"], language="en", prefs={}, author_request=AR("Coelho", "Paulo Coelho"))
ok(not (_r.get("reply") or "").startswith("Do you mean"), "fresh: 'Do you carry Coelho?' → no question")

# (7) 25.2 medium
ok(_pc45("دار الآداب اللبنانية وش لها عندكم؟", _AB) and not _pc45("أبي روايات لبنانية من دار الآداب", _AB)
   and not _pc45("كتب دار الآداب", _AB), "25.2: «دار الآداب اللبنانية» is the publisher's country, «روايات لبنانية» the authors'")
_a25 = {"role": "assistant", "content": "من إصدارات دار الآداب: «بريد الليل»", "book_ids": [I[19], I[20]]}
_r, _f, _g, _d = run(["دار الآداب اللبنانية وش لها عندكم؟", _a25, "أبي أحدث شي نزل منها"],
                     prefs={"unsupported_requests": ["إصدارات دار الآداب اللبنانية"]})
ok(set(_f[:2]) == {I[21], I[22]} and _d.get("pub_newest43"), f"25.2: the 2026 editions first ({ix(_f[:4])})")
_r, _f, _g, _d = run(["وش آخر إصدارات دار الآداب عندكم؟"], prefs={}, order_by="newest")
ok(set(_f[:2]) == {I[21], I[22]}, f"fresh: «آخر إصدارات دار الآداب» → the same ({ix(_f[:4])})")

# (8) 28.1 / 37.2 medium
_r, _f, _g, _d = run(["أبغى أفهم كيف يشتغل شات جي بي تي والنماذج اللغوية، كتاب مبسط"],
                     prefs={"genres": ["علوم"], "unsupported_requests": ["شات جي بي تي", "النماذج اللغوية"]})
_why28 = {f["id"]: str(f.get("why") or f.get("reason") or "") for f in (captured[0]["facts"] if captured else [])}
ok(set(_f[:2]) == {I[23], I[24]} and "اللغويه" not in str((_d.get("reference") or {}).get("topic_phrases"))
   and "اللغويه" not in _why28.get(I[25], ""), f"28.1: the AI books first, never the rhetoric one by «اللغويه» ({ix(_f[:5])})")
_r, _f, _g, _d = run(["Any simple book on how ChatGPT and large language models work?"], language="en",
                     prefs={"unsupported_requests": ["ChatGPT", "large language models"]})
ok(I[23] in _f and I[25] not in _f, f"fresh (en): ChatGPT → the AI book ({ix(_f[:5])})")
_r, _f, _g, _d = run(["وكتاب يحكي تاريخ الكورة وأنديتها؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["كرة القدم", "أندية كرة القدم"]})
_why37 = {f["id"]: str(f.get("why") or f.get("reason") or "") for f in (captured[0]["facts"] if captured else [])}
ok(_f[:1] == [I[26]] and "القدم" not in _why37.get(I[27], "").replace("كره القدم", "").replace("كرة القدم", "")
   and "القدم" != str((_d.get("reference") or {}).get("topic_phrases")), f"37.2: «فلسفة كرة القدم» first, «قدم العالم» never for «القدم» ({ix(_f[:5])})")

# (9) 40.2 medium
_a40 = {"role": "assistant", "content": "«أنت والكون»", "book_ids": [I[28]]}
P40 = {"genres": ["تاريخ"], "audience": "young_adult"}
_r, _f, _g, _d = run(["ولد أختي عمره ١٣ ومدمن روبوتات وفضاء", _a40, "لا، خلها كتب تاريخ بداله"], prefs=P40)
ok("للطفل ولا للكبار" not in (_r.get("reply") or "") and _d.get("audience_carried45") == 13, "40.2: «بداله» → for him, no question")
_r, _f, _g, _d = run(["ولد أختي عمره ١٣ ومدمن روبوتات وفضاء", _a40, "طيب أبي بدالها كتب تاريخ"], prefs=P40)
ok("للطفل ولا للكبار" not in (_r.get("reply") or ""), "fresh: «أبي بدالها كتب تاريخ» → the same")

# (10) minor
ok(len(author_flow.latin_family_all44("Dumas", authors)) == 2 and author_flow.latin_family42("Dumas", authors) is None,
   "1.1: «Dumas» ends two comparable records (père 2, fils 1)")
_r, _f, _g, _d = run(["Anything by Dumas on your shelves?"], language="en", prefs={"authors": []}, author_request=AR("Dumas"))
ok("Do you mean" in (_r.get("reply") or "") or "Which one" in (_r.get("reply") or ""), "1.1: «Dumas» alone asks which one (QADFIX44 (a))")
_card = A.score_book if hasattr(A, "score_book") else None
_r, _f, _g, _d = run(["وشي مترجم تحول لفيلم؟"], prefs={"translated": "yes", "adaptation": "film"})
_why = json.dumps(captured[0]["facts"] if captured else [], ensure_ascii=False)
ok("مدام بوفاري" in _why and "تحوّل إلى فيلم «مدام بوفاري»" in _why.replace("فيلم «مدام بوفاري» (2015)", "فيلم «مدام بوفاري»"),
   "27.2: the film under the book's own title is named first")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
