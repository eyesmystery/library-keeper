"""[QADFIX53] Fixes for the QAD round 2026-11-28 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 14.1–14.2 (the school family's third return: QADFIX51 36.2 → QADFIX52 3.1 → today) — the root on the reader, not the words: a
    reader of school age gets age-fitting books first on every request; a school story is a STORY on the young / children's shelves whose
    record speaks of school (no knowledge book «… ومدارس», no «أحداث ثانوية»); the adult novels are not offered beside those; «بدون محتوى
    كبار» keeps the adult shelves out; «وبدون محتوى للكبار» (the second look's rewrite) names content, never a grown-up reader;
(2) grave 38.1 «مو فلسفة ولا كتب ثقيلة، ابي علم نفس مبسط» (the «ولا» refusal ends at the wish);
(3) grave 31.1–31.2 a Katara winner by a Sudanese or Eritrean author (the nations; prize + country both on the book);
(4) grave 49.2–49.3 «بحدود ٥٠» with no «ريال» after a 20 SAR gift, «بأربعين ريال تقريبا» (the new figure replaces the old; about N =
    nearest under N first);
(5) medium 7.1–7.2 (an outside record's Arabic kinds; kingdoms and dragons are fantasy itself), 25.1 ("Murakammi"), 23.2 (her shortest over
    all her books), 36.1 (a title that is the subject: «الأخلاق»), 8.2 (a love story stays one on «shorter»);
(6) minor 13.3 (Hitler ~ Nazism), 20.2 (about 800 pages: nearest first), 41.2 (no edition over the budget), 29.1 (a title not in our
    records among the author's books is said so).
Every family table is run on the full chat path (_run_chat_once over the synthetic catalog, the interpreter's readings given), with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import authors
import topics
import chat_rules
import honors
from keyword_prefs import normalize
P = F = 0
FAM = {}
def ok(cond, msg, fam=None):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)
    if fam:
        FAM.setdefault(fam, [0, 0])[0 if cond else 1] += 1

_g = lambda mod, name, default: getattr(mod, name, default)
EN = dict(language="en", original_language="en")
SPEC = [
    # 0–10: school life for a reader of school age (14.x)
    dict(title="Wonder", author="R. J. Palacio", genre="أطفال", age_min=8, age_max=12, keywords='["Middle-Grade", "Kindness", "School"]', **EN,
         summary="أوغي يدخل المدرسة لأول مرة في الصف الخامس"),
    dict(title="Anna and the French Kiss", author="Stephanie Perkins", genre="يافعين", age_min=12, keywords='["YA", "Romance", "Boarding-school"]', **EN,
         summary="طالبة في مدرسة داخلية بباريس وصديقاتها"),
    dict(title="One of Us Is Lying", author="Karen M. McManus", genre="يافعين", age_min=14, keywords='["YA", "Mystery", "High-School"]', **EN,
         summary="خمسة طلاب في الحجز المدرسي"),
    dict(title="مدرسة الحمقى", author="ساشا سوكولوف", subgenres='["رواية تجريبية"]', summary="رواية تجريبية يرويها فتى في مدرسة لذوي الاحتياجات الخاصة"),
    dict(title="الحياة المضطربة للفتى تورلس", author="روبرت موزيل", keywords='["مراهقة", "قسوة", "مدرسة"]',
         summary="فتى في مدرسة داخلية عسكرية يكتشف القسوة"),
    dict(title="8 جامعات عربية ومدارس للعلم والترجمة", author="دار الهدهد", genre="أطفال", age_min=12, age_max=17,
         summary="كتاب معرفي لليافعين يعرّف بإسهام الحضارة العربية ويستعرض مراكز العلم والمدارس"),
    dict(title="التنين الأبيض وشخصيات منسية أخرى", author="آدولفو كوردوبا", genre="يافعين", age_min=10,
         summary="قصص لليافعين يستلهم فيها شخصيات وأحداثًا ثانوية من أعمال أدبية أخرى في إطار سحري"),
    dict(title="شلة الفصل السابع", author="كاتبة يافعين", genre="يافعين", age_min=12, age_max=16,
         summary="رواية لليافعين عن صداقة طالبات في المدرسة المتوسطة وأسرار الفصل"),
    dict(title="لغز المدرسة", author="مارتن فيدمارك", genre="أطفال", age_min=6, age_max=9, summary="أوراق مزورة والآثار تدل على مدرسة لاس ومايا"),
    dict(title="تاريخ المدرسة النصرية بغرناطة", author="رشيد العفاقي", genre="تاريخ", summary="تاريخ مدرسة علمية في غرناطة"),
    dict(title="الجنة", author="ميكو كاواكامي", summary="طالبان يتعرضان للتنمر في المدرسة"),
    # 11–16: a children's gift by price (49.x)
    dict(title="سمكة قوس قزح", author="ماركوس فيستر", genre="أطفال", age_min=4, age_max=8, price=49.22, summary="سمكة جميلة تتعلم المشاركة"),
    dict(title="صندوق العجائب", author="كاتب أطفال", genre="أطفال", age_min=5, age_max=8, price=49.22, summary="صندوق فيه عجائب للصغار"),
    dict(title="القيصر سلطان", author="ألكسندر بوشكين", genre="أطفال", age_min=5, age_max=9, price=11.99, summary="حكاية شعرية"),
    dict(title="سلسلة الكون: الفضاء", author="هوم ابلييد", genre="أطفال", age_min=5, age_max=8, price=22, summary="الفضاء للطفل"),
    dict(title="مرح على المسرح", author="كاتبة مسرح", genre="أطفال", age_min=6, age_max=11, price=38, summary="أطفال يمثلون على المسرح"),
    dict(title="الديك الذهبي", author="ألكسندر بوشكين", genre="أطفال", age_min=5, age_max=9, price=9, summary="حكاية عن الوفاء"),
    # 17–20: Katara + the authors' country (31.x)
    dict(title="رغوة سوداء", author="حجي جابر", summary="الهوية والهجرة وأحلام حياة أفضل"),
    dict(title="حصار الغزالة واو", author="مهند رجب الدابي", summary="مدينة واو المحاصرة"),
    dict(title="زحف النمل", author="أمير تاج السر", summary="رواية ساخرة"),
    dict(title="دلشاد", author="بشرى خلفان", summary="سيرة الجوع والشبع في مسقط"),
    # 21–23: psychology, not philosophy (38.1)
    dict(title="فكر كأنك طبيب نفسي", author="كاتب نفس", genre="علم نفس", summary="علم النفس المبسط للقارئ العادي"),
    dict(title="محاورات الفلسفة", author="كاتب فلسفة", genre="فكر", summary="مدخل إلى الفلسفة"),
    dict(title="كيف تحمي منزلك من الغرق", author="كي سي ديفيس", genre="تطوير ذاتي", summary="العناية بالبيت عند الإرهاق"),
    # 24–27: fantasy like «سيد الخواتم» for a boy of 13 (7.x)
    dict(title="سارق غبار النجوم", author="كاتب فانتازيا", subgenres='["فانتازيا"]', summary="ساحر وصحراء وأساطير"),
    dict(title="اسم الريح", author="باتريك روثفوس", subgenres='["فانتازيا ملحمية"]', summary="سحر وجامعة وبطل"),
    dict(title="أمير الضباب", author="كارلوس ثافون", genre="يافعين", age_min=12, subgenres='["فانتازيا"]', summary="ساحر وأجواء غامضة"),
    dict(title="تاريخ الممالك الإسلامية", author="مؤرخ", genre="تاريخ", summary="الممالك الإسلامية في الأندلس"),
    # 28–30: one author's books (23.2)
    dict(title="قصر الحلوى", author="إليف شافاق", page_count=400, summary="عمارة في إسطنبول"),
    dict(title="حليب أسود", author="إليف شافاق", page_count=260, genre="سيرة ذاتية", summary="الكتابة والأمومة"),
    dict(title="كيف نحافظ على سلامة عقولنا", author="إليف شافاق", page_count=64, genre="مقالات ونصوص", summary="تأملات في زمن مضطرب"),
    # 31–33: ethics (36.1), Nazism (13.3)
    dict(title="الأخلاق", author="أرسطو", genre="فكر", summary="أهم ما كتبه أرسطو في الأخلاق عن حياة الناس في اليونان"),
    dict(title="جمهورية أفلاطون", author="أفلاطون", genre="فكر", summary="المدينة الفاضلة والعدالة عند اليونان"),
    dict(title="هندسة الروح النازية", author="مؤرخ ألماني", genre="تاريخ", keywords='["نازية", "دكتاتورية"]', summary="الدعاية في ألمانيا"),
    # 34–38: a short love story (8.2), about 800 pages (20.2)
    dict(title="الليالي البيضاء", author="دوستويفسكي", page_count=143, keywords='["رومانسية", "وحدة"]', summary="حالم في بطرسبرغ"),
    dict(title="الشاب", author="آني إرنو", page_count=48, subgenres='["سيرة ذاتية"]', summary="ذكريات الكاتبة"),
    dict(title="ربما لا", author="كاتبة حب", page_count=174, keywords='["رومانسية"]', summary="قصة حب"),
    dict(title="أولاد الناس", author="ريم بسيوني", page_count=759, summary="ملحمة المماليك"),
    dict(title="رواية ٦٤٠", author="كاتب طويل", page_count=640, summary="ملحمة عائلية"),
    # 39–40: a gift for a grandfather within 50 (41.2): two editions of one work
    dict(title="الفتنة الكبرى: عثمان", author="طه حسين", genre="دين", price=30.25, publisher="دار ديوان", summary="عثمان رضي الله عنه"),
    dict(title="الفتنة الكبرى: عثمان", author="طه حسين", genre="دين", price=68.45, publisher="منشورات الربيع", summary="عثمان رضي الله عنه"),
    # 41: Abdo Khal (29.1)
    dict(title="ترمي بشرر", author="عبده خال", summary="رواية عن قصر في جدة"),
    # 42: Murakami (25.1)
    dict(title="1Q84", author="Haruki Murakami", page_count=1158, **EN, summary="عالم موازٍ في طوكيو"),
    # 43: the longest novel shown first (20.2)
    dict(title="الدون الهادئ", author="ميخائيل شولوخوف", page_count=2141, summary="ملحمة أهل الدون"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن البيت والحديقة", "رواية عن الريف والزراعة",
        "قصة عن الأصدقاء", "كتاب عن الاقتصاد والمال", "دراسة في الشعر الحديث", "رواية عن الهجرة"]
base = [dict(b) for b in A.list_books(only_active=False)][:len(SPEC) + 160]
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
A.embeddings.similar_to_book = lambda *a, **k: []
LOTR = {"title": "سيد الخواتم", "author": "جون رونالد تولكين", "year": 1954, "genres": ["فنتازيا", "فنتازيا عليا", "خيال مغامرات"],
        "subjects": [], "summary": "رواية خيالية ملحمية", "in_our_stock": False}
A.outside_books.lookup = lambda title, *a, **k: dict(LOTR) if "الخواتم" in normalize(title or "") else None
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
books = []
for k, b in enumerate(base):
    b.update(title="كتاب عام " + str(b["book_id"]), quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary=FILL[k % len(FILL)],
             hook="", keywords="", subjects="", subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None,
             age_max=None, page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
             publisher="دار " + str(k % 7) + " للنشر", price=50, original_language="ar", goodreads_rating=None, goodreads_ratings_count=None)
    if k < len(SPEC):
        b.update(SPEC[k])
    books.append(b)
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
A._pub_cache.update(names=None)
A._distinct_cache.clear()
I = {k: books[k]["book_id"] for k in range(len(SPEC))}
_AB = {b["book_id"]: b for b in books}
A.get_profile_cards = lambda: {}
A.book_origins = lambda: {I[17]: " | " + normalize("إرتريا"), I[18]: " | " + normalize("السودان"), I[19]: " | " + normalize("السودان"),
                          I[20]: " | " + normalize("عُمان")}
_KAT = lambda y: {"award_key": "katara", "award_name": "جائزة كتارا للرواية العربية", "result": "winner", "year": y, "category": "الروايات المنشورة"}
H = {"book": {I[17]: [_KAT(2019)], I[18]: [_KAT(2026)], I[20]: [_KAT(2023)]},
     "author": {9001: [dict(_KAT(2015), work_title="٣٦٦")]}, "adapt": {}, "book_authors": {I[19]: [9001]}, "titles": {I[19]: "زحف النمل"},
     "novel": {}, "book_all": {}, "adapt_all": {}}
honors.load = lambda *a, **k: H
A.honors.load = honors.load


def run(msgs, language="ar", register=None, **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language, register_msgs=register)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


def asst(text, idx):
    return {"role": "assistant", "content": text, "book_ids": [I[i] for i in idx]}


IDS = lambda *ks: {I[k] for k in ks}


# ================================================================ (1) the school family, third return (14.1–14.2; QADFIX51 36.2, QADFIX52 3.1)
story = _g(A, "story53", lambda b: True)
srec = _g(A, "school_record53", A.school_record52)
sage = _g(A, "school_age53", lambda a, aud, m=(): aud in ("children", "young_adult"))
for k, want in ((0, True), (1, True), (2, True), (7, True), (8, True), (5, False), (6, False), (9, False), (31, False)):
    ok((story(_AB[I[k]]) and srec(_AB[I[k]])) == want, f"14 table: «{_AB[I[k]]['title']}» is a school story: {want}", "school")
for a, aud, msgs, want in ((None, None, ["بنت خالتي بثالث متوسط مدمنة قصص"], True), (17, None, [], True), (None, None, ["ولدي بالثانوي"], True),
                           (None, "young_adult", [], True), (18, None, [], False), (None, None, ["ابي رواية عن مدرسة"], False)):
    ok(bool(sage(a, aud, msgs)) == want, f"14 table: a reader of school age ({a}, {aud}, {msgs}): {want}", "school")
for t, want in (("ابي شي بالعربي يناسب عمرها بدون محتوى كبار", False), ("أبي قصص بالعربي عن شلة بنات، تناسب عمرها وبدون محتوى للكبار.", False),
                ("ما ابي فيها مشاهد للكبار", False), ("ومن غير محتوى للكبار", False), ("no adult content please", False),
                ("ابي شي للكبار", True), ("كتاب للكبار", True), ("طيب ابي رواية لي انا", True), ("for adults", True)):
    ok(bool(A.adult_said(t)) == want, f"14 table: «{t}» names a grown-up reader: {want}", "school")
ok(A.child_said("ابي شي بالعربي يناسب عمرها") and A.child_said("مناسب لعمره"), "14 table: «يناسب عمرها» is for the child named", "school")
YOUNG = IDS(0, 1, 2, 7, 8)
BAD = IDS(3, 4, 5, 9, 10)   # adult novels on school, a knowledge book «… ومدارس», a school's history (I[6], a young book of «أحداث ثانوية»,
                            # may ride along as a young book, never as the school story: never first)
_SW = [("بنت خالتي بثالث متوسط مدمنة قصص عن شلة بنات بمدرسة داخلية", ["الصداقة", "المدرسة الداخلية"], 15, "ar"),
       ("بنتي ١٤ تبي رواية عن طالبات في مدرسة داخلية", ["طالبات في مدرسة داخلية"], 14, "ar"),
       ("أختي بأول ثانوي تحب قصص الحياة المدرسية", ["الحياة المدرسية"], 15, "ar"),
       ("ولدي في ثاني متوسط يبي قصة عن الطلاب والفصل", ["الطلاب", "الفصل"], 13, "ar"),
       ("بنت اخوي في ثاني متوسط تدور قصص عن يوميات الطالبات والصحبة في المدرسة", ["يوميات الطالبات", "الصداقة", "المدرسة"], 14, "ar"),
       ("بنتي بالثانوي تبي قصة عن المدرسة والصاحبات", ["المدرسة", "الصاحبات"], 16, "ar"),
       ("ولد اختي ١٣ سنة يحب قصص المدارس", ["المدارس"], 13, "ar"),
       ("بنتي ١٥ تبي رواية عن مدرسة", ["مدرسة"], 15, "ar"),
       ("my niece is in 9th grade and loves boarding school stories", ["boarding school"], 14, "en"),
       ("بنتي بالثانوي تبي شي رومانسي او عن المدرسة", ["المدرسة"], 16, "ar")]
for t, phr, age, lang in _SW:
    for name, pr, ra in (("split", {"genres": ["رواية"], "unsupported_requests": phr, "audience": "young_adult"}, age),
                         ("whole", {"genres": ["رواية"], "unsupported_requests": [" و".join(phr)], "audience": "young_adult"}, age),
                         ("no age", {"unsupported_requests": phr, "audience": "young_adult"}, None)):
        _r, ids, _gd, _d = run([t], language=lang, prefs=pr, reader_age=ra)
        ok(bool(ids) and ids[0] in YOUNG and not set(ids) & BAD, f"14 run ({name}): «{t}» → a young school story first, no adult / knowledge book ({ids[:4]})",
           "school_run")
        if name == "split":
            ok(bool(ids) and sum(1 for i in ids[:3] if i in YOUNG) >= min(2, len(ids)), f"14 run ({name}): «{t}» → the school stories lead ({ids[:3]})", "school_run")
# 14.2: «بالعربي … بدون محتوى كبار», in the visitor's words and in the second look's rewrite
_M1 = "بنت خالتي بثالث متوسط مدمنة قصص عن شلة بنات بمدرسة داخلية"
_M2 = "ابي شي بالعربي يناسب عمرها بدون محتوى كبار"
_RW = "أبي قصص بالعربي عن شلة بنات في مدرسة داخلية، تناسب عمرها وبدون محتوى للكبار."
_A1 = asst("«الحياة المضطربة للفتى تورلس» و«Anna and the French Kiss»", [4, 1])
_P2 = {"genres": ["رواية"], "unsupported_requests": ["الصداقة", "مدرسة داخلية", "شلة بنات"], "audience": "young_adult", "avoid_content": ["sexual_content"]}
for name, msgs, reg in (("visitor", [_M1, _A1, _M2], None), ("rewrite", [_M1, _A1, _RW], [_M1, _M2])):
    for ca in ("ar", None):
        _r, ids, _gd, _d = run(msgs, register=reg, prefs=_P2, copy_language=ca)
        _adult = [i for i in ids if (_AB[i].get("genre") or "") not in ("يافعين", "أطفال")]
        ok(ids[:1] == [I[7]] and not _adult and _r.get("audience") == "young_adult" and "للكبار وليس للطفل" not in _gd,
           f"14.2 run ({name}, copy {ca}): the Arabic young school story, the girl kept, no adult-shelf book ({ids[:4]})", "school_run")
# QADFIX51 36.2 / QADFIX52 3.1 wordings once more, with a kind asked
_r, ids, _gd, _d = run(["بنت اخوي في ثاني متوسط تدور قصص عن يوميات الطالبات والصحبة في المدرسة"], reader_age=14,
                       prefs={"genres": ["رواية"], "unsupported_requests": ["يوميات الطالبات والصحبة في المدرسة"], "audience": "young_adult"})
ok(ids and ids[0] in YOUNG and I[3] not in ids and I[5] not in ids, f"14 run (QADFIX52 3.1 wording): no «مدرسة الحمقى», no «8 جامعات … ومدارس» ({ids[:4]})", "school_run")
# negatives: a grown-up's school novel, a history of a school, an adult asking for himself, a boy of 8
_r, ids, _gd, _d = run(["ابي رواية عن مدرسة غريبة"], prefs={"genres": ["رواية"], "unsupported_requests": ["المدرسة"]})
ok(not _d.get("school_young52") and not _d.get("school_kept_out53") and bool(set(ids) & IDS(3, 4, 10)),
   f"14 negative: a grown-up's school novel keeps the adult novels ({ids[:4]})", "school_run")
_r, ids, _gd, _d = run(["ابي كتاب عن تاريخ المدرسة النصرية"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["المدرسة النصرية"]})
ok(ids[:1] == [I[9]], f"14 negative: the history of a school → the history book ({ids[:2]})", "school_run")
_r, ids, _gd, _d = run(["ابي رواية عن مدرسة داخلية لي انا"], prefs={"genres": ["رواية"], "unsupported_requests": ["مدرسة داخلية"]})
ok(I[4] in ids and not _d.get("young_first53"), f"14 negative: «لي انا» → Törless stays for the grown-up ({ids[:4]})", "school_run")
_r, ids, _gd, _d = run(["ولدي بثالث ابتدائي يحب قصص المدرسة"], reader_age=8,
                       prefs={"genres": ["أطفال"], "unsupported_requests": ["المدرسة"], "audience": "children"})
ok(bool(ids) and ids[0] in IDS(0, 8) and not set(ids) & BAD, f"14 run: a boy of 8 → Wonder / «لغز المدرسة» ({ids[:3]})", "school_run")
# the root: a reader of school age gets the books made for her age first on any request (adult-shelf books stay after: Ibrahim 2026-10-22)
_r, ids, _gd, _d = run(["ولدي ١٤ يبي رواية فانتازيا"], reader_age=14, prefs={"genres": ["رواية"], "subgenres": ["فانتازيا"], "audience": "young_adult"})
ok(ids[:1] == [I[26]] and not set(ids) & IDS(24, 25), f"14 root: a boy of 14 asking fantasy → the young readers' fantasy only (DECIDE1203: ≤ 15, adult shelf only when none fits) ({ids[:4]})",
   "school_run")
_r, ids, _gd, _d = run(["ابي رواية فانتازيا"], prefs={"genres": ["رواية"], "subgenres": ["فانتازيا"]})
ok(not _d.get("young_first53"), f"14 root negative: no young reader → no young-first order ({ids[:3]})", "school_run")

# ================================================================ (2) grave 38.1: the «ولا» refusal ends where the wish starts
for t, want in (("مو فلسفة ولا كتب ثقيلة، ابي علم نفس مبسط", {"فكر"}), ("لا فلسفة ولا علم نفس", {"فكر", "علم نفس"}),
                ("ما ابي فلسفة ولا تاريخ بس علم نفس", {"فكر", "تاريخ"}), ("مو فلسفة ولا علم نفس، ابي تاريخ", {"فكر", "علم نفس"}),
                ("مو رواية ولا شعر، أبغى كتاب علم نفس", {"رواية", "شعر"}), ("لا، ابي قصص مصورة عربية", set()),
                ("لا شعر ولا روايات", {"رواية", "شعر"}), ("رواية ولا شعر؟", set())):
    ok(set(chat_rules.excluded_genres([t])) == want, f"38 table: «{t}» refuses {sorted(want)} ({chat_rules.excluded_genres([t])})", "refuse")
_r, ids, _gd, _d = run(["مو فلسفة ولا كتب ثقيلة، ابي علم نفس مبسط"], prefs={"genres": ["علم نفس"], "weight_exclude": ["heavy"], "qualities": ["simple_style"]})
ok(I[21] in ids[:2] and I[22] not in ids and "علم نفس" not in _gd.split("ما يبغى")[-1][:40], f"38.1 run: a simple psychology book, no philosophy ({ids[:3]})", "refuse")

# ================================================================ (3) grave 31.1–31.2: Katara + a Sudanese or Eritrean author
for t, want in (("رواية فائزة بكتارا لكاتب سوداني أو إريتري", {"السودان", "إرتريا"}), ("لكاتب ارتري", {"إرتريا"}), ("روائية إريترية", {"إرتريا"}),
                ("كاتب صومالي", {"الصومال"}), ("رواية جيبوتية", {"جيبوتي"}), ("لكاتب قمري", {"جزر القمر"}), ("رواية موريتانية", {"موريتانيا"})):
    wc = A.wished_country(t)
    ok(bool(wc) and want <= set(wc[1]), f"31 table: «{t}» → {sorted(want)} ({wc})", "nation")
for t in ("التقويم القمري", "رواية مو إريترية", "كتاب عن الصومال"):
    ok(not A.wished_country(t), f"31 table (negative): «{t}» asks no author's country ({A.wished_country(t)})", "nation")
_M31 = ["رواية فائزة بكتارا لكاتب سوداني أو إريتري", asst("«زحف النمل»", [19]), "ابي الرواية نفسها اللي فازت، مو أي رواية للكاتب"]
for name, msgs, extra in (("31.1", _M31[:1], {}), ("31.1 model countries", _M31[:1], {"author_countries": ["السودان", "إريتريا"]}),
                          ("31.2 model countries", _M31, {"author_countries": ["السودان", "إرتريا"]})):
    _r, ids, _gd, _d = run(msgs, prefs={"genres": ["رواية"], "awards": ["katara"]}, wants_new_options=len(msgs) > 1, **extra)
    ok(set(ids[:2]) == IDS(17, 18) and I[19] not in ids and I[20] not in ids[:2],
       f"{name} run: «رغوة سوداء» and «حصار الغزالة واو», never Tag Elsir's book that did not win ({ids[:3]})", "nation")
_r, ids, _gd, _d = run(_M31, prefs={"genres": ["رواية"], "awards": ["katara"]}, wants_new_options=True)
ok(I[19] not in ids[:3] and bool(set(ids[:3]) & IDS(17, 18)), f"31.2 run (no country read again): the winners themselves first ({ids[:4]})", "nation")
_r, ids, _gd, _d = run(["رواية فائزة بكتارا لكاتب سوداني"], prefs={"genres": ["رواية"], "awards": ["katara"]})
ok(ids[:1] == [I[18]] and I[19] not in ids, f"31 run: Sudanese only → «حصار الغزالة واو» ({ids[:3]})", "nation")
_r, ids, _gd, _d = run(["رواية لكاتب سوداني"], prefs={"genres": ["رواية"]})
ok(I[19] in ids and not _d.get("award_country53"), f"31 negative: no prize asked → his novels stay ({ids[:3]})", "nation")

# ================================================================ (4) grave 49.2–49.3: the price said again, in words, «about»
_G1 = "ابي هدية بعشرين ريال لولد اختي عمره ست سنين"
_G2 = "طيب وأغلى شي ممكن بحدود ٥٠؟"
_G3 = "يعني ما عندكم شي بأربعين ريال تقريبا؟"
for msgs, want in (([_G1], 20), ([_G1, _G2], 50), ([_G1, _G2, _G3], 40), (["ابي هدية بخمسين ريال", "وشي بحدود ثلاثين؟"], 30),
                   (["كتاب سعره تحت ٣٠", "طيب تحت مية؟"], 100), (["هدية ما تتعدى ٢٠ ريال", "أرخص شي بحدود ١٥؟"], 15),
                   (["أغلى كتاب بحدود ٥٠"], 50), (["budget is 20 riyals", "what's the priciest around 50?"], 50),
                   ([_G1, "طيب ب٤٠ تقريبا"], 40), (["رواية بعشرين ريال", "طيب ما يتجاوز ثلاثين"], 30),
                   # negatives: pages, an age, years, no price at all, a lifted price
                   ([_G1, "طيب بحدود ٥٠ صفحة؟"], 20), ([_G1, "عمره ٦ سنين"], 20), (["ابي رواية بحدود ٣٠٠ صفحة"], None),
                   (["ابي كتاب لولدي عمره ١٠"], None), (["ابي كتاب عن القرن ١٩ تقريبا"], None), (["ابي كتاب تحت ٥٠"], None),
                   ([_G1, "مو مهم السعر", "طيب بحدود ٥٠"], None), ([_G1, "ابي ٣ كتب بحدود ٥٠ ريال"], 50)):
    ok(chat_rules.price_wish(msgs)[0] == want, f"49 table: {msgs[-1]!r} → {want} ({chat_rules.price_wish(msgs)[0]})", "price")
for msgs, want in (([_G1, _G2, _G3], 40), ([_G1, _G2], 50), ([_G1], None), ([_G1, "طيب ما يتجاوز ثلاثين"], None)):
    ok(_g(chat_rules, "price_about53", lambda m: None)(msgs) == want, f"49 table: «about» in {msgs[-1]!r} → {want}", "price")
_PK = {"genres": ["أطفال"], "use_cases": ["gift"], "audience": "children"}
_A49 = asst("«الديك الذهبي» ٩ ريالات", [16])
_r, ids, _gd, _d = run([_G1, _A49, _G2], prefs=dict(_PK, unsupported_requests=["ميزانية حتى ٥٠ ريال"]), reader_age=6)
ok(ids and (_AB[ids[0]].get("price") or 0) >= 49.22 and all((_AB[i].get("price") or 0) <= 50 for i in ids) and bool(set(ids[:3]) & IDS(11, 12))
   and "لا يتجاوز ٥٠" in _gd and I[13] not in ids[:2], f"49.2 run: the dearest within 50 (49.22 / 50), not Pushkin's 11.99 ({ids[:3]})", "price_run")
_r, ids, _gd, _d = run([_G1, _A49, _G2, asst("«سمكة قوس قزح»", [11]), _G3], prefs=dict(_PK, unsupported_requests=["السعر حوالي ٤٠ ريال"]), reader_age=6)
ok(ids[:1] == [I[15]] and all((_AB[i].get("price") or 0) <= 40 for i in ids) and "لا يتجاوز ٤٠" in _gd,
   f"49.3 run: about 40 → the 38 SAR book first, nothing over 40 ({ids[:3]})", "price_run")
_r, ids, _gd, _d = run(["ابي هدية بخمسين ريال لولدي عمره ٦", asst("«سمكة قوس قزح»", [11]), "طيب شي بحدود خمسة وعشرين تقريبا"], prefs=_PK, reader_age=6)
ok(ids and ids[0] == I[14] and all((_AB[i].get("price") or 0) <= 25 for i in ids), f"49 run: «بحدود خمسة وعشرين تقريبا» → 22 first ({ids[:3]})", "price_run")
_r, ids, _gd, _d = run([_G1], prefs=_PK, reader_age=6)
ok(all((_AB[i].get("price") or 0) <= 20 for i in ids) and not _d.get("near_price53"), f"49 negative: 20 alone → under 20, no «about» order ({ids[:3]})", "price_run")

# ================================================================ (5) medium 7.1–7.2: the outside record's Arabic kinds; kingdoms and dragons are fantasy
ok(A.outside_kinds52(LOTR) == {"فانتازيا"} and A.outside_kinds52({"genres": ["رعب", "Fiction"]}) == {"رعب"}
   and A.outside_kinds52({"genres": ["سيرة", "Biography"]}) == set(), "7 table: the Arabic genres of an outside record are kinds", "fantasy")
for t, want in (("الممالك", True), ("التنانين", True), ("سحر وممالك وتنانين", True), ("dragons and kingdoms", True), ("السحرة", True),
                ("مملكة البحرين", False), ("تاريخ الممالك الإسلامية", False), ("الحرب", False), ("المملكة العربية السعودية", False)):
    ok(bool(_g(A, "fantasy_element53", lambda p: False)(t)) == want, f"7 table: «{t}» is fantasy's elements: {want}", "fantasy")
_REF7 = [{"title": "سيد الخواتم", "author": "تولكين", "relation": "similar", "known": True, "themes": ["مغامرة"]}]
_r, ids, _gd, _d = run(["ولدي عمره ١٣ خلص سيد الخواتم ويبي شي يشبهه"], prefs={"audience": "young_adult"}, reader_age=13,
                       mentioned_titles=["سيد الخواتم"], references=_REF7)
ok(bool(ids) and ids[0] in IDS(24, 25, 26) and _d.get("like_kind52") == ["فانتازيا"], f"7.1 run: like «سيد الخواتم» → fantasy ({ids[:3]})", "fantasy")
_r, ids, _gd, _d = run(["ولدي عمره ١٣ خلص سيد الخواتم ويبي شي يشبهه", asst("«مومو»", []), "بالعربي احسن، ويكون فيه سحر وممالك وتنانين"],
                       reader_age=13, copy_language="ar",
                       prefs={"subgenres": ["سحر", "فانتازيا"], "unsupported_requests": ["الممالك", "التنانين"], "audience": "young_adult"})
ok(ids[:1] == [I[26]] and not set(ids[:4]) & IDS(24, 25) and _d.get("kind_words53") and "الممالك" not in _gd.split("بدقة:")[-1][:60],
   f"7.2 run: «سحر وممالك وتنانين» → the young fantasy (DECIDE1203: 13, no adult shelf while it fits), no «ما لقيت عن الممالك» ({ids[:4]})", "fantasy")
_r, ids, _gd, _d = run(["ابي كتاب عن تاريخ الممالك الإسلامية"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["الممالك الإسلامية"]})
ok(ids[:1] == [I[27]] and not _d.get("kind_words53"), f"7 negative: the history of the kingdoms stays a subject ({ids[:2]})", "fantasy")

# ================================================================ (5) medium 25.1: a family name one slip off
_c = models.get_connection()
try:
    _c.execute("INSERT INTO authors (name_ar, name_latin, aliases) VALUES (?, ?, ?)", ("هاروكي موراكامي", "Haruki Murakami", "[]"))
    _c.commit()
    _mid = _c.execute("SELECT author_id FROM authors WHERE name_latin = 'Haruki Murakami'").fetchone()[0]
    for w, want in (("murakammi", _mid), ("murakamy", _mid), ("murakam", _mid), ("murakami", None), ("mura", None), ("marukami", None)):
        ok(_g(authors, "surname_typo53", lambda k, c: None)(authors.key(w), _c) == want, f"25 table: «{w}» → {want}", "author")
finally:
    _c.close()
_r, ids, _gd, _d = run(["Hi, is there any Murakammi in English? the longer the better"], language="en", copy_language="en",
                       author_request={"name_as_written": "Murakammi", "full_name": "", "aliases": [], "mode": "works"})
ok(_d.get("fuzzy_author53") == ["Murakammi", "Haruki Murakami"] and I[42] in ids and "full name" not in (_r.get("reply") or ""),
   f"25.1 run: «Murakammi» → Haruki Murakami's books, no «full name?» ({ids[:2]}, {(_r.get('reply') or '')[:40]})", "author")

# ================================================================ (5) medium 23.2: her shortest over all her books
_S1 = "عندكم كتب للكاتبه اليف شفق"
_AR23 = {"name_as_written": "إليف شافاق", "full_name": "إليف شافاق", "aliases": ["إليف شفق"], "mode": "none"}
_r, ids, _gd, _d = run([_S1, asst("«قصر الحلوى» و«حليب أسود»", [28, 29]), "وش أقصر وحدة لها؟"], intent="compare",
                       mentioned_titles=["قصر الحلوى", "حليب أسود"], author_request=_AR23)
ok(ids[:1] == [I[30]] and _d.get("short_author53"), f"23.2 run: her shortest of all her books → 64 pages ({ids[:3]})", "short")
_r, ids, _gd, _d = run([_S1, asst("«قصر الحلوى» و«حليب أسود»", [28, 29]), "أيهم أقصر؟"], intent="compare",
                       mentioned_titles=["قصر الحلوى", "حليب أسود"], author_request=_AR23)
ok(not _d.get("short_author53"), "23 negative: «أيهم أقصر؟» stays among the two shown", "short")
ok(_g(A, "short_author_asked53", lambda *a: None)("وأقصر كتاب لها؟", [{"role": "user", "content": "ابي قصص لبنتي"},
                                                                    {"role": "assistant", "content": "x", "book_ids": [I[8]]},
                                                                    {"role": "user", "content": "وأقصر كتاب لها؟"}], {}, _AB) is None,
   "23 negative: «وأقصر كتاب لها؟» about a daughter, no author named → no author's order", "short")

# ================================================================ (5) medium 36.1: a title that is the subject itself; (6) minor 13.3 Hitler ~ Nazism
_r, ids, _gd, _d = run(["أبحث عن كتاب في فلسفة الأخلاق عند اليونان"], prefs={"genres": ["فكر"], "unsupported_requests": ["فلسفة الأخلاق", "اليونان"]})
ok(ids[:1] == [I[31]], f"36.1 run: «فلسفة الأخلاق» → «الأخلاق» first ({ids[:3]})", "title")
_r, ids, _gd, _d = run(["ابي كتاب عن الأخلاق"], prefs={"genres": ["فكر"], "unsupported_requests": ["الأخلاق"]})
ok(not _d.get("title_subject53"), "36 negative: «عن الأخلاق» (no field word) takes the ordinary subject path", "title")
_idx = topics.index(_AB)
ok(bool(topics.match(["هتلر"], I[33], _idx)[0]) and not topics.match(["هتلر"], I[32], _idx)[0], "13.3 table: «هتلر» finds the book on Nazism", "title")
_r, ids, _gd, _d = run(["أدور كتاب عن معركة ستالينغراد", asst("…", []), "طيب كتب عن هتلر؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["هتلر"]})
ok(I[33] in ids[:2], f"13.3 run: «هتلر» → «هندسة الروح النازية» ({ids[:3]})", "title")

# ================================================================ (5) medium 8.2: a love story stays one on «shorter»; (6) minor 20.2 about 800 pages
_r, ids, _gd, _d = run(["ودي بقصة حب خفيفة أخلصها برحلة الطيارة", asst("«ربما لا»", [36]), "مو شرط تكون عربية، بس ابي اقصر من كذا"],
                       wants_new_options=True, prefs={"genres": ["رواية"], "length": "short", "moods_include": ["romantic"], "weight_include": ["light"]})
ok(ids[:1] == [I[34]] and I[35] not in ids[:2], f"8.2 run: shorter and still a love story → «الليالي البيضاء» 143 ({ids[:3]})", "short")
_r, ids, _gd, _d = run(["أبي أطول رواية عندكم أعيش معها الشتا كله", asst("«الدون الهادئ»", [43]), "طيب أقصر شوي بس تظل طويلة، حول ٨٠٠"],
                       wants_new_options=True, prefs={"genres": ["رواية"], "length": "long", "unsupported_requests": ["حوالي ٨٠٠ صفحة"]})
ok(ids[:1] == [I[37]] and "الأقرب إلى" in _gd, f"20.2 run: about 800 → 759 before 640 ({ids[:3]})", "short")

# ================================================================ (6) minor 41.2: no edition over the budget; 29.1: a title not in our records
_r, ids, _gd, _d = run(["جدي متقاعد ويحب سير الصحابة، أبي أهديه كتاب ما يتجاوز خمسين ريال", asst("…", []), "شي ثاني بنفس السعر"],
                       prefs={"genres": ["دين"], "use_cases": ["gift"], "unsupported_requests": ["الصحابة"]})
_f41 = captured[0]["facts"] if captured else []
ok(I[39] in ids and not any((e.get("price_sar") or 0) > 50 for f in _f41 for e in f.get("other_editions") or []),
   f"41.2 run: the 30.25 edition, the 68.45 one not offered ({ids[:2]})", "minor")
_AK = {"name_as_written": "عبده خال", "full_name": "عبده خال", "aliases": [], "mode": "works"}
_r, ids, _gd, _d = run(["عبده خال له رواية جديدة اسمها «نوافذ الرماد»، وصلتكم؟"], intent="about_book", mentioned_titles=["نوافذ الرماد"], author_request=_AK)
ok(_d.get("title_absent53") == "نوافذ الرماد" and "غير موجود في سجلاتنا" in _gd, "29.1 run: «نوافذ الرماد» is said not to be in our records", "minor")
_r, ids, _gd, _d = run(["ترمي بشرر لعبده خال موجودة؟"], intent="about_book", mentioned_titles=["ترمي بشرر"], author_request=_AK)
ok(not _d.get("title_absent53"), "29 negative: his book in stock is not said to be absent", "minor")

# ================================================================ the replay's leftovers (deepseek's readings)
for msgs, want in ((["أبي أطول رواية عندكم", "طيب أقصر شوي بس تظل طويلة، حول ٨٠٠"], (960, 640)), (["ابي هدية حوالي ٥٠ ريال"], (None, None)),
                   (["كتاب عن الحرب حول 1940"], (None, None)), (["ابي رواية طويلة حول ٥٠٠ صفحة"], (600, 400))):
    ok(chat_rules.page_limit(msgs) == want, f"20 table (replay): {msgs[-1]!r} → {want} ({chat_rules.page_limit(msgs)})", "short")
_r, ids, _gd, _d = run(["أبي أطول رواية عندكم أعيش معها الشتا كله", asst("«الدون الهادئ»", [43]), "طيب أقصر شوي بس تظل طويلة، حول ٨٠٠"],
                       wants_new_options=True, order_by="shortest", prefs={"genres": ["رواية"], "length": "long"})
ok(ids[:1] == [I[37]] and I[35] not in ids, f"20.2 run (replay: no page phrase read, «shortest»): about 800 → 759, never 48 pages ({ids[:3]})", "short")
_r, ids, _gd, _d = run([_G1, asst("«الديك الذهبي» و«القيصر سلطان»", [16, 13]), _G2], prefs=dict(_PK), reader_age=6, about_shown=True)
ok(ids and (_AB[ids[0]].get("price") or 0) >= 49.22 and I[13] not in ids[:2],
   f"49.2 run (replay: about_shown, two of Pushkin's shown): a new budget with «أغلى» is over the stock ({ids[:3]})", "price_run")
_r, ids, _gd, _d = run(["ابي كتاب لولدي ١٠ سنين بحدود ثلاثين ريال", asst("…", [15]), "طيب وأغلى شي بحدود خمسين؟"], prefs=dict(_PK), reader_age=10,
                       about_shown=True)
ok(all((_AB[i].get("price") or 0) <= 50 for i in ids) and ids and (_AB[ids[0]].get("price") or 0) >= 49.22,
   f"49 run (replay fresh): «وأغلى شي بحدود خمسين؟» → the dearest under 50 of the stock ({ids[:3]})", "price_run")
_c = models.get_connection()
try:   # her author record, with the visitor's spelling among its aliases (as in our records)
    _c.execute("INSERT INTO authors (name_ar, name_latin, aliases) VALUES (?, ?, ?)", ("إليف شافاق", "Elif Shafak", '["اليف شفق", "إليف شفق"]'))
    _c.commit()
finally:
    _c.close()
_r, ids, _gd, _d = run([_S1, asst("«قصر الحلوى» و«حليب أسود»", [28, 29]), "وش أقصر وحدة لها؟"], intent="compare", about_shown=True,
                       mentioned_titles=["قصر الحلوى", "حليب أسود"], author_request={"name_as_written": "اليف شفق", "full_name": "اليف شفق", "mode": "works"})
ok(ids[:1] == [I[30]], f"23.2 run (replay: her name misspelt, about_shown): her shortest of all her books ({ids[:3]})", "short")
ok(_g(A, "country_spellings53", lambda n: list(n))(["السودان", "إريتريا"]) == ["السودان", "إرتريا", "إريتريا", "ارتيريا"], "31 table (replay): «إريتريا» is «إرتريا» too", "nation")
_r, ids, _gd, _d = run(["رواية فائزة بكتارا لكاتب سوداني أو إريتري"], prefs={"genres": ["رواية"], "awards": ["katara"]}, author_countries=["السودان", "إريتريا"])
ok(I[17] in ids[:2], f"31 run (replay: the interpreter's «إريتريا»): «رغوة سوداء» (recorded «إرتريا») ({ids[:3]})", "nation")
_r, ids, _gd, _d = run(["ولدي ١٤ يبي رواية فيها تنانين وممالك"], reader_age=14,
                       prefs={"genres": ["رواية"], "unsupported_requests": ["التنانين", "الممالك"], "audience": "young_adult"})
ok(_d.get("kind_words53") and ids[:1] == [I[26]], f"7 run (replay fresh): «تنانين وممالك» alone name fantasy ({ids[:3]})", "fantasy")
_r, ids, _gd, _d = run(["بنتي بالثانوي تحب المانغا", asst("…", []), "لا هي ما تحب الأكشن، تبي شي رومانسي او عن المدرسة"], reader_age=16,
                       prefs={"genres": ["قصص مصورة"], "moods_include": ["romantic"], "unsupported_requests": ["المدرسة"], "audience": "young_adult"})
ok(not (set(_d.get("school_young52") or []) & IDS(1, 2)), f"36.2 (replay, QADFIX51): manga asked → the young novels are not the school pick ({_d.get('school_young52')})", "school_run")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
