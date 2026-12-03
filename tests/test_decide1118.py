"""[DECIDE1118] Ibrahim's «نعم» on the waiting decisions (2026-11-18 15:1x), the three items that are code:
(a) QADFIX40 (b): a likeness wish with an author's country («رواية لكاتب كويتي قريبة منها») → the country's authors first, the books like
    it by authors from elsewhere after them, said as such;
(b) QADFIX41 (c): a child asks for a subject and the book on that very subject has a youngest recorded age one year above his → it
    comes first and its age is said (a boy of 5 who loves trains → «جيم الزر وسائق القطار», 6+);
(c) QADFIX42 (c): a short list of eras named by their rulers → their places (المرابطون / الموحدون → الأندلس والمغرب، المماليك → مصر
    والشام، العباسيون → بغداد / العراق، الأمويون → دمشق / الشام والأندلس، الفاطميون → مصر، العثمانيون → الدولة العثمانية / تركيا).
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import honors
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_ep = getattr(A, "era_places1118", lambda p: [])

# ---------------------------------------------------------------- (c) word readers
ok(_ep("عصر المرابطين") == ["الأندلس", "المغرب"] and _ep("المرابطون") == ["الأندلس", "المغرب"] and _ep("دولة الموحدين") == ["الأندلس", "المغرب"],
   "(c): المرابطون / الموحدون → الأندلس والمغرب")
ok(_ep("المماليك") == ["مصر", "الشام"] and _ep("العصر المملوكي") == ["مصر", "الشام"], "(c): المماليك → مصر والشام")
ok(_ep("الخلافة العباسية") == ["بغداد", "العراق"] and _ep("العباسيين") == ["بغداد", "العراق"] and _ep("بني العباس") == ["بغداد", "العراق"],
   "(c): العباسيون → بغداد / العراق")
ok(_ep("بني أمية") == ["دمشق", "الشام", "الأندلس"] and _ep("الدولة الأموية") == ["دمشق", "الشام", "الأندلس"], "(c): الأمويون → دمشق / الشام والأندلس")
ok(_ep("الدولة الفاطمية") == ["مصر"] and _ep("الفاطميين") == ["مصر"], "(c): الفاطميون → مصر")
ok(_ep("العثمانيين") == ["الدولة العثمانية", "تركيا"] and _ep("الدولة العثمانية") == ["تركيا"],
   "(c): العثمانيون → الدولة العثمانية / تركيا (a place named already is not added again)")
ok(_ep("the Abbasid caliphate") == ["بغداد", "العراق"] and _ep("Mamluks") == ["مصر", "الشام"], "fresh (c): English names")
ok(_ep("المماليك في مصر") == ["الشام"], "fresh (c): «المماليك في مصر» adds only the other place")
ok(_ep("المسجد الأموي") == [] and _ep("العباسي") == [] and _ep("الموحدين الدروز") == [] and _ep("الطوائف الدينية") == []
   and _ep("الاقتصاد العالمي") == [], "(c) negative: «المسجد الأموي», a bare «العباسي», «الموحدين الدروز», other subjects → no place")
ok(A.era_place42("ملوك الطوائف") == "الأندلس" and A.era_place42("الطوائف الدينية") is None, "(c): QADFIX42's «ملوك الطوائف» still → الأندلس")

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
SPEC = [
    dict(title="السندباد الأعمى", author="بثينة العيسى", summary="البحر والحرب والذاكرة"),                                                # 0 Kuwait
    dict(title="حارس سطح العالم", author="بثينة العيسى", summary="عالم يحظر الخيال"),                                                     # 1 Kuwait
    dict(title="خزامى", author="سنان أنطون", subjects='["الهوية", "الغربة"]', keywords='["هوية", "غربة", "هجرة"]',
         summary="مهاجرون عرب في أمريكا بين الهوية والغربة"),                                                                              # 2 Iraq
    dict(title="جيم الزر وسائق القطار", author="ميشائيل إنده", genre="أطفال", age_min=6, subjects='["قاطرة", "القطارات"]',
         keywords='["قطار", "مغامرة"]', summary="صبي وسائق قطار وقاطرتهما في مغامرة"),                                                     # 3 trains, 6+
    dict(title="سلسلة طي اللوحات - المدينة", genre="أطفال", age_min=3, summary="يستكشف الطفل المدينة وشوارعها"),                         # 4
    dict(title="سلسلة الكون: الفضاء", genre="أطفال", age_min=3, summary="الكواكب والنجوم"),                                                # 5
    dict(title="دراسات عن المماليك في مصر", genre="تاريخ", summary="تاريخ المماليك في مصر"),                                                # 6
    dict(title="مختصر تاريخ الأندلس", genre="تاريخ", subjects='["الأندلس"]', summary="تاريخ الأندلس من الفتح إلى السقوط"),               # 7
    dict(title="تاريخ المغرب الأقصى", genre="تاريخ", subjects='["المغرب"]', summary="تاريخ المغرب"),                                       # 8
    dict(title="أيام بغداد", genre="تاريخ", subjects='["بغداد"]', summary="وصف بغداد وتاريخها"),                                           # 9
    dict(title="قطار الأطفال الصغير", genre="أطفال", age_min=7, age_max=9, subjects='["القطارات"]', summary="قطار يجوب المدن"),         # 10 trains, 7+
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
A.book_origins = lambda: {I[0]: " | الكويت", I[1]: " | الكويت", I[2]: " | العراق"}


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


# (a) QADFIX40 (b): the country's authors first, the similar books by others after
REF = [{"title": "ساق البامبو", "author": "سعود السنعوسي", "themes": ["الهوية", "الغربة"], "known": True, "relation": "similar"}]
PA = {"genres": ["رواية"], "unsupported_requests": ["الهوية", "الغربة"]}
_aa = {"role": "assistant", "content": "«ساق البامبو» نفسها مو متوفرة عندنا.", "book_ids": []}
_r, _f, _g, _d = run(["فيه عندكم رواية ساق البامبو؟", _aa, "طيب أبي رواية لكاتب كويتي قريبة منها"], prefs=PA, references=REF,
                     mentioned_titles=["ساق البامبو"], wants_new_options=True)
_kw = [i for i in _f if i in (I[0], I[1])]
ok(_kw and I[2] in _f and _f.index(I[2]) > max(_f.index(i) for i in _kw), f"(a) 25.2: Kuwaiti authors' books first, «خزامى» after ({ix(_f[:5])})")
ok("اعرض كتب الكتّاب من هناك أولًا" in _g and "«خزامى»" in _g and (_d.get("country_first1118") or {}).get("others") == [I[2]],
   "(a): the guidance says the country first, the similar one by another country's author after, said so")
_r, _f, _g, _d = run(["أبي شي يشبه ساق البامبو بس لكاتب كويتي"], prefs=PA, references=REF, mentioned_titles=["ساق البامبو"])
ok(I[2] in _f and any(i in _f for i in (I[0], I[1])) and _d.get("country_first1118"), f"fresh (a): «يشبه … بس لكاتب كويتي» → the same ({ix(_f[:5])})")
_r, _f, _g, _d = run(["أبي رواية تشبه ساق البامبو"], prefs=PA, references=REF, mentioned_titles=["ساق البامبو"])
ok(not _d.get("country_first1118") and "اعرض كتب الكتّاب من هناك أولًا" not in _g, "(a) negative: no country asked → no country-first line")

# (b) QADFIX41 (c): one year above the child's age, on the very subject
_ab = {"role": "assistant", "content": "أرشّح «جيم الزر وسائق القطار»", "book_ids": [I[3], I[4]]}
PB = {"audience": "children", "unsupported_requests": ["القطارات"]}
_r, _f, _g, _d = run(["حفيدي يموت في القطارات، وش عندكم له؟", _ab, "هو توه مكمل خمس سنين"], prefs=PB, reader_age=5)
ok(_f and _f[0] == I[3] and _d.get("age_up1118") == [I[3], 6, 5], f"(b) 14.2: «جيم الزر وسائق القطار» (6+) first for a boy of 5 ({ix(_f[:4])})")
ok("عمره المسجّل من ٦ سنوات" in _g and "اعرضه أولًا" in _g, "(b): its recorded age is said, first")
_r, _f, _g, _d = run(["ولدي عمره ٥ سنين ويحب القطار، عندكم له كتاب؟"], prefs=dict(PB, unsupported_requests=["القطار"]), reader_age=5)
ok(_f and _f[0] == I[3], f"fresh (b): «ولدي ٥ ويحب القطار» → the same ({ix(_f[:4])})")
_r, _f, _g, _d = run(["ولدي عمره ٧ ويحب القطارات"], prefs=PB, reader_age=7)
ok(not _d.get("age_up1118") and "أكبر من عمر الطفل" not in _g, "(b) negative: a boy of 7 (a train book covers his age) → no age line")
_r, _f, _g, _d = run(["ولدي عمره ٤ ويحب القطارات"], prefs=PB, reader_age=4)
ok(not _d.get("age_up1118"), f"(b) negative: a boy of 4 (6+ is two years above) → not lifted ({ix(_f[:4])})")

# (c) QADFIX42 (c): the era's places searched beside it
_r, _f, _g, _d = run(["أبي كتاب عن عصر المرابطين"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["عصر المرابطين"]})
ok({I[7], I[8]} <= set(_f[:3]) and "عصر" not in ((_d.get("reference") or {}).get("topic_phrases") or []),
   f"(c): «عصر المرابطين» → al-Andalus and Morocco, never the subject «عصر» ({ix(_f[:4])}, {(_d.get('reference') or {}).get('topic_phrases')})")
_r, _f, _g, _d = run(["عندكم شي عن تاريخ المماليك في مصر؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["المماليك", "مصر"]})
ok(_f and _f[0] == I[6], f"fresh (c): the Mamluk book first ({ix(_f[:4])})")
_r, _f, _g, _d = run(["أبي كتاب عن الخلافة العباسية"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["الخلافة العباسية"]})
ok(I[9] in _f[:2] and "الخلافه" not in ((_d.get("reference") or {}).get("topic_phrases") or []), f"(c): the Abbasids → Baghdad ({ix(_f[:4])})")
_r, _f, _g, _d = run(["أبي كتاب عن المسجد الأموي"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["المسجد الأموي"]})
ok(not _d.get("era_places1118"), "(c) negative: «المسجد الأموي» adds no place")
ok(topics.core_word("عصر المرابطين", topics.index({b["book_id"]: b for b in books})) is None
   and topics.core_word("الخلافة العباسية", topics.index({b["book_id"]: b for b in books})) is None,
   "(c): an era named by its rulers is never cut to «عصر» / «الخلافة»")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
