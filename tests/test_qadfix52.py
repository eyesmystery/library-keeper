"""[QADFIX52] Fixes for the QAD round 2026-11-27 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 35.3–35.4 an English historical novel under 100 SAR, «تدور في زمن قديم» then «فترة أقرب» → «none» twice, no card (a time said
    relatively is an era wish, never a subject; the English shelf's "Historical" keyword is the historical kind; a subject with no book never
    empties the answer when the language / price / kind still hold);
(2) grave 3.1 school life for a girl of the 2nd intermediate → «مدرسة الحمقى» (adult) again (QADFIX51 36.2 returned): the young readers'
    and children's shelves' school books come first for a reader of school age;
(3) grave 4.1 «انسان آلي يحاول يفهم مشاعر البشر» → «ما لقيت» + «أمل» (QADFIX51 5.1 returned): «انسان آلي» without the article is an
    artificial mind in the visitor's words, and the second look's «روبوت» is his own word (QADFIX40 dropped it);
(4) medium 30.1 (the Oscars are not recorded), 36.2 (a reply left starting «أو …»; «يشبهه» for a missing book carries its kind), 18.2
    ("doesn't have to be in English"; Italy and «shorter than shown» kept), 9.2 («وصفات» is no «وصف»; «الطبخ السعودي» is no author's
    country), 40.2 («لنفس العمر» keeps the child);
(5) minor 5.2 («عادي لو بالانجليزي»), 31.3 («نفس الموضوع»), 39.1 (a teenager's age chips), 50.2 (a long book under a ceiling).
Every family table is run on the full chat path (_run_chat_once over the synthetic catalog, the interpreter's readings given), not on the
helper alone, with negatives."""
import json, os, re, sys, time
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import chat_rules
from keyword_prefs import normalize
P = F = 0
FAM = {}
def ok(cond, msg, fam=None):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)
    if fam:
        FAM.setdefault(fam, [0, 0])[0 if cond else 1] += 1

_g = lambda mod, name, default: getattr(mod, name, default)
era = _g(A, "era_rel52", lambda p: None)
school = _g(A, "school_frame52", lambda p: False)
lifted = _g(A, "lang_lifted52", lambda t: None)
cuisine = _g(A, "cuisine_country52", lambda t: False)
okinds = _g(A, "outside_kinds52", lambda o: set())
EN = dict(language="en", original_language="en")
H = '["Historical", "Literary"]'
SPEC = [
    # 0–4: an artificial mind (4.1)
    dict(title="Klara and the Sun", author="Kazuo Ishiguro", keywords='["Sci-Fi", "AI", "Humanity", "Love"]', **EN,
         summary="كلارا صديقة آلية صُنعت لتؤنس الأطفال، عن الحب وما يجعل الإنسان إنسانًا"),
    dict(title="مدينة القديس أوغسطين", author="فيصل الأحمر", keywords='["ديستوبيا"]', summary="مستقبل تديره أنظمة الذكاء الاصطناعي ويُعاد فيه تعليم البشر الحب"),
    dict(title="أمل", author="جيلبير سينويه", summary="تحولات البشر وعلاقتهم بالحياة والمشاعر"),
    dict(title="الإنسان إلى أين", author="كاتب فكر", genre="فكر", summary="الإنسان إلى أين يمضي في عالم سريع"),
    dict(title="الطريق إلى القمر", author="كاتب قمر", summary="رحلة الإنسان إلى القمر، ويدعو الإنسان إلى محبة الناس"),
    # 5–10: English historical novels under 100 (35.x)
    dict(title="Matrix", author="Lauren Groff", keywords='["Historical", "Nuns", "Medieval"]', price=73.95, summary="دير في إنجلترا في العصور الوسطى", **EN),
    dict(title="A Gentleman in Moscow", author="Amor Towles", keywords='["Historical", "Russia", "Hotel"]', price=73.95, summary="كونت محتجز في فندق بموسكو", **EN),
    dict(title="The Remains of the Day", author="Kazuo Ishiguro", keywords='["Historical", "England", "Duty"]', price=73.95, summary="كبير خدم يستعيد حياته", **EN),
    dict(title="Rules of Civility", author="Amor Towles", keywords='["Historical", "New-York", "1930s"]', price=73.95, summary="نيويورك في الثلاثينات", **EN),
    dict(title="Everything I Never Told You", author="Celeste Ng", keywords='["Family", "Secrets"]', price=73.95, summary="عائلة في أوهايو وأسرارها", **EN),
    dict(title="الكاشف", author="كاتب كاشف", subgenres='["رواية تاريخية"]', price=21.34, summary="رواية تمزج التاريخ بالخيال"),
    # 11–16: school life for a young reader (3.1)
    dict(title="Wonder", author="R. J. Palacio", genre="أطفال", age_min=8, age_max=12, keywords='["Middle-Grade", "Kindness", "School"]', **EN,
         summary="أوغي يدخل المدرسة لأول مرة"),
    dict(title="Anna and the French Kiss", author="Stephanie Perkins", genre="يافعين", age_min=12, keywords='["YA", "Romance", "Boarding-school"]', **EN,
         summary="طالبة في مدرسة داخلية بباريس"),
    dict(title="One of Us Is Lying", author="Karen M. McManus", genre="يافعين", age_min=14, keywords='["YA", "Mystery", "High-School"]', **EN,
         summary="خمسة طلاب في الحجز المدرسي"),
    dict(title="مدرسة الحمقى", author="ساشا سوكولوف", subgenres='["رواية تجريبية"]', summary="رواية تجريبية يرويها فتى في مدرسة خاصة"),
    dict(title="الجنة", author="ميكو كاواكامي", summary="طالبان يتعرضان للتنمر في المدرسة"),
    dict(title="تاريخ المدرسة النصرية بغرناطة", author="رشيد العفاقي", genre="تاريخ", summary="تاريخ مدرسة علمية في غرناطة"),
    # 17–19: adapted English novels (30.1)
    dict(title="حياة باي", author="يان مارتل", original_language="en", goodreads_ratings_count=1600000, summary="فتى في قارب مع نمر"),
    dict(title="فرانكشتاين", author="ماري شيلي", original_language="en", goodreads_ratings_count=500000, summary="عالم يصنع مخلوقًا"),
    dict(title="ضوضاء بيضاء", author="دون ديليلو", original_language="en", goodreads_ratings_count=100000, summary="عائلة وسحابة سامة"),
    # 20–22: like Harry Potter, for a teenager (36.2)
    dict(title="أمير الضباب", author="كارلوس ثافون", genre="يافعين", age_min=12, subgenres='["فانتازيا"]', summary="ساحر وأجواء غامضة"),
    dict(title="قضية ست الحسن", author="كاتب تحقيق", subgenres='["رواية بوليسية"]', summary="تحقيق في جريمة"),
    dict(title="لغز عملية السلمندر", author="يورن لير هورست", genre="يافعين", age_min=10, subgenres='["لغز"]', summary="مغامرة تحقيق"),
    # 23–25: recipes (9.2)
    dict(title="وصفات طعام بسيطة", author="كاتبة وصفات", genre="قصص قصيرة", summary="قصص عن المطبخ والوصفات"),
    dict(title="100 مليون عام من الطعام", author="ستيفن لي", genre="علوم", summary="مطابخ الشعوب وثقافة الطعام"),
    dict(title="البرق والبريد", author="عبد الرحمن المعمر", genre="أدب", summary="يصف فيه الكاتب صفات الأشواق ونوادرها"),
    # 26–28: the prophets for a child (40.2)
    dict(title="سلسلة قصص الأنبياء", author="وفاء السبيل", genre="أطفال", age_min=1, age_max=5, summary="قصص الأنبياء المصورة للأطفال"),
    dict(title="أنبياء الله", author="كاتب أنبياء", genre="دين", summary="قصص الأنبياء للكبار"),
    dict(title="أصلي مع ماما", author="فيء موسى", genre="أطفال", age_min=3, age_max=6, summary="طفلة تقلد أمها في الصلاة"),
    # 29–33: Italy, a slow love story (18.x)
    dict(title="الاحتقار", author="ألبرتو مورافيا", page_count=253, subjects='["إيطاليا"]', summary="زواج يتصدع في روما بإيطاليا"),
    dict(title="People We Meet On Vacation", author="Emily Henry", page_count=384, subgenres='["رومانسية"]', **EN, summary="صديقان في إجازات"),
    dict(title="الموت في البندقية", author="توماس مان", page_count=120, subjects='["إيطاليا"]', summary="كاتب في البندقية بإيطاليا"),
    dict(title="ثلاثة جياد", author="أري دي لوكا", page_count=127, subjects='["إيطاليا"]', summary="رجل إيطالي وحب جديد"),
    dict(title="The Love Hypothesis", author="Ali Hazelwood", page_count=336, subgenres='["رومانسية"]', **EN, summary="باحثة وأستاذ"),
    # 34–37: long novels (50.x)
    dict(title="الدون الهادئ", author="ميخائيل شولوخوف", page_count=2141, summary="ملحمة أهل الدون"),
    dict(title="رواية ٧٨٠ صفحة", author="كاتب طويل", page_count=780, summary="ملحمة عائلية"),
    dict(title="رواية ٧٢٠ صفحة", author="كاتب أطول", page_count=720, summary="رحلة عبر قرن"),
    dict(title="رواية ٤٣٢ صفحة", author="كاتب متوسط", page_count=432, summary="حكاية خفيفة"),
    # 38–40: the fall of Granada, translated (31.3)
    dict(title="المنظري الغرناطي", author="غييرمو غوثالبيس", genre="تاريخ", original_language="es", translator="مترجم", summary="قائد غادر غرناطة بعد سقوط غرناطة"),
    dict(title="مختصر تاريخ الأندلس", author="شريف سامي", genre="تاريخ", summary="تاريخ الأندلس حتى سقوط غرناطة"),
    dict(title="مفاتيح اورشليم القدس", author="ريمون ستامبولي", genre="تاريخ", original_language="fr", translator="مترجم", summary="العلاقات بين الفرنجة ومصر"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن البيت والحديقة", "رواية عن الريف والزراعة",
        "قصة عن الأصدقاء", "كتاب عن الاقتصاد والمال", "دراسة في الشعر الحديث", "رواية عن الهجرة"]
base = [dict(b) for b in A.list_books(only_active=False)][:len(SPEC) + 160]
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
A.embeddings.similar_to_book = lambda *a, **k: []
HP = {"title": "هاري بوتر وحجر الفيلسوف", "author": "ج. ك. رولينغ", "year": 1997, "genres": ["Fantasy", "Fiction", "Young Adult", "Magic"],
      "subjects": ["ساحر"], "summary": "ساحر صغير يكتشف إرثه السحري في مدرسة للسحر", "in_our_stock": False}
A.outside_books.lookup = lambda title, *a, **k: dict(HP) if "بوتر" in normalize(title or "") or "potter" in str(title).lower() else None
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
RESP = {}
def respond(conv, facts_json, guidance, *a, **k):
    facts = json.loads(facts_json); captured.append({"facts": facts, "guidance": guidance})
    if RESP:
        return dict(RESP)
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
A.book_origins = lambda: {I[25]: normalize("السعودية")}
FILM = {I[17]: "حياة باي (2012)", I[18]: "Frankenstein (1931)", I[19]: "الضوضاء البيضاء (2022)"}
A.honors.matches_adaptation = lambda bid, kind, *a, **k: ([f"فيلم «{FILM[bid]}»"] if bid in FILM and kind in ("film", "screen", "any") else [])


def run(msgs, language="ar", register=None, **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language, register_msgs=register)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


def asst(text, idx):
    return {"role": "assistant", "content": text, "book_ids": [I[i] for i in idx]}


IDS = lambda *ks: {I[k] for k in ks}


# ================================================================ (3) family «an artificial mind in the visitor's words» (4.1; QADFIX51 5.1 returned)
AI = IDS(0, 1)
_AIW = ["ابغى قصة عن انسان آلي يحاول يفهم مشاعر البشر", "ابغى قصة عن انسان الي يحاول يفهم مشاعر البشر", "رواية عن إنسان آلي",
        "قصة عن الانسان الالي", "رواية عن رجل آلي", "ابي رواية عن روبوت يتعلم الحب", "رواية عن آلة تفكر", "قصة عن انسانة آلية تحب",
        "رواية عن بشر آليين", "ابي قصة عن روبوط", "a novel about a robot who learns to feel", "a story about a machine that thinks",
        "ابي رواية عن انسان آلي"]
for t in _AIW:
    ok(topics.ai_said51(t), f"4 table: «{t}» names an artificial mind", "ai")
for t in ("رواية عن رحلة الانسان الى القمر", "كتاب الإنسان إلى أين", "قصة رجل الى البحر", "ابي رواية عن انسان الي يحب البحر", "آلة موسيقية"):
    ok(not topics.ai_said51(t), f"4 table (negative): «{t}» is no artificial mind", "ai")
_idx = topics.index(_AB)
for k, want in ((0, True), (1, True), (3, False), (4, False)):
    ok(bool(topics.match(["الذكاء الاصطناعي"], I[k], _idx)[0]) == want, f"4 table: the record «{_AB[I[k]]['title']}» is on an artificial mind: {want}", "ai")
for t in _AIW[:10]:
    phr = t.split(" عن ", 1)[-1]
    for name, pr in (("whole", {"genres": ["رواية"], "unsupported_requests": [phr]}),
                     ("split", {"genres": ["رواية"], "unsupported_requests": ["الروبوتات", "المشاعر البشرية"]}),
                     ("no kind", {"unsupported_requests": [phr]})):
        _r, ids, _gd, _d = run([t], prefs=pr)
        ok(bool(set(ids[:2]) & AI) and I[2] not in ids[:1], f"4.1 run ({name}): «{t}» → an artificial mind first ({ids[:3]})", "ai_run")
    # the second look's rewrite «روبوت» of what he wrote: his own word (QADFIX40 dropped it as the rewrite's)
    _r, ids, _gd, _d = run(["أبغى قصة عن روبوت يحاول يفهم مشاعر البشر."], register=[t],
                           prefs={"genres": ["رواية"], "unsupported_requests": ["الروبوتات", "المشاعر البشرية"]})
    ok(bool(set(ids[:2]) & AI) and not _d.get("second_look_added40"), f"4.1 run (rewrite): «{t}» → robots kept ({ids[:3]})", "ai_run")
_r, ids, _gd, _d = run(["ابي رواية عن رحلة الانسان الى القمر"], prefs={"genres": ["رواية"], "unsupported_requests": ["رحلة الانسان الى القمر"]})
ok(not set(ids[:2]) & AI, f"4 negative run: «رحلة الإنسان إلى القمر» is no robot ({ids[:3]})", "ai_run")
_r, ids, _gd, _d = run(["طيب عطني كتاب عن الإسعافات الأولية والتعامل مع الطوارئ"], register=["طيب عطني كتاب عن الإسعافات الأولية"],
                       prefs={"unsupported_requests": ["الإسعافات الأولية", "الطوارئ"]})
ok("الطوارئ" not in str((_d.get("reference") or {}).get("topic_phrases")), "4 negative (QADFIX40 kept): a rewrite's own new subject still goes", "ai_run")
ok(topics.core_word("انسان آلي يحاول يفهم مشاعر البشر", _idx) == "الذكاء الاصطناعي", "4: the whole phrase found nowhere falls back to the mind itself", "ai")

# ================================================================ (1) family «a time said relatively is no subject» (35.3–35.4; QADFIX25 49.1 / QADFIX51 26.1)
for p, want in (("زمن قديم", "old"), ("تدور في زمن قديم", "old"), ("أيام زمان", "old"), ("الزمن القديم", "old"), ("فترة أقرب", "recent"),
                ("فترة تاريخية أقرب", "recent"), ("فترة أحدث", "recent"), ("زمن أقدم", "old"), ("عصور قديمة", "old"), ("قديمة", "old"),
                ("زمان", "old"), ("حقبة قديمة", "old"), ("an older period", "old"), ("long ago", "old"), ("a more recent period", "recent"),
                ("olden days", "old"), ("ancient times", "old"),
                # negatives: subjects
                ("الزمن", None), ("العصور الوسطى", None), ("العصر العباسي", None), ("تاريخ قديم", None), ("السفر عبر الزمن", None),
                ("الحرب", None), ("أقرب", None), ("time travel", None), ("the medieval period", None), ("مدينة قديمة", None)):
    ok(era(p) == want, f"35 table: «{p}» → {want} ({era(p)})", "era")
HIST = IDS(5, 6, 7, 8)
_M1 = "زوجتي تعشق الروايات اللي تدور في زمن قديم، ابي اهديها شي ما يتعدى ١٠٠ ريال"
_M2 = "بس هي تحب تقرا بالانجليزي، فيه شي بالانجليزي بنفس الميزانية؟"
_M3 = "لا ابيها تاريخية فعلًا، تدور في زمن قديم"
_M4 = "طيب فترة أقرب عادي، المهم بالانجليزي وتحت ١٠٠"
_A1, _A2 = asst("«الكاشف»", [10]), asst("«Everything I Never Told You»", [9])
_A3 = asst("ما لقيت لك رواية تاريخية بالإنجليزية تدور في زمن قديم. تقبل فترة أقرب؟", [])
_P35 = {"genres": ["رواية"], "use_cases": ["gift"], "audience": "adult"}
for name, msgs, pr in (
        ("35.2", [_M1, _A1, _M2], dict(_P35, subgenres=["رواية تاريخية"])),
        ("35.3", [_M1, _A1, _M2, _A2, _M3], dict(_P35, subgenres=["تاريخية"], unsupported_requests=["زمن قديم", "ميزانية لا تتعدى ١٠٠ ريال"])),
        ("35.3 no kind", [_M1, _A1, _M2, _A2, _M3], dict(_P35, unsupported_requests=["تدور في زمن قديم"])),
        ("35.4", [_M1, _A1, _M2, _A2, _M3, _A3, _M4], dict(_P35, subgenres=["رواية تاريخية"], unsupported_requests=["فترة تاريخية أقرب"])),
        ("35.4 bare", [_M1, _A1, _M2, _A2, _M3, _A3, _M4], dict(_P35, unsupported_requests=["فترة أقرب"])),
        ("fresh أيام زمان", ["ابي رواية بالانجليزي تدور أيام زمان"], {"genres": ["رواية"], "unsupported_requests": ["أيام زمان"]}),
        ("fresh زمن بعيد", ["ابي رواية بالانجليزي احداثها في زمن بعيد"], {"genres": ["رواية"], "unsupported_requests": ["زمن بعيد"]})):
    _r, ids, _gd, _d = run(msgs, copy_language="en", prefs=pr, wants_new_options=len(msgs) > 1)
    ok(bool(set(ids[:2]) & HIST) and I[9] not in ids[:2] and "ولا تعرض أي كتاب" not in _gd,
       f"35 run {name}: the English historical novels ({ids[:4]})", "era_run")
    if name.startswith("35.3") or name.startswith("35.4"):
        ok(all(_AB[i].get("price", 99) <= 100 for i in ids) and "ما نسجّل زمن أحداث كل رواية" in _gd,
           f"35 run {name}: under 100, the era said in the guidance as no subject", "era_run")
_r, ids, _gd, _d = run(["an English historical novel set in an older period"], language="en", copy_language="en",
                       prefs={"genres": ["رواية"], "subgenres": ["رواية تاريخية"], "unsupported_requests": ["older period"]})
ok(bool(set(ids[:2]) & HIST), f"35 run (en): an older period → the historical novels ({ids[:4]})", "era_run")
ok(A.matching_subgenres(_AB[I[5]], {"subgenres": ["تاريخية"]}) and A.matching_subgenres(_AB[I[6]], {"subgenres": ["رواية تاريخية"]})
   and not A.matching_subgenres(_AB[I[9]], {"subgenres": ["رواية تاريخية"]}), "35: the keyword \"Historical\" is the historical kind", "era_run")
_r, ids, _gd, _d = run(["ابي كتاب عن الزمن"], prefs={"unsupported_requests": ["الزمن"]})
ok(not _d.get("era52") and "الزمن" in (_d.get("reference") or {}).get("topic_phrases", []), "35 negative: «كتاب عن الزمن» stays a subject", "era_run")
# the general rule: a subject with no book keeps the books of the language / price / kind asked (with «none about it» said first)
_r, ids, _gd, _d = run(["ابي رواية تاريخية بالانجليزي عن الفايكنج تحت ١٠٠ ريال"], copy_language="en",
                       prefs={"genres": ["رواية"], "subgenres": ["رواية تاريخية"], "unsupported_requests": ["الفايكنج"]})
ok(bool(set(ids[:2]) & HIST) and "ما لقينا بين كتبنا المتوفرة كتابًا عن «الفايكنج»" in _gd and "ولا تعرض أي كتاب" not in _gd,
   f"35 general: no book on the Vikings → the English historical novels, «none on it» said ({ids[:3]})", "era_run")
_r, ids, _gd, _d = run(["ابي رواية تدور أحداثها عن الفايكنج"], prefs={"genres": ["رواية"], "unsupported_requests": ["الفايكنج"]})
ok("ولا تعرض أي كتاب" in _gd and not ids, "35 general negative (Ibrahim 2026-10-13): a novel and a subject only → «none», a question", "era_run")

# ================================================================ (2) family «school life for a reader of school age: the young shelves first» (3.1; QADFIX51 36.2)
for p, want in (("يوميات الطالبات", True), ("المدرسة", True), ("الحياة المدرسية", True), ("الصحبة في المدرسة", True), ("طالبات المدرسة", True),
                ("الطلاب", True), ("middle school students", True), ("school", True), ("طالبات في مدرسة داخلية", True),
                ("الصداقة", False), ("تاريخ المدارس", False), ("الحب", False), ("يوميات", False), ("المدرسة الوجودية", False)):
    ok(bool(school(p)) == want, f"3 table: «{p}» is school life: {want}", "school")
YOUNG = IDS(11, 12, 13)
ADULT = IDS(14, 15, 16)
for name, msgs, lang, kw in (
        ("3.1", ["بنت اخوي في ثاني متوسط تدور قصص عن يوميات الطالبات والصحبة في المدرسة"], "ar",
         dict(prefs={"genres": ["رواية"], "unsupported_requests": ["يوميات الطالبات", "الصداقة", "المدرسة"], "audience": "young_adult"}, reader_age=14)),
        ("3.1 one phrase", ["بنت اخوي في ثاني متوسط تدور قصص عن يوميات الطالبات والصحبة في المدرسة"], "ar",
         dict(prefs={"genres": ["رواية"], "unsupported_requests": ["يوميات الطالبات والصحبة في المدرسة"], "audience": "young_adult"}, reader_age=14)),
        ("3.1 no age", ["بنت اخوي تدور قصص عن المدرسة والصحبة"], "ar",
         dict(prefs={"genres": ["رواية"], "unsupported_requests": ["المدرسة", "الصداقة"], "audience": "young_adult"})),
        ("1st intermediate", ["ولدي في أول متوسط يبي رواية عن الحياة المدرسية"], "ar",
         dict(prefs={"genres": ["رواية"], "unsupported_requests": ["الحياة المدرسية"], "audience": "young_adult"}, reader_age=12)),
        ("secondary", ["بنتي بالثانوي تبي قصة عن المدرسة والصاحبات"], "ar",
         dict(prefs={"unsupported_requests": ["المدرسة", "الصاحبات"], "audience": "young_adult"}, reader_age=16)),
        ("middle school (en)", ["my niece is in middle school and wants a novel about school friends"], "en",
         dict(prefs={"genres": ["رواية"], "unsupported_requests": ["school friends"], "audience": "young_adult"}, reader_age=13)),
        ("boarding school", ["بنتي ١٤ تبي رواية عن طالبات في مدرسة داخلية"], "ar",
         dict(prefs={"genres": ["رواية"], "unsupported_requests": ["طالبات في مدرسة داخلية"], "audience": "young_adult"}, reader_age=14)),
        ("a boy of 10", ["ولدي عمره ١٠ يبي قصة عن الطلاب في المدرسة"], "ar",
         dict(prefs={"genres": ["أطفال"], "unsupported_requests": ["الطلاب في المدرسة"], "audience": "children"}, reader_age=10))):
    _r, ids, _gd, _d = run(msgs, language=lang, **kw)
    ok(bool(ids) and ids[0] in YOUNG and not set(ids[:2]) & ADULT, f"3 run {name}: the young shelves' school books first ({ids[:4]})", "school_run")
_r, ids, _gd, _d = run(["بنت اخوي في ثاني متوسط تدور قصص عن المدرسة"], prefs={"genres": ["رواية"], "unsupported_requests": ["المدرسة"],
                                                                                   "audience": "young_adult"}, reader_age=14)
ok(I[11] not in ids[:3] or _AB[I[11]]["age_max"] >= 14, "3: Wonder (8–12) not first for 14 — her age holds", "school_run")
_r, ids, _gd, _d = run(["ابي رواية عن مدرسة غريبة"], prefs={"genres": ["رواية"], "unsupported_requests": ["المدرسة"]})
ok(not _d.get("school_young52"), f"3 negative: a grown-up's school novel → no young path ({ids[:3]})", "school_run")
_r, ids, _gd, _d = run(["ابي كتاب عن تاريخ المدرسة النصرية"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["المدرسة النصرية"]})
ok(ids[:1] == [I[16]] and not _d.get("school_young52"), f"3 negative: the history of a school → the history book ({ids[:2]})", "school_run")

# ================================================================ (4) medium 30.1: the Oscars are not recorded
for t, want in (("فيلم أخذ أوسكار", True), ("باوسكار", True), ("فاز بالأوسكار", True), ("an Oscar-winning film", True), ("the Academy Award", True),
                ("فيلم مشهور", False), ("جائزة بوكر", False)):
    ok(bool(_g(A, "_FILM_AWARD52", re.compile(r"(?!x)x")).search(" " + " ".join(normalize(t.replace("-", " ")).split()).lower() + " ")) == want, f"30 table: «{t}» names the Oscars: {want}", "oscar")
for name, pr in (("recorded", {"genres": ["رواية"], "unsupported_requests": ["فيلم فاز بأوسكار"], "original_languages": ["en"], "adaptation": "film"}),
                 ("awards any", {"genres": ["رواية"], "awards": ["any"], "original_languages": ["en"], "adaptation": "film"}),
                 ("باوسكار", {"genres": ["رواية"], "unsupported_requests": ["باوسكار"], "original_languages": ["en"], "adaptation": "film"})):
    _r, ids, _gd, _d = run(["أبي رواية أصلها إنجليزي وصار منها فيلم أخذ أوسكار"], prefs=pr)
    ok(ids[:3] == [I[17], I[18], I[19]] and "ما نسجّل جوائز الأفلام" in _gd and "باوسكار" not in _gd,
       f"30.1 run ({name}): the adapted novels, best known first, the Oscars said unrecorded ({ids[:3]})", "oscar")

# ================================================================ (4) medium 36.2: «يشبهه» for a missing book; a reply left starting «أو»
ok(okinds(HP) == {"فانتازيا"} and okinds({"genres": ["Fiction", "Biography"]}) == set(), "36 table: the outside record's kinds", "like")
_C36 = asst("هاري بوتر بالإنجليزي غير متوفر عندنا حاليًا.", [])
_REF36 = [{"title": "هاري بوتر", "author": "ج. ك. رولينغ", "relation": "similar", "known": True, "themes": ["صداقة"]}]
_r, ids, _gd, _d = run(["Harry Potter النسخة الإنجليزية متوفرة؟", _C36, "طيب شي يشبهه للمراهقين بالعربي؟"], prefs={"genres": ["يافعين"], "audience": "young_adult"},
                       mentioned_titles=["هاري بوتر"], references=_REF36, wants_new_options=True)
ok(ids[:1] == [I[20]] and I[21] not in ids[:2], f"36.2 run: like Harry Potter for a teenager → «أمير الضباب» first ({ids[:3]})", "like")
RESP.update(reply="أرشّح لك «البرق والبريد» أشعارًا ونوادر. أو «لغز عملية السلمندر» مغامرة تحقيق لليافعين. تميل للغموض أو للمغامرة؟",
            show_book_ids=[I[25], I[22]], suggestions=[], unanswered="")
_r, ids, _gd, _d = run(["ولدي ١٣ يبي قصة تحقيق"], prefs={"genres": ["يافعين"], "subgenres": ["لغز"], "audience": "young_adult"}, reader_age=13)
_rep = _r.get("reply") or ""
ok(I[25] in (_d.get("dropped_ids") or []) and not re.match(r"\s*(?:أو|او)\s", _rep) and "«لغز عملية السلمندر»" in _rep,
   f"36.2: the dropped book's sentence goes and the reply does not start with «أو» ({_rep[:50]})", "like")
RESP.update(reply="I'd suggest «البرق والبريد». Or «لغز عملية السلمندر», a young mystery. Which do you prefer?")
_r, ids, _gd, _d = run(["a mystery for my son of 13"], language="en", prefs={"genres": ["يافعين"], "subgenres": ["لغز"], "audience": "young_adult"}, reader_age=13)
ok(not re.match(r"\s*Or\s", _r.get("reply") or ""), f"36.2 (en): no reply left starting «Or» ({(_r.get('reply') or '')[:40]})", "like")
RESP.clear()

# ================================================================ (4) medium 18.2: a copy language lifted; Italy and «shorter» kept
for t, want in (("Something shorter, and it doesn't have to be in English", "en"), ("doesn't have to be in English", "en"), ("مو لازم بالانجليزي", "en"),
                ("مو شرط انجليزي", "en"), ("not necessarily English", "en"), ("وعادي لو بالانجليزي", "en"), ("حتى لو انجليزي", "en"),
                ("مو لازم بالعربي", "ar"), ("ابيها بالانجليزي", None), ("in English please", None), ("مو لازم رواية", None)):
    # an allowance («عادي لو / حتى لو انجليزي») still names the copy language for wanted_edition (QAD5 ج1 / م1, QADFIX5 #3 kept);
    # only the chat path leaves it unnarrowed (the 5.2 run below)
    _allow = _g(A, "lang_allowed52", lambda t: None)(t)
    ok(lifted(t) == want and (want is None or (A.wanted_edition(t, "en") == want if _allow else A.wanted_edition(t, "en") is None)),
       f"18 table: «{t}» lifts the copy language: {want}", "lang")
for t, want in (("وعادي لو بالانجليزي", "en"), ("حتى لو انجليزي", "en"), ("ابي وحدة ولو انجليزي", "en"), ("fine if it's in English", "en"),
                ("مو لازم بالانجليزي", None), ("doesn't have to be in English", None), ("ابيها بالانجليزي", None)):
    ok(_g(A, "lang_allowed52", lambda t: None)(t) == want, f"18 table: «{t}» is an allowance only: {want}", "lang")
_r, ids, _gd, _d = run(["I want a slow-burn love story set somewhere in Italy", asst("Contempt; People We Meet On Vacation", [29, 30]),
                        "Something shorter, and it doesn't have to be in English"], language="en", wants_new_options=True,
                       prefs={"genres": ["رواية"], "subgenres": ["رومانسية"], "length": "short", "unsupported_requests": ["إيطاليا"]})
ok(set(ids[:2]) <= IDS(31, 32) and "copies in English" not in _gd, f"18.2 run: shorter than 253, in Italy, any language ({ids[:3]})", "lang")
_r, ids, _gd, _d = run(["بنتي ١٣ تحب السحر والتنانين", asst("«أمير الضباب»", [20]), "تبي تنانين أكثر، وعادي لو بالانجليزي"], reader_age=13,
                       prefs={"genres": ["يافعين"], "subgenres": ["فانتازيا"], "unsupported_requests": ["تنانين"], "audience": "young_adult"})
ok(_d.get("lang_lifted52") == "en" and "نسخًا باللغة الإنجليزية" not in _gd, "5.2 run: «عادي لو بالانجليزي» asks no English-only copies", "lang")

# ================================================================ (4) medium 9.2: a recipe is only a recipe; a cuisine's country is no author's
for w in ("وصفات", "الوصفات", "وصفة", "بالوصفات"):
    ok(not topics.stems(w) & {"وصف", "صفات", "صفه"}, f"9 table: «{w}» is no «وصف / صفات»", "recipe")
ok("وصف" in topics.stems("ووصف") or "وصف" in topics.stems("الوصف"), "9 table (negative): «الوصف» keeps its own stem", "recipe")
for t, want in (("عندكم كتب عن الطبخ السعودي والأكلات الشعبية؟", True), ("كتاب وصفات للطبخ السعودي", True), ("ابي كتاب عن الأكل المغربي", True),
                ("a book on Moroccan cooking", True), ("رواية لكاتب سعودي عن الطبخ السعودي", False), ("ابي رواية سعودية", False),
                ("كتب كاتبات سعوديات", False)):
    ok(bool(cuisine(t)) == want, f"9 table: «{t}» names a cuisine by its country: {want}", "recipe")
_r, ids, _gd, _d = run(["عندكم كتب عن الطبخ السعودي والأكلات الشعبية؟", asst("«100 مليون عام من الطعام»", [24]), "طيب ما عندكم كتاب وصفات طبخ نفسه؟"],
                       prefs={"unsupported_requests": ["الطبخ السعودي", "الأكلات الشعبية", "وصفات"]}, author_countries=["السعودية"])
ok(I[25] not in ids and I[23] in ids[:2] and _d.get("cuisine52") == ["السعودية"], f"9.2 run: the recipe book, never «البرق والبريد» ({ids[:3]})", "recipe")
_r, ids, _gd, _d = run(["ابي رواية لكاتب سعودي عن الطبخ السعودي"], prefs={"genres": ["رواية"], "unsupported_requests": ["الطبخ"]}, author_countries=["السعودية"])
ok(not _d.get("cuisine52"), "9 negative: a Saudi writer asked → the author's country stays", "recipe")

# ================================================================ (4) medium 40.2: «لنفس العمر» keeps the child
for t, want in (("وشي عن قصص الأنبياء لنفس العمر؟", True), ("وفيه شي لنفس السن؟", True), ("something for the same age?", True), ("وكتب علوم لها", True),
                ("وشي عن قصص الأنبياء؟", False), ("ابي كتاب لي", False)):
    ok(A.child_said(t) == want, f"40 table: «{t}» is for the child named before: {want}", "same_age")
_r, ids, _gd, _d = run(["كتاب للأطفال يعلمهم الوضوء والصلاة", asst("«أصلي مع ماما»", [28]), "وشي عن قصص الأنبياء لنفس العمر؟"],
                       prefs={"genres": ["دين", "سيرة نبوية"], "unsupported_requests": ["الأنبياء"], "audience": "children"})
ok(not (_d.get("audience_question")) and ids[:1] == [I[26]], f"40.2 run: no «للطفل ولا للكبار؟» — the children's prophets' stories ({ids[:2]})", "same_age")
_r, ids, _gd, _d = run(["كتاب للأطفال يعلمهم الوضوء والصلاة", asst("«أصلي مع ماما»", [28]), "وشي عن قصص الأنبياء؟"],
                       prefs={"genres": ["دين", "سيرة نبوية"], "unsupported_requests": ["الأنبياء"], "audience": "children"})
ok(_d.get("audience_question") == "دين", "40 negative: nothing said of the reader → the question is still asked", "same_age")

# ================================================================ (5) minor 31.3 «نفس الموضوع», 39.1 a teenager's ages, 50.2 a long book under a ceiling
_r, ids, _gd, _d = run(["ودي افهم كيف انتهى حكم المسلمين في غرناطة", asst("«مختصر تاريخ الأندلس» و«المنظري الغرناطي»", [39, 38]),
                        "فيه شي مترجم عن نفس الموضوع؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["سقوط غرناطة"], "translated": "yes"},
                       wants_new_options=True)
ok(I[40] not in ids and _d.get("same_subject52"), f"31.3 run: «نفس الموضوع» keeps the subject — no book on the Franks ({ids[:3]})", "minor")
_r, ids, _gd, _d = run(["ابي رواية لبنتي المراهقة"], prefs={"genres": ["رواية"], "audience": "young_adult"})
ok(_d.get("age_question") and "عمرها ١٤ سنة" in (_r.get("suggestions") or []) and not any("٤ سنوات" in c for c in _r.get("suggestions") or []),
   f"39.1 run: a teenager's age chips ({_r.get('suggestions')})", "minor")
_r, ids, _gd, _d = run(["ابي رواية لبنتي"], prefs={"genres": ["رواية"], "audience": "children"})
ok(any("٤ سنوات" in c for c in _r.get("suggestions") or []), "39 negative: no teenager said → the usual chips", "minor")
_r, ids, _gd, _d = run(["مسافر وابي رواية طويلة اعيش معها أسبوعين", asst("«الدون الهادئ»", [34]), "شي أخف من كذا، ما يتعدى ٨٠٠ صفحة"],
                       prefs={"genres": ["رواية"], "weight_include": ["light"]}, wants_new_options=True)
ok(ids[:2] == [I[35], I[36]], f"50.2 run: the longest under 800 first — 780 / 720 ({ids[:3]})", "minor")
_r, ids, _gd, _d = run(["ابي رواية ما تتعدى ٣٠٠ صفحة"], prefs={"genres": ["رواية"]})
ok(not _d.get("near_ceiling52"), "50 negative: a ceiling with no long wish before → no «close to N» order", "minor")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
