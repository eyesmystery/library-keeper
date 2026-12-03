"""[QADFIX51] Fixes for the QAD round 2026-11-26 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 26.1 «روايات عربية تحولت مسلسلات رمضانية» → «ولا كتابًا تحوّل إلى مسلسل» (a word describing the screen work is no subject; a subject
    no adapted book is about never hides the adapted books);
(2) grave 33.1 «رواية من الخمسينات أو الستينات لكاتب عراقي» → «none» while a 1965 novel is in stock (decades said together are their union);
(3) grave 36.2 a high-school girl, «رومانسي او عن المدرسة» → «تاريخ المدرسة النصرية بغرناطة» (school life for a young reader is a story's
    frame — the stories and the young shelves — and "High-school" in the English keywords is it);
(4) grave 5.1 «رواية عن ذكاء اصطناعي يعيش مع عائلة ويتعلم يحبهم» → two family novels (an artificial mind is one word of the subject — AI ~
    robot ~ «الذكاء الاصطناعي»; it governs the kind; «العائلة» after «يعيش مع» describes it);
(5) medium 2.2–2.3 («ولدي صار ١٥» is an age; a parent narrowing his own subject to teenagers stays the reader), 4.2–4.3 (the shortest «of all
    the winners»), 9.1 (a series with no position and no year: its order is said to be unknown), 19.2–19.3 (an author's «short» one = her
    shortest), 27.2 (the kitchen / food), 31.1 (watching the stars is astronomy), 35.1 (insects lead to the ant, the bee …);
(6) minor 43.2 («بحدود ٦٠٠ صفحة» is about 600); QADFIX50 41.1 («عبدالمحسن» joined finds «عبد المحسن»).
The family tables carry wordings (Arabic / English) with negatives each."""
import json, os, re, sys, time
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import chat_rules
import authors
from keyword_prefs import normalize
P = F = 0
FAM = {}
def ok(cond, msg, fam=None):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)
    if fam:
        FAM.setdefault(fam, [0, 0])[0 if cond else 1] += 1

_g = lambda mod, name, default: getattr(mod, name, default)
screen_desc = _g(A, "screen_desc51", lambda *a, **k: False)
gaps = _g(A, "decade_gaps51", lambda t: [])
school_frame = _g(A, "school_frame51", lambda p: False)
ai_said = _g(topics, "ai_said51", lambda t: False)
ai_ctx = _g(A, "ai_context51", lambda *a, **k: False)
star = _g(A, "stargazing51", lambda *a, **k: False)
all_win = _g(A, "all_winners51", lambda t: False)
Y = time.localtime().tm_year

# ---------------------------------------------------------------- synthetic catalog (records shortened from data/library.db 2026-11-26, on
# prototype ids) + neutral filler
ALL, ZAY, BADR = "إيزابيل الليندي", "جرجي زيدان", "بدر بن عبد المحسن"
ZS = "روايات تاريخ الإسلام"
SPEC = [
    # 0–5: Arabic novels and Ramadan (26.x)
    dict(title="واحة الغروب", author="بهاء طاهر", original_year=2006, summary="ضابط منفي إلى واحة سيوة"),
    dict(title="ذات", author="صنع الله إبراهيم", original_year=1992, summary="حياة امرأة مصرية عبر عقود"),
    dict(title="غراميات شارع الأعشى", author="بدرية البشر", original_year=2013, summary="بنات حي في الرياض"),
    dict(title="أفراح القبة", author="نجيب محفوظ", original_year=1981, summary="فرقة مسرحية وأسرارها"),
    dict(title="حكايات رمضانية", author="كاتب رمضان", subjects='["رمضان"]', summary="طقوس شهر رمضان في حي قديم"),
    dict(title="ليالي رمضان في القاهرة", author="كاتب ليالي", subjects='["رمضان"]', summary="رمضان في القاهرة القديمة"),
    # 6–10: Iraqi novels by year (33.1)
    dict(title="النخلة والجيران", author="غائب طعمة فرمان", original_year=1965, summary="فقراء محلة في بغداد"),
    dict(title="رواية بغدادية قديمة", author="كاتب بغدادي", original_year=1955, summary="بغداد في زمن مضى"),
    dict(title="الرجع البعيد", author="فؤاد التكرلي", original_year=1975, summary="عائلة بغدادية"),
    dict(title="فرانكشتاين في بغداد", author="أحمد سعداوي", original_year=2013, summary="كائن من أشلاء الضحايا"),
    dict(title="رواية مصرية من الستينات", author="كاتب مصري", original_year=1962, summary="حارة مصرية"),
    # 11–15: school and manga (36.x)
    dict(title="I Wanna Be Your Girl Vol. 1", author="Umi Takase", genre="قصص مصورة", language="en", original_language="ja", age_min=12,
         keywords='["Manga", "Romance", "Cross-dressing", "High-school", "Comedy"]', summary="صديقتا طفولة في المدرسة الثانوية"),
    dict(title="تاريخ المدرسة النصرية بغرناطة", author="رشيد العفاقي", genre="تاريخ", summary="تاريخ مدرسة علمية في غرناطة"),
    dict(title="مسرات صغيرة: مدرسة الحياة", author="مدرسة الحياة", genre="تطوير ذاتي", summary="متع الحياة اليومية"),
    dict(title="ألترامان ج1", author="إييتشي شيميزو", genre="قصص مصورة", original_language="ja", age_min=12, keywords='["أكشن", "أبطال خارقون"]',
         summary="مانغا عن بطل خارق"),
    dict(title="مدرسة الحمقى", author="ساشا سوكولوف", summary="رواية تجريبية عن فتى في مدرسة خاصة"),
    # 16–21: an artificial mind and families (5.1)
    dict(title="Klara and the Sun", author="Kazuo Ishiguro", language="en", original_language="en", keywords='["Sci-Fi", "AI", "Humanity", "Love"]',
         summary="كلارا صديقة آلية صُنعت لتؤنس الأطفال، عن الحب وما يجعل الإنسان إنسانًا"),
    dict(title="مدينة القديس أوغسطين", author="فيصل الأحمر", keywords='["ديستوبيا", "مستقبل"]',
         summary="في مستقبل تديره أنظمة الذكاء الاصطناعي تُختار أهداب لتعيد تعليم البشر شعور الحب"),
    dict(title="العائلة التي ابتلعت رجالها", author="ديمة ونوس", keywords='["عائلة", "أجيال"]', summary="نساء عائلة سورية عبر أجيال"),
    dict(title="شيزوفرينيا", author="الهادي التيمومي", subjects='["عائلة مطرودة"]', summary="عائلة تُطرد من فيلتها فتتكشف أسرار"),
    dict(title="تفاني المشتبه به X", author="كيغو هيغاشينو", summary="أستاذ رياضيات بذكاء حاد يحمي جارته"),
    dict(title="الإنسان إلى أين", author="كاتب فكر", genre="فكر", summary="الإنسان إلى أين يمضي في عالم سريع"),
    # 22–25: astronomy and the title word «النجوم» (31.1)
    dict(title="عن هذا الكون الفسيح", author="نيل ديغراس تايسون", genre="علوم", keywords='["فلك", "مجرات", "كون"]', summary="ما نعرفه عن المجرات"),
    dict(title="أنت والكون", author="ستيفن هوكينج", genre="علوم", keywords='["كون", "فضاء"]', summary="تأمل في الكون"),
    dict(title="جواب النجوم", author="جاك لندن", summary="سجين يسافر بروحه عبر حيوات سابقة"),
    dict(title="نحو النجوم وقصص أخرى", author="وليام فوكنر", genre="قصص قصيرة", summary="تحولات نفسية لشخصيات جنوبية"),
    # 26–28: food (27.2)
    dict(title="100 مليون عام من الطعام", author="ستيفن لي", genre="علوم", keywords='["أسلاف", "غذاء"]', summary="مطابخ الشعوب ثمرة قرون من التكيف"),
    dict(title="إضرام النيران - الطبخ الذي جعل منا بشرا", author="ريتشارد رانغام", genre="علوم", keywords='["تطور", "طهي"]',
         summary="التحكم في النار وطهي الطعام غيّرا جسم الإنسان"),
    dict(title="المكتبات: تاريخ مضطرب", author="أندرو بيتيغري", genre="تاريخ", summary="تاريخ المكتبات وجمع الكتب"),
    # 29–31: insects for a boy of 7 (35.1)
    dict(title="نملة سليمان", author="كاتب نملة", genre="أطفال", age_min=5, age_max=9, keywords='["نملة", "حذر"]', summary="قصة للأطفال عن نملة حذرت قومها"),
    dict(title="النحلة الصغيرة", author="كاتب نحلة", genre="أطفال", age_min=5, age_max=9, summary="نحلة تجمع الرحيق"),
    dict(title="الأسد ملك الغابة", author="كاتب أسد", genre="أطفال", age_min=5, age_max=9, summary="أسد يتعلم التواضع"),
    # 32–36: Isabel Allende (19.x)
    dict(title="الحب والظلال", author=ALL, page_count=398, summary="الحب والعنف السياسي في تشيلي"),
    dict(title="الريح تعرف اسمي", author=ALL, page_count=318, summary="طفل يهرب من فيينا"),
    dict(title="العاشق الياباني", author=ALL, page_count=368, summary="حب عابر للعقود"),
    dict(title="فيوليتا", author=ALL, page_count=446, summary="امرأة تروي مئة عام"),
    dict(title="نساء روحي", author=ALL, genre="سيرة ذاتية", page_count=136, summary="نص سيري عن النساء"),
    # 37–41: Hugo / Nebula winners (4.x)
    dict(title="أغنية من أجل ليا", author="جورج ر. ر. مارتن", page_count=110, summary="رواية قصيرة عن كوكب وحب"),
    dict(title="كتاب المقبرة", author="نيل غايمان", page_count=420, summary="فتى تربيه الأشباح"),
    dict(title="وردن للجرنون", author="دانيال كيز", page_count=248, summary="رجل وفأر وتجربة"),
    dict(title="الحراس", author="آلان مور", genre="قصص مصورة", page_count=415, summary="أبطال متقاعدون"),
    dict(title="Dune", author="Frank Herbert", language="en", page_count=600, summary="صحراء وتوابل"),
    # 42–45: Zaidan's series, no positions and no years (9.1)
    dict(title="فتح الأندلس", author=ZAY, series_name=ZS, summary="فتح الأندلس على يد طارق بن زياد"),
    dict(title="أحمد بن طولون", author=ZAY, series_name=ZS, summary="مصر على عهد أحمد بن طولون"),
    dict(title="عذراء قريش", author=ZAY, series_name=ZS, summary="الفتنة الكبرى"),
    dict(title="غادة كربلاء", author=ZAY, series_name=ZS, summary="كربلاء ومقتل الحسين"),
    # 46–48: a parent and his son of 15 (2.x)
    dict(title="دليل الآباء لفهم المراهقين", author="كاتب تربية", genre="تربية", keywords='["مراهقين", "تربية"]', summary="للآباء عن تربية المراهقين"),
    dict(title="هجمة واعدة: قصة لاعب كرة قدم", author="علوان السهيمي", genre="يافعين", age_min=12, age_max=17, keywords='["كرة القدم"]',
         summary="فتى يحلم بأن يصبح لاعب كرة قدم"),
    dict(title="يد ملأى بالنجوم", author="رفيق شامي", genre="يافعين", age_min=14, summary="يوميات فتى دمشقي"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن البيت والحديقة", "رواية عن الريف والزراعة",
        "قصة عن الأصدقاء", "كتاب عن الاقتصاد والمال", "دراسة في الشعر الحديث", "رواية عن الهجرة"]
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
IRAQ = {I[k] for k in (6, 7, 8, 9)}
A.book_origins = lambda: {**{i: normalize("العراق") for i in IRAQ}, I[10]: normalize("مصر")}
ADAPT = {I[0]: "واحة الغروب (2017)", I[1]: "بنت اسمها ذات (2013)", I[2]: "غراميات شارع الأعشى (2023)", I[3]: "أفراح القبة (2016)",
         I[5]: "ليالي رمضان (2010)"}
A.honors.matches_adaptation = lambda bid, kind, *a, **k: ([f"تحوّل إلى مسلسل «{ADAPT[bid]}»"] if bid in ADAPT and kind in ("series", "screen", "tv") else [])
HN = {I[37]: 1975, I[38]: 2009, I[39]: 1966, I[40]: 1988, I[41]: 1966}
A.honors.matches_award = lambda bid, keys, *a, **k: ([f"فاز بجائزة هوغو {HN[bid]}"] if bid in HN and set(keys or []) & {"hugo", "nebula"} else [])
A.honors.newest_award_year = lambda bid, keys, *a, **k: HN.get(bid) if set(keys or []) & {"hugo", "nebula"} else None
conn = models.get_connection()
AUT = {}
for _ar, _la, _al in ((ALL, "Isabel Allende", ["Isabel Allende"]), (ZAY, "Jurji Zaydan", ["Jurji Zaidan"]), (BADR, "Badr bin Abdulmohsen", []),
                      ("عبد الله البصيص", "Abdullah Al-Busais", [])):
    _rec = authors.lookup(_ar, conn=conn, spelling=False)
    AUT[_ar] = _rec["author_id"] if _rec else conn.execute(
        "INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
        (_ar, _la, json.dumps(_al, ensure_ascii=False))).lastrowid
for _k, _a in [(k, ALL) for k in range(32, 37)] + [(k, ZAY) for k in range(42, 46)]:
    conn.execute("INSERT OR IGNORE INTO book_authors (book_id, author_id, role, position, source) VALUES (?, ?, 'author', 0, 'research')",
                 (I[_k], AUT[_a]))
conn.commit(); conn.close()
import author_flow
getattr(author_flow, "_IDX46", {}).update(sig=None)


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


def asst(text, idx):
    return {"role": "assistant", "content": text, "book_ids": [I[i] for i in idx]}


# ================================================================ (1) family «a word describing the screen work is no subject» (26.1, QADFIX25 49.1)
_SER = "روايات عربية تحولت مسلسلات رمضانية"
for phrase, text, want in (("مسلسلات رمضانية", _SER, True), ("رمضانيه", _SER, True), ("رمضانية", "روايات انعرضت مسلسلات رمضانية", True),
                           ("مسلسل خليجي", "رواية صارت مسلسل خليجي", True), ("خليجي", "رواية صارت مسلسل خليجي", True),
                           ("مسلسلات مصرية", "روايات تحولت مسلسلات مصرية", True), ("مسلسل تركي", "رواية تحولت لمسلسل تركي", True),
                           ("انعرضت في رمضان", "روايات انعرضت في رمضان كمسلسلات", True), ("رمضان", "مسلسل انعرض في رمضان", True),
                           ("نتفلكس", "رواية صارت مسلسل نتفلكس", True), ("مسلسل تلفزيوني مشهور", "رواية صارت مسلسل تلفزيوني مشهور", True),
                           ("Ramadan series", "Arabic novels turned into Ramadan series", True),
                           ("old Egyptian TV", "a novel that became an old Egyptian TV series", True),
                           # negatives: a subject of the book itself
                           ("رمضان", "رواية عن رمضان تحولت لمسلسل", False), ("رمضان", "كتب عن رمضان صارت مسلسلات", False),
                           ("الحرب", "رواية عن الحرب صارت مسلسل", False), ("الصحراء", "رواية عن الصحراء صارت فيلم", False),
                           ("عائلة مصرية", "رواية عن عائلة مصرية صارت مسلسل", False), ("مسلسلات", _SER, False),
                           ("about Ramadan", "a novel about Ramadan turned into a series", False)):
    ok(bool(screen_desc(phrase, normalize(text))) == want, f"26 table: «{phrase}» in «{text}» describes the screen work only: {want}", "screen")
P26 = {"genres": ["رواية"], "original_languages": ["ar"], "adaptation": "series", "unsupported_requests": ["مسلسلات رمضانية"]}
_adapt = {I[0], I[1], I[2], I[3], I[5]}
_r, ids, _gd, _d = run([_SER], prefs=P26)
ok(len(set(ids) & _adapt) >= 3 and I[4] not in ids[:2], f"26.1: «مسلسلات رمضانية» → the adapted Arabic novels ({ids[:6]})", "screen_run")
ok("تحوّل إلى مسلسل" not in _gd.split("ما لقينا في سجلاتنا")[-1][:30] if "ما لقينا في سجلاتنا" in _gd else True,
   "26.1: no «ما لقينا في سجلاتنا كتابًا تحوّل إلى مسلسل» while adapted novels are in stock", "screen_run")
ok("رمضان" in _gd and "لا تدّعِ أن عملًا عُرض في رمضان" in _gd, "26.1: the guidance says the Ramadan airing is not recorded", "screen_run")
_r, ids, _gd, _d = run(["روايات عربية تحولت مسلسلات خليجية"], prefs=dict(P26, unsupported_requests=["مسلسلات خليجية"]))
ok(len(set(ids) & _adapt) >= 3, f"26 fresh: «مسلسلات خليجية» → the adapted novels ({ids[:6]})", "screen_run")
_r, ids, _gd, _d = run(["رواية عن رمضان تحولت لمسلسل"], prefs=dict(P26, unsupported_requests=["رمضان"]))
ok(ids[:1] == [I[5]], f"26 negative: «رواية عن رمضان تحولت لمسلسل» → the adapted novel on Ramadan first ({ids[:4]})", "screen_run")
_r, ids, _gd, _d = run(["ابي كتب عن رمضان"], prefs={"unsupported_requests": ["رمضان"]})
ok(set(ids[:2]) & {I[4], I[5]}, f"26 negative: «كتب عن رمضان» (no adaptation) → the books on Ramadan ({ids[:3]})", "screen_run")
adapt_ok = _g(A, "adaptation_ok", lambda b, p: False)
ok(adapt_ok(_AB[I[0]], {"adaptation": "series"}) and not adapt_ok(_AB[I[4]], {"adaptation": "series"})
   and not adapt_ok(_AB[I[0]], {}), "26: adaptation_ok reads the adaptation wished", "screen_run")

# ================================================================ (2) family «decades said together are their union» (33.1): the table
_DEC = [("رواية من الخمسينات أو الستينات لكاتب عراقي", (1950, 1969)), ("روايات الخمسينات والستينات", (1950, 1969)),
        ("بين الخمسينات والسبعينات", (1950, 1979)), ("a novel from the 50s or 60s", (1950, 1969)), ("the fifties or sixties", (1950, 1969)),
        ("روايات الثمانينات والتسعينات", (1980, 1999)), ("من الستينات إلى الثمانينات", (1960, 1989)), ("من الستينات لين الثمانينات", (1960, 1989)),
        ("الخمسينات أو السبعينات", (1950, 1979)), ("the 1950s and 60s", (1950, 1969)), ("خمسينيات وستينيات القرن الماضي", (1950, 1969)),
        ("روايات الأربعينات ولا الخمسينات", (1940, 1959)), ("in the sixties or seventies", (1960, 1979)), ("the 70s", (1970, 1979)),
        ("رواية من الستينات", (1960, 1969)), ("روايات الستينيات", (1960, 1969)), ("1960s novels", (1960, 1969)),
        # negatives: one decade only, or no decade
        ("رواية من الخمسينات، مو السبعينات", (1950, 1959)), ("عمري خمسين", None), ("رواية فيها ستين قصة", None), ("كتاب ٥٠ صفحة", None),
        ("روايات عن الستين عامًا الأولى", None)]
for t, want in _DEC:
    ok(A.decade_said(t) == want, f"33 table: «{t}» → {want} ({A.decade_said(t)})", "decades")
for t, want in (("الخمسينات أو السبعينات", [(1960, 1969)]), ("the 50s or the 70s", [(1960, 1969)]), ("بين الخمسينات والسبعينات", []),
                ("من الخمسينات إلى السبعينات", []), ("الخمسينات أو الستينات", []), ("رواية من الستينات", [])):
    ok(gaps(t) == want, f"33 table: «{t}» leaves out {want} ({gaps(t)})", "decades")
for t, want in (("رواية من الخمسينات أو الستينات لكاتب عراقي", (1950, 1969)), ("قبل الخمسينات", (None, 1949)), ("بعد الستينات", (1970, None)),
                ("رواية من القرن العشرين", (1901, 2000)), ("روايات صدرت بين ٢٠١٠ و٢٠١٥", (2010, 2015))):
    ok(tuple(A.years_said(t)) == want, f"33 table: «{t}» → publication years {want} ({A.years_said(t)})", "decades")
_r, ids, _gd, _d = run(["رواية من الخمسينات أو الستينات لكاتب عراقي"], prefs={"genres": ["رواية"], "original_languages": ["ar"]}, author_countries=["العراق"])
ok(I[6] in ids[:2] and I[7] in ids[:3] and I[8] not in ids and I[9] not in ids, f"33.1: «الخمسينات أو الستينات» → 1955 and 1965, not 1975 / 2013 ({ids[:5]})",
   "decades_run")
ok("1950" in _gd and "1969" in _gd, "33.1: the guidance names 1950–1969", "decades_run")
_r, ids, _gd, _d = run(["ابي رواية عراقية من الخمسينات أو السبعينات"], prefs={"genres": ["رواية"], "original_languages": ["ar"]}, author_countries=["العراق"])
ok(I[6] not in ids and set(ids[:2]) == {I[7], I[8]}, f"33 fresh: «الخمسينات أو السبعينات» → 1955 and 1975, not the 1965 novel ({ids[:4]})", "decades_run")
_r, ids, _gd, _d = run(["رواية عراقية من الستينات"], prefs={"genres": ["رواية"], "original_languages": ["ar"]}, author_countries=["العراق"])
ok(ids[:1] == [I[6]] and I[7] not in ids, f"33 negative: «من الستينات» → the 1965 novel only ({ids[:3]})", "decades_run")

# ================================================================ (3) family «school life for a young reader is a story's frame» (36.2)
for p, want in (("المدرسة", True), ("المدرسه", True), ("الحياة المدرسية", True), ("عن المدرسة", True), ("high school", True), ("school", True),
                 ("الثانوية", True), ("مدرسة الحياة", True), ("تاريخ المدارس", False), ("المدرسة الوجودية", False), ("الحب", False)):
    ok(bool(school_frame(p)) == want, f"36 table: «{p}» is school life: {want}", "school")
for w in ("المدرسه", "مدرسه", "الثانويه", "طالبات"):
    ok("school" in {f for g in topics.content_words(w) for f in g}, f"36 table: «{w}» reaches the English keyword school", "school")
P36 = {"genres": ["قصص مصورة"], "moods_include": ["romantic"], "unsupported_requests": ["المدرسة"], "original_languages": ["ja"],
       "audience": "young_adult", "subgenres_exclude": ["أكشن"]}
_r, ids, _gd, _d = run(["بنتي بالثانوي تحب المانغا", asst("«ألترامان ج1»", [14]), "لا هي ما تحب الأكشن، تبي شي رومانسي او عن المدرسة"],
                       prefs=P36, reader_age=16)
ok(ids[:1] == [I[11]], f"36.2: romance or school for a high-school girl → «I Wanna Be Your Girl» ({ids[:4]})", "school_run")
ok(I[12] not in ids and I[13] not in ids, f"36.2: never the history of a school nor «مدرسة الحياة» ({ids[:6]})", "school_run")
_r, ids, _gd, _d = run(["ولدي عمره ١٤ ويبي قصة عن المدرسة"], prefs={"unsupported_requests": ["المدرسة"], "audience": "young_adult"}, reader_age=14)
ok(I[12] not in ids[:3] and I[13] not in ids[:3], f"36 fresh: a story about school for 14 → no history / self-help title ({ids[:4]})", "school_run")
_r, ids, _gd, _d = run(["ابي كتاب عن تاريخ المدرسة النصرية"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["المدرسة النصرية"]})
ok(I[12] in ids[:2], f"36 negative: a grown-up asking the history of the school → the history book ({ids[:3]})", "school_run")

# ================================================================ (4) family «an artificial mind is one subject and governs the kind» (5.1, QADFIX50 32)
for t, want in (("ذكاء اصطناعي", True), ("الذكاء الاصطناعي", True), ("روبوت", True), ("الروبوتات", True), ("بالروبوتات", True),
                ("الإنسان الآلي", True), ("أندرويد", True), ("an AI", True), ("artificial intelligence", True), ("a robot", True),
                ("androids", True), ("Sci-Fi AI Humanity", True),
                # negatives
                ("الإنسان إلى أين", False), ("رجل إلى البحر", False), ("ذكاء الطفل", False), ("ذكاء حاد", False), ("آلة موسيقية", False),
                ("said", False), ("الرياضيات", False)):
    ok(bool(ai_said(t)) == want, f"5 table: «{t}» names an artificial mind: {want}", "ai")
_ai_forms = topics.content_words("الذكاء الاصطناعي")
ok(_ai_forms and all(getattr(topics, "AI_TOKEN51", "-") in f for f in _ai_forms[:1]) and len(_ai_forms) == 1, "5 table: «الذكاء الاصطناعي» is one word of the subject", "ai")
_idx = topics.index(_AB)
for k, want in ((16, True), (17, True), (18, False), (19, False), (20, False), (21, False)):
    ok(bool(topics.match(["الذكاء الاصطناعي"], I[k], _idx)[0]) == want, f"5 table: «{_AB[I[k]]['title']}» is on an artificial mind: {want}", "ai")
ok(bool(topics.match(["روبوتات"], I[16], _idx)[0]), "5 table: «روبوتات» finds Klara (keyword AI)", "ai")
_M5 = ["رواية عن ذكاء اصطناعي يعيش مع عائلة ويتعلم يحبهم"]
for topic, msgs, want in (("العائلة", _M5, True), ("عائلة", _M5, True), ("الحب", _M5, True), ("العائلة", ["روبوت يعيش عند عائلة فقيرة"], True),
                          ("family", ["a novel about an AI living with a family"], True), ("العائلة", ["رواية عن عائلة وروبوت"], False),
                          ("العائلة", ["رواية عن العائلة"], False), ("الحرب", _M5, False), ("العائلة", ["رواية عن عائلة تعيش مع جدتها"], False)):
    ok(bool(ai_ctx(topic, msgs)) == want, f"5 table: «{topic}» in «{msgs[-1]}» only describes the artificial mind: {want}", "ai")
_r, ids, _gd, _d = run(_M5, prefs={"genres": ["رواية"], "unsupported_requests": ["الذكاء الاصطناعي", "العائلة", "ذكاء"]})
ok(set(ids[:2]) == {I[16], I[17]}, f"5.1: an AI living with a family → Klara and «مدينة القديس أوغسطين» ({ids[:4]})", "ai_run")
ok(I[18] not in ids[:3] and I[19] not in ids[:3] and I[20] not in ids[:3], f"5.1: no family novel, no «ذكاء» detective first ({ids[:4]})", "ai_run")
ok(_d.get("ai_kind51") and set(_d.get("ai_context51") or []) == {"العائلة", "ذكاء"}, f"5.1: science fiction governs, «العائلة»/«ذكاء» described ({_d.get('ai_context51')})",
   "ai_run")
_r, ids, _gd, _d = run(["رواية عن روبوت يعيش عند عائلة"], prefs={"genres": ["رواية"], "unsupported_requests": ["الروبوتات", "العائلة"]})
ok(ids[:1] == [I[16]] or ids[:1] == [I[17]], f"5 fresh: «روبوت يعيش عند عائلة» → an AI novel first ({ids[:3]})", "ai_run")
_r, ids, _gd, _d = run(["ابي رواية عن العائلة"], prefs={"genres": ["رواية"], "unsupported_requests": ["العائلة"]})
ok(set(ids[:2]) & {I[18], I[19]}, f"5 negative: «رواية عن العائلة» → the family novels ({ids[:3]})", "ai_run")


# ================================================================ (5) medium 31.1: watching the stars is astronomy
_M31 = ["صديقي يحب التخييم ويطالع النجوم، ابي له هدية"]
for p, msgs, want in (("النجوم", _M31, True), ("نجوم", ["يحب رصد النجوم بالليل"], True), ("السماء", ["تحب تتأمل السماء والنجوم"], True),
                      ("stars", ["my friend loves stargazing"], True), ("النجوم", ["هو يراقب النجوم كل ليلة"], True),
                      ("النجوم", ["رواية عن النجوم"], False), ("نجوم الكرة", ["كتاب عن نجوم الكرة"], False), ("التخييم", _M31, False),
                      ("الفلك", ["ابي كتاب فلك"], False), ("النجوم", ["ابي كتاب لنجوم السينما"], False)):
    ok(bool(star(p, msgs)) == want, f"31 table: «{p}» from «{msgs[-1]}» is astronomy: {want}", "stars")
_r, ids, _gd, _d = run(_M31, prefs={"use_cases": ["gift"], "unsupported_requests": ["التخييم", "النجوم"]})
ok(set(ids[:2]) <= {I[22], I[23]}, f"31.1: a stargazer's gift → the books on the universe, not «جواب النجوم» ({ids[:4]})", "stars")
ok(I[25] not in ids[:2] and I[24] not in ids[:2], "31.1: no title word «النجوم» first", "stars")

# ================================================================ (5) medium 27.2 / 35.1: the words a subject is written with
for w, want in (("المطبخ", "طعام"), ("الأكل", "طعام"), ("الطبخ", "طعام"), ("الأكلات", "طعام"), ("cooking", "طعام"), ("الحشرات", "نمله"),
                ("الحشرات", "نحله"), ("الحشرات", "عنكبوت"), ("insects", "نمل"), ("العناكب", "عنكبوت")):
    ok(normalize(want) in {f for g in topics.content_words(w) for f in g}, f"27/35 table: «{w}» reaches «{want}»", "words")
for w, no in (("الطعام", "اكل"), ("النحل", "نمل"), ("نمله", "نحل"), ("العنكبوت", "نمله"), ("الحشرات", "اسد")):
    ok(normalize(no) not in {f for g in topics.content_words(w) for f in g}, f"27/35 table (negative): «{w}» does not reach «{no}»", "words")
_r, ids, _gd, _d = run(["طيب شي عن تاريخ المطبخ أو الأكل الشعبي؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["تاريخ المطبخ", "الأكل الشعبي"]})
ok(set(ids[:3]) & {I[26], I[27]} and I[28] not in ids[:2], f"27.2: the kitchen / food → the food books, not the history of libraries ({ids[:4]})", "words")
_r, ids, _gd, _d = run(["ولدي عمره ٧ يحب الحشرات والعناكب"], prefs={"genres": ["أطفال"], "unsupported_requests": ["الحشرات", "العناكب"], "audience": "children"},
                       reader_age=7)
ok(I[29] in ids[:2] and I[31] not in ids[:2], f"35.1: insects for 7 → «نملة سليمان» ({ids[:3]})", "words")

# ================================================================ (5) medium 2.2–2.3: «ولدي صار ١٥»
for t, want in (("ولدي صار ١٥", [15]), ("بنتي صارت ١٢ وتحب الرسم", [12]), ("ولدي الحين صار ١٥ ويحب الكورة", [15]), ("ولدي صار خمسطعش", [15]),
                ("بنتي بلغت ١٤", [14]), ("ولدي كمل ١٠", [10]), ("my son just turned 15", [15]), ("ولدي صار عمره ١٥", [15]),
                # negatives: a span, a count, no number
                ("ولدي صار له ١٥ سنة بالمدرسة", []), ("صار لي ١٥ سنة اقرأ", []), ("ولدي صار يحب الكورة", []), ("ولدي صار ١٥ كتاب عنده", [])):
    ok(chat_rules.ages_in(t) == want, f"2 table: «{t}» → age {want} ({chat_rules.ages_in(t)})", "age")
_P2 = ["ابي كتاب عن تربية الأطفال طلع خلال آخر خمس سنوات"]
for msgs, want in ((_P2 + ["طيب ابي شي عن المراهقين بالذات، ولدي صار ١٥"], True), (_P2 + ["ابي شي عن المراهقين، ولدي ١٥"], True),
                   (_P2 + ["طيب ابي شي عن المراهقين بالذات، ولدي صار ١٥", "وفيه شي لولدي نفسه يقراه؟ يحب الكورة"], False),
                   (_P2 + ["ابي له رواية عن المراهقين"], False), (["ابي رواية عن المراهقين، ولدي ١٥"], False)):
    ok(chat_rules.parent_reader(msgs) == want, f"2.2 table: «{msgs[-1]}» — the parent reads: {want}", "age")
_r, ids, _gd, _d = run(_P2 + [asst("«دليل الآباء لفهم المراهقين»", [46]), "طيب ابي شي عن المراهقين بالذات، ولدي صار ١٥",
                              asst("«دليل الآباء لفهم المراهقين»", [46]), "وفيه شي لولدي نفسه يقراه؟ يحب الكورة"],
                       prefs={"unsupported_requests": ["كرة القدم"], "audience": "young_adult"})
ok(_r.get("audience_age") == 15 or "كم عمر" not in (_r.get("reply") or ""), f"2.3: the son's 15 carried, no «كم عمر ولدك؟» ({_r.get('reply')[:40]})", "age")
ok(I[47] in ids[:2], f"2.3: football for the son of 15 → «هجمة واعدة» ({ids[:3]})", "age")

# ================================================================ (5) medium 4.2–4.3: the shortest of all the winners
for t, want in (("اقصد من كل الفايزين مو بس هذولي، أي واحد أقصر؟", True), ("أقصرهم كلهم", True), ("من بين كل الكتب اللي فازت", True),
                ("مو بس هذولي", True), ("the shortest of all the winners", True), ("not just these two", True), ("أي واحد أقصر فيهم؟", False),
                ("وش أقصرها؟", False), ("كلمة كل", False)):
    ok(bool(all_win(t)) == want, f"4 table: «{t}» is over all the winners: {want}", "prize")
for t, want in (("وش أقصرهم؟", "shortest"), ("أقصرها", "shortest"), ("وأقصرهن؟", "shortest"), ("أقصر", "shorter"), ("وش أطولهم؟", None)):
    ok(chat_rules.shortest_asked(t) == want, f"4 table: «{t}» → {want} ({chat_rules.shortest_asked(t)})", "prize")
_P4 = {"awards": ["hugo", "nebula"]}
_C4 = asst("عندنا ٥ كتب فاز الكتاب نفسه بجائزة هوغو أو نيبولا. منها «كتاب المقبرة» و«الحراس».", [38, 40])
_r, ids, _gd, _d = run(["ابغى اعرف كم كتاب عندكم اخذ هوغو او نيبولا", _C4, "وش أقصرهم؟"], intent="compare", prefs=_P4, about_shown=True)
ok(ids[:1] == [I[37]], f"4.2: «وش أقصرهم؟» after «٥ كتب» → «أغنية من أجل ليا» 110 ({ids[:4]})", "prize_run")
_C4b = asst("«الحراس» هي الأقصر بين الكتابين، ٤١٥ صفحة.", [40, 38])
_r, ids, _gd, _d = run(["ابغى اعرف كم كتاب عندكم اخذ هوغو او نيبولا", _C4, "أي واحد أقصر فيهم؟", _C4b,
                        "اقصد من كل الفايزين مو بس هذولي، أي واحد أقصر؟"], prefs=_P4, wants_new_options=True)
ok(ids[:1] == [I[37]] and _d.get("prize_all51"), f"4.3: «من كل الفايزين» → «أغنية من أجل ليا» 110 over every winner ({ids[:4]})", "prize_run")
_r, ids, _gd, _d = run(["ابغى اعرف كم كتاب عندكم اخذ هوغو او نيبولا", asst("منها «كتاب المقبرة» و«الحراس».", [38, 40]), "أي واحد أقصر فيهم؟"],
                       intent="about_book", prefs=_P4, order_by="shortest", about_shown=True)
ok(ids[:1] == [I[40]] and not _d.get("prize_all51"), f"4 negative: «أي واحد أقصر فيهم؟» with no count → the shorter of the two shown ({ids[:3]})",
   "prize_run")

# ================================================================ (5) medium 9.1: a series with no position and no year
for t, want in (("وش أول وحدة فيها؟", True), ("وش أولها؟", True), ("أول رواية فيها", True), ("which one comes first?", True),
                ("وش أول كتاب؟", True), ("وش آخرها؟", False), ("أول مرة أقرا له", False)):
    ok(bool(chat_rules.first_asked50(t)) == want, f"9 table: «{t}» asks for the first: {want}", "series")
_M9 = ["سلسلة روايات تاريخ الإسلام لجرجي زيدان، وش أول وحدة فيها؟"]
_R9 = {"name_as_written": ZAY, "full_name": ZAY, "aliases": ["Jurji Zaidan"], "mode": "works"}
_r, ids, _gd, _d = run(_M9, intent="about_book", prefs={"genres": ["رواية"], "authors": [ZAY]}, author_request=_R9, mentioned_titles=[ZS])
ok(_d.get("series_unknown51") and "غير مسجّل عندنا" in _gd and "ولا تقل عن أي منها إنه الأول" in _gd,
   "9.1: no position and no year → the order is said to be unknown, none called the first", "series")
for k, y in ((42, 1903), (43, 1909), (44, 1899)):
    _AB[I[k]]["original_year"] = y
_r, ids, _gd, _d = run(_M9, intent="about_book", prefs={"genres": ["رواية"], "authors": [ZAY]}, author_request=_R9, mentioned_titles=[ZS])
ok(ids[:1] == [I[44]] and "عذراء قريش" in _gd and "1899" in _gd and not _d.get("series_unknown51"),
   f"9.1: with the first years recorded → «عذراء قريش» (1899), the earliest ({ids[:3]})", "series")
for k in (42, 43, 44):
    _AB[I[k]]["original_year"] = None

# ================================================================ (5) medium 19.2: an author's «short» one is her shortest
_RA = {"name_as_written": ALL, "full_name": ALL, "aliases": ["Isabel Allende"], "mode": "works"}
_r, ids, _gd, _d = run(["ايزابيل اليندي وش احلى شي لها؟", asst("«فيوليتا» و«نساء روحي»", [35, 36]), "طيب ابي رواية لها مو سيرة، وتكون قصيرة"],
                       prefs={"genres": ["رواية"], "length": "short", "authors": [ALL]}, author_request=_RA)
ok(ids[:1] == [I[33]] and I[36] not in ids[:2] and _d.get("short_author51") == 318,
   f"19.2: her short novel → «الريح تعرف اسمي» 318, her shortest novel ({ids[:4]})", "short_author")
_r, ids, _gd, _d = run(["ابي رواية لإيزابيل الليندي"], prefs={"genres": ["رواية"], "authors": [ALL]}, author_request=_RA)
ok(not _d.get("short_author51"), "19 negative: no «قصيرة» said → no shortest order", "short_author")

# ================================================================ (6) minor 43.2 «بحدود ٦٠٠ صفحة», QADFIX50 41.1 «عبدالمحسن»
for t, want in (("لا شي أقل، بحدود ٦٠٠ صفحة", (720, 480)), ("أبيها تاريخية وبحدود ٦٠٠ صفحة", (720, 480)), ("حوالي ٣٠٠ صفحة", (360, 240)),
                ("في حدود 200 صفحة", (240, 160)), ("around 400 pages", (480, 320)),
                ("ما يتعدى حدود ٣٠٠ صفحة", (300, None)), ("أقل من ١٠٠ صفحة", (99, None)), ("أكثر من ٥٠٠ صفحة", (None, 501))):
    ok(chat_rules.page_limit([t]) == want, f"43 table: «{t}» → (most, fewest) {want} ({chat_rules.page_limit([t])})", "pages")
for n, want in (("بدر بن عبدالمحسن", BADR), ("بدر بن عبد المحسن", BADR), ("عبدالله البصيص", "عبد الله البصيص"),
                ("عبد الله البصيص", "عبد الله البصيص"), ("بدر بن عبدالرحمن", None)):
    _rec = authors.lookup(n, spelling=False)
    ok((_rec["name_ar"] if _rec else None) == want, f"41.1 table: «{n}» finds the record {want} ({_rec and _rec['name_ar']})", "abd")
ok(authors.abd_joined51("بدر بن عبد المحسن") == "بدر بن عبدالمحسن" and authors.abd_joined51("عبدالله") == "عبدالله",
   "41.1: «عبد ال…» joined") if hasattr(authors, "abd_joined51") else ok(False, "41.1: abd_joined51 missing", "abd")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
