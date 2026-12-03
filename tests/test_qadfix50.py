"""[QADFIX50] Fixes for the QAD round 2026-11-25 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 35.1–35.3 «روايات سعودية جديدة طلعت آخر ثلاث سنين» → a child of 3 (a span of time is never an age; «لا مو لطفل» ends a carried
    age; «سنة ٢٠٢٣» is a year; «آخر ثلاث سنين» is the last three years of publication);
(2) grave 10.1 / 10.3 the shortest Booker winner «حتى لو مترجمة للعربي» → «no Booker book» (an author the visitor never named is no author
    request; «للعربي» is no name — «عميد الأدب العربي» is a title of honour) and «أقصر وحدة فيهم» → the shorter of the two shown (after a
    reply that counted more of the prize's books, «فيهم» is all of them);
(3) grave 32.1–32.2 science fiction with robots that feel and love → love novels (a verb describing the subject is no subject; «مو روايات
    حب» refuses one kind of novel, never novels; a keyword of a refused kind does not take out a book of the kind wished);
(4) medium 1.1 «رعب قوطي» (gothic is a kind of its own; the setting beside a kind only describes it), 8.1 (a boy of 14 and action: the
    young shelves' adventures first), 37.1 / 37.3 (a princess is never «أمير»), 46.2–46.3 (the first book of a series named, by position or
    by the year the work first came out);
(5) minor 4.1 («روايات نابولي» is the Neapolitan quartet), 41.1 (a named author with no book in stock is said first);
(6) INBOX1124 «كتب عن النائجين من الحرب العالمية الأولى أو اهاليهم» → «يريفان» dropped (the typo; three subjects: the book with two first).
The family tables carry wordings (Arabic / English) with negatives each."""
import json, os, re, sys, time
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import chat_rules
import authors
import author_flow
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
strip_dur = _g(chat_rules, "strip_durations50", lambda t: t)
not_child = _g(chat_rules, "not_a_child50", lambda t: False)
model_age_ok = _g(A, "model_age_ok50", lambda m, a: True)
unsaid = _g(A, "author_unsaid50", lambda *a, **k: False)
counted_more = _g(A, "counted_more50", lambda *a, **k: False)
verb_topic = _g(A, "verb_topic50", lambda *a, **k: False)
kind_refused = _g(A, "novels_kind_refused50", lambda t: False)
atmos = _g(A, "atmosphere50", lambda p: False)
series_named = _g(chat_rules, "series_named50", lambda *a, **k: None)
first_of = _g(chat_rules, "first_of_series50", lambda bs: None)
first_asked = _g(chat_rules, "first_asked50", lambda t: False)
epithet = _g(author_flow, "epithet50", lambda n: False)
Y = time.localtime().tm_year

# ---------------------------------------------------------------- synthetic catalog (records shortened from data/library.db 2026-11-25, on
# prototype ids) + neutral filler
TAHA, BADR, LEB, FER = "طه حسين", "بدر بن عبدالمحسن", "موريس لوبلان", "إيلينا فيرانتي"
SPEC = [
    # 0–6: Saudi novels by year (35.x) and picture books
    dict(title="عمة آل مشرق", author="أميمة الخميس", original_year=Y - 2, summary="حكاية عائلة عبر أجيال"),
    dict(title="غرفة الأم", author="ليلى الجهني", original_year=Y - 2, summary="الفقد والذاكرة"),
    dict(title="بنت عطشة", author="أمل الفاران", original_year=Y - 1, summary="تحول قرية نجدية"),
    dict(title="باهبل", author="رجاء عالم", original_year=Y - 3, summary="مكة وأهلها"),
    dict(title="أصلي مع بابا", author="فيء موسى", genre="أطفال", age_min=3, age_max=6, original_year=Y - 2, summary="كتاب مصور للصغار"),
    dict(title="سلسلة قصص الأنبياء", author="وفاء السبيل", genre="أطفال", age_min=3, age_max=7, original_year=Y - 3, summary="قصص مصورة للصغار"),
    dict(title="شقة الحرية", author="غازي القصيبي", original_year=1994, summary="شباب في القاهرة"),
    # 7–11: Booker winners (10.x) and Taha Hussein
    dict(title="أمستردام", author="إيان ماكيوان", page_count=240, summary="صديقان وعهد"),
    dict(title="الخائن", author="بول بيتي", page_count=360, summary="رواية ساخرة"),
    dict(title="حياة باي", author="يان مارتل", page_count=400, summary="فتى وقارب ونمر"),
    dict(title="في بلاد حرة", author="ف. س. نايبول", page_count=322, summary="رحلة في أفريقيا"),
    dict(title="الأيام", author=TAHA, genre="سيرة ذاتية", page_count=220, summary="سيرة طه حسين في صباه"),
    # 12–19: science fiction and love (32.x)
    dict(title="Klara and the Sun", author="Kazuo Ishiguro", language="en", keywords='["Sci-Fi", "AI", "Love", "Future"]',
         summary="كلارا روبوت صُنع ليؤنس الأطفال، عن الحب وما يجعل الإنسان إنسانًا"),
    dict(title="Neuromancer", author="William Gibson", language="en", subgenres='["خيال علمي"]', summary="اختراق ذكاء اصطناعي"),
    dict(title="كوكب القردة", author="بيير بول", subgenres='["خيال علمي"]', summary="كوكب تحكمه القردة"),
    dict(title="الحب على الطريقة العربية", author="ريم بسيوني", keywords='["حب"]', summary="عن الحب والطغيان"),
    dict(title="الحب", author="دومينيك فرنانديز", keywords='["حب", "مشاعر"]', summary="عن المشاعر والفن والموسيقى والحب"),
    dict(title="قاموس المشاعر الغامضة", author="جون كوينغ", genre="علم نفس", summary="مشاعر يصعب تسميتها"),
    dict(title="دليل كمبريدج للخيال العلمي", author="إدوارد جيمس", genre="نقد", summary="مرجع عن تاريخ الخيال العلمي ونقده"),
    dict(title="مدينة الآلات", author="كاتب آلات", subgenres='["خيال علمي"]', summary="مدينة تحكمها الآلات"),
    # 20–26: gothic (1.1)
    dict(title="ظل الريح", author="كارلوس زافون", subgenres='["غموض أدبي", "رواية قوطية"]', summary="برشلونة ومقبرة الكتب"),
    dict(title="أورا", author="كارلوس فوينتس", subgenres='["رواية قصيرة", "قوطية"]', summary="بيت مظلم وامرأة عجوز"),
    dict(title="مرتفعات ويذرنج", author="إميلي برونتي", keywords='["حب", "قوطي", "انتقام"]', summary="حب وانتقام في الريف"),
    dict(title="Dracula", author="Bram Stoker", language="en", keywords='["Horror", "Gothic", "Vampires"]', summary="مصاص دماء"),
    dict(title="المنزل قبل الظلام", author="رايلي ساجر", subgenres='["رعب"]', summary="قصر قديم وأسراره"),
    dict(title="ليلة في ضيافة الكونت", author="خالد أمين", subgenres='["رعب"]', keywords='["رعب", "قوطي", "قصر"]', summary="قلعة ومصاصو دماء"),
    dict(title="دير نورثانجر", author="جين أوستن", keywords='["قوطي", "سخرية"]', summary="فتاة تحب الروايات"),
    # 27–30: action for a boy of 14 (8.1)
    dict(title="طابق مخصص للقتل", author="لي تشايلد", subgenres='["تشويق"]', keywords='["أكشن", "جريمة"]', summary="جاك ريتشر ومطاردة"),
    dict(title="رجل تتعقبه الغربان", author="يوسف المحيميد", keywords='["مطاردة"]', summary="رجل مطارد في الرياض"),
    dict(title="رينكو والكنز", author="إيميلي تيشيدور", genre="يافعين", age_min=12, age_max=15, keywords='["مغامرات", "كنز"]',
         summary="مغامرة البحث عن كنز"),
    dict(title="ريمي بلا عائلة", author="هيكتور مالو", genre="يافعين", age_min=10, age_max=15, keywords='["مغامرة"]', summary="رحلة بحث عن العائلة"),
    # 31–33: princesses (37.x)
    dict(title="الأميرة الميتة والعمالقة السبعة", author="ألكسندر بوشكين", genre="أطفال", subgenres='["حكاية شعرية"]',
         page_count=40, summary="حكاية خيالية للصغار عن أميرة وعمالقة سبعة"),
    dict(title="سيف الدولة الحمداني", author="فالح فلوح", genre="أطفال", page_count=40, summary="سيرة الأمير وبطولاته للأطفال"),
    dict(title="أرنوب يتعلم العد", author="كاتب أرنوب", genre="أطفال", age_min=3, age_max=5, page_count=24, summary="كتاب عد للصغار"),
    # 34–37: Arsène Lupin (46.x)
    dict(title="أرسين لوبين اللص الظريف", author=LEB, original_year=1907, keywords='["مغامرات", "سرقة"]', summary="المجموعة الأولى من مغامراته"),
    dict(title="الحياة المزدوجة لأرسين لوبين", author=LEB, original_year=1910, series_name="أرسين لوبين", summary="لوبين مرة أخرى"),
    dict(title="اعترافات أرسين لوبين", author=LEB, series_name="أرسين لوبين", summary="حكايات لوبين"),
    dict(title="أرسين لوبين ودقات الساعة الثماني", author=LEB, series_name="أرسين لوبين", summary="ثماني قضايا"),
    # 38–41: the Neapolitan quartet (4.1)
    dict(title="صديقتي المذهلة", author=FER, series_name="رباعية نابولي", series_position=1, summary="صديقتان في نابولي"),
    dict(title="حكاية الاسم الجديد", author=FER, series_name="رباعية نابولي", series_position=2, summary="الصديقتان تكبران"),
    dict(title="الهاربون والباقون", author=FER, series_name="رباعية نابولي", series_position=3, summary="مسارات مختلفة"),
    dict(title="حكاية الطفلة الضائعة", author=FER, series_name="رباعية نابولي", series_position=4, summary="الجزء الأخير"),
    # 42–43: Nabati poetry (41.1)
    dict(title="مخطوطة العسافي (ديوان شعر - نبطي)", author="محمد الحمد", genre="شعر", subgenres='["شعر نبطي"]', summary="قصائد نبطية قديمة"),
    dict(title="سليمان العويس مختارات من شعره", author="موسى العويس", genre="شعر", subgenres='["شعر نبطي"]', summary="شعر نبطي وطني"),
    # 44–48: INBOX1124
    dict(title="يريفان", author="جيلبير سينويه", subgenres='["رواية تاريخية"]',
         summary="مأساة الأرمن إلى التهجير والمجازر في الحرب العالمية الأولى، ثم عمليات الاغتيال الانتقامية التي نفذها ناجون بعد الحرب"),
    dict(title="سارتوريس", author="وليام فوكنر", subjects='["الحرب العالمية الأولى", "العائلات"]', summary="طيار يعود من الحرب إلى عائلة جنوبية"),
    dict(title="شؤون عائلية", author="روينتون ميستري", subjects='["العائلات"]', summary="عائلة في بومباي"),
    dict(title="شجرة العائلة", author="كاتب عائلة", subjects='["العائلات"]', summary="سيرة عائلة روسية"),
    dict(title="الجندي الطيب شفيك وما جرى له في الحرب العالمية الأولى", author="ياروسلاف هاشيك", summary="جندي ساخر"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن الطبخ والبيت", "رواية عن الريف والزراعة",
        "قصة عن المدرسة والأصدقاء", "كتاب عن الاقتصاد والمال", "دراسة في الشعر الحديث", "رواية عن الهجرة"]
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
REPLY = {}
def respond(conv, facts_json, guidance, *a, **k):
    facts = json.loads(facts_json); captured.append({"facts": facts, "guidance": guidance})
    if REPLY:
        return {"reply": REPLY["text"], "show_book_ids": REPLY["ids"], "suggestions": [], "unanswered": ""}
    return {"reply": "ok", "show_book_ids": [f["id"] for f in facts][:2], "suggestions": [], "unanswered": ""}
A.chat.respond = respond
books = []
for k, b in enumerate(base):
    b.update(title="كتاب عام " + str(b["book_id"]), quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary=FILL[k % len(FILL)], hook="", keywords="",
             subjects="", subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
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
def _card(fmt="novel", *flags):
    return {"moods": [], "pace": None, "emotional_weight": None, "language_difficulty": None, "reader_level": "unknown", "perceived_length": None,
            "use_cases": [], "age_suitability": None, "format": fmt, "sensitive_content": list(flags), "themes": [],
            "confidence": {("sensitive_content", f): (0.8, False) for f in flags}, "severity": {f: None for f in flags}}
CARDS = {I[27]: _card("novel", "violence"), I[28]: _card("novel", "violence"), I[29]: _card("young_adult"), I[30]: _card("young_adult"),
         I[31]: _card("children"), I[32]: _card("children"), I[33]: _card("children"), I[4]: _card("children"), I[5]: _card("children")}
A.get_profile_cards = lambda: CARDS
SAUDI = {I[k] for k in range(0, 7)}
A.book_origins = lambda: {i: normalize("السعودية") for i in SAUDI}
BOOKER = {I[7]: 1998, I[8]: 2016, I[9]: 2002, I[10]: 1971}
A.honors.matches_award = lambda bid, keys, *a, **k: ([f"فاز بجائزة البوكر {BOOKER[bid]}"] if bid in BOOKER and "booker" in (keys or []) else [])
A.honors.newest_award_year = lambda bid, keys, *a, **k: BOOKER.get(bid) if "booker" in (keys or []) else None
# author records: Taha Hussein (his alias a title of honour), Badr bin Abdulmohsen (no book in stock), Leblanc, Ferrante
conn = models.get_connection()
AUT = {}
for _ar, _la, _al in ((TAHA, "Taha Hussein", ["Taha Hussein", "عميد الأدب العربي"]), (BADR, "Badr bin Abdulmohsen", ["بدر بن عبد المحسن"]),
                      (LEB, "Maurice Leblanc", ["Maurice Leblanc"]), (FER, "Elena Ferrante", ["Elena Ferrante"]),
                      ("فيودور دوستويفسكي", "Fyodor Dostoevsky", ["Fyodor Dostoevsky", "دوستويفسكي"])):
    _rec = authors.lookup(_ar, conn=conn, spelling=False)
    AUT[_ar] = _rec["author_id"] if _rec else conn.execute(
        "INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
        (_ar, _la, json.dumps(_al, ensure_ascii=False))).lastrowid
for _k, _a in ((11, TAHA), (34, LEB), (35, LEB), (36, LEB), (37, LEB), (38, FER), (39, FER), (40, FER), (41, FER)):
    conn.execute("INSERT OR IGNORE INTO book_authors (book_id, author_id, role, position, source) VALUES (?, ?, 'author', 0, 'research')",
                 (I[_k], AUT[_a]))
conn.commit(); conn.close()
getattr(author_flow, "_IDX46", {}).update(sig=None)


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


def asst(text, idx):
    return {"role": "assistant", "content": text, "book_ids": [I[i] for i in idx]}


# ================================================================ (1) family «a span of time is never an age» (35.1–35.3): the table
_DUR = ["روايات سعودية جديدة طلعت آخر ثلاث سنين", "كتب صدرت قبل خمس سنين", "رواية نزلت من سنتين", "روايات خلال السنتين الأخيرة",
        "روايات صدرت في آخر ٣ سنوات", "novels from the last 3 years", "books published in the past five years", "a novel that came out 2 years ago",
        "كتب انكتبت خلال آخر عشر سنين", "روايات صدرت آخر سنتين", "روايات من آخر ٥ سنين", "كتاب صار له ثلاث سنين بالسوق",
        "رواية عمرها عشر سنين بالسوق", "روايات صدرت ٢٠٢٤ او ٢٠٢٥", "رواية صدرت سنة ٢٠٢٣", "كتب سنة 2019", "روايات السنوات الثلاث الأخيرة",
        "رواية طلعت قبل ٣ سنوات", "روايات منذ عشر سنوات", "within the last two years", "روايات العشر سنين الأخيرة", "في آخر خمس سنوات",
        "over the last 10 years", "رواية قريتها قبل سنتين", "الخمس سنوات الماضية", "روايات صدرت خلال ٤ أعوام"]
_AGES = [("ولدي عمره ٣ سنين", [3]), ("بنتي ٥ سنوات", [5]), ("ولدي ثلاث سنين", [3]), ("عمرها ٣ سنين", [3]), ("my son is 3 years old", [3]),
         ("بنتي عمرها خمس سنوات", [5]), ("طفل ٤ سنين", [4]), ("ولدي عمره ١٤", [14]), ("ولدي عمره عشر سنين", [10]), ("بنت اختي ١٥ سنة", [15]),
         ("انا عمري ٣٥", [35]), ("كتب للأطفال من ٣ سنين", [3])]
for t in _DUR:
    ok(chat_rules.ages_in(t) == [], f"35 table: «{t}» says no age ({chat_rules.ages_in(t)})", "duration")
    ok(A.detect_audience(normalize(t)) is None, f"35 table: «{t}» names no child reader", "duration")
for t, want in _AGES:
    ok(chat_rules.ages_in(t) == want, f"35 table (negative): «{t}» is the age {want} ({chat_rules.ages_in(t)})", "duration")
for t, want in (("روايات سعودية جديدة طلعت آخر ثلاث سنين", (Y - 3, Y)), ("روايات صدرت خلال السنتين الأخيرة", (Y - 2, Y)),
                ("novels published in the last 5 years", (Y - 5, Y)), ("روايات الخمس سنوات الماضية", (Y - 5, Y)),
                ("عطني اسماء روايات سعودية صدرت ٢٠٢٤ او ٢٠٢٥", (2024, 2025)), ("رواية صدرت سنة ٢٠٢٣", (2023, 2023)),
                ("رواية تدور احداثها خلال عشر سنين", (None, None)), ("ولدي عمره ٣ سنين", (None, None)), ("كتب عن آخر سنة في حياته", (None, None))):
    ok(tuple(A.years_said(t)) == want, f"35 table: «{t}» → publication years {want} ({A.years_said(t)})", "duration")
# «لا مو لطفل» / "it's for me" / «عمري ٣٥» ends the carried age
for msgs, want in ((["روايات سعودية جديدة طلعت آخر ثلاث سنين", "لا مو لطفل، أنا ابي لي روايات سعودية حديثة"], None),
                   (["ولدي عمره ٣", "لا مو له، ابي لي انا رواية"], None), (["ولدي عمره ٣", "لا مو لطفل، ابي لي رواية"], None),
                   (["بنتي ٥ سنوات", "it's for me actually"], None), (["ولدي عمره ٣", "I'm 35, the book is for me"], 35),
                   (["ولدي عمره ٣", "انا عمري ٣٥ مو ٣"], 35), (["my son is 4", "not for a kid, for myself"], None)):
    ok(chat_rules.reader_person(msgs)[1] == want, f"35.2 table: «{msgs[-1]}» → reader's age {want} ({chat_rules.reader_person(msgs)[1]})", "not_child")
for msgs, want in ((["بنتي ٥ سنوات", "وأنا ابي رواية لي", "نرجع لبنتي"], 5), (["ولدي عمره ٣", "طيب ابي له قصة ثانية"], 3),
                   (["ابي لولدي مو لبنتي، عمره ٨"], 8), (["ولدي عمره ٩", "عمري ٣٥ وابي كتاب لولدي"], 9)):
    ok(chat_rules.reader_person(msgs)[1] == want, f"35.2 table (negative): «{msgs[-1]}» keeps the child's age {want} ({chat_rules.reader_person(msgs)[1]})",
       "not_child")
for t, want in (("لا مو لطفل", True), ("مو للأطفال ابي لي", True), ("it's for me", True), ("I'm 40", True), ("ابي قصة لولدي", False),
                ("وش عندكم جديد", False), ("عمري ١٥", False)):
    ok((not_child(t) is not False) == want, f"35.2 table: «{t}» says the visitor is the reader: {want}", "not_child")
ok(not model_age_ok(["روايات سعودية جديدة طلعت آخر ثلاث سنين"], 3), "35.1: the model's age 3 from «آخر ثلاث سنين» is dropped", "not_child")
ok(not model_age_ok(["روايات سعودية جديدة طلعت آخر ثلاث سنين", "لا مو لطفل، أنا ابي لي روايات سعودية حديثة"], 3),
   "35.2: the model's age 3 after «لا مو لطفل» is dropped", "not_child")
ok(model_age_ok(["ولدي عمره ٣ ويحب القطط"], 3) and model_age_ok(["ولأختهم الصغيرة سنة ونص؟"], 1.5),
   "35 negative: a child's age the model read from a child named stays", "not_child")
P35 = {"genres": ["رواية"], "original_languages": ["ar"]}
_saudi_novels = {I[0], I[1], I[2], I[3]}
for msgs, extra in ((["روايات سعودية جديدة طلعت آخر ثلاث سنين"], {}),
                    (["روايات سعودية جديدة طلعت آخر ثلاث سنين", asst("«أصلي مع بابا»", [4]), "لا مو لطفل، أنا ابي لي روايات سعودية حديثة"],
                     {"publication_years": [Y - 3, Y]}),
                    (["روايات سعودية جديدة طلعت آخر ثلاث سنين", asst("«أصلي مع بابا»", [4]), "لا مو لطفل، أنا ابي لي روايات سعودية حديثة",
                      asst("«سلسلة قصص الأنبياء»", [5]), "عطني اسماء روايات سعودية صدرت ٢٠٢٤ او ٢٠٢٥"], {})):
    _r, ids, _gd, _d = run(msgs, prefs=P35, author_countries=["السعودية"], reader_age=3, **extra)
    ok(ids and set(ids[:2]) <= _saudi_novels and I[4] not in ids[:3] and I[5] not in ids[:3],
       f"35: «{msgs[-1]}» → recent Saudi novels, no picture book ({ids[:4]})", "duration_run")
    ok(_r.get("audience") not in ("children",) and not _r.get("audience_age"), f"35: «{msgs[-1]}» — no child reader ({_r.get('audience')})",
       "duration_run")
_r, ids, _gd, _d = run(["روايات سعودية جديدة طلعت آخر ثلاث سنين"], prefs=P35, author_countries=["السعودية"])
ok(I[6] not in ids and f"{Y - 3}" in _gd, f"35.1: the last three years ({Y - 3}–{Y}) are the books' years, not «شقة الحرية» 1994", "duration_run")
_r, ids, _gd, _d = run(["ولدي عمره ٤ يحب القصص المصورة"], prefs={"genres": ["أطفال"], "audience": "children"})
ok(_r.get("audience") == "children" and I[33] in ids[:4], f"35 negative: a boy of 4 → the picture books ({ids[:4]})", "duration_run")

# ================================================================ (2) family «an author the visitor never named» (10.1) and «the shortest of
# the prize's books» (10.3, the QADFIX49 27.1 family): the tables
_names = lambda t: [p["ids"] for p in author_flow.persons_named46(t, authors, strict=True)]
for t, want in (("حتى لو مترجمة للعربي", False), ("وش أقصر رواية فازت بالبوكر الإنجليزية عندكم؟ حتى لو مترجمة للعربي عادي", False),
                ("رواية مترجمة للعربي", False), ("ابيها بالإنجليزي", False), ("النسخة العربية", False),
                ("عندكم شي لطه حسين؟", True), ("ابي كتب عميد الأدب العربي", True), ("Taha Hussein books?", True)):
    ok(bool([x for x in _names(t) if AUT[TAHA] in x]) == want, f"10.1 table: «{t}» names Taha Hussein: {want} ({_names(t)})", "unsaid")
ok(epithet("عميد الأدب العربي") and epithet("أمير الشعراء") and not epithet("طه حسين") and not epithet("أبو القاسم الشابي"),
   "10.1 table: a title of honour is no name with a family word", "unsaid")
RT = {"name_as_written": TAHA, "full_name": TAHA, "aliases": [], "mode": "works"}
RD = {"name_as_written": "فيودور دوستويفسكي", "full_name": "فيودور دوستويفسكي", "aliases": ["Fyodor Dostoevsky"], "mode": "works"}
_U = lambda *m: [{"role": "user", "content": x} if isinstance(x, str) else x for x in m]
for msgs, req, it_, want in (
        (_U("وش أقصر رواية فازت بالبوكر الإنجليزية عندكم؟ حتى لو مترجمة للعربي عادي"), RT, {}, True),
        (_U("ابي رواية عن الحرب"), RT, {}, True),
        (_U("عندكم شي لطه حسين؟"), RT, {}, False),
        (_U("عندكم شي لطه حسن؟"), RT, {}, False),
        (_U("ابي كتب عميد الأدب العربي"), RT, {}, False),
        (_U("عندكم «الأيام»؟", asst("عندنا «الأيام» لطه حسين", [11]), "وش غيره له؟"), RT, {}, False),
        (_U("ابي سيرة", asst("«الأيام»", [11]), "وش غيره؟"), RT, {}, False),
        (_U("ابي شي لدستيوفسكي"), RD, {}, False),
        (_U("Got any Dostoevsky?"), RD, {}, False),
        (_U("ابي رواية روسية طويلة"), RD, {}, True),
        (_U("عندكم شي للكاتب المصري الأعمى؟"), RT, {}, False),
        (_U("the Russian novelist who wrote about gamblers"), RD, {}, False),
        (_U("عندكم الأيام؟"), RT, {"mentioned_titles": ["الأيام"]}, False),
        (_U("ابي رواية عن الحرب"), dict(RT, mode="similar"), {}, False)):
    ok(bool(unsaid(msgs, req, dict({"mentioned_titles": [], "references": []}, **it_), _AB)) == want,
       f"10.1 table: «{msgs[-1]['content']}» with the request «{req['name_as_written']}» ({req['mode']}) is unsaid: {want}", "unsaid")
P10 = {"genres": ["رواية"], "awards": ["booker"]}
_r, ids, _gd, _d = run(["وش أقصر رواية فازت بالبوكر الإنجليزية عندكم؟ حتى لو مترجمة للعربي عادي"], prefs=dict(P10, authors=[TAHA]),
                       author_request=RT, order_by="shortest")
ok(ids[:1] == [I[7]] and I[11] not in ids, f"10.1: the shortest Booker winner → «أمستردام» 240, never Taha Hussein ({ids[:4]})", "unsaid_run")
ok(_d.get("author_unsaid50") and not _d.get("authors_named46"), "10.1: the author nobody named is dropped (debug)", "unsaid_run")
_r, ids, _gd, _d = run(["عندكم شي لطه حسين؟"], prefs={"authors": [TAHA]}, author_request=RT)
ok(I[11] in ids[:2] and not _d.get("author_unsaid50"), f"10.1 negative: «عندكم شي لطه حسين؟» → «الأيام» ({ids[:3]})", "unsaid_run")
_SHOW10 = asst("إيه، عندنا ٤ كتب فازت بجائزة البوكر نفسها. منها «الخائن» و«حياة باي».", [8, 9])
for q in ("طيب أقصر وحدة فيهم كم صفحة؟", "أي واحد أقصر فيهم؟", "وش أقصرها؟"):
    _r, ids, _gd, _d = run(["يعني ما عندكم ولا رواية فازت بالبوكر؟", _SHOW10, q], intent="about_book", prefs=P10, order_by="shortest",
                           about_shown=True)
    ok(ids[:1] == [I[7]] and _d.get("prize_all50"), f"10.3: «{q}» after «٤ كتب فازت» → «أمستردام» 240 over all four ({ids[:4]})", "prize_all")
_r, ids, _gd, _d = run(["يعني ما عندكم ولا رواية فازت بالبوكر؟", asst("منها «الخائن» و«حياة باي».", [8, 9]), "أي واحد أقصر فيهم؟"],
                       intent="about_book", prefs=P10, order_by="shortest", about_shown=True)
ok(ids[:1] == [I[8]] and not _d.get("prize_all50"), f"10.3 negative: no count said → the shorter of the two shown («الخائن») ({ids[:3]})", "prize_all")
for txt, shown, want in (("عندنا ١٢ كتابًا فاز بجائزة البوكر نفسها. منها «الخائن» و«حياة باي».", [8, 9], True),
                         ("We have 12 Booker winners; two of them: The Sellout and Life of Pi.", [8, 9], True),
                         ("عندنا «الخائن» و«حياة باي».", [8, 9], False), ("فازت بالبوكر ٢٠١٦ و٢٠٠٢", [8, 9], False),
                         ("عندنا ٢ كتاب منها", [8, 9], False)):
    ok(bool(counted_more(_U("x", asst(txt, shown)), [I[i] for i in shown])) == want, f"10.3 table: «{txt}» counted more than shown: {want}", "prize_all")

# ================================================================ (3) family «the kind said governs; a describing verb is no subject» (32.x)
for topic, msgs, want in (("الحب", ["قصة خيال علمي فيها روبوتات تحس وتحب"], True), ("المشاعر", ["قصة خيال علمي فيها روبوتات تحس وتحب"], True),
                          ("المشاعر", ["قصة خيال علمي فيها روبوتات تحس وتحب", "اقصد روايات خيال علمي، مو روايات حب"], True),
                          ("الحب", ["رواية عن آلة تحب صاحبها"], True), ("التفكير", ["خيال علمي عن آلات تفكر"], True),
                          ("love", ["sci-fi about robots that love"], True), ("feelings", ["a robot that feels"], True),
                          ("الحياة", ["رواية عن كائنات تعيش في البحر"], True), ("الأحلام", ["قصة عن آلة تحلم"], True),
                          # negatives: the noun itself said
                          ("الحب", ["رواية عن الحب"], False), ("الحب", ["ابي قصة حب"], False), ("المشاعر", ["كتاب عن المشاعر والعواطف"], False),
                          ("love", ["a love story"], False), ("الروبوتات", ["قصة فيها روبوتات تحب"], False), ("الحرب", ["رواية عن الحرب"], False)):
    ok(bool(verb_topic(topic, msgs)) == want, f"32 table: «{topic}» from «{msgs[-1]}» is only a describing verb: {want}", "verb_topic")
for t, want in (("اقصد روايات خيال علمي، مو روايات حب", True), ("مو روايات رومانسية", True), ("بدون روايات رعب", True),
                ("ابي روايات خيال علمي", True), ("مو روايات أصلا، ابي كتاب واقعي", False), ("مو روايات", False), ("بدون روايات", False)):
    ok(bool(kind_refused(t)) == want, f"32.2 table: «{t}» refuses one kind of novel (not novels): {want}", "verb_topic")
P32 = {"genres": ["رواية"], "subgenres": ["خيال علمي"], "unsupported_requests": ["الروبوتات", "المشاعر", "الحب"]}
_love = {I[15], I[16], I[17]}
_r, ids, _gd, _d = run(["قصة خيال علمي فيها روبوتات تحس وتحب"], prefs=P32)
ok(ids[:1] == [I[12]] and not set(ids[:2]) & _love, f"32.1: robots that feel and love → «Klara and the Sun», no love novel ({ids[:4]})", "verb_run")
ok(set(_d.get("verb_topics50") or []) == {"المشاعر", "الحب"}, "32.1: «تحس / تحب» are no subjects of their own (debug)", "verb_run")
_r, ids, _gd, _d = run(["قصة خيال علمي فيها روبوتات تحس وتحب", asst("«الحب على الطريقة العربية» و«الحب»", [15, 16]),
                        "اقصد روايات خيال علمي، مو روايات حب"],
                       prefs={"genres": ["رواية"], "subgenres": ["خيال علمي"], "unsupported_requests": ["الروبوتات", "المشاعر"],
                              "subgenres_exclude": ["رواية رومانسية"]}, wants_new_options=True)
ok(I[12] in ids[:2] and not set(ids[:3]) & (_love | {I[18]}), f"32.2: «مو روايات حب» → science fiction novels (Klara), no criticism handbook ({ids[:4]})",
   "verb_run")
_r, ids, _gd, _d = run(["ابي رواية عن الحب"], prefs={"genres": ["رواية"], "unsupported_requests": ["الحب"]})
ok(set(ids[:2]) & {I[15], I[16]}, f"32 negative: «رواية عن الحب» → the love novels ({ids[:3]})", "verb_run")
_r, ids, _gd, _d = run(["مو روايات أصلا، ابي كتاب واقعي عن المشاعر"], prefs={"unsupported_requests": ["المشاعر"]})
ok(I[17] in ids[:2], f"32 negative: «مو روايات أصلا» → non-fiction («قاموس المشاعر الغامضة») ({ids[:3]})", "verb_run")
_pk = {"genres": ["رواية"], "subgenres": ["خيال علمي"], "subgenres_exclude": ["رواية رومانسية"]}
ok(A.refusals_ok(_AB[I[12]], None, _pk, {"moods": set(), "weight": set()}),
   "32.2: a science fiction book with the keyword «Love» is not refused as romance when science fiction is wished", "verb_run")
_rom = dict(_AB[I[13]], subgenres='["خيال علمي", "رواية رومانسية"]')
ok(not A.refusals_ok(_rom, None, _pk, {"moods": set(), "weight": set()}),
   "32.2 negative: a book recorded as science fiction AND romance is refused", "verb_run")

# ================================================================ (4) medium: «رعب قوطي» (1.1, the QADFIX49 6.1 family), the table
_GOTH = [("رعب قوطي", 20, True), ("رعب قوطي", 21, True), ("رعب قوطي", 22, True), ("رعب قوطي", 23, True), ("قوطي", 20, True),
         ("قوطية", 21, True), ("رواية قوطية", 22, True), ("القوطية", 26, True), ("gothic", 23, True), ("gothic horror", 20, True),
         ("أدب قوطي", 21, True), ("روايات قوطية", 25, True),
         # negatives: no gothic word on the record, or no gothic wished
         ("رعب قوطي", 13, False), ("قوطي", 24, False), ("رعب", 20, False), ("غموض", 22, False), ("خيال علمي", 23, False)]
for phrase, k, want in _GOTH:
    ok(bool(A.matching_subgenres(_AB[I[k]], {"subgenres": [phrase]})) == want,
       f"1.1 table: «{phrase}» answered by «{_AB[I[k]]['title']}»: {want}", "gothic")
for p, want in (("قصر قديم", True), ("ضباب", True), ("جو كئيب", True), ("بيت مهجور", True), ("old mansion", True),
                ("الحرب", False), ("مصاصي الدماء", False), ("قصر قديم وعائلة", False)):
    ok(bool(atmos(p)) == want, f"1.1 table: «{p}» is only a setting / weather: {want}", "gothic")
_GOTHS = {I[k] for k in (20, 21, 22, 23, 24, 25, 26)}
_r, ids, _gd, _d = run(["ودي برواية رعب قوطي، قصر قديم وجو كئيب وضباب"],
                       prefs={"genres": ["رواية"], "subgenres": ["رعب قوطي"], "moods_include": ["dark"], "unsupported_requests": ["قصر قديم", "ضباب"]})
ok(len(set(ids) & _GOTHS) >= 3 and set(ids[:2]) <= _GOTHS, f"1.1: «رعب قوطي، قصر قديم…» → several gothic novels, the castle ones first ({ids[:6]})",
   "gothic_run")
ok(set(ids[:2]) & {I[24], I[25]}, f"1.1: the books whose record has the castle come first ({ids[:3]})", "gothic_run")
_r, ids, _gd, _d = run(["ابي رواية قوطية"], prefs={"genres": ["رواية"], "subgenres": ["قوطية"]})
ok(len(set(ids) & _GOTHS) >= 3, f"1.1: «رواية قوطية» → the gothic novels by their record ({ids[:5]})", "gothic_run")
_r, ids, _gd, _d = run(["ابي رواية رعب عن مصاصي الدماء"], prefs={"genres": ["رواية"], "subgenres": ["رعب"], "unsupported_requests": ["مصاصي الدماء"]})
ok(not _d.get("atmosphere50"), "1.1 negative: «مصاصي الدماء» is a subject, not a setting", "gothic_run")

# ================================================================ (4) medium 8.1: a boy of 14 and action → the young shelves first
_r, ids, _gd, _d = run(["ولدي عمره ١٤ ويبي رواية أكشن ومطاردات"],
                       prefs={"genres": ["رواية"], "subgenres": ["أكشن", "مطاردات"], "audience": "young_adult"})
ok(set(ids[:2]) <= {I[29], I[30]}, f"8.1: «أكشن ومطاردات» for 14 → «رينكو والكنز» / «ريمي بلا عائلة» before Lee Child ({ids[:4]})", "ya_action")
ok(I[27] not in ids[:2], "8.1: the adult novel with violence is not among the first two", "ya_action")
for t, want in (("أكشن", True), ("مطاردات", True), ("action and chases", True), ("مغامرات", False), ("رومانسية", False)):
    ok(("action" in A.young_kinds33([t])) == want, f"8.1 table: «{t}» is the young readers' action kind: {want}", "ya_action")
_r, ids, _gd, _d = run(["ابي رواية أكشن ومطاردات"], prefs={"genres": ["رواية"], "subgenres": ["أكشن", "مطاردات"]})
ok(I[29] not in ids[:2] and I[30] not in ids[:2], f"8.1 negative: a grown-up's action → no young readers' shelf first ({ids[:3]})", "ya_action")

# ================================================================ (4) medium 37.x: a princess is never «أمير»
for w, masc, want in (("الأميرات", "امير", False), ("أميرة", "امير", False), ("الملكة", "ملك", False), ("الأمير", "امير", True),
                      ("الملوك", "ملك", True), ("المعلمات", "معلم", True), ("البنات", "بنات", True)):
    ok((masc in topics.stems(w)) == want, f"37 table: «{w}» reaches «{masc}»: {want}", "princess")
_r, ids, _gd, _d = run(["بنتي في الروضة مهووسة بالأميرات"], prefs={"genres": ["أطفال"], "unsupported_requests": ["الأميرات"], "audience": "children"})
ok(ids[:1] == [I[31]] and I[32] not in ids[:2], f"37.1: princesses for a girl in kindergarten → «الأميرة الميتة…», never «سيف الدولة» ({ids[:3]})",
   "princess")
_r, ids, _gd, _d = run(["بنتي في الروضة مهووسة بالأميرات", asst("«الأميرة الميتة والعمالقة السبعة»", [31]), "طيب وأخوها عمره ١٢ يبي خيال علمي",
                        asst("«كوكب القردة» و«مدينة الآلات»", [14, 19]), "وبنتي الصغيرة اللي بالروضة؟ ابي لها قصة أميرات بالعربي"],
                       prefs={"genres": ["أطفال"], "unsupported_requests": ["الأميرات"], "audience": "children"}, wants_new_options=True)
ok(I[31] in ids[:2], f"37.3 (replay): back to the girl after her brother → the princess book shown for her comes back ({ids[:3]})", "princess")
_r, ids, _gd, _d = run(["ولدي عمره ٦ يحب قصص الأمراء والفرسان"], prefs={"genres": ["أطفال"], "unsupported_requests": ["الأمراء"], "audience": "children"})
ok(I[32] in ids[:2], f"37 negative: «الأمراء» → «سيف الدولة الحمداني» ({ids[:3]})", "princess")

# ================================================================ (4) medium 46.x: the first book of a series named
_allb = {b["book_id"]: b for b in books}
for t, want in (("طيب ارسين لوبين وش الجزء الأول منه؟", "أرسين لوبين"), ("يعني وش اول كتاب صدر لأرسين لوبين عندكم؟", "أرسين لوبين"),
                ("رباعية نابولي من وين ابدا؟", "رباعية نابولي"), ("ابي رواية بوليسية", None), ("وش اول كتاب لنجيب محفوظ؟", None)):
    s = series_named(t, _allb)
    ok((s[0] if s else None) == want, f"46 table: «{t}» names the series {want} ({s[0] if s else None})", "series_first")
for t, want in (("وش الجزء الأول منه؟", True), ("وش اول كتاب صدر له؟", True), ("من وين ابدا؟", True), ("which is the first book?", True),
                ("وش آخر جزء؟", False), ("كم سعره؟", False)):
    ok(bool(first_asked(t)) == want, f"46 table: «{t}» asks for the first: {want}", "series_first")
_fs = first_of([_AB[I[k]] for k in (34, 35, 36, 37)])
ok(_fs and _fs[0]["book_id"] == I[34] and _fs[1] == "year", "46: with no positions, the earliest year (1907) is the first", "series_first")
_fs = first_of([_AB[I[k]] for k in (38, 39, 40, 41)])
ok(_fs and _fs[0]["book_id"] == I[38] and _fs[1] == "position", "46: a series_position 1 is the first", "series_first")
ok(first_of([_AB[I[k]] for k in (36, 37)]) is None, "46 negative: no position and no years → no first said", "series_first")
for q in ("طيب ارسين لوبين وش الجزء الأول منه؟", "يعني وش اول كتاب صدر لأرسين لوبين عندكم؟"):
    _r, ids, _gd, _d = run(["ودي ابدأ سلسلة بوليسية طويلة", asst("«قضية ست الحسن» أو أرسين لوبين", [44]), q],
                           intent="about_book" if "الجزء" in q else "recommend", prefs={"genres": ["رواية"], "subgenres": ["بوليسية"]})
    ok(ids[:1] == [I[34]] and "اللص الظريف" in _gd and "1907" in _gd, f"46: «{q}» → «أرسين لوبين اللص الظريف» (1907) ({ids[:3]})", "series_first")

# ================================================================ (5) minor 4.1 «روايات نابولي», 41.1 a named author with no book in stock
for m, ctx, want in (("روايات نابولي", [], "رباعية نابولي"), ("روايات نابولي حقت إيلينا فيرانتي", [FER], "رباعية نابولي"),
                     ("سلسلة نابولي", [], "رباعية نابولي"), ("the Neapolitan novels", [], "رباعية نابولي"),
                     ("روايات نجيب محفوظ", [], None), ("روايات الحب", [], None), ("روايات عن نابليون", [], None)):
    got = A.collective_work49(m, ctx, _allb)
    ok((got[0] if got else None) == want, f"4.1 table: «{m}» → {want} ({got[0] if got else None})", "collective")
_r, ids, _gd, _d = run(["سمعت عن روايات نابولي حقت إيلينا فيرانتي، عندكم كلها؟ وبأي وحدة ابدا"], mentioned_titles=["روايات نابولي"],
                       prefs={"genres": ["رواية"], "authors": [FER]},
                       author_request={"name_as_written": FER, "full_name": FER, "aliases": ["Elena Ferrante"], "mode": "works"})
ok(ids[:1] == [I[38]] and "٤ أجزاء" in _gd and "كلها متوفرة" in _gd, f"4.1: «روايات نابولي… عندكم كلها؟» → the four parts, all in stock ({ids[:4]})",
   "collective")
AB = {"name_as_written": BADR, "full_name": BADR, "aliases": ["بدر بن عبد المحسن"], "mode": "both"}
_r, ids, _gd, _d = run(["أبغى شعر نبطي، شي لبدر بن عبدالمحسن أو أي شاعر سعودي كبير"],
                       prefs={"genres": ["شعر"], "subgenres": ["نبطي"], "authors": [BADR]}, author_request=AB)
ok(_d.get("absent_both50") and "نفسه شيء: قل ذلك أولًا" in _gd, f"41.1: no book of Badr's in stock is said first ({ids[:3]})")
_r, ids, _gd, _d = run(["ابي روايات لإيلينا فيرانتي أو شي يشبهها"], prefs={"genres": ["رواية"], "authors": [FER]},
                       author_request={"name_as_written": FER, "full_name": FER, "aliases": [], "mode": "both"})
ok(not _d.get("absent_both50"), "41.1 negative: an author with books in stock is not said absent")

# ================================================================ (6) INBOX1124: «النائجين من الحرب العالمية الأولى أو اهاليهم»
for w, want in (("النائجين", "ناج"), ("الناجين", "ناج"), ("الناجون", "ناج"), ("نائجين", "ناج")):
    ok(want in topics.stems(w), f"INBOX1124 table: «{w}» reaches «{want}»", "inbox")
ok("ناج" not in topics.stems("النائم") and "ناج" not in topics.stems("الناس"), "INBOX1124 negative: «النائم» / «الناس» are no survivors", "inbox")
for subj in (["الحرب العالمية الأولى", "الناجون", "العائلات"], ["الحرب العالمية الأولى", "النائجين", "اهاليهم"]):
    _r, ids, _gd, _d = run(["كتب عن النائجين من الحرب العالمية الأولى أو اهاليهم"], prefs={"unsupported_requests": subj})
    ok(I[44] in ids[:4], f"INBOX1124: {subj} → «يريفان» (the war and its survivors) among the first ({ids[:5]})", "inbox")
    ok(ids.index(I[44]) < ids.index(I[46]) if I[46] in ids else True, "INBOX1124: «يريفان» before «شؤون عائلية» (families only)", "inbox")
_r, ids, _gd, _d = run(["ابي كتب عن العائلات"], prefs={"unsupported_requests": ["العائلات"]})
ok(I[44] not in ids[:3], f"INBOX1124 negative: «العائلات» alone → no «يريفان» first ({ids[:3]})", "inbox")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
