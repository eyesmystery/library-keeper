"""[QADFIX48] Fixes for the QAD round 2026-11-23 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 12.2 «شي ثاني من التنوير بس لكاتب عربي» after the Tanweer novels → other publishers' novels + «موظف المكتبة يقدر يساعدك في إصدارات
    التنوير» (reference.publisher null, «إصدارات التنوير» left as a wish the search cannot apply, the badge dropped): «إصدارات X» among the
    interpreter's wishes is the publisher X, and a house the visitor named that our last answer showed books of stays the subject;
(2) grave 49.1 «الإمام محمد بن سعود وبدايات الدولة» → «ما لقيت» + Ottoman / Iran books: «بدايات الدولة السعودية» was cut to «بدايات». The
    beginning / rise of a thing is never the subject alone; an honorific + a name with «بن» is searched as that name, its words side by side;
(3) medium 3.1 «قصة الحضارة … كاملة؟» (a work stocked only as parts under their own titles), 4.1 «رواية حرب ضخمة» (a big book is the
    longest, over every book on the subject; the QADFIX45 6.1 / QADFIX47 12.1 family), 5.1–5.3 a boy of 10 and ghosts (the young
    readers' shelf books recorded for his age), 33.1 «المسخ» = Kafka's «التحول», 39.1 «أيام الملكة فكتوريا» (the Victorian years, British
    authors first; the QADFIX42 (c) family), 43.2 «ثريلر نفسي» for 12 (a kind, never the subject «نفسي»), 48.2 horror for 12 (the young
    readers' dark fantasy);
(4) minor 2.3 (an author's long novel = his longest first), 13.1 («مليت من الروايات الثقيلة» is no wish for non-fiction), 20.2 (his best
    known: the most read first, answered from general knowledge), 42.1 («محاورة» alone: the clarifying question names the poetry duel).
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import chat_rules
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_g = lambda name, default: getattr(A, name, default)
work_parts48 = _g("work_parts48", lambda *a, **k: [])
person48 = getattr(topics, "person48", lambda p: None)
big_asked48 = getattr(chat_rules, "big_asked48", lambda t: False)
famous_asked48 = getattr(chat_rules, "famous_asked48", lambda t: False)
work_alias48 = getattr(chat_rules, "work_alias48", lambda m: [])

# ---------------------------------------------------------------- synthetic catalog (records copied from data/library.db 2026-11-23,
# shortened; on prototype ids) + neutral filler so that the subject words stay rare, as in the real stock
TAN, OTH = "التنوير", "دار الكرمة"
SPEC = [
    # 0–5: Tanweer novels (Arabic-original 0–3, translated 4–5); 6–7 other houses, Arabic-original
    dict(title="الطلياني", author="شكري المبخوت", publisher=TAN, original_language="ar", summary="عبد الناصر الطلياني شاب تونسي في الجامعة"),
    dict(title="رغوة سوداء", author="حجي جابر", publisher=TAN, original_language="ar", summary="رواية عن رجل إرتري يبحث عن هوية"),
    dict(title="البدوي الأبيض", author="معتز البدر", publisher=TAN, original_language="ar", summary="بيتر ريك شاب بائس في لندن"),
    dict(title="نبوءة السقا", author="حامد الناظر", publisher=TAN, original_language="ar", summary="السعي للحرية في بلدة قرب الساحل الإرتري"),
    dict(title="كهف الأفكار", author="خوسييه كارلوس سوموتا", publisher=TAN, original_language="es", summary="لغز فلسفي في أثينا القديمة"),
    dict(title="سمكري خياط جندي جاسوس", author="جون لوكاريه", publisher=TAN, original_language="en", summary="رواية جاسوسية بحبكة هادئة"),
    dict(title="أيام سرقة الشيلات", author="وقاص الصادق", publisher="دار الكتب خان", original_language="ar", summary="تحولات السودان عبر قرية"),
    dict(title="العراوي", author="خيري شلبي", publisher=OTH, original_language="ar", summary="قرية صغيرة وتقلباتها"),
    # 8–12: Saudi state (49.1) and the books the round gave instead
    dict(title="ملاحم الدولة السعودية التأسيس: الصمود: التوحيد", genre="تاريخ", summary="قراءة تحليلية لتاريخ الدولة السعودية في أطوارها الثلاثة"),
    dict(title="أمشاج تاريخية", genre="تاريخ", summary="بحوث عما كتبه الفرنسيون عن مراحل قيام الدولة السعودية وعن السكان والأرض"),
    dict(title="تاريخ المنقور", genre="تاريخ", summary="أحداث نجد في القرنين السابقين لقيام الدولة السعودية الأولى"),
    dict(title="الحلقة المفقودة في تاريخ العرب", genre="تاريخ", summary="بدايات العثمانيين وأحوال العرب تحت حكم آل عثمان"),
    dict(title="تاريخ الحكم النيابي في إيران ج1", genre="تاريخ", summary="بدايات الحركة الدستورية في إيران"),
    # 13–17: Durant (3.1)
    dict(title="الصين وحضارتها آدابها وسياستها واجتماعها", author="ول ديورانت", genre="تاريخ", summary="القسم الخاص بالصين من «قصة الحضارة» لول ديورانت"),
    dict(title="الحضارة الإسلامية: النشأة والنهوض", author="ول ديورانت", genre="تاريخ", summary="الفصول الخاصة بالمسلمين من «قصة الحضارة»"),
    dict(title="على أبواب الثورة الأوروبية", author="ول ديورانت", genre="تاريخ", summary="جزء من عمل ول ديورانت في تاريخ الحضارة يتناول أوروبا"),
    dict(title="قصة الفلسفة: من أعلام الفلسفة الأوروبية", author="ول ديورانت", genre="فكر", summary="ول ديورانت، صاحب «قصة الحضارة»، يعرّف بالفلاسفة"),
    dict(title="الحضارة اليهودية", author="ول ديورانت", genre="تاريخ", summary="فصول من «قصة الحضارة» عن اليهود"),
    # 18–23: war novels (4.1)
    dict(title="من قلب المعركة: أزينكور", subgenres='["رواية تاريخية", "حرب"]', keywords='["حرب", "معركة"]', page_count=1030, summary="حملة عسكرية إنجليزية"),
    dict(title="حرب نهاية العالم", subjects='["حرب كانودوس في البرازيل"]', page_count=888, summary="تمرد في البرازيل"),
    dict(title="طبل الصفيح", keywords='["النازية", "الحرب"]', page_count=744, summary="أوسكار الذي قرر ألا يكبر"),
    dict(title="الساعة الخامسة والعشرون", subgenres='["حرب"]', page_count=496, summary="رواية عن الحرب العالمية الثانية"),
    dict(title="الكفارة", subgenres='["حرب"]', page_count=487, summary="الذنب والحرب"),
    dict(title="أطلس الحب الطويل", page_count=1200, summary="رواية عن الحب في مدينة كبيرة"),
    # 24–29: children / young readers (5, 43.2, 48.2)
    dict(title="كتاب المقبرة", genre="يافعين", age_min=10, keywords='["أشباح", "طفل", "مقبرة"]', summary="بود طفل آوته المقبرة وسكانها الموتى"),
    dict(title="فوق السطح", genre="أطفال", age_min=4, age_max=6, page_count=24, summary="طفل يخاف العتمة"),
    dict(title="أمير الضباب", genre="يافعين", age_min=12, subgenres='["فانتازيا مظلمة", "أدب اليافعين"]', keywords='["السحر", "اللعنة"]',
         summary="عائلة ماكس تنتقل إلى بلدة ساحلية فيكتشف حديقة تماثيل غريبة"),
    dict(title="لغز اللافندر", genre="يافعين", age_min=13, summary="بعد اختفاء والديها تكتشف لين أسرارًا. رواية تشويق لليافعين"),
    dict(title="سلسلة أنا", genre="أطفال", age_min=1, age_max=5, summary="مهارات الحياة والاعتماد على النفس ومعرفة نفسك ومشاعرك"),
    dict(title="بيت الأشباح الصغير", genre="يافعين", age_min=14, keywords='["أشباح"]', summary="مراهقون في بيت مسكون"),
    # 30–31: Kafka / Lavant (33.1); 32: Camus
    dict(title="التحول", author="فرانز كافكا", page_count=100, summary="غريغور سامسا يستيقظ وقد تحول إلى حشرة"),
    dict(title="المسخ الصغير", author="كريستينه لافانت", page_count=84, summary="طفلة معاقة في قرية نمساوية"),
    dict(title="الغريب", author="ألبير كامو", page_count=120, summary="مورسو موظف لا يبالي بشيء"),
    # 33–36: Victorian (39.1)
    dict(title="صرصار الليل على الموقد", author="تشارلز ديكنز", original_year=1845, original_language="en", page_count=143, summary="حكاية عائلية"),
    dict(title="دكتور جيكل ومستر هايد", author="روبرت لويس ستيفنسون", original_year=1886, original_language="en", page_count=120, summary="طبيب ووجهه الآخر"),
    dict(title="بارتلبي النساخ", author="هرمان ملفيل", original_year=1853, original_language="en", page_count=90, summary="كاتب في وول ستريت"),
    dict(title="الإنسان الصرصار", author="فيودور دوستويفسكي", original_year=1864, original_language="ru", page_count=150, summary="رجل تحت الأرض"),
    # 37–40: Zweig (2.3); 41–43: Mahfouz (20.2)
    dict(title="الحب ليس شفقة", author="ستيفان زفايغ", page_count=400, summary="الشفقة والذنب"),
    dict(title="سر حارق", author="ستيفان زفايغ", page_count=144, summary="الطفولة وأسرار الكبار"),
    dict(title="لاعب الشطرنج", author="ستيفان زفايغ", page_count=109, summary="العزلة وأثرها في العقل"),
    dict(title="رسالة من امرأة مجهولة", author="ستيفان زفايغ", page_count=126, summary="رسالة حب"),
    dict(title="حضرة المحترم", author="نجيب محفوظ", page_count=180, summary="الطموح", goodreads_ratings_count=900),
    dict(title="أولاد حارتنا", author="نجيب محفوظ", page_count=560, summary="حارة ورموزها", goodreads_ratings_count=32769),
    dict(title="بين القصرين", author="نجيب محفوظ", page_count=550, summary="أسرة السيد أحمد عبد الجواد", goodreads_ratings_count=23647),
    # 44–45: funny novels / non-fiction (13.1)
    dict(title="الرحلة العجيبة للفقير الذي علق في خزانة إيكيا", summary="رواية كوميدية بأجواء مرحة"),
    dict(title="الدجل: تاريخ موجز لأسوأ الطرق لعلاج كل شيء", genre="تاريخ", summary="بطرافة عن علاجات وهمية"),
]
FILL = ["رواية عن الحياة اليومية في المدينة", "حكاية عن السفر والبحر", "كتاب عن الطبخ والبيت", "رواية عن الحب والفقد",
        "قصة عن المدرسة والأصدقاء", "كتاب عن الاقتصاد والمال", "رواية عن الريف والزراعة", "دراسة في الشعر الحديث",
        "رواية عن قرية في زمن الحرب"]   # (as in our stock, «الحرب» is too common a word to be searched: QADFIX45's path)
base = [dict(b) for b in A.list_books(only_active=False)][:len(SPEC) + 160]
A.get_profile_cards = lambda: {}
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
    b.update(title="كتاب عام " + str(b["book_id"]), quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary=FILL[k % len(FILL)], hook="", keywords="",
             subjects="", subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
             publisher="دار " + str(k % 7) + " للنشر", price=50, original_language="ar", goodreads_rating=None, goodreads_ratings_count=None)
    if k < len(SPEC):
        b.update(SPEC[k])
    books.append(b)
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
getattr(A, "work_title1115", None) and hasattr(A.work_title1115, "cache_clear") and A.work_title1115.cache_clear()
A._pub_cache.update(names=None)
A._distinct_cache.clear()
I = {k: books[k]["book_id"] for k in range(len(SPEC))}
_AB = {b["book_id"]: b for b in books}
ORIG = {I[33]: " | بريطانيا", I[34]: " | بريطانيا (اسكتلندا)", I[35]: " | الولايات المتحده", I[36]: " | روسيا"}
A.book_origins = lambda: ORIG


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


def asst(text, idx):
    return {"role": "assistant", "content": text, "book_ids": [I[i] for i in idx]}


# ---------------------------------------------------------------- (1) grave 12.2: the publisher kept with a new wish
_all = {b["book_id"]: b for b in books}
ok((A.find_publisher(["إصدارات التنوير"], "شي ثاني من التنوير بس لكاتب عربي", _all) or (None, None))[1] == TAN
   and (A.find_publisher(["اصدارات التنوير"], "ابي شي ثاني", _all) or (None, None))[1] == TAN,
   "12.2: «إصدارات التنوير» among the wishes is the publisher «التنوير»")
ok((A.find_publisher(["التنوير"], "وش عند التنوير من روايات؟", _all) or (None, None))[1] == TAN
   and (A.find_publisher([], "ايش لدى التنوير من كتب", _all) or (None, None))[1] == TAN,
   "12.1 (replay): «وش عند التنوير من روايات؟» names the house, even when the interpreter read the Enlightenment")
ok(A.find_publisher(["التنوير"], "وش عندكم عن التنوير من كتب؟", _all) is None and A.find_publisher([], "ابي كتب عن التنوير", _all) is None,
   "12.1 negative: «عن التنوير» stays the subject")
ok(A.find_publisher(["إصدارات حديثة"], "ابي إصدارات حديثة", _all) is None and A.find_publisher(["الاصدارات"], "عندكم الاصدارات؟", _all) is None,
   "12.2 negative: «إصدارات حديثة» / «الاصدارات» name no house")
ok(not topics.content_words("اصدارات") and not topics.content_words("الإصدارات"), "12.2: «إصدارات» is never a subject")
Q121 = "وش عند التنوير من روايات؟"
A121 = asst("عندنا من إصدارات التنوير ٢٧٦ عنوانًا. أرشّح لك «كهف الأفكار» أو «سمكري خياط جندي جاسوس».", [4, 5])
P122 = {"genres": ["رواية"], "original_languages": ["ar"], "unsupported_requests": ["إصدارات التنوير"]}
_tan_ar = {I[k] for k in range(4)}
for wording, prefs in (("شي ثاني من التنوير بس لكاتب عربي", P122),
                       ("شي ثاني من التنوير بس لكاتب عربي", dict(P122, unsupported_requests=[])),
                       ("طيب وفيه منها شي لكاتب عربي؟", dict(P122, unsupported_requests=[])),
                       ("وعندهم روايات عربية مو مترجمة؟", dict(P122, unsupported_requests=[]))):
    _r, ids, _gd, _d = run([Q121, A121, wording], prefs=prefs, wants_new_options=True)
    _ctx = {c.get("key") for c in _r.get("context") or []}
    ok(ids and set(ids[:4]) <= _tan_ar and (_d.get("reference") or {}).get("publisher") == TAN and "publisher" in _ctx
       and "إصدارات التنوير" not in _gd.split("البحث لا يستطيع")[-1][:60],
       f"12.2: «{wording}» ({'wish given' if prefs['unsupported_requests'] else 'no wish'}) → Tanweer's Arabic novels, badge kept ({ids[:4]})")
_r, ids, _gd, _d = run(["ابي رواية عربية حلوة", asst("أرشّح لك «الطلياني»، وهي من إصدارات التنوير.", [0]), "شي ثاني لكاتب عربي"],
                       prefs={"genres": ["رواية"], "original_languages": ["ar"]}, wants_new_options=True)
ok((_d.get("reference") or {}).get("publisher") is None and not _d.get("publisher_reply48"),
   "12.2 negative: a house our answer named in passing (the visitor never did) is no wish")
_r, ids, _gd, _d = run([Q121, A121, "خلاص أي دار، بس لكاتب عربي"], prefs={"genres": ["رواية"], "original_languages": ["ar"]}, wants_new_options=True)
ok((_d.get("reference") or {}).get("publisher") is None, "12.2 negative: «أي دار» lifts the house")

# ---------------------------------------------------------------- (2) grave 49.1
_cw = topics.content_words("بدايات الدولة السعودية")
ok(len(_cw) == 2 and not any({"بدايات", "بدايه"} & f for f in _cw) and not topics.content_words("البدايات")
   and not topics.content_words("نشأة"), "49.1: «بدايات / نشأة» are never a subject word, never a subject alone")
_rx = person48("الإمام محمد بن سعود")
ok(_rx and _rx.search(" في عهد محمد بن سعود ") and _rx.search(" ومحمد بن سعود ") and not _rx.search(" محمد وال سعود ")
   and person48("الشيخ محمد بن عبدالوهاب").search(" دعوه محمد بن عبد الوهاب ") and person48("الشيخ محمد بن عبد الوهاب").search(" محمد بن عبدالوهاب "),
   "49.1: an honorific + a «بن» name → the name's words side by side (both spellings of «عبد …»), never scattered")
ok(person48("عمر بن عبد العزيز") is None and person48("الإمام الشافعي") is None,
   "49.1 negative: no honorific, or no «بن», as before (QADFIX42 / QADFIX44)")
_idx = topics.index(_all)
ok(topics.core_word("بدايات الدولة السعودية", _idx) != "بدايات", "49.1: «بدايات الدولة السعودية» is never cut to «بدايات»")
P49 = {"genres": ["تاريخ"], "unsupported_requests": ["الإمام محمد بن سعود", "بدايات الدولة السعودية", "الامام"]}
_saudi = {I[8], I[9], I[10]}
for wording, prefs in (("ابي اعرف عن الإمام محمد بن سعود وبدايات الدولة", P49),
                       ("عندكم شي عن نشأة الدولة السعودية الأولى؟", {"genres": ["تاريخ"], "unsupported_requests": ["نشأة الدولة السعودية الأولى"]}),
                       ("ابي كتاب عن بدايات الدولة السعودية", {"genres": ["تاريخ"], "unsupported_requests": ["بدايات الدولة السعودية"]})):
    _r, ids, _gd, _d = run([wording], prefs=prefs)
    ok(set(ids[:3]) & _saudi and I[11] not in ids[:3] and I[12] not in ids[:3]
       and "بدايات" not in str((_d.get("reference") or {}).get("topic_phrases")).replace("بدايات الدولة", ""),
       f"49.1: «{wording}» → the Saudi-state books first, not the Ottoman / Iranian beginnings ({ids[:4]})")

# ---------------------------------------------------------------- (3) medium
# 3.1 «قصة الحضارة … كاملة؟»
_parts = [b["book_id"] for b in work_parts48("قصة الحضارة", _all, ["ول ديورانت"])]
ok(set(_parts) == {I[13], I[14], I[15], I[17]} and I[16] not in _parts,
   f"3.1: the parts of «قصة الحضارة» from their summaries («من «قصة الحضارة»»، «جزء من … الحضارة»); not «صاحب «قصة الحضارة»» ({_parts})")
ok(set(b["book_id"] for b in work_parts48("قصة الحضارة", _all)) == {I[13], I[14], I[17]}, "3.1: without the author, the quoted ones")
ok(not work_parts48("الصين وحضارتها", _all) and not work_parts48("الحضارة", _all), "3.1 negative: a stocked title, or one word, has no parts")
AR3 = {"name_as_written": "ول ديورانت", "full_name": "ول ديورانت", "aliases": ["Will Durant"], "mode": "works"}
for wording in ("قصة الحضارة لول ديورانت عندكم كاملة؟", "عندكم موسوعة قصة الحضارة كل مجلداتها؟"):
    _r, ids, _gd, _d = run([wording], intent="about_book", mentioned_titles=["قصة الحضارة"], author_request=AR3)
    ok({I[13], I[14]} <= set(ids) and "ما هو عندنا عملًا كاملًا بهذا العنوان" in _gd and "لا تقل «ما أقدر أؤكد»" in _gd,
       f"3.1: «{wording}» → «not here complete; these parts are», never «ما أقدر أؤكد» ({ids[:5]})")
_r, ids, _gd, _d = run(["Do you have The Story of Civilization complete?"], language="en", intent="about_book", mentioned_titles=["قصة الحضارة"])
ok("not in stock as one complete work" in _gd, "3.1 (en): the same in English")

# 4.1 a big war novel
for t in ("أبغى رواية حرب ضخمة، من النوع اللي تقعد معاها شهر كامل", "ودي بملحمة عائلية تمتد على أجيال، وكل ما طالت أحسن",
          "عطني رواية سميكة عن الحرب", "a huge war novel to keep me busy for a month please", "ابي شي ياخذ مني شهرين"):
    ok(big_asked48(t), f"4.1: a big book wished: «{t}»")
for t in ("رواية من أيام الملكة فكتوريا، كلاسيكية بس مو ضخمة", "ابي رواية مو طويلة مره", "رواية طويلة", "وش أقصر رواية ضخمة",
          "رجعت من السفر قبل شهر", "something not too long"):
    ok(not big_asked48(t), f"4.1 negative: «{t}»")
P41 = {"genres": ["رواية"], "subgenres": ["حرب"], "length": "long", "unsupported_requests": ["الحرب"]}
_war = [I[18], I[19], I[20], I[21], I[22]]
for wording, prefs in (("أبغى رواية حرب ضخمة، من النوع اللي تقعد معاها شهر كامل", P41),
                       ("أبغى رواية حرب ضخمة، من النوع اللي تقعد معاها شهر كامل", dict(P41, unsupported_requests=[])),
                       ("عطني رواية حرب سميكة اقعد معها اسابيع", P41)):
    _r, ids, _gd, _d = run([wording], prefs=prefs)
    ok(ids[:3] == _war[:3] and I[23] not in ids, f"4.1: «{wording}» → 1030 / 888 / 744 pages first, not a longer book of no war ({ids[:5]})")
    _cards = [b["book_id"] for b in _r.get("books") or []]
    ok(_cards[:2] == _war[:2], f"4.1 (replay): their cards stay, though only some carry the subgenre «حرب» ({_cards})")
_r, ids, _gd, _d = run(["ابي رواية حرب قصيرة"], prefs={"genres": ["رواية"], "subgenres": ["حرب"], "length": "short", "unsupported_requests": ["الحرب"]})
ok(not _d.get("longest48") and ids[:1] != [I[18]], "4.1 negative: a short war novel is not the longest")

# 5.1–5.3 a boy of 10 and ghosts
P5 = {"genres": ["أطفال"], "subgenres": ["أشباح"], "weight_exclude": ["intense"], "unsupported_requests": ["الأشباح"], "audience": "children"}
for msgs in (["ولدي عمره ١٠ ويموت في حكايات الأشباح والقلاع، وش يناسبه؟"],
             ["ولدي عمره ١٠ ويموت في حكايات الأشباح", asst("«فوق السطح»", [25]), "يبي اشباح اكثر، بس مو مرعبة مره"],
             ["ابي قصة اشباح لولد عمره عشر سنين"]):
    _r, ids, _gd, _d = run(msgs, prefs=P5)
    ok(I[24] in ids[:3] and I[29] not in ids and "القارئ عمره ١٠" in _gd and "١٢ أو ١٣" not in _gd,
       f"5: «{msgs[-1]}» → «كتاب المقبرة» (recorded 10+), not the one recorded 14+ ({ids[:4]})")
_r, ids, _gd, _d = run(["ولدي عمره ٨ ويحب قصص الأشباح"], prefs=P5)
ok(I[24] not in ids, "5 negative: a boy of 8 does not get a young readers' book recorded 10+")
_r, ids, _gd, _d = run(["ولدي عمره ١٠ وش يناسبه؟"], prefs={"genres": ["أطفال"], "audience": "children"})
ok(not _d.get("ya_kid36"), "5 negative: a boy of 10 and no kind asked: the children's shelf as before")

# 33.1 «المسخ» = Kafka's «التحول»
ok(work_alias48("المسخ") == [("التحول", "كافكا")] and work_alias48("الانمساخ") == [("التحول", "كافكا")]
   and not work_alias48("المسخ الصغير") and not work_alias48("الغريب"), "33.1: «المسخ» / «الانمساخ» are Kafka's «التحول»")
for wording, mt in (("الغريب ولا المسخ؟ اول مرة اقرأ ادب عالمي", ["الغريب", "المسخ"]), ("عندكم رواية المسخ؟", ["المسخ"])):
    _r, ids, _gd, _d = run([wording], intent="compare" if len(mt) > 1 else "about_book", mentioned_titles=mt)
    ok(I[30] in ids[:2] and I[31] not in ids[:3], f"33.1: «{wording}» → «التحول» (Kafka), not «المسخ الصغير» ({ids[:4]})")
_r, ids, _gd, _d = run(["عندكم المسخ الصغير؟"], intent="about_book", mentioned_titles=["المسخ الصغير"])
ok(ids[:1] == [I[31]], "33.1 negative: «المسخ الصغير» asked by its whole title is Lavant's")

# 39.1 the Victorian age
ok(A.era_said("رواية من أيام الملكة فكتوريا، كلاسيكية بس مو ضخمة") == (1837, 1901) and A.era_said("novel from Queen Victoria's reign") == (1837, 1901)
   and A.era_said("من عصر فيكتوريا") == (1837, 1901), "39.1: «أيام الملكة فكتوريا» / 'Queen Victoria's reign' are the Victorian years")
ok(A.era_said("كتاب عن الملكة فكتوريا وحياتها") is None and A.era_said("ابي رواية لفكتوريا هيسلوب") is None,
   "39.1 negative: a book about the queen herself, an author named Victoria")
_r, ids, _gd, _d = run(["رواية من أيام الملكة فكتوريا، كلاسيكية بس مو ضخمة"], prefs={"genres": ["رواية"], "unsupported_requests": ["العصر الفيكتوري"]})
ok(set(ids[:2]) == {I[33], I[34]} and I[36] not in ids[:2] and "1837" in _gd, f"39.1: British Victorian novels first ({ids[:4]})")

# 43.2 «ثريلر نفسي» for 12; 48.2 horror for 12
ok(not topics.content_words("ثريلر نفسي") and not topics.content_words("رعب نفسي") and not topics.content_words("psychological thriller")
   and topics.content_words("علم النفس") and topics.content_words("الصحة النفسية"), "43.2: «ثريلر نفسي» is a kind, never the subject «نفسي»")
ok("thriller" in A.kind_families37(["ثريلر نفسي"]) and "horror" in A.kind_families37(["رعب"]), "43.2 / 48.2: the kind families read")
for wording, prefs in (("ثريلر نفسي، للولد عمره ١٢", {"genres": ["رواية"], "subgenres": ["ثريلر نفسي"], "audience": "children"}),
                       ("ابي رواية تشويق لولد عمره ١٢", {"genres": ["رواية"], "subgenres": ["تشويق"], "audience": "children"})):
    _r, ids, _gd, _d = run(["ثريلر", asst("تفضّل الثريلر النفسي أو الغموض؟", []), wording], prefs=prefs)
    ok(I[27] in ids[:3] or I[26] in ids[:3], f"43.2: «{wording}» → the young readers' thrillers ({ids[:4]})")
    ok(I[28] not in ids[:3], "43.2: never the life-skills set for 1–5")
for msgs in (["ابغا روايه رعب بس مو مخيفه مره للولد عمره ١٢"],
             ["ابغا روايه رعب بس مو مخيفه مره للولد عمره ١٢", asst("«كتاب المقبرة»", [24]), "ابي رواية مو قصة صغار"]):
    _r, ids, _gd, _d = run(msgs, prefs={"genres": ["رواية"], "subgenres": ["رعب"], "weight_exclude": ["intense"], "audience": "children"},
                           wants_new_options=len(msgs) > 1)
    ok(I[26] in ids[:4], f"48.2: «{msgs[-1]}» → «أمير الضباب» (12, dark fantasy) among the first ({ids[:5]})")

# ---------------------------------------------------------------- (4) minor
AZ = {"name_as_written": "زفايغ", "full_name": "ستيفان زفايغ", "aliases": ["Stefan Zweig"], "mode": "works"}
_r, ids, _gd, _d = run(["عندكم لزفايغ شي؟", asst("«لاعب الشطرنج»", [39]), "وعندكم له رواية طويلة؟"],
                       prefs={"genres": ["رواية"], "length": "long", "authors": ["زفايغ"]}, author_request=AZ)
ok(ids[:1] == [I[37]] and _d.get("long_author48"), f"2.3: «رواية طويلة» of his → his longest first (400) ({ids[:3]})")
_r, ids, _gd, _d = run(["عندكم لزفايغ شي مو طويل؟"], prefs={"genres": ["رواية"], "length": "short", "authors": ["زفايغ"]}, author_request=AZ)
ok(not _d.get("long_author48"), "2.3 negative: «مو طويل» is not the longest")
_nf = lambda t: bool(A._NONFIC26.search(" " + " ".join(normalize(t).split()) + " "))
ok(not _nf("مليت من الروايات الثقيلة ابغى شي خفيف يضحكني") and not _nf("زهقت من الروايات الحزينة") and not _nf("مليت من الروايات اللي تطول")
   and _nf("مليت من الروايات ابي شي واقعي") and _nf("كفايه روايات"), "13.1: tired of HEAVY novels is no wish for non-fiction; tired of novels is")
_r, ids, _gd, _d = run(["مليت من الروايات الثقيلة، ابغى شي خفيف يضحكني"],
                       prefs={"genres": ["رواية"], "moods_include": ["funny"], "weight_include": ["light"], "weight_exclude": ["heavy"]})
ok(ids and I[45] not in ids and all(_AB[i]["genre"] == "رواية" for i in ids[:4]) and not _d.get("nonfiction26"),
   f"13.1: novels, not a history book ({ids[:3]})")
ok(famous_asked48("طيب وش اشهر رواية له؟") and famous_asked48("what's his most famous book?") and famous_asked48("وش أشهر كتبه؟")
   and not famous_asked48("رجعت قبل ثلاثة أشهر") and not famous_asked48("ابي رواية مشهورة"), "20.2: «أشهر رواية له» (not «أشهر» = months)")
AM = {"name_as_written": "محفوظ", "full_name": "نجيب محفوظ", "aliases": ["Naguib Mahfouz"], "mode": "works"}
_r, ids, _gd, _d = run(["اول مرة اقرأ لمحفوظ", asst("«حضرة المحترم»", [41]), "طيب وش اشهر رواية له؟"],
                       prefs={"genres": ["رواية"], "authors": ["محفوظ"], "unsupported_requests": ["أشهر رواية"]}, author_request=AM)
ok(ids[:2] == [I[42], I[43]] and "ولا تقل إنك ما تقدر تحدد" in _gd, f"20.2: his most read first, answered, never «ما أقدر أحدد» ({ids[:3]})")
_r, ids, _gd, _d = run(["اول مرة اقرأ لمحفوظ", asst("«حضرة المحترم»", [41]), "طيب وش اشهر رواية له؟"], author_request=AM)
ok(ids[:2] == [I[42], I[43]], f"20.2 (replay): the same with nothing else read from the message ({ids[:3]})")
_r, ids, _gd, _d = run(["محاورة"], intent="clarify", prefs={"genres": ["مسرحية"], "subgenres": ["محاورة"]})
ok("شعر المحاورة" in _gd, "42.1: «محاورة» alone → the question names the poetry duel")
_r, ids, _gd, _d = run(["فلسفة"], intent="clarify", prefs={"genres": ["فكر"]})
ok("شعر المحاورة" not in _gd, "42.1 negative: another one-word message")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
