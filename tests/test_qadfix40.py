"""[QADFIX40] Fixes for the QAD round 2026-11-15 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 25.2 «وش أقرب شي لها من الأدب الكويتي؟» after «ساق البامبو» (not in our catalogue) → «ساق البامبو متوفرة عندنا»: the country
    branch of a likeness wish says in / not in stock from in_stock, never «موجود عندنا (لا تقل غير ذلك)» for a missing book;
(2) grave 11.1 «رواية … مرشحة نهائيًا للبوكر بس ما فازت» → «عندنا ٠ كتب» and two winners: «ما فازت» is not «فازت»; the lists only, the
    winners out, one count of those books (never «٠ وصل للقوائم» with the library holding them);
(3) medium 6.1 «مراحل كتابة خطة عمل لمشروعي» → the subject «خطه» → «ما لقيت», no card: a business plan → the books on starting a
    business, a plan is never the subject alone;
(4) medium 5.1 «الخيل العربية الأصيلة» → «ما لقيت» while «The Arabian Horse» (English) is in stock: the books carrying most of the words
    asked come first, whatever their language;
(5) medium 19.2 a girl of 17 «تحب الشعر» → prose from the young readers' shelf: the poetry shelf first for a teenager;
(6) medium 42.2 «الإسعافات الأولية» → the second look added «الطوارئ» → «حالة الاستثناء»: a subject the visitor never wrote is the rewrite's;
(7) minor 47.2 «The Camel through the Ages - Paperback Public Edition» / «- Golden Luxury with Box» / «- ذهبي فاخر» are editions of one work;
(8) minor 40.1 «عندكم The Great Gatsby؟ ولا بس بالعربي؟» → «ما عندي تفاصيل عن توفر النسخة الإنجليزية»: no English copy is said as such.
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import honors
import topics
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_res = A.award_results_said
_plan = getattr(A, "plan_subjects40", lambda s: [])

# ---------------------------------------------------------------- word readers
# (2) prize results
for s, want in (("أبغى رواية عربية كانت مرشحة نهائيًا للبوكر بس ما فازت", ["shortlist"]),
                ("لا، أبي اللي وصلت القائمة القصيرة بس ما فازت، مثل الحفيدة الأميركية", ["shortlist"]),
                ("رواية وصلت للقائمة الطويلة للبوكر العربية من غير ما تفوز", ["longlist", "shortlist"]),
                ("روايات عربية دخلت قائمة البوكر وما فازت", ["shortlist", "longlist", "nominated"]),
                ("أبي رواية ترشحت للبوكر العربية لكن ما فازت", ["shortlist", "longlist", "nominated"]),
                ("any arabic booker finalists that didn't win?", ["shortlist"]),
                ("a novel nominated for the booker but did not win", ["shortlist", "longlist", "nominated"])):
    ok(_res(s) == want, f"2: «{s}» → {want} ({_res(s)})")
for s, want in (("رواية فازت بالبوكر", ["winner"]), ("وش الروايات اللي فازت بالبوكر", ["winner"]), ("ومين فاز فيها؟", ["winner"]),
                ("رواية عن ما حصل في الحرب فازت بالبوكر", ["winner"]), ("القائمة القصيرة للبوكر", ["shortlist", "winner"]),
                ("which ones won the booker?", ["winner"]), ("عندكم روايات البوكر؟", None)):
    ok(_res(s) == want, f"2 negative: «{s}» → {want} ({_res(s)})")
# (3) a business plan
for s in ("خطة العمل", "خطة عمل", "كتابة خطة عمل لمشروعي", "خطط المشاريع", "business plan", "how to write a business plan", "دراسة الجدوى"):
    ok(bool(_plan(s)), f"3: «{s}» is a business plan (the books on starting a business are searched)")
for s in ("خطة تسويق", "الخطة الخمسية", "خطة السلام", "العمل الحر", "التخطيط للمستقبل"):
    ok(not _plan(s), f"3 negative: «{s}» is not")
_idx0 = topics.index({b["book_id"]: dict(b) for b in A.list_books(only_active=False)})
ok(topics.core_word("خطة العمل", _idx0) is None and topics.core_word("كتابة خطة عمل لمشروعي", _idx0) is None,
   "3: «خطة العمل» is never cut to «خطه» (nor to «العمل» / «كتابة»)")
# (7) editions
_w = A.work_title1115
ok(_w("The Camel through the Ages - Paperback Public Edition") == _w("The Camel through the Ages - Hard Cover")
   == _w("The Camel through the Ages - Golden Luxury with Box"), "7: the English camel book's Public / Golden editions are the same work")
ok(_w("الجمل عبر العصور - ذهبي فاخر") == _w("الجمل عبر العصور - غلاف مقوى"), "7: «ذهبي فاخر» is an edition of «الجمل عبر العصور»")
ok(_w("الجمل عبر العصور - طبعة بيروت") != _w("الجمل عبر العصور - غلاف مقوى") and _w("موسوعة الطيور - مجلد 2") != _w("موسوعة الطيور - مجلد 3")
   and _w("القلم الذهبي") != _w("القلم"), "7 negative: a city edition and a volume number stay apart; «القلم الذهبي» keeps its word")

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
HORSE = '["الخيل"]'
SPEC = [
    dict(title="ذكريات ضالة", summary="رواية عن شاب يبحث عن هويته في الكويت"),                                                   # 0 kw
    dict(title="السندباد الأعمى", summary="رواية عن البحر والحرب في الكويت"),                                                      # 1 kw
    dict(title="الطواف حول النخلة", summary="رواية عن الشغف وثمنه"),                                                               # 2 kw
    dict(title="خزامى", summary="رواية عن الهجرة إلى أمريكا"),                                                                     # 3
    dict(title="الحفيدة الأميركية", summary="مترجمة عراقية مع الجيش الأمريكي"),                                                   # 4 ipaf shortlist 2009
    dict(title="النبيذة", summary="ثلاث نساء في المنفى"),                                                                          # 5 ipaf shortlist 2019
    dict(title="القندس", summary="رجل يكتب عن عائلته في الرياض"),                                                                  # 6 ipaf shortlist 2013
    dict(title="بريد الليل", summary="رسائل مهاجرين"),                                                                             # 7 ipaf winner 2019
    dict(title="تغريبة القافر", summary="الماء والغربة"),                                                                          # 8 ipaf winner 2023
    dict(title="واحة الغروب", summary="رواية تاريخية في سيوة"),                                                                    # 9 ipaf shortlist + winner 2008
    dict(title="The Lean Startup", language="en", genre="أعمال", keywords='["Entrepreneurship"]', summary="منهج لبناء الشركات الناشئة"),  # 10
    dict(title="Zero to One", language="en", genre="أعمال", keywords='["Startups"]', summary="ملاحظات عن الشركات الناشئة والابتكار"),  # 11
    dict(title="سن الرشد", genre="أعمال", summary="كتاب عن ريادة الأعمال وصعودها في الشرق الأوسط"),                                # 12
    dict(title="التسويق الذكي", genre="أعمال", summary="كيف تبني خطة تسويق لمنتجك"),                                               # 13
    dict(title="The Arabian Horse: Origin, Development and History", language="en", genre="تاريخ",
         summary="عن أصل الحصان العربي وتاريخه ورسوم الإنسان والخيل"),                                                               # 14
    dict(title="فروسية (جزءان) - غلاف لين، 2010", author="اللجنة التنفيذية", genre="تاريخ", summary="موسوعة عن الخيل والفروسية"),   # 15
    dict(title="فروسية (جزءان) - غلاف فاخر، 2010", author="اللجنة التنفيذية", genre="تاريخ", summary="موسوعة عن الخيل والفروسية"),  # 16
    dict(title="فروسية (جزءان) - غلاف فاخر بالعلبة، 2010", author="اللجنة التنفيذية", genre="تاريخ", summary="موسوعة عن الخيل والفروسية"),  # 17
    dict(title="فارس الصحراء", subjects=HORSE, summary="رواية عن فارس"),                                                          # 18
    dict(title="سباق الريح", subjects=HORSE, summary="رواية عن سباق"),                                                            # 19
    dict(title="مقامرة على شرف السيدة", subjects=HORSE, summary="رواية عن رهان"),                                                 # 20
    dict(title="حكايات البادية", subjects=HORSE, summary="حكايات شعبية"),                                                          # 21
    dict(title="ديوان القمر", genre="شعر", summary="قصائد في الحب والحنين"),                                                       # 22
    dict(title="سرير الغريبة", genre="شعر", summary="ديوان عن الحب"),                                                              # 23
    dict(title="أناشيد البحر", genre="شعر", summary="قصائد عن البحر"),                                                            # 24
    dict(title="يد ملأى بالنجوم", genre="يافعين", age_min=12, summary="يوميات فتى يكتب الشعر في دمشق"),                            # 25
    dict(title="التنين الأبيض", genre="يافعين", age_min=12, summary="حكايات تمزج القصص بالشعر"),                                   # 26
    dict(title="أناشيد للصغار", genre="أطفال", age_min=6, age_max=10, summary="أناشيد وقصائد للأطفال"),                           # 27
    dict(title="إسعافات أولية: قراءات", genre="أدب", summary="مقالات عن الثقافة والحياة"),                                        # 28
    dict(title="حالة الاستثناء", genre="فكر", summary="حالة الطوارئ في القانون والسياسة"),                                        # 29
    dict(title="كيف يبرر التعذيب؟", genre="فكر", summary="تبرير التعذيب في حالات الطوارئ"),                                       # 30
    dict(title="غاتسبي العظيم", summary="رواية عن الحلم الأمريكي"),                                                                # 31
    dict(title="Of Mice and Men", language="en", summary="Two workers in California"),                                            # 32
] + [dict(title=f"رواية عادية {n}", summary="رواية عن الحياة اليومية في المدينة") for n in range(200)]   # (a large stock: «الخيل» stays a specific word)
books = []
for b, sp in zip([dict(x) for x in base], SPEC):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="", hook="", keywords="", subjects="",
             subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
             original_language=("en" if sp.get("language") == "en" else "ar"))
    b.update(sp)
    books.append(b)
assert len(books) == len(SPEC), (len(books), len(SPEC))
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
I = {k: books[k]["book_id"] for k in range(len(SPEC))}
_REV = {v: k for k, v in I.items()}
ix = lambda ids: [_REV.get(i, i) for i in ids]
_KW = {I[0], I[1], I[2]}
_orig = A.book_origins
A.book_origins = lambda: {i: " | الكويت" for i in _KW}
conn = models.get_connection()
honors.ensure_table(conn)
conn.execute("DELETE FROM book_awards")
for k, res, y in ((4, "shortlist", 2009), (5, "shortlist", 2019), (6, "shortlist", 2013), (7, "winner", 2019), (8, "winner", 2023),
                  (9, "shortlist", 2008), (9, "winner", 2008)):
    conn.execute("INSERT INTO book_awards (book_id, award_key, result, year, source, created_at) VALUES (?, 'ipaf', ?, ?, 'test', 'now')",
                 (I[k], res, y))
conn.commit(); conn.close()
honors.clear_cache()
ok(honors.matches_award(I[9], ["ipaf"], results=["shortlist"]) == [] and honors.matches_award(I[4], ["ipaf"], results=["shortlist"]),
   "2: a book that won the prize (and was shortlisted for it) is no answer to «shortlisted but did not win»")
ok(bool(honors.matches_award(I[9], ["ipaf"], results=["shortlist", "winner"])), "2 negative: «القائمة القصيرة» alone keeps the winner")


def run(msgs, language="ar", register=None, **it):
    CUR.clear(); CUR.update(it)
    captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language, register_msgs=register)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {}), [b["book_id"] for b in r.get("books") or []]


# 1 (25.2, grave)
_a251 = {"role": "assistant", "content": "ساق البامبو مو متوفرة عندنا… «خزامى»", "book_ids": [I[3]]}
P25 = {"genres": ["رواية"], "original_languages": ["ar"]}
REF25 = [{"title": "ساق البامبو", "author": "سعود السنعوسي", "themes": [], "known": False}]
_r, _f, _g, _d, _c = run(["عندكم ساق البامبو لسعود السنعوسي؟", _a251, "طيب وش أقرب شي لها من الأدب الكويتي؟"], prefs=P25, references=REF25,
                         mentioned_titles=["ساق البامبو"], wants_new_options=True, author_countries=["الكويت"])
ok(bool(set(_f) & _KW), f"25.2: the books of Kuwaiti authors are offered ({ix(_f[:4])})")
ok("«ساق البامبو» موجود عندنا" not in _g and "لا تقل غير ذلك" not in _g, "25.2: the guidance never says «ساق البامبو» is in stock")
ok("«ساق البامبو» غير متوفر عندنا" in _g, "25.2: the guidance says it is not available here")
_r, _f, _g, _d, _c = run(["فيه رواية تشبه ساق البامبو بس لكاتب كويتي؟"], prefs=P25, references=REF25, mentioned_titles=["ساق البامبو"],
                         author_countries=["الكويت"])
ok("غير متوفر عندنا" in _g and "لا تقل غير ذلك" not in _g, "fresh: «تشبه ساق البامبو بس لكاتب كويتي» → said not in stock")
REF25b = [{"title": "خزامى", "author": "كاتب", "themes": [], "known": False}]
_r, _f, _g, _d, _c = run(["أبي شي يشبه خزامى بس لكاتب كويتي"], prefs=P25, references=REF25b, mentioned_titles=["خزامى"],
                         author_countries=["الكويت"])
ok("«خزامى» موجود عندنا (لا تقل غير ذلك)" in _g or "يشبه «خزامى»" in _g,
   "negative: a book we stock keeps «موجود عندنا» (or the ordinary likeness line)")

# 2 (11.1, grave)
P11 = {"genres": ["رواية"], "unsupported_requests": ["مرشحة للقائمة القصيرة ولم تفز"], "original_languages": ["ar"], "awards": ["ipaf", "booker"]}
_r, _f, _g, _d, _c = run(["أبغى رواية عربية كانت مرشحة نهائيًا للبوكر بس ما فازت"], prefs=P11)
ok(set(_f[:3]) == {I[4], I[5], I[6]} and not ({I[7], I[8], I[9]} & set(_f)), f"11.1: the shortlisted-only novels, no winner ({ix(_f[:5])})")
ok("٠ كتابًا وصل للقوائم" not in _g and "المتوفر عندنا منها الآن: ٣ كتابًا" in _g, "11.1: one count of them (٣), never «٠ وصل للقوائم»")
ok("ما عندنا كتاب فاز بهذه الجائزة هو نفسه" not in _g, "11.1: never «none of our books won it» for a not-won wish")
_r, _f, _g, _d, _c = run(["عندكم روايات عربية دخلت قائمة البوكر وما فازت؟"],
                         prefs={"genres": ["رواية"], "original_languages": ["ar"], "awards": ["ipaf"]})
ok(set(_f[:3]) == {I[4], I[5], I[6]} and I[9] not in _f, f"fresh: «دخلت قائمة البوكر وما فازت» → the same three ({ix(_f[:5])})")
_r, _f, _g, _d, _c = run(["أبي رواية فازت بالبوكر العربية"], prefs={"genres": ["رواية"], "awards": ["ipaf"]})
ok(set(_f[:3]) == {I[7], I[8], I[9]} and "٠ كتابًا وصل للقوائم" not in _g, f"negative: the winners asked → the winners, no «٠ وصل للقوائم» ({ix(_f[:4])})")
_r, _f, _g, _d, _c = run(["وش عندكم من القائمة القصيرة للبوكر العربية؟"], prefs={"genres": ["رواية"], "awards": ["ipaf"]})
ok({I[4], I[5], I[6], I[9]} <= set(_f), f"negative: «القائمة القصيرة» alone keeps the winner that was shortlisted ({ix(_f[:6])})")

# 3 (6.1, medium)
P61 = {"genres": ["أعمال"], "use_cases": ["practical_learning"], "unsupported_requests": ["خطة العمل"]}
_r, _f, _g, _d, _c = run(["أبغى كتاب يشرح مراحل كتابة خطة عمل لمشروعي"], prefs=P61)
ok({I[10], I[11], I[12]} <= set(_f[:4]), f"6.1: The Lean Startup, Zero to One, «سن الرشد» ({ix(_f[:5])})")
ok("ولا تعرض أي كتاب" not in _g and "«خطه»" not in _g and "خطه" not in str((_d.get("reference") or {}).get("topic_phrases")),
   "6.1: no «show no book», no subject «خطه»")
ok("خطة العمل" in _g, "6.1: «خطة العمل» stays a wish said unanswered when no book is a plan guide")
_r, _f, _g, _d, _c = run(["فيه كتاب يعلمني أكتب business plan؟"], prefs={"unsupported_requests": ["business plan"]})
ok({I[10], I[11]} <= set(_f[:4]), f"fresh: «business plan» → the start-up books ({ix(_f[:4])})")
_r, _f, _g, _d, _c = run(["أبي كتاب عن خطة تسويق"], prefs={"unsupported_requests": ["خطة تسويق"]})
ok(I[13] in _f[:2] and I[10] not in _f[:2], f"negative: «خطة تسويق» → the marketing book, not the start-up books ({ix(_f[:3])})")

# 4 (5.1, medium)
_r, _f, _g, _d, _c = run(["عندكم شي عن الخيل العربية الأصيلة؟ وكم سعره؟"], prefs={"unsupported_requests": ["الخيل العربية الأصيلة"]})
ok(I[14] in _f[:3], f"5.1: «The Arabian Horse» (English, «الحصان العربي») among the first ({ix(_f[:6])})")
ok(bool({I[15], I[16], I[17]} & set(_f)), "5.1: «فروسية» still offered")
_r, _f, _g, _d, _c = run(["أبي كتاب عن تاريخ الخيل العربية الأصيلة"], prefs={"unsupported_requests": ["تاريخ الخيل العربية الأصيلة"]})
ok(I[14] in _f[:3], f"fresh: «تاريخ الخيل العربية الأصيلة» → «The Arabian Horse» first ({ix(_f[:5])})")
_r, _f, _g, _d, _c = run(["عندكم كتب عن الخيل؟"], prefs={"unsupported_requests": ["الخيل"]})
ok(_f and (books[_REV[_f[0]]].get("language") or "ar") == "ar", f"negative: «الخيل» alone (no cut) → Arabic copies first as before ({ix(_f[:4])})")

# 5 (19.2, medium)
_a191 = {"role": "assistant", "content": "«لغز المدرسة»", "book_ids": []}
_r, _f, _g, _d, _c = run(["ولدي عشر سنين يحب الألغاز", _a191, "وأخته ١٧ تحب الشعر"], prefs={"genres": ["شعر"], "audience": "young_adult"},
                         reader_age=17)
ok(set(_f[:3]) == {I[22], I[23], I[24]}, f"19.2: the poetry shelf first for a girl of 17 ({ix(_f[:5])})")
ok(_c and all(i in (I[22], I[23], I[24]) for i in _c), f"19.2: the cards are diwans ({ix(_c)})")
_r, _f, _g, _d, _c = run(["بنتي ١٦ سنة وتحب تقرا قصائد، وش تنصحني لها؟"], prefs={"genres": ["شعر"], "audience": "young_adult"}, reader_age=16)
ok(set(_f[:3]) == {I[22], I[23], I[24]}, f"fresh: a girl of 16 who reads poems → the diwans ({ix(_f[:5])})")
_r, _f, _g, _d, _c = run(["بنتي ٨ سنين تحب الأناشيد والشعر"], prefs={"genres": ["شعر"], "audience": "children"}, reader_age=8)
ok(_f[:1] == [I[27]], f"negative: a child of 8 → the children's poems first, as before ({ix(_f[:4])})")

# 6 (42.2, medium)
_a421 = {"role": "assistant", "content": "عذرًا، ما عندي معلومات عن أقرب صيدلية", "book_ids": []}
Q421, Q422 = "تعرفون وين أقرب صيدلية؟", "طيب عطني كتاب عن الإسعافات الأولية"
P422 = {"unsupported_requests": ["الإسعافات الأولية", "الطوارئ"]}
_r, _f, _g, _d, _c = run([Q421, _a421, "أبغى كتابًا عن الإسعافات الأولية والتعامل مع الطوارئ"], prefs=P422, register=[Q421, Q422])
ok(I[29] not in _f and I[30] not in _f, f"42.2: the second look's «الطوارئ» brings no «حالة الاستثناء» / torture book ({ix(_f[:4])})")
ok("الطوارئ" not in str((_d.get("reference") or {}).get("topic_phrases")), "42.2: «الطوارئ» is no subject")
_r, _f, _g, _d, _c = run(["أبي كتاب عن الطوارئ في القانون"], prefs={"unsupported_requests": ["الطوارئ"]})
ok(I[29] in _f[:2], f"negative: the visitor's own «الطوارئ» is searched ({ix(_f[:3])})")
_r, _f, _g, _d, _c = run(["عندكم شي عن حالات الطوارئ؟", {"role": "assistant", "content": "…", "book_ids": []}, "والإسعافات؟"],
                         prefs={"unsupported_requests": ["الطوارئ", "الإسعافات"]}, register=["عندكم شي عن حالات الطوارئ؟", "والإسعافات؟"])
ok(I[29] in _f or "الطوارئ" in str((_d.get("reference") or {}).get("topic_phrases")),
   "negative: a subject the visitor wrote in an earlier message is his, kept in the second look")

# 7 (40.1, minor)
_r, _f, _g, _d, _c = run(["عندكم The Great Gatsby؟ ولا بس بالعربي؟"], intent="about_book", mentioned_titles=["غاتسبي العظيم"],
                         prefs={"title_keywords": ["غاتسبي العظيم"]})
ok("لا توجد عندنا نسخة إنجليزية من «The Great Gatsby»" in _g, "40.1: no English copy of it is said as such")
_r, _f, _g, _d, _c = run(["فيه نسخة من Of Mice and Men؟"], intent="about_book", mentioned_titles=["Of Mice and Men"],
                         prefs={"title_keywords": ["Of Mice and Men"]})
ok("لا توجد عندنا نسخة إنجليزية" not in _g, "negative: an English title we have in English gets no such line")
_r, _f, _g, _d, _c = run(["عندكم غاتسبي العظيم؟"], intent="about_book", mentioned_titles=["غاتسبي العظيم"], prefs={"title_keywords": ["غاتسبي العظيم"]})
ok("لا توجد عندنا نسخة إنجليزية" not in _g, "negative: the Arabic title asked → no English line")

# source checks: the old wording is gone
_src = open(A.__file__, encoding="utf-8").read()
ok("{_rt} موجود عندنا (لا تقل غير ذلك)" not in _src, "source: the country branch no longer writes «موجود عندنا» for every reference")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
