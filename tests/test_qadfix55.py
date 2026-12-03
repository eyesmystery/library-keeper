"""[QADFIX55] Fixes for the QAD round 2026-11-30 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(guard B) the reader switch — «تمام، وأنا أبي لي …»، «أما أنا فأبي …»، "and for me, …" after a child makes the visitor the reader and drops
    the child's age from the guidance and the search (36.2; the fourth return: 10-16 12.2, 10-29 17.2, 11-03 18.2); «وأنا أبيه يقرا معي»
    keeps the child;
(guard A) a subject found in no book never empties the candidates while a concrete wish holds (a kind beyond «رواية», a subgenre, a
    language, a price, pages, the reader's age, a country, a woman author, a prize, very short stories) — checked once after every path (45.1);
(numbers) compound numbers in words («ميتين وخمسين»، «ثلاث مية»، «ميتين وخمسة وعشرين»، "two hundred and fifty"), «لين N», a new bound
    with no «صفحة» while a page limit is in force, «عادي لو تتعدى شوي» (2.2–2.3);
(grave) 6.2 the angle «من وجهة نظر أصحابها» is no subject, the idea stays and its proponents' books come first; 8.1 a person named in a
    child's request: his biography from the adult shelf after the age books; 28.1 the old trade routes → the silk road;
(medium) 5.1 examples after a word for people («فلاسفة … مثلا سقراط وأفلاطون»); 10.1 «بنفس أجواء كافكا» — the far better known author
    settles it; 46.2 an Abbasid poet → the era's poets by name; 48.1 "nothing too scary" for 14 → the young shelves' spooky books first.
Every family is run on the full chat path (_run_chat_once over the synthetic catalog, the interpreter's readings given), with negatives."""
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
    # 0–3: Andalusian historical novels; 4–5: children's adventure (36.2)
    dict(title="ثلاثية غرناطة", author="رضوى عاشور", subgenres='["رواية تاريخية"]', page_count=500, summary="ثلاثة أجيال في غرناطة بعد سقوط الأندلس"),
    dict(title="فتح الأندلس", author="جرجي زيدان", subgenres='["رواية تاريخية"]', page_count=250, summary="رواية تاريخية عن فتح الأندلس"),
    dict(title="الموريسكي", author="حسن أوريد", subgenres='["رواية تاريخية"]', page_count=256, summary="موريسكي يهرب من الأندلس"),
    dict(title="خريف إشبيلية", author="كاتب أندلسي", subgenres='["رواية تاريخية"]', page_count=300, summary="إشبيلية في آخر أيام الأندلس"),
    dict(title="مغامرات في الغابة", author="كاتب أطفال", genre="أطفال", age_min=7, age_max=10, page_count=60, summary="مغامرة لصبيين في الغابة"),
    dict(title="جزيرة الكنز للصغار", author="كاتب أطفال ثان", genre="أطفال", age_min=8, age_max=11, page_count=80, summary="مغامرة بحرية وكنز"),
    # 6–11: crime novels by pages (2.2)
    dict(title="حكاية بسيطة", author="كاتب أول", subgenres='["بوليسية"]', page_count=96, summary="جريمة في بلدة"),
    dict(title="شمس منتصف الليل", author="كاتب ثاني", subgenres='["بوليسية"]', page_count=166, summary="تحقيق في جريمة قتل"),
    dict(title="دراسة في القرمزي", author="آرثر كونان دويل", subgenres='["بوليسية"]', page_count=184, summary="شرلوك هولمز وجريمة"),
    dict(title="لكل ما له", author="كاتب ثالث", subgenres='["بوليسية"]', page_count=200, summary="محقق وجريمة غامضة"),
    dict(title="علامة الأربعة", author="آرثر كونان دويل", subgenres='["بوليسية"]', page_count=206, summary="هولمز وكنز"),
    dict(title="بلا رؤوس", author="كاتب رابع", subgenres='["بوليسية"]', page_count=310, summary="جريمة متسلسلة"),
    # 12–15: short stories (45.1)
    dict(title="قصص رعب قصيرة جدا", author="مترجم", genre="قصص قصيرة", page_count=96, summary="مختارات من القصص القصيرة جدًا المعروفة بالقصة الومضة"),
    dict(title="أحلام فترة النقاهة", author="نجيب محفوظ", genre="قصص قصيرة", page_count=150, summary="نصوص قصيرة جدًا كتبها محفوظ في سنواته الأخيرة"),
    dict(title="صدى النسيان", author="نجيب محفوظ", genre="قصص قصيرة", page_count=120, summary="اثنتان وعشرون قصة عن الحارة"),
    dict(title="مجموعة البحر", author="قاص", genre="قصص قصيرة", page_count=200, summary="قصص عن البحر والصيادين"),
    # 16–20: communism (6.2)
    dict(title="المعبود الذي هوى: آراء في الشيوعية", author="مجموعة", genre="فكر", keywords='["شيوعية", "خيبة"]', summary="كتاب في نقد الشيوعية وإخفاق التطبيق"),
    dict(title="ماركسية القرن العشرين", author="روجيه غارودي", genre="فكر", keywords='["ماركسية", "اشتراكية"]', summary="يدعو غارودي إلى ماركسية منفتحة، كتاب يعبّر عن فكر ماركسي"),
    dict(title="قراءة ماركس", author="جيجيك", genre="فكر", keywords='["ماركس", "رأسمالية"]', summary="تفسير لنقد ماركس للاقتصاد السياسي، كتاب فلسفي بتوجه ماركسي"),
    dict(title="موت الفلسفة", author="فيلسوف", genre="فكر", summary="أسئلة الفلسفة المعاصرة"),
    dict(title="العقل المعتقل", author="ميووش", genre="فكر", keywords='["الشيوعية", "الحرية"]', summary="كتبه بعد انشقاقه عن الحكم الشيوعي"),
    # 21–22: trade routes (28.1)
    dict(title="التاريخ الكامل لطريق الحرير", author="مؤرخ صيني", genre="تاريخ", keywords='["تجارة", "آسيا", "طريق"]', summary="قصة طريق الحرير وتبادل السلع"),
    dict(title="الإسلام في شرق إفريقيا", author="مؤرخ", genre="تاريخ", summary="جذور الاستعمار الديني في شرق إفريقيا"),
    # 23–26: Greek philosophers (5.1)
    dict(title="أربع وعشرون ساعة من حياة سقراط", author="ساندرين ألكسندر", genre="فكر", summary="يوم في حياة الفيلسوف اليوناني"),
    dict(title="جمهورية أفلاطون", author="أفلاطون", genre="فكر", summary="محاورة في العدالة والدولة"),
    dict(title="كتاب أمونيوس في آراء قدماء الفلاسفة", author="أمونيوس", genre="فكر", summary="آراء الفلاسفة القدماء"),
    dict(title="الفلاسفة والحب: الحب من سقراط إلى سيمون دي بوفوار", author="ماري لومونييه", genre="فكر", summary="الحب عند الفلاسفة"),
    # 27–31: Kafka (10.1)
    dict(title="المحاكمة", author="فرانز كافكا", summary="رجل يحاكم بلا تهمة في عالم كابوسي", subgenres='["أدب عبثي"]'),
    dict(title="القلعة", author="فرانز كافكا", summary="مساح يحاول دخول القلعة", subgenres='["أدب عبثي"]'),
    dict(title="المسخ", author="فرانز كافكا", summary="رجل يستيقظ حشرة", subgenres='["أدب عبثي"]'),
    dict(title="أرنوب الصغير", author="سينثيا كافكا", genre="أطفال", age_min=3, summary="أرنب صغير"),
    dict(title="الغريب", author="ألبير كامو", summary="رجل غريب عن العالم في جو عبثي", subgenres='["أدب عبثي"]'),
    # 32–33: Abbasid poetry (46.2)
    dict(title="ديوان الحلاج ويليه كتاب الطواسين", author="منصور حلاج", genre="شعر", subgenres='["شعر صوفي"]', summary="شعر في العشق الإلهي"),
    dict(title="أنا بدوي دمي", author="شاعر حديث", genre="شعر", summary="قصائد حديثة"),
    # 34–37: horror for 14 (48.1)
    dict(title="Mexican Gothic", author="Silvia Moreno-Garcia", keywords='["Horror", "Gothic"]', summary="gothic horror in a mansion", **EN),
    dict(title="كتاب المقبرة", author="نيل غايمان", genre="يافعين", age_min=10, keywords='["أشباح", "مقبرة"]', summary="طفل تربيه أشباح المقبرة"),
    dict(title="الأطفال الزجاجيون", author="كريستينا أولسون", genre="يافعين", age_min=9, summary="منزل قديم وأمور غريبة، رواية غموض مخيفة قليلًا"),
    dict(title="رواية رعب للكبار", author="كاتب رعب", subgenres='["رعب"]', keywords='["رعب"]', summary="رعب دموي في قرية"),
    # 38–39: Messi (8.1)
    dict(title="ميسي: القصة الكاملة", author="غيّم بالاغي", genre="سيرة ذاتية", summary="سيرة اللاعب الأرجنتيني ليونيل ميسي"),
    dict(title="لغز كرة القدم", author="مارتن فيدمارك", genre="أطفال", age_min=6, age_max=10, summary="لغز حول مباراة كرة قدم مهمة"),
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
A.book_origins = lambda: {}
A.book_author_gender = lambda: {}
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
KID = ("القارئ طفل", "The reader is a child")


# ================================================================ (guard B) the reader switch (36.2; 10-16 12.2, 10-29 17.2, 11-03 18.2)
_rs = _g(chat_rules, "reader_switch55", lambda t: False)
for t, want in (("تمام، وأنا أبي لي رواية تاريخية عن الأندلس", True), ("حلو، وأنا أبغى رواية تاريخية", True), ("أما أنا فأبي رواية تاريخية", True),
                ("شكرًا، أنا أبي رواية تاريخية لي", True), ("وبالنسبة لي أنا ابي رواية", True), ("زين، ولي أنا رواية تاريخية", True),
                ("and for me, a thriller please", True), ("ok and something for me: a historical novel", True), ("ممتاز، وأنا بعد ابي رواية", True),
                ("وأنا أبيه يقرا معي رواية", False), ("وأنا أبي له رواية ثانية", False), ("ابي لي قصة لولدي", False), ("رشح لي شي ثاني له", False),
                ("وأنا أبي لي قصة أقراها له قبل النوم", False), ("انا ما ابي شي مخيف", False), ("and for him, something with dinosaurs", False),
                ("رواية عن الأندلس", False)):
    ok(bool(_rs(t)) == want, f"reader table: «{t}» → the visitor himself: {want}", "reader")
_C9 = "ولدي ٩ سنين يبي قصص مغامرات"
_PA = {"genres": ["رواية"], "subgenres": ["رواية تاريخية"], "unsupported_requests": ["الأندلس"]}
for t in ("تمام، وأنا أبي لي رواية تاريخية عن الأندلس", "حلو، وأنا أبغى رواية تاريخية عن الأندلس", "أما أنا فأبي رواية تاريخية عن الأندلس",
          "ممتاز، وأنا بعد ابي رواية تاريخية عن الأندلس", "طيب وأنا؟ ابي لي رواية تاريخية عن الأندلس", "عمري ٤٠ وابي رواية تاريخية عن الأندلس"):
    for name, pr in (("adult", dict(_PA, audience="adult")), ("none", dict(_PA))):
        _r, ids, _gd, _d = run([_C9, asst("…", [4]), t], prefs=pr)
        ok(bool(set(ids[:3]) & IDS(0, 1, 2, 3)) and not any(k in _gd for k in KID) and I[4] not in ids,
           f"36.2 run ({name}) «{t}»: the Andalusian novels for the visitor, no child ({ids[:4]})", "reader")
_r, ids, _gd, _d = run(["my son is 9 and loves adventure stories", asst("…", [4]), "and for me, a historical novel about al-Andalus please"], language="en",
                       prefs=_PA)
ok(bool(set(ids[:3]) & IDS(0, 1, 2, 3)) and not any(k in _gd for k in KID), f"36.2 run (en): «for me» is the visitor ({ids[:4]})", "reader")
for t in ("وأنا أبيه يقرا معي رواية مغامرات", "وأنا أبي له قصة ثانية"):
    _r, ids, _gd, _d = run([_C9, asst("…", [4]), t], prefs={"genres": ["أطفال"], "audience": "children"}, reader_age=9)
    ok(any(k in _gd for k in KID) and not set(ids) & IDS(0, 1, 2, 3), f"36 negative «{t}»: the boy still reads ({ids[:3]})", "reader")

# ================================================================ (numbers) compound numbers and a bound with no «صفحة» (2.2–2.3)
C180 = "ابي رواية بوليسية ما تتعدى مية وثمانين صفحة"
for msgs, want in (([C180], (180, None)), ([C180, "عادي لو تتعدى شوي، بس مو أكثر من ميتين وخمسين"], (250, None)),
                   ([C180, "عادي لو تتعدى شوي، بس مو أكثر من ميتين وخمسين", "وأطول وحدة تحت الميتين وخمسين؟"], (250, None)),
                   ([C180, "طيب لين ميتين وخمسين"], (250, None)), ([C180, "عادي لو تتعدى شوي"], (225, None)), ([C180, "مو أكثر من مئتين وخمسين"], (250, None)),
                   ([C180, "ما ابي أكثر من ثلاثمية"], (300, None)), ([C180, "لا يزيد عن ثلاث مية"], (300, None)),
                   (["رواية ما تتعدى مئتين وخمسين صفحة"], (250, None)), (["رواية ما تتعدى ميتين وخمسة وعشرين صفحة"], (225, None)),
                   (["رواية مو أكثر من مية وخمسة وعشرين صفحة"], (125, None)), (["رواية ألف وخمسمية صفحة وأكثر"], (None, 1500)),
                   (["رواية ثلاثمية وخمسين صفحة أو أقل"], (350, None)), (["رواية فوق الخمسمية صفحة"], (None, 501)), (["رواية ثلاث مية صفحة أو أكثر"], (None, 300)),
                   (["رواية أقل من أربع مية صفحة"], (399, None)), (["رواية تقريبا خمسمية وخمسين صفحة"], (660, 440)), (["رواية ما تتعدى ألف ومية صفحة"], (1100, None)),
                   (["رواية ألفين صفحة وأكثر"], (None, 2000)), (["a novel under two hundred and fifty pages"], (249, None)),
                   (["a novel, nothing over three hundred pages"], (300, None)), (["a novel of at least one thousand five hundred pages"], (None, 1500)),
                   (["a novel around four hundred pages"], (480, 320)), (["no more than two hundred fifty pages please"], (250, None)),
                   (["رواية بين مية وخمسين وميتين صفحة"], (200, 150)), (["رواية من مية لين ميتين وخمسين صفحة"], (250, 100)),
                   (["ابي رواية ٢٥٠ صفحة بالكثير"], (250, None)), (["رواية ما تتعدى ميتين وخمسين"], (None, None)),
                   (["ابي هدية بمية وخمسين ريال"], (None, None)), ([C180, "وبمية وخمسين ريال؟"], (180, None)), ([C180, "ولدي عمره خمسطعش سنة"], (180, None)),
                   (["كتاب عن ألف ليلة وليلة"], (None, None)), (["رواية عن حرب الثلاث مية سنة"], (None, None))):
    ok(chat_rules.page_limit(msgs) == want, f"numbers table: {msgs[-1]!r} → {want} ({chat_rules.page_limit(msgs)})", "numbers")
for t, w in (("ميتين وخمسة وعشرين", "225"), ("ثلاث مية", "300"), ("ثلاثة آلاف", "3000"), ("two hundred and fifty", "250"), ("twenty five", "25"),
             ("مية عام من العزلة", "100 عام من العزله"), ("خمسة وعشرين", "25"), ("ألف وخمسمية", "1500"), ("one two three", "1 2 3"), ("ستطعش", "16")):
    ok(chat_rules.num_canon(t) == w, f"numbers table: num_canon({t!r}) → {w} ({chat_rules.num_canon(t)})", "numbers")
_POL = {"genres": ["رواية"], "subgenres": ["بوليسية"], "length": "short"}
for t, hi, ph in (("عادي لو تتعدى شوي، بس مو أكثر من ميتين وخمسين", 250, ["حد أقصى ٢٥٠ صفحة"]), ("عادي لو تتعدى شوي، بس مو أكثر من ميتين وخمسين", 250, []),
                  ("طيب لين ميتين وخمسين", 250, []), ("ما ابي أكثر من ثلاثمية", 300, [])):
    _r, ids, _gd, _d = run([C180, asst("…", [6, 7]), t], prefs=dict(_POL, unsupported_requests=ph))
    ok(bool(ids) and all(0 < PG(i) <= hi for i in ids) and bool(set(ids) & IDS(8, 9, 10)), f"2.2 run «{t}» {ph}: ≤ {hi}, the 184–206 ones in ({[(i, PG(i)) for i in ids[:5]]})", "numbers")
_H2 = [C180, asst("…", [6, 7]), "عادي لو تتعدى شوي، بس مو أكثر من ميتين وخمسين", asst("…", [6, 7]), "وأطول وحدة تحت الميتين وخمسين؟"]
_r, ids, _gd, _d = run(_H2, prefs=dict(_POL, unsupported_requests=["250 صفحة كحد أقصى"]), order_by="longest")
ok(ids[:1] == [I[10]] and I[11] not in ids, f"2.3 run: the longest under 250 is 206 ({[(i, PG(i)) for i in ids[:3]]})", "numbers")

# ================================================================ (guard A) a subject found nowhere + a concrete wish (45.1)
for t, want in (("قصص قصيرة جدًا، القصة صفحة أو صفحتين", True), ("ابي قصص ومضة", True), ("very short stories please", True), ("flash fiction", True),
                ("رواية قصيرة", False), ("قصص قصيرة", False), ("رواية قصيرة جدا", False)):
    ok(bool(_g(chat_rules, "very_short55", lambda x: False)(t)) == want, f"guardA table: «{t}» very short stories: {want}", "guardA")
_VS = "قصص قصيرة جدًا، القصة صفحة أو صفحتين"
for name, pr in (("round", {"genres": ["قصص قصيرة"], "length": "short", "unsupported_requests": ["القصة صفحة أو صفحتين"]}),
                 ("word", {"genres": ["قصص قصيرة"], "unsupported_requests": ["صفحتين"]}), ("bare", {"genres": ["قصص قصيرة"]})):
    _r, ids, _gd, _d = run([_VS], prefs=pr)
    ok(set(ids[:2]) == IDS(12, 13) and "لا تعرض أي كتاب" not in _gd, f"45.1 run ({name}): the very short collections first, never «nothing» ({ids[:3]})", "guardA")
for t, pr, want in (("ديوان شعر عن القطارات البخارية القديمة", {"genres": ["شعر"], "unsupported_requests": ["القطارات البخارية القديمة"]}, IDS(32, 33)),
                    ("رواية بوليسية عن سكة الحديد المهجورة", {"genres": ["رواية"], "subgenres": ["بوليسية"], "unsupported_requests": ["سكة الحديد المهجورة"]}, None)):
    _r, ids, _gd, _d = run([t], prefs=pr)
    ok(bool(ids) and (want is None or set(ids) <= want) and "لا تعرض أي كتاب" not in _gd, f"guardA run «{t}»: the kind kept, never «nothing» ({ids[:3]})", "guardA")
_r, ids, _gd, _d = run(["رواية تدور أحداثها في شهر أكتوبر في مدينة سدني الكورية"], prefs={"genres": ["رواية"], "unsupported_requests": ["مدينة سدني الكورية"]})
ok(not ids and "لا تعرض أي كتاب" in _gd, f"guardA negative: a bare «رواية» + a subject found nowhere is still «ما لقينا» (Ibrahim 2026-10-13) ({ids[:3]})", "guardA")


# ================================================================ (grave) 6.2 the angle; 28.1 the trade routes; 8.1 a person for a child
for t, want in (("وفيه كتاب يعرضها من وجهة نظر أصحابها مو ينتقدها؟", True), ("كتاب بقلم أصحابها", True), ("ابي شي مو ينتقدها", True),
                ("from the inside, by its supporters", True), ("كتاب عن الشيوعية", False), ("ابي كتاب ينتقد الشيوعية", False)):
    ok(bool(_g(chat_rules, "angle_within55", lambda x: False)(t)) == want, f"6 table: «{t}» the proponents' angle: {want}", "angle")
_H6 = ["ابي افهم الشيوعية كفكرة", asst("…", [16, 20])]
_Q6 = "وفيه كتاب يعرضها من وجهة نظر أصحابها مو ينتقدها؟"
for name, pr in (("round", {"genres": ["فكر"], "unsupported_requests": ["الشيوعية", "وجهة نظر مؤيدي الشيوعية"]}),
                 ("angle only", {"genres": ["فكر"], "unsupported_requests": ["وجهة نظر أصحابها"]}), ("supporters", {"genres": ["فكر"], "unsupported_requests": ["مؤيدي الشيوعية"]})):
    _r, ids, _gd, _d = run(_H6 + [_Q6], prefs=pr, wants_new_options=True)
    ok(set(ids[:2]) == IDS(17, 18) and I[16] not in ids[:3] and "مؤيدي." not in _gd and "يعرضها أصحابها" in _gd,
       f"6.2 run ({name}): Garaudy / «قراءة ماركس» first, the idea kept ({ids[:4]})", "angle")
for t, want in (("طرق التجارة القديمة", "طريق الحرير"), ("تجارة التوابل", "طريق الحرير"), ("ancient trade routes", "طريق الحرير"), ("طريق البخور", "طريق الحرير"),
                ("طريق الحرير", None), ("التجارة الإلكترونية", None), ("طرق الطبخ", None)):
    ok(topics.field54(t) == want, f"28 table: «{t}» → {want}", "trade")
for t, pr in (("أبحث عن كتاب يحكي قصة البهارات وطرق التجارة القديمة", {"genres": ["تاريخ"], "unsupported_requests": ["البهارات", "طرق التجارة القديمة"]}),
              ("كتاب عن طرق التجارة القديمة", {"unsupported_requests": ["طرق التجارة القديمة"]})):
    _r, ids, _gd, _d = run([t], prefs=pr)
    ok(ids[:1] == [I[21]], f"28.1 run «{t}»: «التاريخ الكامل لطريق الحرير» first ({ids[:3]})", "trade")
for t, want in (("ليونيل ميسي", True), ("ميسي", True), ("الدوري الإنجليزي", False)):
    ok(bool(_g(topics, "football_person55", lambda x: False)(t)) == want, f"8 table: «{t}» a player: {want}", "person")
for t, pr in (("ولدي ١١ سنة مجنون برشلونة وميسي، وش عندكم يناسبه؟", {"genres": ["أطفال"], "unsupported_requests": ["كرة القدم", "برشلونة", "ليونيل ميسي"], "audience": "children"}),
              ("ولدي ١٠ يحب ميسي", {"unsupported_requests": ["ميسي"], "audience": "children"})):
    _r, ids, _gd, _d = run([t], prefs=pr, reader_age=11)
    ok(ids[:1] == [I[39]] and I[38] in ids and "رف الكبار" in _gd and I[38] in [b.get("book_id") for b in _r.get("books") or []],
       f"8.1 run «{t}»: the age book first, Messi's life after it with the adult shelf said, and its card shown ({ids[:3]})", "person")
_r, ids, _gd, _d = run(["ولدي ١١ يحب قصص المغامرات"], prefs={"genres": ["أطفال"], "unsupported_requests": ["المغامرات"], "audience": "children"}, reader_age=11)
ok(I[38] not in ids and not _d.get("kid_person55"), f"8 negative: no person named, no adult biography ({ids[:3]})", "person")
_r, ids, _gd, _d = run(["ولدي ١١ يحب ميسي", asst("…", [39]), "عادي حتى لو للكبار، المهم يكون عن ميسي"], prefs={"unsupported_requests": ["ميسي"]}, wants_new_options=True)
ok(ids[:1] == [I[38]], f"8.2 run: «المهم يكون عن ميسي» → his life story first ({ids[:3]})", "person")

# ================================================================ (medium) 5.1 examples; 10.1 Kafka; 46.2 Abbasid; 48.1 mild horror
_kn = lambda x: normalize(x) in {normalize(w) for w in ("سقراط", "أفلاطون")}
for t, want in (("كتاب يعرّفني بفلاسفة اليونان، مثلا سقراط وأفلاطون", ["سقراط", "افلاطون"]), ("ابي كتاب مثل سقراط", []),
                ("سيرة لعالم مسلم مثل ابن سينا أو الخوارزمي", ["ابن سينا", "الخوارزمي"]), ("فلاسفة مثلا الحب والحرب", [])):
    ok(chat_rules.example_names54(t, known=_kn) == [normalize(x) for x in want], f"5 table: «{t}» → {want} ({chat_rules.example_names54(t, known=_kn)})", "examples")
for name, pr in (("round", {"genres": ["فكر"], "unsupported_requests": ["فلسفة", "فلاسفة اليونان", "سقراط", "أفلاطون"]}),
                 ("bare", {"genres": ["فكر"], "unsupported_requests": ["فلاسفة اليونان"]})):
    _r, ids, _gd, _d = run(["أبحث عن كتاب يعرّفني بفلاسفة اليونان، مثلا سقراط وأفلاطون"], prefs=pr)
    ok(set(ids[:2]) == IDS(23, 24) and I[25] not in ids[:2], f"5.1 run ({name}): Socrates' and Plato's books first ({ids[:3]})", "examples")
_AK = {"name_as_written": "كافكا", "full_name": "فرانز كافكا", "aliases": ["فرانز كافكا", "Franz Kafka"], "mode": "similar",
       "style": {"known": True, "formats": ["novel"], "subgenres": ["أدب عبثي"], "moods": ["dark"], "pace": "slow", "length": "short", "themes": []}}
_r, ids, _gd, _d = run(["أبي شي بنفس أجواء كافكا، غرابة وكوابيس"], prefs={}, author_request=_AK)
ok(not _d.get("author_gate") and "سينثيا" not in (_r.get("reply") or ""), f"10.1 run: «بنفس أجواء كافكا» → a likeness, no «فرانز ولا سينثيا؟» ({ids[:3]})", "kafka")
_r, ids, _gd, _d = run(["عندكم كتب كافكا؟"], prefs={}, author_request=dict(_AK, mode="works", full_name="", aliases=[]))
ok(bool(_d.get("author_gate")) or bool(ids), "10 negative: «كتب كافكا» (works, no full name) is left to the gate as before", "kafka")
for t in ("طيب ديوان لشاعر عباسي ثاني؟", "ابي شعر عباسي", "an Abbasid poet's diwan please"):
    ok(bool(_g(chat_rules, "era_poets55", lambda x: None)(t)), f"46 table: «{t}» an era of poetry", "era")
ok(not _g(chat_rules, "era_poets55", lambda x: None)("رواية عن العصر العباسي"), "46 table (negative): a novel about the Abbasid age is no poetry era", "era")
for t in ("طيب ديوان لشاعر عباسي ثاني؟", "عندكم ديوان لشاعر عباسي؟"):
    _r, ids, _gd, _d = run(["عندكم ديوان المتنبي؟", asst("…", []), t], language="en" if t[:1].isascii() else "ar",
                           prefs={"genres": ["شعر"], "subgenres": ["شعر عباسي"]}, wants_new_options=True)
    ok(ids[:1] == [I[32]] and "عصر الشاعر" in _gd, f"46.2 run «{t}»: «ديوان الحلاج» first ({ids[:3]})", "era")
for t, want in (("I'm 14 and I like horror but nothing too scary", True), ("ولدي يحب الرعب بس مو مخيف كثير", True), ("رعب خفيف", True),
                ("I love scary books", False), ("رواية رعب", False)):
    ok(bool(_g(chat_rules, "mild_scare55", lambda x: False)(t)) == want, f"48 table: «{t}» mild: {want}", "mild")
for name, pr in (("round", {"genres": ["يافعين"], "subgenres": ["رعب"], "weight_exclude": ["intense"], "audience": "young_adult"}),
                 ("plain", {"subgenres": ["رعب"], "audience": "young_adult"})):
    _r, ids, _gd, _d = run(["I'm 14 and I like horror but nothing too scary"], language="en", prefs=pr, reader_age=14)
    ok(bool(ids) and ids[0] in IDS(35, 36) and I[34] not in ids[:2], f"48.1 run ({name}): the young shelf's spooky books first ({ids[:3]})", "mild")
_r, ids, _gd, _d = run(["I'm 30 and I like horror but nothing too scary"], language="en", prefs={"subgenres": ["رعب"]})
ok(not _d.get("mild55"), "48 negative: a grown-up's mild horror takes no young-shelf order", "mild")

# ================================================================ QADFIX55b: the replay's leftovers (deepseek's readings)
_r, ids, _gd, _d = run(["I'm 14 and I like horror but nothing too scary"], language="en",
                       prefs={"subgenres": ["رعب"], "moods_exclude": ["dark"], "weight_exclude": ["heavy", "intense"], "audience": "young_adult"})
ok(bool(ids) and ids[0] in IDS(35, 36) and I[34] not in ids[:2] and bool(IDS(35, 36) & {b.get("book_id") for b in _r.get("books") or []}),
   f"48.1 (replay: no reader age read): the young shelf's spooky books first, and their cards shown ({ids[:3]})", "replay")
_r, ids, _gd, _d = run(["ولدي ١١ سنة مجنون برشلونة وميسي، وش عندكم يناسبه؟"], prefs={"unsupported_requests": ["كرة القدم", "برشلونة"], "audience": "children"},
                       reader_age=11)
ok(I[38] in ids and "رف الكبار" in _gd, f"8.1 (replay: «ميسي» dropped by the interpreter): his life story still after the age books ({ids[:3]})", "replay")
_r, ids, _gd, _d = run(["ولدي ١١ مجنون مغامرات وكنوز"], prefs={"unsupported_requests": ["الكنوز"], "audience": "children"}, reader_age=11)
ok(I[38] not in ids and not _d.get("kid_person55"), f"8 negative (replay): no person in the message, no biography ({ids[:3]})", "replay")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
