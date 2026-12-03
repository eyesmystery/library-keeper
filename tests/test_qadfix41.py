"""[QADFIX41] Fixes for the QAD round 2026-11-16 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 7.2 «والعربية بكم؟» after «عندكم Men in the Sun بالإنجليزي؟» (Arabic copies only) → the price of The Lincoln Highway (English):
    the copy language named as the follow-up's own noun is the copy asked now; «ها» is the Arabic copy shown (with its other edition);
(2) grave 15.1 «يحب يفك الشفرات والرموز» → «ما لقيت», no card, while «جورج والشفرة المنيعة» is in stock: «الشفرات» ~ «الشفرة»;
(3) grave 41.1 «كتب عن تأسيس المملكة والملك عبدالعزيز» → «ما عندي تفاصيل كافية» + «الربذة» twice: «عبدالعزيز» ~ «عبد العزيز», «المملكة» ~
    «السعودية», the founding of a state is not cut to the state, and an edition listed under another fact never gets its own card;
(4) medium 1.2 «لكاتب كويتي بدل العماني» kept Oman: the country after «بدل» is replaced;
(5) medium 34.2 «ويسترن» → «دراما وشخصيات» searched «الشخصيات» as a subject and dropped the western: characters are a wish on the writing,
    and an English novel with the keyword "Western" is a western;
(6) medium 36.1–36.2 existentialism → «الوجود والعدم» (Mustafa Mahmoud), no Camus / Sartre: «الوجودية» is not «الوجود», and the books
    of the school's own philosophers carry it;
(7) medium 43.1 «قصص الأنبياء لطفل عمره ٦» → Quran-animal stories first: the title with the visitor's own words comes first;
(8) minor 46.1 the books that share the cheapest price are all named; 30.1 an English copy of an Arabic work is a translation;
    27.2 the page count of the copy asked about is said to be unrecorded.
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_cl = getattr(A, "copy_lang_followup41", lambda s: None)
_cw = getattr(A, "character_wish41", lambda s: False)
_runs = getattr(A, "literal_title_runs41", lambda m, t: [])

# ---------------------------------------------------------------- word readers
# (1) the copy language as the follow-up's noun
for s, want in (("والعربية بكم؟", "ar"), ("وبالعربي؟", "ar"), ("طيب العربية كم سعرها؟", "ar"), ("والنسخة العربية بكم؟", "ar"),
                ("والإنجليزية بكم؟", "en"), ("طيب وبالإنجليزي كم؟", "en"), ("and the arabic one?", "ar")):
    ok(_cl(s) == want, f"1: «{s}» names the copy {want} ({_cl(s)})")
for s in ("والرواية العربية؟", "كتب عن اللغة العربية", "الأدب الإنجليزي", "كم سعرها؟", "تاريخ الجزيرة العربية",
          "أبي رواية عربية قصيرة عن الحب وكم سعرها لو سمحت يا أخت"):
    ok(_cl(s) is None, f"1 negative: «{s}» names no copy language ({_cl(s)})")
# (2) a feminine plural is its singular too
ok("شفره" in topics.stems("الشفرات") and "شفره" in topics.stems("والشفرات"), "2: «الشفرات» ~ «الشفرة»")
ok("كلمه" in topics.stems("الكلمات") and "حكايه" in topics.stems("حكايات"), "2: «الكلمات» ~ «الكلمة», «حكايات» ~ «حكاية»")
ok(not any(len(x) < 3 for x in topics.stems("بنات") - {"بن"}) and "به" not in topics.stems("بنات"), "2 negative: «بنات» gives no two-letter stem")
# (3) «عبدالعزيز» / «عبد العزيز», the founding of a state
_tk = topics._tokens
ok("عبدالعزيز" in _tk("رحلة الحج في عهد الملك عبد العزيز") and {"عبد", "العزيز"} <= _tk("سيرة الملك عبدالعزيز"),
   "3: «عبد العزيز» and «عبدالعزيز» are one name in both spellings")
ok("عبدالله" in _tk("مذكرات عبد الله") and "عبدالعزيز" not in _tk("العزيز الحكيم"), "3 negative: only a name made with «عبد»")
ok(A.head_object30("تأسيس المملكة") is None and A.head_object30("تأسيس الدولة السعودية") is None,
   "3: «تأسيس المملكة» is never searched as «المملكه» alone")
ok(A.head_object30("تأسيس شركة ناشئة") == "شركه ناشئه" and A.head_object30("بناء العادات") == "العادات",
   "3 negative: the company founded / the habits built stay the subject (QADFIX39 #7, QADFIX30 #4)")
_sa = topics._SAME_AS
ok("السعوديه" in _sa.get("المملكه", set()) and "المملكه" not in _sa.get("السعوديه", set()),
   "3: «المملكة» leads to «السعودية», «السعودية» not back to every kingdom")
# (4) «بدل»
ok(A.wished_country("وعندكم شي لكاتب كويتي بدل العماني؟")[1] == ["الكويت"], "1.2: «كويتي بدل العماني» → Kuwait only")
ok("عمان" in A.unwanted_countries("وعندكم شي لكاتب كويتي بدل العماني؟"), "1.2: Oman is the one replaced")
ok(A.wished_country("طيب أبي لكاتب إماراتي بدلا من السعودي")[1] == ["الإمارات"], "fresh: «إماراتي بدلًا من السعودي» → the Emirates only")
ok({"الكويت", "عمان"} <= set(A.wished_country("أبي رواية لكاتب كويتي أو عماني")[1]), "1.2 negative: «كويتي أو عماني» keeps both")
# (5) characters
for s in ("الشخصيات", "دراما وشخصيات", "شخصيات عميقة"):
    ok(_cw(s) and A.style_wish38(s), f"34.2: «{s}» is a wish on the writing, no subject")
for s in ("الشخصيات التاريخية", "الشخصيات البارزة في المملكة", "الدراما"):
    ok(not _cw(s), f"34.2 negative: «{s}» is not")
ok(A.matching_subgenres({"subgenres": None, "keywords": '["Western", "Coming-of-age"]'}, {"subgenres": ["ويسترن"]}) == ["ويسترن"],
   "34.2: an English novel with the keyword \"Western\" is a western")
ok(not A.matching_subgenres({"subgenres": None, "keywords": '["West", "Frontier"]'}, {"subgenres": ["ويسترن"]}),
   "34.2 negative: «West» alone says no kind")
# (6) existentialism words
_cwds = topics.content_words("الفلسفة الوجودية")
ok(len(_cwds) == 1 and "الوجوديه" in _cwds[0] and "الوجود" not in _cwds[0] and "وجود" not in _cwds[0],
   "36.1: «الفلسفة الوجودية» = «الوجودية», never «الوجود»")
ok(len(topics.content_words("الفلسفة الإسلامية")) == 2, "36.1 negative: «الفلسفة الإسلامية» keeps both words")
ok("الاندلس" in topics.stems("الأندلسية"), "36.1 negative: other adjectives still meet their noun («الأندلسية» ~ «الأندلس»)")
# (7) the visitor's own words
ok(("قصص", "انبياء") in _runs("قصص الأنبياء لطفل عمره ٦", ["الأنبياء"]), "43.1: «قصص الأنبياء» is a run of his words")
ok(A.title_has_run41("سلسلة قصص الأنبياء 3", _runs("قصص الأنبياء لطفل عمره ٦", ["الأنبياء"]))
   and not A.title_has_run41("حوت يونس عليه السلام (سلسلة قصص الحيوان في القرآن)", _runs("قصص الأنبياء لطفل عمره ٦", ["الأنبياء"])),
   "43.1: «سلسلة قصص الأنبياء» carries it, «قصص الحيوان في القرآن» does not") if hasattr(A, "title_has_run41") else ok(False, "43.1: title_has_run41")
# (8) a translation
ok("مترجمة عن العربية" in (A.origin_label({"language": "en", "original_language": "ar"}) or "")
   and "translation" in (A.origin_label({"language": "en", "original_language": "ar"}, "en") or ""),
   "30.1: an English copy of an Arabic work is said to be a translation")
ok("not translated" in A.origin_label({"language": "en", "original_language": "en"}, "en")
   and "غير مترجم" in A.origin_label({"language": "en", "original_language": "en"}), "30.1 negative: an English work in English is not")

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
REPLY = {}
def respond(conv, facts_json, guidance, *a, **k):
    facts = json.loads(facts_json); captured.append({"facts": facts, "guidance": guidance})
    if REPLY:
        return dict(REPLY, suggestions=[], unanswered="")
    return {"reply": "ok", "show_book_ids": [f["id"] for f in facts][:2], "suggestions": [], "unanswered": ""}
A.chat.respond = respond
SPEC = [
    dict(title="رجال في الشمس", author="غسان كنفاني", publisher="دار الأهلية", price=29.99, summary="ثلاثة رجال في خزان ماء"),        # 0
    dict(title="رجال في الشمس", author="غسان كنفاني", publisher="دار تنوين", price=42.19, summary="ثلاثة رجال في خزان ماء"),          # 1
    dict(title="The Lincoln Highway", author="Amor Towles", language="en", price=147.5, summary="رحلة أخوين"),                     # 2
    dict(title="جورج والشفرة المنيعة", genre="أطفال", age_min=8, age_max=12, summary="مغامرة علمية في الفضاء لحل لغز"),          # 3
    dict(title="أرنوب في الحديقة", genre="أطفال", age_min=6, age_max=9, summary="أرنب صغير يلعب"),                               # 4
    dict(title="ملاحم الدولة السعودية التأسيس: الصمود: التوحيد", genre="تاريخ", summary="تاريخ الدولة"),                        # 5
    dict(title="رحلة الحج النجدية في عهد الملك عبد العزيز", genre="تاريخ", summary="الحج في نجد"),                               # 6
    dict(title="الطائف في صحيفة أم القرى: عهد الملك عبد العزيز", genre="تاريخ", summary="أخبار الطائف"),                          # 7
    dict(title="الربذة: صورة للحضارة الإسلامية المبكرة في المملكة العربية السعودية - غلاف لين", author="سعد الراشد", genre="تاريخ",
         price=330, summary="آثار الربذة"),                                                                                         # 8
    dict(title="الربذة: صورة للحضارة الإسلامية المبكرة في المملكة العربية السعودية", author="سعد الراشد", genre="تاريخ", price=380,
         summary="آثار الربذة"),                                                                                                    # 9
    dict(title="تطور العمران في المملكة العربية السعودية", genre="تاريخ", summary="العمارة"),                                     # 10
    dict(title="سلسلة قصص الأنبياء", author="وفاء السبيل", genre="أطفال", summary="قصص آدم ونوح للأطفال"),                       # 11
    dict(title="سلسلة قصص الأنبياء 2", author="وفاء السبيل", genre="أطفال", summary="قصص يوسف وموسى للأطفال"),                   # 12
    dict(title="حوت يونس عليه السلام (سلسلة قصص الحيوان في القرآن)", genre="أطفال", keywords='["الأنبياء"]', summary="قصة الحوت"),  # 13
    dict(title="هدهد سليمان عليه السلام (سلسلة قصص الحيوان في القرآن)", genre="أطفال", keywords='["الأنبياء"]', summary="قصة الهدهد"),  # 14
    dict(title="الوجود والعدم", author="مصطفى محمود", genre="فكر", summary="تأملات في الوجود ومعنى الحياة"),                     # 15
    dict(title="أسطورة سيزيف", author="ألبير كامو", genre="فكر", summary="مقالة عن العبث والانتحار والتمرد"),                    # 16
    dict(title="ما الأدب؟", author="جان بول سارتر", genre="فكر", summary="عن الالتزام في الكتابة"),                               # 17
    dict(title="على مقهى الوجودية", author="سارة بكويل", genre="فكر", summary="مدخل ميسر إلى الوجودية وفلاسفتها"),               # 18
    dict(title="All the Pretty Horses", author="Cormac McCarthy", language="en", keywords='["Western", "Coming-of-age"]',
         summary="فتى من تكساس يعبر إلى المكسيك"),                                                                                 # 19
    dict(title="المرايا", author="نجيب محفوظ", subgenres='["دراما"]', summary="صور قلمية لشخصيات كثيرة"),                       # 20
    dict(title="حكاية حب", author="غازي القصيبي", price=32, summary="رواية"),                                                     # 21
    dict(title="رجل جاء وذهب", author="غازي القصيبي", price=32, summary="سيرة"),                                                 # 22
    dict(title="ثورة في السنة", author="غازي القصيبي", price=32, summary="فكر"),                                                 # 23
    dict(title="العصفورية", author="غازي القصيبي", price=80, summary="رواية ساخرة"),                                             # 24
    dict(title="The Thief and the Dogs", author="نجيب محفوظ", language="en", original_language="ar", summary="لص يخرج من السجن"),   # 25
    dict(title="ثرثرة فوق النيل", author="نجيب محفوظ", summary="عوامة على النيل"),                                               # 26
] + [dict(title=f"رواية عادية {n}", summary="رواية عن الحياة اليومية في المدينة") for n in range(200)]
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
_ORIG = {I[0]: " | فلسطين", I[1]: " | فلسطين"}
A.book_origins = lambda: _ORIG


def run(msgs, language="ar", register=None, reply=None, **it):
    CUR.clear(); CUR.update(it)
    captured.clear(); REPLY.clear()
    if reply:
        REPLY.update(reply)
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language, register_msgs=register)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, c["facts"], c["guidance"], (r.get("_debug") or {}), [b["book_id"] for b in r.get("books") or []]


# 1 (7.2, grave)
_a71 = {"role": "assistant", "content": "ما عندنا «رجال في الشمس» بالإنجليزي، لكنه متوفر بنسخة عربية. و«The Lincoln Highway» رواية إنجليزية.",
        "book_ids": [I[0], I[2]]}
Q71 = "عندكم Men in the Sun بالإنجليزي؟"
_r, _f, _g, _d, _c = run([Q71, _a71, "والعربية بكم؟"], intent="about_book", mentioned_titles=["The Lincoln Highway"])
ok(_f and _f[0]["id"] == I[0], f"7.2: «والعربية بكم؟» is about the Arabic «رجال في الشمس» ({ix([x['id'] for x in _f[:3]])})")
ok("«ها» في سؤال الزائر تعني «رجال في الشمس»" in _g and "تعني «The Lincoln Highway»" not in _g, "7.2: «ها» is the Arabic copy, not the English card")
ok("يبغى نسخًا باللغة الإنجليزية" not in _g, "7.2: no English copy wish carried")
ok(_f and I[1] in [e.get("id") for e in _f[0].get("other_editions") or []], "7.2: its other Arabic edition (42.19) is listed with it")
_r, _f, _g, _d, _c = run([Q71, _a71, "طيب وبالعربي كم سعرها؟"], intent="about_book", mentioned_titles=["رجال في الشمس"])
ok(_f and _f[0]["id"] == I[0] and "تعني «رجال في الشمس»" in _g, "fresh: «طيب وبالعربي كم سعرها؟» → the Arabic copy")
_r, _f, _g, _d, _c = run([Q71, _a71, "كم سعرها؟"], intent="about_book", mentioned_titles=["The Lincoln Highway"])
ok(_f and _f[0]["id"] == I[2] and "تعني «The Lincoln Highway»" in _g, "negative: «كم سعرها؟» after «بالإنجليزي» → the English copy, as before")

# 2 (15.1, grave)
P15 = {"genres": ["أطفال"], "unsupported_requests": ["الشفرات", "الرموز"], "audience": "children"}
_r, _f, _g, _d, _c = run(["ولد جيراننا في ثالث ابتدائي ويحب يفك الشفرات والرموز"], prefs=P15, reader_age=8)
ok(I[3] in [x["id"] for x in _f[:2]], f"15.1: «جورج والشفرة المنيعة» is offered ({ix([x['id'] for x in _f[:3]])})")
ok("show_book_ids فارغة" not in _g, "15.1: no «show no book»")
_r, _f, _g, _d, _c = run(["بنت أختي عمرها تسع سنين وتحب حل الشفرات السرية"],
                         prefs={"genres": ["أطفال"], "unsupported_requests": ["الشفرات السرية"], "audience": "children"}, reader_age=9)
ok(I[3] in [x["id"] for x in _f[:2]], "fresh: «تحب حل الشفرات السرية» → the cipher book")
_r, _f, _g, _d, _c = run(["ولدي سبع سنين يحب الأرانب"], prefs={"genres": ["أطفال"], "unsupported_requests": ["الأرانب"], "audience": "children"},
                         reader_age=7)
ok(I[3] not in [x["id"] for x in _f[:1]], "negative: a rabbit wish does not bring the cipher book first")

# 3 (41.1, grave)
P41 = {"genres": ["تاريخ"], "unsupported_requests": ["تأسيس المملكة", "الملك عبدالعزيز", "تاسيس"]}
_r, _f, _g, _d, _c = run(["كتب عن تأسيس المملكة والملك عبدالعزيز"], prefs=P41)
_ids = [x["id"] for x in _f]
ok({I[5], I[6], I[7]} <= set(_ids[:4]), f"41.1: the founding and King Abdulaziz books come first ({ix(_ids[:5])})")
ok("المملكه" not in ((_d.get("reference") or {}).get("topic_phrases") or []), "41.1: no subject «المملكه» alone")
_r, _f, _g, _d, _c = run(["عندكم شي عن عهد الملك عبد العزيز وتوحيد المملكة؟"],
                         prefs={"genres": ["تاريخ"], "unsupported_requests": ["الملك عبد العزيز", "توحيد المملكة"]})
ok({I[6], I[7]} <= set(x["id"] for x in _f[:4]), "fresh: «الملك عبد العزيز» (apart) → the same books")
RB = "الربذة: صورة للحضارة الإسلامية المبكرة في المملكة العربية السعودية"
for show in ([I[8]], [I[9]]):
    _r, _f, _g, _d, _c = run(["أبي كتب عن آثار الربذة"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["آثار الربذة"]},
                             reply={"reply": f"عندنا «{RB}»، الغلاف اللين بـ٣٣٠ والطبعة الأخرى بـ٣٨٠.", "show_book_ids": show})
    ok(len([i for i in _c if i in (I[8], I[9])]) == 1, f"41.1: «الربذة» in two bindings is one card, the model choosing {ix(show)} ({ix(_c)})")
_r, _f, _g, _d, _c = run(["عندكم كتب عن العمران في المملكة؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["العمران في المملكة"]})
ok(I[10] in [x["id"] for x in _f[:2]], "negative: «العمران في المملكة» still finds «تطور العمران في المملكة العربية السعودية»")

# 4 (1.2, medium)
_ORIG.update({I[20]: " | مصر"})
_ORIG.update({books[k]["book_id"]: " | الكويت" for k in range(30, 33)})
_ORIG.update({books[k]["book_id"]: " | عمان" for k in range(33, 36)})
_a11 = {"role": "assistant", "content": "«سيدات القمر»", "book_ids": [books[33]["book_id"]]}
_r, _f, _g, _d, _c = run(["أبي رواية لكاتب عماني", _a11, "وعندكم شي لكاتب كويتي بدل العماني؟"], prefs={"original_languages": ["ar"]},
                         author_countries=["الكويت", "عمان"], wants_new_options=True)
_ids = [x["id"] for x in _f]
ok(_ids and all(i in {books[k]["book_id"] for k in range(30, 33)} for i in _ids[:3]), f"1.2: Kuwaiti authors only ({ix(_ids[:4])})")
ok("الكويت أو عُمان" not in _g and "من الكويت" in _g, "1.2: the guidance names Kuwait, not «Kuwait or Oman»")
_r, _f, _g, _d, _c = run(["أبي رواية لكاتب كويتي أو عماني"], prefs={"original_languages": ["ar"]}, author_countries=["الكويت", "عمان"])
ok({books[k]["book_id"] for k in range(33, 36)} & set(x["id"] for x in _f), "negative: «كويتي أو عماني» keeps the Omani authors")

# 5 (34.2, medium)
_a341 = {"role": "assistant", "content": "تبغى ويسترن مليان مغامرات، أو يميل للدراما والشخصيات؟", "book_ids": []}
_r, _f, _g, _d, _c = run(["ويسترن", _a341, "دراما وشخصيات"], prefs={"genres": ["رواية"], "subgenres": ["ويسترن", "دراما"],
                                                                  "unsupported_requests": ["الشخصيات"]})
ok("الشخصيات" not in ((_d.get("reference") or {}).get("topic_phrases") or []), "34.2: «الشخصيات» is no subject")
ok(I[19] in [x["id"] for x in _f], f"34.2: the western («All the Pretty Horses») is among the candidates ({ix([x['id'] for x in _f[:5]])})")
ok("طلب الزائر «ويسترن» أولًا" in _g and "«All the Pretty Horses»" in _g, "34.2: the western asked first is to be offered first")
_r, _f, _g, _d, _c = run(["ويسترن", _a341, "دراما وشخصيات محورية"], prefs={"subgenres": ["ويسترن", "دراما"],
                                                                           "unsupported_requests": ["شخصيات محورية"]})
ok("محوريه" not in str((_d.get("reference") or {}).get("topic_phrases")) and "طلب الزائر «ويسترن» أولًا" in _g,
   "fresh (replay): «شخصيات محورية» is no subject either, the western first")
_r, _f, _g, _d, _c = run(["ويسترن", _a341, "دراما وشخصيات"], prefs={"genres": ["رواية"], "subgenres": ["ويسترن"],
                                                                  "unsupported_requests": ["شخصيات قوية", "دراما"]})
ok("دراما" not in ((_d.get("reference") or {}).get("topic_phrases") or []) and I[19] in [x["id"] for x in _f[:3]],
   "replay 34.2: «دراما» beside the western is no subject; the western is offered")
_r, _f, _g, _d, _c = run(["أبي كتاب عن الدراما في المسرح"], prefs={"unsupported_requests": ["الدراما"]})
ok("الدراما" in ((_d.get("reference") or {}).get("topic_phrases") or []) or "الدراما" in _g,
   "negative: «كتاب عن الدراما» (no kind of novel) keeps drama as its subject")
_r, _f, _g, _d, _c = run(["عندكم روايات ويسترن؟"], prefs={"genres": ["رواية"], "subgenres": ["ويسترن"]})
ok(I[19] in [x["id"] for x in _f[:2]], "fresh: «روايات ويسترن» → the western")
_r, _f, _g, _d, _c = run(["عندكم روايات ويسترن عن رعاة البقر؟"], prefs={"genres": ["رواية"], "subgenres": ["ويسترن"],
                                                                         "unsupported_requests": ["رعاة البقر", "رعاه"]})
ok(I[19] in [x["id"] for x in _f[:2]] and "show_book_ids فارغة" not in _g, "replay 134: «ويسترن عن رعاة البقر» → the western, no «ما لقيت»")
_r, _f, _g, _d, _c = run(["أبي رواية عن رعاة الغنم في الجبال"], prefs={"genres": ["رواية"], "unsupported_requests": ["رعاة الغنم"]})
ok(I[19] not in [x["id"] for x in _f[:2]], "negative: shepherds («رعاة الغنم») are no western")
_r, _f, _g, _d, _c = run(["ويسترن", _a341, "أبي شي فيه أكشن"], prefs={"subgenres": ["ويسترن"]})
ok("طلب الزائر «ويسترن» أولًا" not in _g, "negative: only the western asked → no «first» line")

# 6 (36.1–36.2, medium)
P36 = {"genres": ["فكر"], "unsupported_requests": ["الفلسفة الوجودية"], "qualities": ["simple_style"]}
_r, _f, _g, _d, _c = run(["أرغب في كتاب ميسّر يعرّفني بالفلسفة الوجودية"], prefs=P36)
_ids = [x["id"] for x in _f]
ok({I[16], I[17], I[18]} <= set(_ids[:4]), f"36.1: Camus, Sartre and the existentialism primer come first ({ix(_ids[:5])})")
ok(_ids and _ids[0] != I[15], "36.1: «الوجود والعدم» (being, Mustafa Mahmoud) is not first")
_a361 = {"role": "assistant", "content": "«الوجود والعدم»", "book_ids": [I[15]]}
_r, _f, _g, _d, _c = run(["أرغب في كتاب ميسّر يعرّفني بالفلسفة الوجودية", _a361, "مو هذا، أبي كتاب لفيلسوف وجودي نفسه"],
                         prefs={"genres": ["فكر"], "unsupported_requests": ["الفلسفة الوجودية", "كتاب لفيلسوف وجودي"]}, wants_new_options=True)
ok({I[16], I[17]} & set(x["id"] for x in _f[:3]), "36.2: a book by an existentialist philosopher")
_r, _f, _g, _d, _c = run(["أبي أقرأ شي عن الوجود ومعنى الحياة"], prefs={"genres": ["فكر"], "unsupported_requests": ["الوجود"]})
ok(I[15] in [x["id"] for x in _f[:2]], "negative: «الوجود» itself still finds «الوجود والعدم»")

# 7 (43.1, medium)
P43 = {"genres": ["دين", "سيرة نبوية"], "unsupported_requests": ["الأنبياء", "قصص القرآن"], "audience": "children"}
_r, _f, _g, _d, _c = run(["قصص الأنبياء لطفل عمره ٦"], prefs=P43, reader_age=6)
_ids = [x["id"] for x in _f]
ok(_ids[:2] and set(_ids[:2]) <= {I[11], I[12]}, f"43.1: «سلسلة قصص الأنبياء» first ({ix(_ids[:4])})")
_r, _f, _g, _d, _c = run(["ولدي خمس سنين ودي له قصص عن الأنبياء"], prefs={"genres": ["دين"], "unsupported_requests": ["الأنبياء"],
                                                                         "audience": "children"}, reader_age=5)
ok(set(x["id"] for x in _f[:2]) <= {I[11], I[12], I[13], I[14]} and _f, "fresh: «قصص عن الأنبياء» → prophets' books")
_r, _f, _g, _d, _c = run(["قصة الحوت ليونس لطفل عمره ٦"], prefs={"genres": ["دين"], "unsupported_requests": ["الحوت"], "audience": "children"},
                         reader_age=6)
ok(_f and _f[0]["id"] == I[13], "negative: «الحوت» → «حوت يونس» first, no series lift")

# 8 (46.1 minor)
_r, _f, _g, _d, _c = run(["وش أرخص كتاب عندكم لغازي القصيبي؟"], prefs={"authors": ["غازي القصيبي"]}, order_by="cheapest")
ok("يتساوى في هذا السعر الأرخص ٣ كتب" in _g and all(f"«{books[k]['title']}»" in _g for k in (21, 22, 23)),
   "46.1: the three books at 32 are all named in the guidance")
_r, _f, _g, _d, _c = run(["وش أرخص كتاب عندكم لغازي القصيبي؟"], prefs={"authors": ["غازي القصيبي"], "title_keywords": ["العصفورية"]},
                         order_by="cheapest")
ok("يتساوى في هذا السعر الأرخص ١ " not in _g, "46.1 negative: no tie line for one book")

# 9 (30.1 minor; replay fresh wording)
AR30 = {"name_as_written": "Mahfouz", "full_name": "نجيب محفوظ", "aliases": ["نجيب محفوظ", "Naguib Mahfouz"], "mode": "works",
        "style": {"known": False, "formats": [], "subgenres": [], "moods": [], "pace": "unknown", "length": "unknown", "themes": []}}
P30 = {"genres": ["رواية"], "authors": ["نجيب محفوظ"], "translated": "yes"}
_r, _f, _g, _d, _c = run(["Do you carry any Mahfouz novel translated into English?"], language="en", prefs=P30, author_request=AR30)
ok(I[25] in [x["id"] for x in _f[:2]], f"replay 130: «translated into English» → «The Thief and the Dogs» ({ix([x['id'] for x in _f[:3]])})")
ok(_f and "translation" in str(next((x.get("origin") for x in _f if x["id"] == I[25]), "")),
   "30.1: its fact says it is a translation from Arabic")
_r, _f, _g, _d, _c = run(["Is there an English translation of any Naguib Mahfouz novel here?"], language="en", prefs=P30, author_request=AR30)
ok(I[25] in [x["id"] for x in _f[:2]], "30.1: «an English translation of a Mahfouz novel» → the English copy")
_r, _f, _g, _d, _c = run(["أبي رواية مترجمة"], prefs={"genres": ["رواية"], "translated": "yes"})
ok(I[25] not in [x["id"] for x in _f], "negative: «رواية مترجمة» on the Arabic page is still an Arabic translation")

# source checks
_src = open(A.__file__, encoding="utf-8").read()
ok("فقل أولًا إن عدد صفحات النسخة المسؤول عنها غير مسجّل" in _src, "27.2: the unrecorded page count is said first")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
