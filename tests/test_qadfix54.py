"""[QADFIX54] Fixes for the QAD round 2026-11-29 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) the number family, from the root (grave 47.1, 3.2, 5.2–5.3, 40.2; medium 38.2–38.3; minor 12.1): pages and prices in the other
    wordings — «ألف صفحة وأكثر / فما فوق / أو أكثر / at least» a floor, «ما ابي أكثر من / مو أكثر من / أو أقل / بالكثير / أقصر من» a
    ceiling, «over 300 is fine / عادي لو أكثر من» a lift (no floor), «عدد صفحاتها تقريبا ٤٠٠» about 400 (nearest first), numbers in words
    and Arabic-Indic digits; «لحدود / لحد / إلى حد / لين / حتى / أزيد لـ N» and «تحت الستين» a price; a new limit replaces the old one of its
    kind and drops the other one it contradicts; the limit holds for the books of every path;
(2) grave 49.1 «كاتبة سعودية من الجيل الجديد» (the new generation is how recent the writing is, never a subject; the Saudi wish kept),
    46.1 «مثل ابن سينا أو الخوارزمي» (examples are searched), 11.2 «النازية نفسها» (QADFIX53 13.3 back), 28.1 inflation → economics,
    39.1–39.2 the Premier League → football and "Arabic books are fine too" is no original language;
(3) medium 6.1 (a boy of 16: the adult-shelf epic fantasy after the young books, no 6+ book), 15.x (the English bonus only for a book of
    the mood asked), 1.2 («بنفس الجو» after a name is a likeness), 20.2 («كم سعرها؟» is the book the visitor named);
(4) minor 16.1 (cats and rabbits), 30.2 (the book read before is no card).
Every family table is run on the full chat path (_run_chat_once over the synthetic catalog, the interpreter's readings given), with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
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
EN = dict(language="en")
SPEC = [
    # 0–7: long novels and one author's short one (47.1)
    dict(title="الدون الهادئ", author="ميخائيل شولوخوف", page_count=2141, summary="ملحمة أهل الدون في الحرب والثورة"),
    dict(title="آنا كارينينا", author="ليو تولستوي", page_count=1740, summary="امرأة في المجتمع الروسي"),
    dict(title="موت إيفان إيليتش", author="ليو تولستوي", page_count=114, summary="موظف يواجه الموت"),
    dict(title="2666", author="روبرتو بولانيو", page_count=900, summary="جرائم في مدينة على الحدود"),
    dict(title="رواية ٦٧٠", author="كاتب طويل", page_count=670, summary="ملحمة عائلية"),
    dict(title="عالم بلا نهاية", author="كين فوليت", page_count=1272, summary="بلدة إنجليزية في القرون الوسطى"),
    dict(title="رواية ٤٩٠", author="كاتب متوسط", page_count=490, summary="حكاية مدينة"),
    dict(title="رواية ٣٠٠", author="كاتب ثالث", page_count=300, summary="حكاية قرية"),
    # 8–11: al-Andalus, short (3.2)
    dict(title="تاريخ المدرسة النصرية بغرناطة", author="رشيد العفاقي", genre="تاريخ", page_count=126, summary="تاريخ مدرسة علمية في غرناطة الأندلس"),
    dict(title="الرمز في الفكر الأندلسي", author="باحث", genre="فكر", page_count=104, summary="الرمز عند مفكري الأندلس"),
    dict(title="مختصر تاريخ الأندلس", author="شريف سامي", genre="تاريخ", page_count=478, summary="تاريخ الأندلس وعلومها"),
    dict(title="المنظري الغرناطي مؤسس تطوان", author="غوثالبيس", genre="تاريخ", page_count=356, summary="سيرة قائد أندلسي"),
    # 12–15: short romance (38.x)
    dict(title="الليالي البيضاء", author="دوستويفسكي", page_count=143, keywords='["رومانسية", "وحدة"]', summary="حالم في بطرسبرغ يحب فتاة"),
    dict(title="حكاية حب", author="إريك سيغال", page_count=128, keywords='["رومانسية"]', summary="قصة حب بين طالبين"),
    dict(title="ربما لا", author="كولين هوفر", page_count=174, keywords='["رومانسية"]', summary="قصة حب"),
    dict(title="هيبتا", author="محمد صادق", page_count=215, keywords='["رومانسية"]', summary="مراحل الحب"),
    # 16–19: historical novels near 400 (12.1)
    dict(title="جزيرة الغروب", author="كاتب تاريخي", page_count=396, subgenres='["رواية تاريخية"]', summary="جزيرة في زمن قديم"),
    dict(title="يريفان", author="كاتب أرمني", page_count=397, subgenres='["رواية تاريخية"]', summary="مدينة في التاريخ"),
    dict(title="بابر", author="كاتب ثاني", page_count=376, subgenres='["رواية تاريخية"]', summary="حكاية من التاريخ"),
    dict(title="درب الصفا", author="كاتب ثالث تاريخي", page_count=436, subgenres='["رواية تاريخية"]', summary="مصر المملوكية"),
    # 20–23: poetry gifts by price (5.x)
    dict(title="أثر الفراشة", author="محمود درويش", genre="شعر", price=58.83, summary="يوميات ونصوص شعرية حديثة"),
    dict(title="روائع طاغور", author="طاغور", genre="شعر", price=57.5, summary="قصائد"),
    dict(title="الأبدية تبحث عن ساعة يد", author="أندريه بريتون", genre="شعر", price=29.99, summary="شعر حديث تجريبي"),
    dict(title="لا حد لي", author="عبد الرحمن الموكلي", genre="شعر", price=10.76, summary="قصائد حديثة"),
    # 24–27: Russian classics in English and an English short novel (40.x)
    dict(title="The Idiot", author="Fyodor Dostoevsky", page_count=732, original_language="ru", subgenres='["كلاسيكيات"]', summary="a prince in Petersburg", **EN),
    dict(title="Anna Karenina", author="Leo Tolstoy", page_count=838, original_language="ru", subgenres='["كلاسيكيات"]', summary="a woman in Russian society", **EN),
    dict(title="Of Mice and Men", author="John Steinbeck", page_count=107, original_language="en", subgenres='["كلاسيكيات"]', summary="two workers", **EN),
    dict(title="حياتي: حكاية رجل من الريف", author="أنطون تشيخوف", page_count=175, original_language="ru", subgenres='["كلاسيكيات"]', summary="شاب يغير حياته"),
    # 28–31: Saudi women novelists (49.1)
    dict(title="خمسة أصدقاء أحدهم جثة", author="سنا عبدالرحمن", publication_year=2025, original_year=2025, summary="أصدقاء وجريمة"),
    dict(title="بنت عطشة", author="أمل الفاران", publication_year=2025, original_year=2025, summary="فتاة في نجد"),
    dict(title="البحريات", author="أميمة الخميس", publication_year=2006, original_year=2006, summary="نساء في الرياض"),
    dict(title="نارنجة", author="جوخة الحارثي", publication_year=2016, original_year=2016, summary="جدة وحفيدة"),
    # 32–35: Ibn Sina (46.1), Nazism (11.2)
    dict(title="سيرة أبي علي بن سينا وشقيقه أبي الحارث", author="مؤرخ", genre="سيرة ذاتية", summary="سيرة الشيخ الرئيس ابن سينا"),
    dict(title="كتاب أمونيوس في آراء قدماء الفلاسفة", author="أمونيوس", genre="فكر", summary="آراء الفلاسفة القدماء"),
    dict(title="هندسة الروح النازية", author="مؤرخ ألماني", genre="تاريخ", keywords='["نازية", "دكتاتورية"]', summary="الدعاية في ألمانيا"),
    dict(title="صعود الأمم وانحدارها", author="مانكور أولسون", genre="فكر", summary="صعود الدول وتراجعها"),
    # 36–37: inflation (28.1)
    dict(title="الاقتصاد كما أشرحه لابنتي", author="يانيس فاروفاكيس", genre="فكر", subgenres='["اقتصاد مبسّط"]', summary="شرح مبسط للاقتصاد والمال"),
    dict(title="تونيو كروغر، يليه فوضى ومعاناة مبكرة", author="توماس مان", genre="قصص قصيرة", summary="قصص عن عائلة في ألمانيا زمن التضخم"),
    # 38–41: football for a boy of 10 (39.x)
    dict(title="لغز كرة القدم", author="مارتن فيدمارك", genre="أطفال", age_min=6, age_max=10, original_language="sv", summary="لغز حول مباراة كرة قدم مهمة"),
    dict(title="سلسلة الكون: الفضاء", author="هوم ابلييد", genre="أطفال", age_min=3, summary="الفضاء للطفل"),
    dict(title="Mr. Lemoncello's Library Olympics", author="Chris Grabenstein", genre="أطفال", age_min=8, age_max=12, summary="a library game", **EN),
    dict(title="The Lightning Thief", author="Rick Riordan", genre="يافعين", age_min=10, summary="a boy and the gods", **EN),
    # 42–47: epic fantasy for a boy of 16 (6.1)
    dict(title="أمير الضباب", author="كارلوس ثافون", genre="يافعين", age_min=12, subgenres='["فانتازيا"]', summary="ساحر شرير وأجواء غامضة"),
    dict(title="أضواء سبتمبر", author="كارلوس ثافون", genre="يافعين", age_min=12, subgenres='["فانتازيا"]', summary="ظلال وسحر"),
    dict(title="قصر منتصف الليل", author="كارلوس ثافون", genre="يافعين", age_min=12, subgenres='["فانتازيا"]', summary="أسرار في كلكتا"),
    dict(title="جم الزر وعصابة ال 13 المتوحشة", author="ميشائيل إنده", genre="يافعين", age_min=6, subgenres='["فانتازيا"]', summary="تنين وقراصنة"),
    dict(title="اسم الريح", author="باتريك روثفوس", page_count=662, subgenres='["فانتازيا ملحمية"]', summary="سحر وجامعة وبطل"),
    dict(title="سارق غبار النجوم", author="تشيلسي عبد الله", page_count=524, subgenres='["فانتازيا"]', summary="ساحر وصحراء وأساطير"),
    # 48–49: Radwa Ashour (20.2)
    dict(title="الطنطورية", author="رضوى عاشور", price=48.39, summary="اللجوء والذاكرة"),
    dict(title="حجر دافئ", author="رضوى عاشور", price=29.82, summary="أسرة مصرية"),
    # 50–51: absurd (30.2)
    dict(title="الغريب", author="ألبير كامو", subgenres='["أدب عبثي"]', summary="رجل غريب عن العالم"),
    dict(title="الصرصار", author="إيان ماكيوان", subgenres='["أدب عبثي"]', summary="حكاية ساخرة عبثية"),
    # 52–53: cats (16.1)
    dict(title="مُلصقات فوم الكبيرة - القطّة", author="دار أطفال", genre="أطفال", age_min=3, age_max=7, summary="ملصقات"),
    dict(title="حكايات القط الشقي", author="مارسيل إيميه", genre="أطفال", age_min=6, age_max=10, summary="طفلتان وحيوانات المزرعة"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن البيت والحديقة", "رواية عن الريف والزراعة",
        "قصة عن الأصدقاء", "دراسة في الشعر القديم", "رواية عن الهجرة", "كتاب عن الطبيعة"]
base = [dict(b) for b in A.list_books(only_active=False)][:len(SPEC) + 160]
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
A.embeddings.similar_to_book = lambda *a, **k: []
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
_SA = " | " + normalize("السعودية")
A.book_origins = lambda: {I[28]: _SA, I[29]: _SA, I[30]: _SA, I[31]: " | " + normalize("عمان")}
A.book_author_gender = lambda: {I[28]: "f", I[29]: "f", I[30]: "f", I[31]: "f", I[48]: "f", I[49]: "f"}
honors.load = lambda *a, **k: {"book": {}, "author": {}, "adapt": {}, "book_authors": {}, "titles": {}, "novel": {}, "book_all": {}, "adapt_all": {}}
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
PG = lambda i: _AB[i].get("page_count") or 0
PR = lambda i: _AB[i].get("price") or 0


# ================================================================ (1) the number family: pages (47.1, 3.2, 38.2, 40.2, 12.1)
_PT = [  # (messages, (most, fewest))
    (["رواية ألف صفحة وأكثر"], (None, 1000)), (["رواية ألف صفحة فما فوق"], (None, 1000)), (["ابي رواية ٥٠٠ صفحة أو أكثر"], (None, 500)),
    (["novel 1000+ pages"], (None, 1000)), (["a novel of 800 pages or more"], (None, 800)), (["at least 600 pages please"], (None, 600)),
    (["رواية على الأقل ٤٠٠ صفحة"], (None, 400)), (["ابي شي خفيف عن الأندلس", "أقصر من كذا؟ ما ابي أكثر من ٢٠٠ صفحة"], (200, None)),
    (["ما أبغى أكثر من مية وخمسين صفحة"], (150, None)), (["مو أكثر من ٣٠٠ صفحة"], (300, None)), (["I don't want anything over 250 pages"], (250, None)),
    (["nothing over 200 pages"], (200, None)), (["رواية لا تتجاوز ٢٠٠ صفحة"], (200, None)), (["٢٠٠ صفحة أو أقل"], (200, None)),
    (["ميتين صفحة بالكثير"], (200, None)), (["300 pages max"], (300, None)), (["أقصر من ١٥٠ صفحة؟"], (149, None)),
    (["something shorter than 200 pages"], (199, None)), (["رواية تحت المية صفحة"], (99, None)), (["ما ابي أقل من ٣٠٠ صفحة"], (None, 300)),
    (["Russian classic in English, under 300 pages", "ok over 300 is fine then, which is the shortest?"], (None, None)),
    (["Russian classic under 300 pages", "I meant the Russian classics you have in English, even if they're over 300 pages. Which is the shortest?"], (None, None)),
    (["رواية أقل من ٣٠٠ صفحة", "عادي لو أكثر من ٣٠٠"], (None, None)), (["رواية أقل من ٣٠٠ صفحة", "طيب عادي لو طويلة"], (None, None)),
    (["رواية أكثر من ٥٠٠ صفحة", "عادي لو أقل من ٥٠٠"], (None, None)), (["رواية تاريخية عدد صفحاتها تقريبا ٤٠٠"], (480, 320)),
    (["رواية صفحاتها حوالي ثلاثمية"], (360, 240)), (["رواية ألف صفحة وأكثر", "لا ما ابي أكثر من ٥٠٠ صفحة"], (500, None)),
    (["أقل من ٢٠٠ صفحة", "طيب ألف صفحة وأكثر"], (None, 1000)), (["أقل من ٢٠٠ صفحة", "وبرضو قصة حب"], (199, None)),
    (["بين ١٠٠ و٢٠٠ صفحة"], (200, 100)), (["أكثر من ٥٠٠ صفحة"], (None, 501)),
    # negatives: no page limit
    (["كتاب عن ألف ليلة وليلة"], (None, None)), (["ما ابي أكثر من ٥٠ ريال"], (None, None)), (["كتاب عن أكثر من ٢٠٠ سنة من التاريخ"], (None, None)),
    (["ولدي عمره ١٠ وأكثر شي يحبه الكورة"], (None, None)), (["ok under 200 pages please"], (199, None)), (["ما ابي أكثر من كتابين"], (None, None)),
    (["عادي لو أكثر من ٣٠ ريال"], (None, None))]
for msgs, want in _PT:
    ok(chat_rules.page_limit(msgs) == want, f"pages table: {msgs[-1]!r} → {want} ({chat_rules.page_limit(msgs)})", "pages")
for t, want in (("أقصر من ١٥٠ صفحة؟", None), ("something shorter than 200 pages", None), ("وش أقصر واحد؟", "shortest"), ("أقصر من كذا", "shorter")):
    ok(chat_rules.shortest_asked(t) == want, f"pages table: shortest_asked({t!r}) → {want}", "pages")
_pa = lambda m: _g(chat_rules, "pages_about54", lambda x: None)(m)
for msgs, want in ((["رواية تاريخية عدد صفحاتها تقريبا ٤٠٠"], 400), (["رواية حوالي ٣٠٠ صفحة"], 300), (["رواية أقل من ٣٠٠ صفحة"], None),
                   (["رواية حوالي ٣٠٠ صفحة", "وبرضو قصة حب"], 300)):
    ok(_pa(msgs) == want, f"pages table: about {msgs[-1]!r} → {want} ({_pa(msgs)})", "pages")
NOV = {"genres": ["رواية"]}
def _within(ids, hi, lo):
    return bool(ids) and all(PG(i) and (not hi or PG(i) <= hi) and (not lo or PG(i) >= lo) for i in ids)
for t, hi, lo, ln in (("رواية ألف صفحة وأكثر", None, 1000, "long"), ("ابي رواية ٥٠٠ صفحة أو أكثر", None, 500, "long"),
                      ("a novel of 1000 pages or more", None, 1000, "long"), ("رواية ما ابي أكثر من ٢٠٠ صفحة", 200, None, "short"),
                      ("رواية أقصر من ١٥٠ صفحة", 149, None, "short"), ("رواية ميتين صفحة بالكثير", 200, None, "short")):
    for name, pr in (("phrase", dict(NOV, unsupported_requests=[t])), ("length", dict(NOV, length=ln)), ("bare", {})):
        _r, ids, _gd, _d = run([t], language="en" if t[:1].isascii() else "ar", prefs=pr)
        ok(_within(ids, hi, lo), f"pages run ({name}): «{t}» → every book within ({[(i, PG(i)) for i in ids[:4]]})", "pages_run")
_r, ids, _gd, _d = run(["رواية ألف صفحة وأكثر"], prefs=dict(NOV, length="long"))
ok(I[2] not in ids and bool(set(ids) & IDS(0, 1, 5)), f"47.1 run: no 114-page novel of the same author rides along ({ids[:4]})", "pages_run")
_H3 = ["لا روايات ولا شعر الله يعافيك، بس ابغى شي خفيف عن تاريخ الأندلس", asst("…", [8, 10]), "أقصر من كذا؟ ما ابي أكثر من ٢٠٠ صفحة"]
for name, pr in (("round", {"genres": ["تاريخ"], "unsupported_requests": ["الأندلس", "لا يزيد عن ٢٠٠ صفحة"], "subgenres_exclude": ["رواية", "شعر"]}),
                 ("no phrase", {"genres": ["تاريخ"], "unsupported_requests": ["الأندلس"], "subgenres_exclude": ["رواية", "شعر"]})):
    _r, ids, _gd, _d = run(_H3, prefs=pr, wants_new_options=True)
    ok(_within(ids, 200, None) and bool(set(ids[:2]) & IDS(8, 9)) and "لا يقل عن" not in _gd,
       f"3.2 run ({name}): at most 200 pages, «المدرسة النصرية» / «الرمز» ({ids[:3]})", "pages_run")
_H38 = ["عطني روايه غراميه قصيره ما تطول", asst("…", [15, 14]), "أقصر من ١٥٠ صفحة؟"]
_ROM = {"genres": ["رواية"], "length": "short", "moods_include": ["romantic"]}
for name, pr, ob in (("round", dict(_ROM, unsupported_requests=["أقل من ١٥٠ صفحة"]), None), ("model order", _ROM, "shortest")):
    _r, ids, _gd, _d = run(_H38, prefs=pr, order_by=ob)
    ok(_within(ids, 149, None) and set(ids[:2]) == IDS(12, 13), f"38.2 run ({name}): the love stories under 150 ({ids[:3]})", "pages_run")
_r, ids, _gd, _d = run(_H38[:2] + [asst("…", []), "ايه دور لي رواية حب أقل من ١٥٠ صفحة"], prefs=dict(_ROM, unsupported_requests=["أقل من ١٥٠ صفحة"]),
                       wants_new_options=True)
ok(_within(ids, 149, None) and not _d.get("near_ceiling52"), f"38.3 run: «ما تطول» is no long book wished ({ids[:3]})", "pages_run")
_H40 = ["Looking for a Russian classic in English, under 300 pages", asst("…", [27]), "ok over 300 is fine then, which is the shortest?"]
for name, extra in (("compare", {"intent": "compare"}), ("recommend", {}), ("order", {"order_by": "shortest"})):
    _r, ids, _gd, _d = run(_H40, language="en", prefs={"subgenres": ["كلاسيكيات"], "original_languages": ["ru"]}, copy_language="en", **extra)
    ok(ids[:1] == [I[24]] and I[26] not in ids and "Compare the named" not in _gd, f"40.2 run ({name}): The Idiot first, never Of Mice and Men ({ids[:3]})", "pages_run")
for name, pr in (("phrase", dict(NOV, subgenres=["رواية تاريخية"], unsupported_requests=["حوالي ٤٠٠ صفحة"])), ("bare", dict(NOV, subgenres=["رواية تاريخية"]))):
    _r, ids, _gd, _d = run(["رواية تاريخية عدد صفحاتها تقريبا ٤٠٠"], prefs=pr)
    ok(set(ids[:2]) == IDS(16, 17) and _d.get("near_pages54"), f"12.1 run ({name}): about 400 → 396 / 397 first ({[(i, PG(i)) for i in ids[:3]]})", "pages_run")

# ================================================================ (1) the number family: prices (5.2–5.3; QADFIX53 49.2)
_G = "ابغى هدية لصاحبتي تحب الشعر الحديث، ميزانيتي ٣٠ ريال بس"
for msgs, want in (([_G], 30), ([_G, "طيب لو أزيد لحدود ستين؟"], 60), ([_G, "طيب لو أزيد لحدود ستين؟", "وأغلى شي تحت الستين؟"], 60),
                   ([_G, "وأغلى شي تحت الستين؟"], 60), ([_G, "لو أزيد لـ٦٠"], 60), ([_G, "طيب لين سبعين"], 70), ([_G, "طيب إلى حد ستين"], 60),
                   ([_G, "حتى خمسين عادي"], 50), ([_G, "طيب لو أزيد الميزانية لخمسين"], 50), ([_G, "طيب بحدود الخمسين"], 50), ([_G, "وتحت المية؟"], 100),
                   (["هدية ما تتعدى مية ريال"], 100), (["هدية بمئتين ريال"], 200), (["budget is 30 riyals", "ok up to 60?"], 60),
                   (["ابي هدية بعشرين ريال", "طيب وأغلى شي ممكن بحدود ٥٠؟"], 50), (["رواية بعشرين ريال", "طيب ما يتجاوز ثلاثين"], 30),
                   ([_G, "تحت الستين صفحة"], 30), ([_G, "عمرها تحت العشرين"], 30), (["رواية عن الستينات"], None), (["ابي كتاب لولدي عمره ١٠"], None),
                   (["ابي رواية بحدود ٣٠٠ صفحة"], None), ([_G, "مو مهم السعر", "طيب حتى خمسين"], None), (["كتاب عن حرب الستين"], None),
                   (["ابي رواية لحد ما تخلص"], None)):
    ok(chat_rules.price_wish(msgs)[0] == want, f"price table: {msgs[-1]!r} → {want} ({chat_rules.price_wish(msgs)[0]})", "price")
_pp = _g(chat_rules, "price_from_phrases54", lambda p, m: None)
for ph, last, want in ((["الميزانية نحو ٦٠ ريال"], "طيب لو أزيد لحدود ستين؟", 60), (["الميزانية أكثر من ٦٠ ريال"], "فوق الستين", None),
                       (["الميزانية نحو ٦٠ ريال"], "طيب وش عندك غيرها؟", None), (["حوالي ٢٠٠ صفحة"], "حوالي ٢٠٠", None)):
    ok(_pp(ph, last) == want, f"price table: the interpreter's {ph} with {last!r} → {want}", "price")
_PO = {"genres": ["شعر"], "use_cases": ["gift"]}
_A5 = asst("«الأبدية تبحث عن ساعة يد» و«لا حد لي»", [22, 23])
for q, ph in (("طيب لو أزيد لحدود ستين؟", ["الميزانية نحو ٦٠ ريال"]), ("طيب لو أزيد لحدود ستين؟", []), ("طيب لين ستين", [])):
    _r, ids, _gd, _d = run([_G, _A5, q], prefs=dict(_PO, unsupported_requests=ph), wants_new_options=True)
    ok(ids[:1] == [I[20]] and all(PR(i) <= 60 for i in ids) and "رفع ميزانيته" in _gd, f"5.2 run «{q}» {ph}: the dearer ones the raise reaches first ({[(i, PR(i)) for i in ids[:3]]})", "price_run")
_r, ids, _gd, _d = run([_G, _A5, "طيب لو أزيد لحدود ستين؟", asst("…", [20, 21]), "وأغلى شي تحت الستين؟"], prefs=dict(_PO, unsupported_requests=["الأغلى"]))
ok(ids[:1] == [I[20]] and all(PR(i) <= 60 for i in ids), f"5.3 run: the dearest under 60 ({[(i, PR(i)) for i in ids[:3]]})", "price_run")
_r, ids, _gd, _d = run([_G], prefs=_PO)
ok(bool(ids) and all(PR(i) <= 30 for i in ids) and not _d.get("near_price53"), f"5 negative: 30 alone → under 30, no raise order ({ids[:3]})", "price_run")

# ================================================================ (2) grave 49.1: a woman novelist of the new generation
for t, want in (("رواية لكاتبة سعودية من الجيل الجديد", True), ("الجيل الجديد", True), ("كاتبة سعودية شابة", True), ("young writers please", True),
                ("الأقلام الجديدة", True), ("رواية عن الشباب", False), ("رواية جديدة", False), ("ابي كتاب جديد", False), ("رواية عن صراع الأجيال", False)):
    ok(bool(_g(chat_rules, "new_generation54", lambda x: False)(t)) == want, f"49 table: «{t}» is the new generation: {want}", "newgen")
_W49 = "رواية لكاتبة سعودية من الجيل الجديد"
for name, pr, extra in (("round", {"genres": ["رواية"], "unsupported_requests": ["كاتبة", "الجيل الجديد"], "original_languages": ["ar"]}, {}),
                        ("countries", {"genres": ["رواية"], "unsupported_requests": ["كاتبة", "الجيل الجديد"]}, {"author_countries": ["السعودية"]}),
                        ("whole", {"genres": ["رواية"], "unsupported_requests": ["كاتبة سعودية من الجيل الجديد"]}, {})):
    _r, ids, _gd, _d = run([_W49], prefs=pr, **extra)
    ok(set(ids[:2]) == IDS(28, 29) and I[31] not in ids[:3] and "لا تعرض أي كتاب" not in _gd,
       f"49.1 run ({name}): the Saudi women's 2025 novels first, no «nothing» ({ids[:4]})", "newgen")
_r, ids, _gd, _d = run(["رواية لكاتبة سعودية"], prefs={"genres": ["رواية"], "original_languages": ["ar"]})
ok(set(ids) <= IDS(28, 29, 30) and bool(ids), f"49 run: «لكاتبة سعودية» with an Arabic original keeps the Saudi authors ({ids[:4]})", "newgen")

# ================================================================ (2) grave 46.1: examples named after «مثل»
for t, want in (("فيه سيرة لعالم مسلم قديم مثل ابن سينا أو الخوارزمي؟", ["ابن سينا", "الخوارزمي"]), ("علماء زي ابن رشد والفارابي", ["ابن رشد", "الفارابي"]),
                ("ابي رواية مثل الغريب", []), ("شي مثل هاري بوتر", []), ("كتاب عن الفضاء", [])):
    ok(_g(chat_rules, "example_names54", lambda x: [])(t) == [normalize(x) for x in want], f"46 table: «{t}» → {want}", "examples")
for name, pr in (("round", {"genres": ["سيرة ذاتية"], "unsupported_requests": ["علماء مسلمون", "علماء قدماء"]}), ("no kind", {"unsupported_requests": ["علماء مسلمون"]})):
    _r, ids, _gd, _d = run(["فيه سيرة لعالم مسلم قديم مثل ابن سينا أو الخوارزمي؟"], prefs=pr)
    ok(ids[:1] == [I[32]] and I[33] not in ids[:1], f"46.1 run ({name}): «سيرة أبي علي بن سينا» first ({ids[:3]})", "examples")

# ================================================================ (2) grave 11.2 (QADFIX53 13.3 back): Nazism itself
_idx = topics.index(_AB)
ok(topics.core_word("صعود النازية للحكم", _idx) == normalize("النازية"), f"11 table: «صعود النازية للحكم» falls back to Nazism ({topics.core_word('صعود النازية للحكم', _idx)})", "nazi")
ok(topics.core_word("كرة القدم السعودية", _idx) in (None, normalize("كرة القدم")), "11 table (negative, QADFIX46): a country's adjective is still no subject alone", "nazi")
_H11 = ["ودي بكتاب يحكي عن صعود هتلر للحكم", asst("…", [35]), "طيب كتاب تاريخ عن النازية نفسها مو رواية"]
for name, pr in (("round", {"genres": ["تاريخ"], "unsupported_requests": ["النازية", "صعود النازية للحكم", "النازيه"], "subgenres_exclude": ["رواية"]}),
                 ("itself", {"genres": ["تاريخ"], "unsupported_requests": ["النازية نفسها"]}), ("one", {"genres": ["تاريخ"], "unsupported_requests": ["صعود النازية للحكم"]})):
    _r, ids, _gd, _d = run(_H11, prefs=pr, wants_new_options=True)
    ok(ids[:1] == [I[34]] and I[35] not in ids[:1], f"11.2 run ({name}): «هندسة الروح النازية» first ({ids[:3]})", "nazi")
_r, ids, _gd, _d = run(["أدور كتاب عن معركة ستالينغراد", asst("…", []), "طيب كتب عن هتلر؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["هتلر"]})
ok(I[34] in ids[:2], f"13.3 run (QADFIX53, again): «هتلر» → «هندسة الروح النازية» ({ids[:3]})", "nazi")
_r, ids, _gd, _d = run(["ابي كتاب عن صعود الأمم"], prefs={"genres": ["فكر"], "unsupported_requests": ["صعود الأمم"]})
ok(I[35] in ids[:1], f"11 negative: «صعود الأمم» still finds the nations' book ({ids[:2]})", "nazi")

# ================================================================ (2) grave 28.1: a concept leads to its field
for t, want in (("التضخم", "الاقتصاد"), ("ارتفاع الأسعار والتضخم", "الاقتصاد"), ("inflation", "الاقتصاد"), ("الركود", "الاقتصاد"),
                ("الاقتصاد", None), ("كتاب عن البحر", None), ("التضخم الثقافي الاقتصاد", None), ("سعر الكتاب", None), ("الفائدة من القراءة", None),
                ("سعر الفائدة", "الاقتصاد")):
    ok(_g(topics, "field54", lambda x: None)(t) == want, f"28 table: «{t}» → {want}", "field")
for name, pr in (("round", {"unsupported_requests": ["التضخم"], "qualities": ["simple_style"]}), ("two", {"unsupported_requests": ["التضخم", "ارتفاع الأسعار"]})):
    _r, ids, _gd, _d = run(["بشرح مبسط جداً: ليش الأسعار ترتفع؟ أبي كتاب يفهمني التضخم"], prefs=pr)
    ok(ids[:1] == [I[36]] and I[37] not in ids[:1], f"28.1 run ({name}): «الاقتصاد كما أشرحه لابنتي» first, not the Mann story ({ids[:3]})", "field")

# ================================================================ (2) grave 39.1–39.2: the league is football; "Arabic books are fine too"
for t, want in (("الدوري الإنجليزي الممتاز", "كرة القدم"), ("premier league", "كرة القدم"), ("أندية الكرة الإنجليزية", "كرة القدم"), ("كأس العالم", "كرة القدم"),
                ("كرة القدم", None), ("نادي القراءة", None), ("الدوري", None), ("كتب عن البحر", None)):
    ok(_g(topics, "football54", lambda x: None)(t) == want, f"39 table: «{t}» → {want}", "football")
for t, want in (("Arabic books are fine too", False), ("Arabic is fine", False), ("arabic ones are ok as well", False), ("a short Arabic novel", True),
                ("Arabic literature please", True), ("an Arabic novel in English", True)):
    ok(chat_rules.arabic_origin_asked(t) == want, f"39 table: arabic_origin_asked({t!r}) → {want}", "football")
_H39 = ["my boy is ten, mad about the premier league. books?"]
for name, msgs, pr in (("39.1", _H39, {"unsupported_requests": ["الدوري الإنجليزي الممتاز", "أندية كرة القدم"], "audience": "children"}),
                       ("39.1 league only", _H39, {"unsupported_requests": ["الدوري الإنجليزي الممتاز"], "audience": "children"}),
                       ("39.2", _H39 + [asst("…", [40, 41]), "Arabic books are fine too"], {"unsupported_requests": ["الدوري الإنجليزي الممتاز", "كرة القدم"], "audience": "children"})):
    _r, ids, _gd, _d = run(msgs, language="en", prefs=pr, reader_age=10)
    ok(ids[:1] == [I[38]] and I[39] not in ids[:2], f"{name} run: «لغز كرة القدم» first, the picture book for 3+ not beside it ({ids[:3]})", "football")

# ================================================================ (3) medium 6.1: a boy of 16 — the young books first, then the adult-shelf epic fantasy; no 6+ book
_M6 = "ولدي ١٦ يدور رواية ملحمية: جيوش، تنين يحرق القلاع، وساحر شرير"
_P6 = {"genres": ["رواية"], "subgenres": ["فانتازيا", "فانتازيا ملحمية"], "length": "long", "unsupported_requests": ["الجيوش", "القلاع"], "audience": "young_adult"}
_r, ids, _gd, _d = run([_M6], reader_age=16, prefs=_P6)
ok(bool(set(ids) & IDS(46, 47)) and I[45] not in ids and ids[:1] and ids[0] in IDS(42, 43, 44) and "من رف الكبار" in _gd,
   f"6.1 run: young fantasy first, adult epic fantasy after (said adult shelf), no «جم الزر» 6+ ({ids[:6]})", "teen")
_r, ids, _gd, _d = run([_M6, asst("…", [42]), "ابي شي بدون محتوى كبار"], reader_age=16, prefs=dict(_P6, avoid_content=["sexual_content"]))
ok(not set(ids) & IDS(46, 47), f"6 negative: «بدون محتوى كبار» keeps the adult shelf out ({ids[:4]})", "teen")
_r, ids, _gd, _d = run(["ابي رواية فانتازيا ملحمية"], prefs={"genres": ["رواية"], "subgenres": ["فانتازيا ملحمية"]})
ok(not _d.get("teen_adult54"), "6 negative: a grown-up's request takes no teenager's order", "teen")

# ================================================================ (3) medium 1.2: «بنفس الجو» after a name; 20.2: the pronoun; 15: Arabic allowed
_ask = {"name_as_written": "أجاثا كريستي", "full_name": "أجاثا كريستي", "aliases": ["Agatha Christie"]}
for t, want in (("هي تقرا لأجاثا كريستي عادي، عندكم شي بنفس الجو؟", True), ("عندكم شي مثل أجاثا كريستي؟", True), ("أجاثا كريستي عندكم شي زيها؟", True),
                ("عندكم كتاب عن أجاثا كريستي نفسها؟", False), ("عندكم كتب أجاثا كريستي؟", False)):
    ok(bool(A.name_as_likeness(_ask, t)) == want, f"1.2 table: «{t}» names Christie as a likeness: {want}", "minor")
_sw = _g(A, "_pronoun_title_swap54", lambda *a: False)
_U20 = ["الطنطوريه موجوده؟ اللي كتبتها رضوى", "كم سعرها؟ وفيها طبعة ثانية؟"]
ok(_sw(_U20[-1], "كم سعر «حجر دافئ»؟", _U20, _AB) and not _sw(_U20[-1], "كم سعر «الطنطورية»؟", _U20, _AB)
   and not _sw("كم سعر حجر دافئ؟", "كم سعر «حجر دافئ»؟", ["ابي روايات لرضوى", "كم سعر حجر دافئ؟"], _AB),
   "20.2 table: a pronoun points at the book the visitor named, not the other one of the reply", "minor")
_r, ids, _gd, _d = run([_U20[0], asst("«الطنطورية» و«حجر دافئ»", [48, 49]), _U20[1]], intent="about_book", mentioned_titles=["حجر دافئ"],
                       prefs={"title_keywords": ["حجر دافئ"]})
ok(ids[:1] == [I[48]], f"20.2 run: «كم سعرها؟» → «الطنطورية» ({ids[:2]})", "minor")
_r, ids, _gd, _d = run(["كم سعر حجر دافئ؟"], intent="about_book", mentioned_titles=["حجر دافئ"])
ok(ids[:1] == [I[49]] and not _d.get("pronoun_title54"), "20 negative: a title said now is that title", "minor")

# ================================================================ (4) minor 30.2: the book read before; 16.1: cats and rabbits
for t, title, want in (("طيب وبعد الغريب وش أقرا؟", "الغريب", True), ("what should I read after The Stranger?", "The Stranger", True),
                       ("بعد ما خلصت الغريب ابي شي ثاني", "الغريب", True), ("الغريب موجود؟", "الغريب", False), ("ابي شي مثل الغريب", "الغريب", False)):
    ok(bool(_g(chat_rules, "read_after54", lambda *a: False)(title, t)) == want, f"30 table: «{t}» → read before: {want}", "minor")
_r, ids, _gd, _d = run(["الغريب لكامو والا المحاكمة لكافكا؟", asst("…", [50]), "طيب وبعد الغريب وش أقرا؟"], mentioned_titles=["الغريب"],
                       wants_new_options=True, prefs={"subgenres": ["أدب عبثي"]})
ok(I[50] not in ids and I[51] in ids[:2], f"30.2 run: «الغريب» is no card again, «الصرصار» instead ({ids[:3]})", "minor")
_r, ids, _gd, _d = run(["بنوتي بالصف الأول تعشق القطط والأرانب، وش يناسبها؟"], reader_age=6,
                       prefs={"genres": ["أطفال"], "unsupported_requests": ["القطط", "الأرانب"], "audience": "children"})
ok(set(ids[:2]) == IDS(52, 53), f"16.1 run: the cat books, «القطّة» too ({ids[:3]})", "minor")

# ================================================================ QADFIX54b: the replay's leftovers (deepseek's readings)
_r, ids, _gd, _d = run(_H40, language="en", prefs={"original_languages": ["ru"], "translated": "yes"}, copy_language="en")
ok(ids[:1] == [I[24]] and I[26] not in ids, f"40.2 run (replay: no kind read, «translated»): the shortest Russian classic in English ({ids[:3]})", "replay")
_r, ids, _gd, _d = run(["a short novel please"], language="en", prefs={"genres": ["رواية"], "length": "short"})
ok(bool(ids), f"40 negative: an English visitor with a plain wish still gets books ({ids[:3]})", "replay")
_sl_old = (A.second_look.needed, A.second_look.readings)
A.second_look.needed = lambda *a, **k: True
A.second_look.readings = lambda *a, **k: [{"kind": "topic", "query": "علماء المسلمين", "rewrite": "فيه كتب عن سير علماء المسلمين القدامى؟",
                                           "clarify": "فهمت إنك تبغى كتبًا عن سير علماء المسلمين"}]
try:
    CUR.clear(); CUR.update(prefs={"genres": ["سيرة ذاتية"], "unsupported_requests": ["علماء مسلمون"]}); captured.clear()
    _r = A._run_chat_looked([{"role": "user", "content": "فيه سيرة لعالم مسلم قديم مثل ابن سينا أو الخوارزمي؟"}], active=("synthetic", "no-network"))
    _sl = ((_r.get("_debug") or {}).get("second_look") or {})
    ok(any(x.get("skipped") == "drops the examples named" for x in _sl.get("readings") or [])
       and [b.get("book_id") for b in _r.get("books") or []][:1] == [I[32]],
       f"46.1 (replay): the second look's rewrite that drops «ابن سينا» is not used ({[b.get('book_id') for b in _r.get('books') or []][:2]})", "replay")
finally:
    A.second_look.needed, A.second_look.readings = _sl_old

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
