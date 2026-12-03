"""[QADFIX49] Fixes for the QAD round 2026-11-24 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 6.1 «رعب نفسي مو دموي» → two psychology books (a kind with a qualifier is that kind, for every age; the kind said now stays
    when the subject is searched again) and 6.3 «عندكم لستيفن كينغ نفسه؟» → «ما أقدر أؤكد» (a refusal carried from before never empties
    a named author: his books, with the warning);
(2) grave 29.1 "novels adapted into a TV series?" → nothing (a TV series is the screen, never a series of books);
(3) grave 33.1–33.2 «اولاد حارتنا ولا الثلاثية؟» / «اقصد ثلاثية نجيب محفوظ» → Fosse's «ثلاثية» (a work known by a collective name is
    read from its parts in our series records; the author named or one of his works says whose);
(4) grave 49.1 «التراث النجدي» → Palestinian embroidery (a place's adjective is the place);
(5) medium 5.1–5.2 / 48.1–48.3 (the age said is read and carried; «كنوز مدفونة» is never cut to «مدفونة»; «شي انظف» is a clean wish),
    17.1 (the kind wished first by the record), 27.1–27.2 (a prize's shortest over every copy), 39.2 (the shown book that fits stays);
(6) minor 8.2, 9.1, 10.1, 12.1–12.2, 34.3.
The returning families carry a table of wordings (Arabic / English) with negatives each."""
import json, os, re, sys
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

_g = lambda name, default: getattr(A, name, default)
qualified = _g("_qualified_kind49", lambda p, l: False)
collective = _g("collective_work49", lambda *a, **k: None)
screen_only = _g("screen_series_only49", lambda t: False)
any_lang = _g("any_language49", lambda t: False)

# ---------------------------------------------------------------- synthetic catalog (records shortened from data/library.db 2026-11-24, on
# prototype ids) + neutral filler
KING, MAHF, FER = "ستيفن كينغ", "نجيب محفوظ", "إيلينا فيرانتي"
SPEC = [
    # 0–9: horror / psychology (6.x)
    dict(title="البريق", author=KING, subgenres='["رعب"]', keywords='["رعب", "إثارة نفسية"]', summary="فندق معزول في الشتاء"),
    dict(title="كاري", author=KING, subgenres='["رعب"]', keywords='["رعب", "تشويق"]', summary="فتاة تتعرض للتنمر"),
    dict(title="أشباح هيل هاوس", author="شيرلي جاكسون", subgenres='["رعب"]', keywords='["رعب", "منزل", "نفس"]', summary="بيت قديم وضيوف"),
    dict(title="طفل روزماري", author="آيرا ليفين", subgenres='["رعب"]', keywords='["رعب", "شيطان"]', summary="زوجان في نيويورك"),
    dict(title="الغوريلا الخفية", genre="علم نفس", subjects='["العقل", "الإدراك"]', summary="كيف يخدعنا العقل والتلاعب بالعقل في الإدراك"),
    dict(title="اغتصاب العقل", genre="علم نفس", subjects='["غسل الدماغ"]', summary="غسل الدماغ والتلاعب بالعقل والسيطرة على الفكر"),
    dict(title="حمى الأحلام", subgenres='["رعب"]', keywords='["رعب نفسي", "أمومة"]', summary="امرأة في مستشفى ريفي"),
    dict(title="الشبيه", subgenres='["تشويق نفسي"]', summary="رجل يرى شبيهه في فيلم"),
    dict(title="جريمة في القطار", subgenres='["تشويق"]', summary="رحلة طويلة وجريمة"),
    dict(title="مدينة الآلات", subgenres='["خيال علمي"]', summary="مدينة تحكمها الآلات"),
    # 10–14: screen series (29.1)
    dict(title="أعمدة الأرض", subgenres='["رواية تاريخية"]', page_count=1232, summary="بناء كاتدرائية في القرون الوسطى"),
    dict(title="الدون الهادئ", subgenres='["رواية تاريخية"]', page_count=2141, summary="القوزاق والحرب"),
    dict(title="ميلينيوم 1", author="ستيغ لارسون", series_name="ميلينيوم", series_position=1, summary="صحفي ومخترقة"),
    dict(title="ميلينيوم 2", author="ستيغ لارسون", series_name="ميلينيوم", series_position=2, summary="صحفي ومخترقة مرة ثانية"),
    dict(title="خريف القصر", subgenres='["رواية تاريخية"]', summary="قصر في العهد العثماني"),
    # 15–22: collective names (33.x)
    dict(title="أولاد حارتنا", author=MAHF, page_count=560, summary="حارة ورموزها"),
    dict(title="بين القصرين", author=MAHF, series_name="ثلاثية القاهرة", series_position=1, page_count=581, summary="أسرة السيد أحمد عبد الجواد"),
    dict(title="قصر الشوق", author=MAHF, series_name="ثلاثية القاهرة", series_position=2, page_count=520, summary="الجيل الثاني"),
    dict(title="السكرية", author=MAHF, series_name="ثلاثية القاهرة", series_position=3, page_count=470, summary="الجيل الثالث"),
    dict(title="ثلاثية", author="جون فوسه", series_name="ثلاثية فوسه", page_count=280, summary="ثلاث روايات قصيرة في مجلد"),
    dict(title="صديقتي المذهلة", author=FER, series_name="رباعية نابولي", series_position=1, summary="صديقتان في نابولي"),
    dict(title="حكاية الاسم الجديد", author=FER, series_name="رباعية نابولي", series_position=2, summary="الصديقتان تكبران"),
    dict(title="ثلاثية غرناطة", author="رضوى عاشور", series_name="ثلاثية غرناطة", summary="غرناطة ومريمة والرحيل"),
    # 23–27: places (49.1)
    dict(title="أحوال المرأة النجدية في عهد الدولة السعودية الثانية", genre="تاريخ", summary="دراسة لأوضاع نساء نجد"),
    dict(title="رحلة إلى نجد مهد العرب", genre="أدب رحلات", summary="رحلة الليدي آن بلنت إلى جبل شمر"),
    dict(title="التطريز الفلسطيني: غرزة الفلاحي", genre="فنون وسينما", summary="التراث الشعبي الفلسطيني والعادات في التطريز"),
    dict(title="تقاليد التراث", genre="فنون وسينما", summary="العمارة الشعبية والعادات والتراث"),
    dict(title="تاريخ الأحساء الحديث", genre="تاريخ", summary="الأحساء في القرن التاسع عشر"),
    # 28–31: children (5.x)
    dict(title="قصة الباحثين عن الكنز", genre="أطفال", age_min=9, age_max=11, keywords='["مغامرات"]', summary="إخوة يحاولون العثور على كنز"),
    dict(title="جورج والبحث عن الكنز الكوني", genre="أطفال", age_min=8, age_max=12, summary="جورج وآني في مهمة"),
    dict(title="أرنوب يتعلم العد", genre="أطفال", age_min=3, age_max=5, summary="كتاب عد للصغار"),
    dict(title="القرية المدفونة", summary="قرية مدفونة تحت الرمال وأهلها"),
    # 32–36: young readers' romance (17.1)
    dict(title="Everything, Everything", genre="يافعين", age_min=12, language="en", keywords='["YA", "Romance", "Illness"]', summary="فتاة لا تخرج من البيت"),
    dict(title="Anna and the French Kiss", genre="يافعين", age_min=12, language="en", keywords='["YA", "Romance", "Paris"]', summary="سنة في باريس"),
    dict(title="شقائق النعمان", genre="يافعين", age_min=13, summary="شقيقان في أجواء الحرب"),
    dict(title="45 ساعة تحت الثلج", genre="يافعين", age_min=13, summary="مراهقون عالقون في الثلج"),
    dict(title="سكوت بيلجريم 1", genre="يافعين", age_min=13, keywords='["كوميكس", "تشويق"]', summary="شاب وفرقته الموسيقية"),
    # 37–40: Pulitzer winners (27)
    dict(title="العجوز والبحر", author="إرنست همنغواي", page_count=151, summary="صياد عجوز وسمكة كبيرة"),
    dict(title="The Nickel Boys", author="Colson Whitehead", language="en", page_count=224, summary="إصلاحية في فلوريدا"),
    dict(title="The Road", author="Cormac McCarthy", language="en", page_count=287, summary="أب وابنه بعد الكارثة"),
    dict(title="الأرض الطيبة", author="بيرل بك", page_count=205, summary="فلاح صيني وأرضه"),
    # 41–44: the 18th century (39.2)
    dict(title="كنديد أو التفاؤل", author="فولتير", original_year=1759, page_count=174, subgenres='["كلاسيكيات"]', summary="شاب يتعلم أن العالم ليس الأفضل"),
    dict(title="كلافيجو", author="غوته", genre="مسرحية", original_year=1774, page_count=148, subgenres='["كلاسيكيات"]', summary="الطموح والوفاء"),
    dict(title="آلام فرتر", author="غوته", original_year=1774, page_count=239, subgenres='["كلاسيكيات"]', summary="رسائل حب يائس"),
    dict(title="جوستين", author="الماركيز دو ساد", original_year=1791, page_count=448, subgenres='["كلاسيكيات"]', summary="فتاة تواجه الشرور"),
    # 45–47: science fiction for 13 (48.x)
    dict(title="بيت العقرب", genre="يافعين", age_min=12, subgenres='["خيال علمي"]', summary="فتى مستنسخ في مزرعة"),
    dict(title="The Maze Runner", genre="يافعين", age_min=12, language="en", subgenres='["خيال علمي"]', summary="فتيان في متاهة"),
    dict(title="استدعاء ذاتي", subgenres='["خيال علمي"]', summary="الذاكرة والزمن"),
    # 48–52: Márquez (9.1) and al-Qusaibi (10.1)
    dict(title="ليس لدى الكولونيل من يكاتبه", author="غابرييل غارسيا ماركيز", summary="عقيد ينتظر"),
    dict(title="عشت لأروي", author="غابرييل غارسيا ماركيز", page_count=560, summary="سيرته"),
    dict(title="عشت لأروي", author="غابرييل غارسيا ماركيز", page_count=560, publisher="دار ثانية", summary="سيرته، طبعة ثانية"),
    dict(title="العصفورية", author="غازي القصيبي", summary="رواية ساخرة في مصحة"),
    dict(title="سبعة", author="غازي القصيبي", summary="سبعة رجال"),
    # 53–55: poetry (12)
    dict(title="مخطوطة العسافي (ديوان شعر - نبطي)", genre="شعر", summary="قصائد نبطية قديمة"),
    dict(title="نهر الشعر العربي", genre="شعر", summary="مختارات من الشعر الحديث"),
    dict(title="محاورة الاستشراق", genre="فكر", summary="حوار في نقد الاستشراق"),
    # 56–58: 34.3
    dict(title="الذكاء الإصطناعي", genre="علوم", summary="مقدمة في الذكاء الاصطناعي"),
    dict(title="أغنية من أجل ليا", subgenres='["خيال علمي"]', page_count=110, summary="كوكب بعيد"),
    dict(title="شمس منتصف الليل", subgenres='["خيال علمي"]', page_count=166, summary="جريمة في المستقبل"),
    # 59: 8.2
    dict(title="صرصار الليل على الموقد", author="تشارلز ديكنز", original_year=1845, page_count=143, summary="حكاية عائلية"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن الطبخ والبيت", "رواية عن الحب والفقد",
        "قصة عن المدرسة والأصدقاء", "كتاب عن الاقتصاد والمال", "رواية عن الريف والزراعة", "دراسة في الشعر الحديث"]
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
def _card(*flags):
    return {"moods": [], "pace": None, "emotional_weight": None, "language_difficulty": None, "reader_level": "unknown", "perceived_length": None,
            "use_cases": [], "age_suitability": None, "format": "novel", "sensitive_content": list(flags), "themes": [],
            "confidence": {("sensitive_content", f): (0.8, False) for f in flags}, "severity": {f: None for f in flags}}
CARDS = {I[0]: _card("horror", "violence"), I[1]: _card("horror", "violence"), I[2]: _card("horror"), I[3]: _card("horror"),
         I[45]: _card("substance_use"), I[47]: _card("self_harm")}
A.get_profile_cards = lambda: CARDS
ADAPT = {I[10], I[11]}
A.honors.matches_adaptation = lambda bid, kind, *a, **k: (["مسلسل"] if bid in ADAPT and kind in ("series", "screen", "tv") else [])
WIN = {I[37]: 1953, I[38]: 2020, I[39]: 2007, I[40]: 1932}
_orig_ma = A.honors.matches_award
A.honors.matches_award = lambda bid, keys, *a, **k: ([f"فاز بجائزة بوليتزر {WIN[bid]}"] if bid in WIN and "pulitzer" in (keys or []) else [])
_orig_ny = getattr(A.honors, "newest_award_year", None)
A.honors.newest_award_year = lambda bid, keys, *a, **k: WIN.get(bid) if "pulitzer" in (keys or []) else None
A.book_origins = lambda: {}


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


def asst(text, idx):
    return {"role": "assistant", "content": text, "book_ids": [I[i] for i in idx]}


_all = {b["book_id"]: b for b in books}
HORROR = {I[0], I[1], I[2], I[3], I[6]}

# ================================================================ (1) family «رعب نفسي» (QADFIX48 43.2 → 6.1, every age): the table
_QK = [("رعب نفسي", "رعب", True), ("الرعب النفسي", "رعب", True), ("رعب سيكولوجي", "رعب", True), ("psychological horror", "رعب", True),
       ("ثريلر نفسي", "تشويق", True), ("تشويق نفسي", "غموض وإثارة", True), ("psychological thriller", "تشويق", True),
       ("خيال علمي نفسي", "خيال علمي", True), ("غموض نفسي", "جريمة وغموض", True), ("رعب قوطي", "رعب", True), ("gothic horror", "رعب", True),
       ("فانتازيا مظلمة", "فانتازيا", True), ("إثارة نفسية", "تشويق", True),
       # negatives: no kind beside the qualifier, or another kind's record
       ("رواية نفسية", "رواية فلسفية", False), ("علم نفس", "رعب", False), ("تحليل نفسي", "رعب", False), ("رعب نفسي", "علم نفس", False),
       ("رعب نفسي", "تشويق", False), ("خيال علمي نفسي", "رواية نفسية", False), ("دراما نفسية", "رعب", False), ("رعب", "رعب", False)]
for phrase, label, want in _QK:
    ok(bool(qualified(phrase, label)) == want, f"6.1 table: «{phrase}» answered by a record «{label}»: {want}", "qualified")
for phrase in ("رعب نفسي", "psychological horror", "رعب قوطي"):
    _b = dict(_AB[I[3]])
    ok(A.matching_subgenres(_b, {"subgenres": [phrase]}) == ["رعب"], f"6.1: matching_subgenres reads «{phrase}» on a «رعب» record", "qualified")
ok(not A.matching_subgenres(dict(_AB[I[4]]), {"subgenres": ["رعب نفسي"]}), "6.1 negative: a psychology book is no «رعب نفسي»", "qualified")
P61 = {"subgenres": ["رعب نفسي"], "unsupported_requests": ["التلاعب بالعقل"], "avoid_content": ["violence"]}
for wording, prefs in (("ابغى رعب نفسي مو دموي، شي يلعب بالعقل", P61),
                       ("ودي برواية رعب نفسي بدون دم", {"subgenres": ["رعب نفسي"], "avoid_content": ["violence"]}),
                       ("عطني رعب سيكولوجي يخرب المخ", {"subgenres": ["رعب سيكولوجي"], "unsupported_requests": ["تخريب المخ"]}),
                       ("أبي psychological horror", {"subgenres": ["psychological horror"]})):
    _r, ids, _gd, _d = run([wording], prefs=prefs)
    ok(ids and set(ids[:2]) <= HORROR and I[4] not in ids[:3] and I[5] not in ids[:3],
       f"6.1: «{wording}» → horror novels, never the psychology books ({ids[:4]})", "qualified_run")
    if prefs.get("avoid_content"):
        ok(I[0] not in ids and I[1] not in ids, f"6.1: «{wording}» keeps «مو دموي»: the violent ones out ({ids[:4]})", "qualified_run")
_r, ids, _gd, _d = run(["ابغى رعب نفسي مو دموي، شي يلعب بالعقل"], prefs=P61)
ok(set(ids[:2]) & {I[2], I[6]}, f"6.1: those whose record says «نفسي» first (Hill House «نفس», «رعب نفسي») ({ids[:4]})", "qualified_run")
_r, ids, _gd, _d = run(["ابي كتاب عن التلاعب بالعقل"], prefs={"genres": ["علم نفس"], "unsupported_requests": ["التلاعب بالعقل"]})
ok(set(ids[:2]) <= {I[4], I[5]}, f"6.1 negative: «كتاب عن التلاعب بالعقل» (no kind) → the psychology books ({ids[:3]})", "qualified_run")
# 6.3: a named author is never emptied by a refusal carried from before
AK = {"name_as_written": KING, "full_name": KING, "aliases": ["Stephen King"], "mode": "works"}
_r, ids, _gd, _d = run(["ابغى رعب نفسي مو دموي", asst("«أشباح هيل هاوس»", [2]), "عندكم لستيفن كينغ نفسه؟"],
                       prefs={"genres": ["رواية"], "authors": [KING], "avoid_content": ["violence"]}, author_request=AK)
ok({I[0], I[1]} <= set(ids) and (_d.get("avoid_lifted49") or [[]])[0] == ["violence"] and "فيها عنف" in _gd,
   f"6.3: «عندكم لستيفن كينغ نفسه؟» → his books, said to hold violence ({ids[:3]})")
_r, ids, _gd, _d = run(["عندكم لستيفن كينغ شي بدون عنف؟"], prefs={"genres": ["رواية"], "authors": [KING], "avoid_content": ["violence"]},
                       author_request=AK)
ok(not _d.get("avoid_lifted49"), "6.3 negative: the refusal said in this very message holds (no lift)")
_r, ids, _gd, _d = run(["بنت اختي ١٣ ما تبي دم ولا عنف", asst("«أشباح هيل هاوس»", [2]), "عندكم لستيفن كينغ؟"],
                       prefs={"genres": ["رواية"], "authors": [KING], "avoid_content": ["violence"], "audience": "young_adult"}, author_request=AK)
ok(not _d.get("avoid_lifted49"), "6.3 negative: a teenager's refusal holds for the named author too")

# ================================================================ (2) family «TV series» (29.1): the table
_SS = [("any novels that were adapted into a TV series?", True), ("books that became a Netflix series", True),
       ("which novels were turned into a series?", True), ("a novel with a series adaptation", True), ("made into a mini series", True),
       ("is there a TV series of it?", True), ("historical novels with an HBO series", True), ("adapted as a series on BBC", True),
       ("روايات تحولت إلى سلسلة تلفزيونية", True), ("period drama series based on a book", True), ("anime series books", True),
       ("novels with a television series", True), ("a book that got a limited series", True),
       ("a fantasy series to follow", False), ("the whole Millennium series", False), ("سلسلة روايات أتابعها", False),
       ("is it part of a series?", False), ("a TV series and a book series too", False), ("ابي ثلاثية", False), ("trilogy please", False)]
for t, want in _SS:
    ok(bool(screen_only(t)) == want, f"29.1 table: «{t}» is a screen series only: {want}", "screen")
for wording in ("My wife binge-watches period dramas, any novels that were adapted into a TV series?",
                "Which historical novels became a Netflix series?", "Any books that were made into a TV series? historical ones"):
    _r, ids, _gd, _d = run([wording], language="en", prefs={"genres": ["رواية"], "subgenres": ["تاريخية"], "adaptation": "series",
                                                            "audience": "adult"})
    ok(set(ids[:2]) == {I[10], I[11]} and I[12] not in ids and I[13] not in ids,
       f"29.1: «{wording}» → the novels with a series row, never a book series ({ids[:4]})", "screen_run")
_r, ids, _gd, _d = run(["I want a long book series to follow"], language="en", prefs={"genres": ["رواية"]})
ok(I[12] in ids[:3], f"29.1 negative: a book series wished is still the series path ({ids[:3]})", "screen_run")

# ================================================================ (3) family «collective names» (33.1, back from 11-23): the table
_CW = [("الثلاثية", [MAHF], "ثلاثية القاهرة"), ("ثلاثية القاهرة", [], "ثلاثية القاهرة"), ("ثلاثية محفوظ", [], "ثلاثية القاهرة"),
       ("ثلاثية نجيب محفوظ", [], "ثلاثية القاهرة"), ("الثلاثية لنجيب محفوظ", [], "ثلاثية القاهرة"), ("ثلاثية لمحفوظ", [], "ثلاثية القاهرة"),
       ("the Cairo Trilogy", [], "ثلاثية القاهرة"), ("Cairo trilogy", [], "ثلاثية القاهرة"), ("trilogy", [MAHF], "ثلاثية القاهرة"),
       ("رباعية نابولي", [], "رباعية نابولي"), ("الرباعية", [FER], "رباعية نابولي"), ("رباعية فيرانتي", [], "رباعية نابولي"),
       ("the Neapolitan quartet", [], "رباعية نابولي"), ("الثلاثيه", ["محفوظ"], "ثلاثية القاهرة"),
       # negatives
       ("الثلاثية", [], None), ("الثلاثية", ["جون فوسه"], None), ("الرباعية", [MAHF], None), ("ثلاثية غرناطة", [], None),
       ("ثلاثية الموز", [], None), ("أولاد حارتنا", [MAHF], None)]
for m, ctx, want in _CW:
    got = collective(m, ctx, _all)
    ok((got[0] if got else None) == want, f"33.1 table: «{m}» (context {ctx}) → {want} ({got[0] if got else None})", "collective")
_cq = collective("ثلاثية القاهرة", [], _all)
ok(_cq and [b["book_id"] for b in _cq[1]] == [I[16], I[17], I[18]], "33.1: the parts in their order (1, 2, 3)", "collective")
for msgs, mt, extra in ((["ايهم افضل للبداية: اولاد حارتنا ولا الثلاثية؟"], ["أولاد حارتنا", "الثلاثية"], {}),
                        (["ايهم افضل للبداية: اولاد حارتنا ولا الثلاثية؟", asst("«ثلاثية» لجون فوسه", [19, 15]), "اقصد ثلاثية نجيب محفوظ"],
                         ["الثلاثية"], {"prefs": {"genres": ["رواية"], "authors": [MAHF]}}),
                        (["عندكم ثلاثية محفوظ كاملة؟"], ["ثلاثية محفوظ"], {}),
                        (["Do you have the Cairo Trilogy?"], ["Cairo Trilogy"], {"language": "en"})):
    lang = extra.pop("language", "ar")
    _r, ids, _gd, _d = run(msgs, language=lang, intent="compare" if len(mt) > 1 else "about_book", mentioned_titles=mt, **extra)
    ok(I[16] in ids[:3] and I[19] not in ids[:4],
       f"33.1: «{msgs[-1]}» → «بين القصرين» (part 1) and never Fosse's «ثلاثية» ({ids[:4]})", "collective_run")
    ok("ثلاثية القاهرة" in _gd, f"33.1: «{msgs[-1]}»: the guidance names «ثلاثية القاهرة» and its parts", "collective_run")
_r, ids, _gd, _d = run(["عندكم ثلاثية جون فوسه؟"], intent="about_book", mentioned_titles=["ثلاثية"])
ok(ids[:1] == [I[19]], f"33.1 negative: «ثلاثية» (Fosse's title) asked by itself stays Fosse's ({ids[:2]})", "collective_run")
_r, ids, _gd, _d = run(["عندكم ثلاثية غرناطة؟"], intent="about_book", mentioned_titles=["ثلاثية غرناطة"])
ok(ids[:1] == [I[22]], f"33.1 negative: a stocked title «ثلاثية غرناطة» is that book ({ids[:2]})", "collective_run")

# ================================================================ (4) family «a place's adjective» (49.1, back from 11-23): the table
_NB = [("النجدي", "نجد", True), ("النجدية", "نجد", True), ("نجدي", "نجد", True), ("النجديون", "نجد", True), ("الحساوية", "احساء", True),
       ("الأحسائي", "احساء", True), ("اليمني", "يمن", True), ("التهامية", "تهامه", True), ("الحجازي", "حجاز", True), ("الحجازية", "حجاز", True),
       ("الجنوبية", "جنوب", True), ("القصيمي", "قصيم", True), ("العسيرية", "عسير", True), ("الجيزاني", "جيزان", True),
       ("الينبعاوي", "ينبع", True),
       # negatives: a common word or a family name stays itself
       ("المالي", "مال", False), ("المصري", "مصر", False), ("الشامي", "شام", False), ("بدوي", "بدو", False), ("المكي", "مكه", False),
       ("العربي", "عرب", False), ("الدولي", "دول", False)]
for w, place, want in _NB:
    ok((normalize(place) in topics.stems(w)) == want, f"49.1 table: «{w}» ~ «{place}»: {want}", "nisba")
for wording, prefs in (("كتاب عن التراث النجدي والعادات القديمة", {"genres": ["تاريخ"], "unsupported_requests": ["التراث النجدي", "العادات القديمة"]}),
                       ("ابي شي عن المرأة النجدية زمان", {"unsupported_requests": ["المرأة النجدية"]}),
                       ("عندكم كتب عن الحياة النجدية القديمة؟", {"unsupported_requests": ["الحياة النجدية"]})):
    _r, ids, _gd, _d = run([wording], prefs=prefs)
    ok(set(ids[:2]) <= {I[23], I[24]} and ids and I[25] not in ids[:2], f"49.1: «{wording}» → the Najd books, not Palestinian embroidery ({ids[:4]})",
       "nisba_run")
_r, ids, _gd, _d = run(["كتاب عن التراث النجدي والعادات القديمة"], prefs={"unsupported_requests": ["التراث النجدي", "العادات القديمة"]})
ok(_d.get("place_subject49") and {I[23], I[24]} & set(ids), f"49.1 (replay): the place of «التراث النجدي» is searched by itself too ({ids[:5]})",
   "nisba_run")
_r, ids, _gd, _d = run(["ابي كتاب عن التراث الشعبي"], prefs={"unsupported_requests": ["التراث الشعبي"]})
ok(not _d.get("place_subject49"), "49.1 negative: «التراث الشعبي» names no place", "nisba_run")
_r, ids, _gd, _d = run(["ابي كتاب عن التاريخ الحساوي"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["التاريخ الحساوي"]})
ok(ids[:1] == [I[27]], f"49.1: «التاريخ الحساوي» → «تاريخ الأحساء الحديث» ({ids[:2]})", "nisba_run")
CUR.clear(); CUR.update(prefs={"unsupported_requests": ["التراث الشعبي", "العادات", "الحياة الاجتماعية", "نجد"]}); captured.clear()
A._run_chat_once([{"role": "user", "content": "عندكم كتاب عن التراث الشعبي والعادات في نجد؟"}], active=("synthetic", "no-network"),
                 register_msgs=["كتاب عن التراث النجدي والعادات القديمة"])
ids = [f["id"] for f in captured[0]["facts"]] if captured else []
ok(set(ids[:2]) & {I[23], I[24]}, f"49.1 (second look): «نجد» of the rewrite is the visitor's «النجدي» — kept ({ids[:4]})", "nisba_run")

# ================================================================ (5) family «the age said is carried» (5.x / 48.x, recurring): the table
_AG = [("عيالي التوأم في تاسع سنة من عمرهم، يحبون القراصنة", 9), ("ولدي في سنته التاسعة", 9), ("بنتي بعمر الرابعة عشرة", 14),
       ("ولدي في السنة العاشرة من عمره", 10), ("ابغا روايه خيال علمى لولد عمرو ١٣", 13), ("عمرهم ٨ ويحبون الديناصورات", 8),
       ("my twins are 9 and love pirates", 9), ("the kids are nine", 9), ("in his ninth year, loves space", 9), ("بنت اختي ١٥ سنة", 15),
       ("ولدي عمره عشر سنين", 10), ("my son is 12", 12),
       ("قرأت عمرو بن العاص", None), ("الخليفة عمر الثاني", None), ("في السنة الثالثة من الجامعة", None), ("عندي ٣ كتب", None),
       ("I'm 15 minutes away", None)]
for t, want in _AG:
    got = chat_rules.reader_person([t])[1]
    ok(got == want, f"5 / 48 table: «{t}» → age {want} ({got})", "age")
ok(chat_rules.reader_person(["عيالي التوأم في تاسع سنة من عمرهم، يحبون القراصنة", "عندك شي ثاني عن الكنوز؟ يكون بالعربي"])[1] == 9
   and chat_rules.reader_person(["ابغا روايه خيال علمى لولد عمرو ١٣", "ما ابي فيه مخدرات، شي انظف", "ابيها بالعربي"])[1] == 13,
   "5.2 / 48.3: the age said earlier is carried until changed", "age")
ok(chat_rules.reader_person(["ولدي عمره ٩", "طيب وولدي الثاني عمره ١٣"])[1] == 13, "5 negative: an age said again replaces it", "age")
P5 = {"genres": ["رواية"], "unsupported_requests": ["قراصنة", "كنوز مدفونة"], "audience": "children"}
_r, ids, _gd, _d = run(["عيالي التوأم في تاسع سنة من عمرهم، يحبون قصص القراصنة والكنوز المدفونة"], prefs=P5)
ok(I[28] in ids[:3] and I[31] not in ids[:3], f"5.1: «الكنوز المدفونة» → the treasure books, never cut to «مدفونة» ({ids[:4]})", "age_run")
ok(topics.core_word("كنوز مدفونة", topics.index(_all)) == "كنوز" and topics.core_word("قصور مهجورة", topics.index(_all)) != "مهجوره",
   "5.1: a curated thing («كنوز»، «قصور») wins over its describing word", "age_run")
_r, ids, _gd, _d = run(["عيالي التوأم في تاسع سنة من عمرهم، يحبون قصص القراصنة", asst("«قصة الباحثين عن الكنز»", [28]),
                        "عندك شي ثاني عن الكنوز؟ يكون بالعربي"],
                       prefs={"genres": ["أطفال"], "unsupported_requests": ["الكنوز"], "audience": "children"}, wants_new_options=True)
ok(not (_r.get("_debug") or {}).get("age_question") and "كم عمر" not in (_r.get("reply") or ""),
   "5.2: no «كم عمر ولدك؟» after «في تاسع سنة من عمرهم»", "age_run")
_r, ids, _gd, _d = run(["ولدي في سنته العاشرة ويحب الديناصورات", asst("«جورج والبحث عن الكنز الكوني»", [29]), "طيب وشي عن الفضاء؟"],
                       prefs={"genres": ["علوم"], "unsupported_requests": ["الفضاء"], "audience": "children"})
ok(not (_r.get("_debug") or {}).get("audience_question"), "20.2 (replay): «طيب وشي عن الفضاء؟» after a boy of 10 — no «للطفل ولا للكبار؟»", "age_run")
_r, ids, _gd, _d = run(["ولدي في سنته العاشرة ويحب الديناصورات", asst("«جورج والبحث عن الكنز الكوني»", [29]), "كتب تاريخ؟"],
                       prefs={"genres": ["تاريخ"], "audience": "children"})
ok((_r.get("_debug") or {}).get("audience_question"), "20.2 negative (Ibrahim 2026-10-08): «كتب تاريخ؟» after a child is still asked", "age_run")
# 48.2: «شي انظف» for a boy of 13 is a clean wish
for t in ("ما ابي فيه مخدرات، شي انظف", "ابي شي محترم", "something cleaner please"):
    ok(A.clean_wish(t), f"48.2: «{t}» asks for a clean book", "age_run")
for t in ("ابي رواية عن النظافة", "روايه نظافتها"):
    ok(not A.clean_wish(t), f"48.2 negative: «{t}»", "age_run")
_r, ids, _gd, _d = run(["ابغا روايه خيال علمى لولد عمرو ١٣", asst("«بيت العقرب»", [45]), "ما ابي فيه مخدرات، شي انظف"],
                       prefs={"genres": ["رواية"], "subgenres": ["خيال علمي"], "audience": "young_adult", "avoid_content": ["substance_use"]},
                       wants_new_options=True)
ok(I[47] not in ids and I[45] not in ids and I[46] in ids[:2], f"48.2: a clean young readers' book for 13, never the adult novel ({ids[:3]})", "age_run")
_r, ids, _gd, _d = run(["ابغا روايه خيال علمى لولد عمرو ١٣", asst("«بيت العقرب»", [45]), "ما ابي فيه مخدرات، شي انظف",
                        asst("«The Maze Runner»", [46]), "ابيها بالعربي"],
                       prefs={"genres": ["رواية"], "subgenres": ["خيال علمي"], "audience": "young_adult", "avoid_content": ["substance_use"],
                              "original_languages": []}, wants_new_options=True)
ok(I[47] not in ids and "مخدرات" not in str((_d.get("reference") or {}).get("topic_phrases")),
   f"48.3: «ابيها بالعربي» → never the adult novel, and «مخدرات» (refused) is never the subject ({ids[:3]})", "age_run")

# ================================================================ (6) the other medium items
# 17.1 the kind wished first by the record
_r, ids, _gd, _d = run(["بنت اختي ١٥ سنة تبي رواية رومانسية نظيفة"],
                       prefs={"genres": ["رواية"], "moods_include": ["romantic"], "audience": "young_adult", "avoid_content": ["sexual_content"]})
ok(set(ids[:2]) <= {I[32], I[33]}, f"17.1: the young readers' romances (keywords Romance) first ({ids[:4]})")
ok("بالإنجليزية" in _gd, "17.1: the guidance says they may be offered in English")
_r, ids, _gd, _d = run(["بنت اختي ١٥ سنة تبي رواية مغامرات"], prefs={"genres": ["رواية"], "subgenres": ["مغامرات"], "audience": "young_adult"})
ok(not _d.get("kind_record49"), "17.1 negative: a kind no record shows (adventure here) changes nothing")
# 27.1–27.2 a prize's shortest over every copy
for wording in ("Which of your books won the Pulitzer Prize for fiction, and which is shortest?",
                "Counting the Arabic copies too, which winner is the shortest?"):
    _r, ids, _gd, _d = run([wording], language="en", prefs={"genres": ["رواية"], "awards": ["pulitzer"]}, order_by="shortest")
    ok(ids[:1] == [I[37]] and "whatever its language" in _gd, f"27: «{wording}» → «العجوز والبحر» 151 (Arabic copy said) ({ids[:3]})")
_r, ids, _gd, _d = run(["What's your shortest novel in English?"], language="en", prefs={"genres": ["رواية"]}, order_by="shortest")
ok(not _d.get("all_copies49") and all(_AB[i].get("language") == "en" for i in ids[:1]), "27 negative: no prize, no «Arabic too»: English copies")
for t, want in (("Counting the Arabic copies too", True), ("in any language", True), ("including Arabic ones", True), ("حتى العربي", True),
                ("in Arabic please", False), ("only English", False)):
    ok(bool(any_lang([t])) == want, f"27: «{t}» counts every copy: {want}")
# 39.2 the shown book that fits the new wish stays
_r, ids, _gd, _d = run(["ابي كلاسيكيات القرن الثامن عشر", asst("«كنديد» و«كلافيجو»", [41, 42]), "ابي رواية مو مسرحية، واقصر"],
                       prefs={"genres": ["رواية"], "subgenres": ["كلاسيكيات"], "length": "short", "unsupported_requests": ["القرن الثامن عشر"],
                              "subgenres_exclude": ["مسرحية"]}, wants_new_options=True)
ok(ids[:1] == [I[41]] and I[42] not in ids, f"39.2: «اقصر» → «كنديد» (174), shown before and a novel, first ({ids[:3]})")

# ================================================================ (7) minor
_r, ids, _gd, _d = run(["Something written in the Victorian era, under 200 pages please", asst("«صرصار الليل على الموقد»", [59]),
                        "Is the Dickens one available in English?"], language="en", intent="about_book",
                       mentioned_titles=["صرصار الليل على الموقد"], prefs={"length": "short"})
ok("199 pages or fewer" not in _gd, "8.2: a question about the book in view gets no length-limit line")
AM = {"name_as_written": "ماركيز", "full_name": "غابرييل غارسيا ماركيز", "aliases": ["Gabriel García Márquez"], "mode": "works"}
_r, ids, _gd, _d = run(["ماركيز الكولومبي، كم كتاب له موجود؟"], prefs={"authors": ["ماركيز"]}, author_request=AM)
ok(_d.get("author_count49") == 2 and "٢ عنوانًا" in _gd, f"9.1: his titles in stock counted, one per work ({_d.get('author_count49')})")
_r, ids, _gd, _d = run(["عندكم شي لماركيز؟"], prefs={"authors": ["ماركيز"]}, author_request=AM)
ok(not _d.get("author_count49"), "9.1 negative: no count asked")
AQ = {"name_as_written": "غازي القصيبي", "full_name": "غازي القصيبي", "aliases": [], "mode": "works"}
_r, ids, _gd, _d = run(["وش اشهر شي كتبه غازي القصيبي وموجود عندكم؟"], prefs={"authors": ["غازي القصيبي"]}, author_request=AQ)
ok("لا تقل إنه ما عندك ترتيب موثّق" in _gd, "10.1: his best known answered from general knowledge, never «ما عندي ترتيب موثّق»")
for t in ("قلطه", "القلطة", "محاورة"):
    _r, ids, _gd, _d = run([t], intent="smalltalk")
    ok("شعر المحاورة" in _gd and not ids, f"12.1: «{t}» alone → the question names the poetry duel")
_r, ids, _gd, _d = run(["هلا"], intent="smalltalk")
ok("شعر المحاورة" not in _gd, "12.1 negative: a greeting")
_r, ids, _gd, _d = run(["قلطه", asst("تقصد شعر المحاورة؟", []), "اقصد شعر القلطة والمحاورة"],
                       prefs={"genres": ["شعر"], "subgenres": ["شعر القلطة", "شعر المحاورة"]})
ok(ids[:1] == [I[53]] and I[55] not in ids, f"12.2: «شعر القلطة والمحاورة» → the Nabati diwan, never «محاورة الاستشراق» ({ids[:3]})")
REPLY.update(text="ما لقيت هنا رواية واضحة عن تمرد الذكاء الاصطناعي، لكن عندنا «أغنية من أجل ليا» و«شمس منتصف الليل».", ids=[I[57], I[58]])
_r, ids, _gd, _d = run(["عطني سايفاي عن ذكاء اصطناعي يتمرد", asst("«الذكاء الإصطناعي»", [56]), "اقصر"],
                       prefs={"subgenres": ["خيال علمي"], "length": "short", "unsupported_requests": ["تمرد الذكاء الاصطناعي"]})
_cards = [b["book_id"] for b in _r.get("books") or []]
ok(I[56] not in _cards and I[57] in _cards, f"34.3: the subject written in the reply gives no card to the book of that title ({_cards})")
REPLY.update(text="عندنا «الذكاء الإصطناعي» وهو مقدمة في الموضوع.", ids=[I[56]])
_r, ids, _gd, _d = run(["عندكم كتاب الذكاء الإصطناعي؟"], intent="about_book", mentioned_titles=["الذكاء الإصطناعي"])
ok(I[56] in [b["book_id"] for b in _r.get("books") or []], "34.3 negative: the same title in «» is that book")
REPLY.clear()

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
