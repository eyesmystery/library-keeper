"""[DECIDE1203] Ibrahim 2026-12-03 «صلحها حسب اقتراحك» on the open questions of QADFIX47–57:
QADFIX53 (a) «ج»: a reader of 15 or less gets adult-shelf books only when no age-fitting book of the request remains (16–17 as before);
QADFIX49 (a) «ب»: «الثلاثية» alone with no author → ask, naming «ثلاثية القاهرة» first. Same synthetic harness as test_qadfix57."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import topics
import chat_rules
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
EN = dict(language="en")
HOR = dict(subgenres='["رعب"]', keywords='["رعب"]')
EN = dict(language="en")
SPEC = [
    # 0–4: comics for a girl of 15 (6.1)
    dict(title="Stranger Things Graphic", author="Comic Writer A", genre="قصص مصورة", age_min=14, page_count=120, summary="a comic", **EN),
    dict(title="Internet Novel Vol. 1", author="Comic Writer B", genre="قصص مصورة", age_min=12, page_count=200, summary="a manga", **EN),
    dict(title="Persepolis Like", author="Comic Writer C", genre="قصص مصورة", page_count=160, summary="a memoir in comics", **EN),
    dict(title="Maze Novel", author="YA Writer", genre="يافعين", age_min=12, page_count=380, summary="a young adult adventure novel", **EN),
    dict(title="Liars Novel", author="YA Writer 2", genre="يافعين", age_min=13, page_count=300, summary="a young adult mystery novel", **EN),
    # 5–9: football for a boy of 13 who refuses horror (36.2–36.3)
    dict(title="ميسي: القصة الكاملة", author="غيليم بالاغي", genre="سيرة ذاتية", page_count=327, summary="سيرة لاعب كرة القدم ليونيل ميسي"),
    dict(title="رونالدو: الساعي إلى الكمال", author="لوكا كايولي", genre="سيرة ذاتية", page_count=343, summary="سيرة لاعب كرة القدم كريستيانو رونالدو"),
    dict(title="فلسفة كرة القدم", author="كاتب رياضي", genre="فكر", page_count=200, summary="تأملات في كرة القدم وجمهورها"),
    dict(title="مغامرة في الغابة السوداء", author="كاتب يافعين", genre="يافعين", age_min=12, page_count=180, summary="فتى يضيع في غابة"),
    dict(title="رفيقك لمرحلة البلوغ", author="كاتبة يافعين", genre="يافعين", age_min=12, page_count=110, summary="دليل للفتيان عن البلوغ"),
    # 10–12: Newton for a girl of 11 (2.1)
    dict(title="لم تسقط التفاحة على رأس نيوتن", author="أنطون هولو", genre="علوم", page_count=215, summary="أساطير العلم وحكاياته"),
    dict(title="رحلة إلى القمر", author="كاتب أطفال", genre="أطفال", age_min=8, age_max=12, page_count=40, summary="صبي يسافر إلى القمر"),
    dict(title="فالنتينا والقطار", author="كاتب ثالث", genre="أطفال", age_min=8, age_max=12, page_count=30, summary="فتاة تركب القطار"),
    # 13–15: burnout (10.1)
    dict(title="هل أنت مستنزفة؟ دليلك نحو الفكاك من أسر التوتر", author="إيميلي ناجوسكي", genre="تطوير ذاتي", page_count=320,
         summary="يشرح التوتر والإنهاك وضغوط البيت والعمل"),
    dict(title="احرق بعد الكتابة", author="شارون جونز", genre="تطوير ذاتي", page_count=150, summary="كتاب تفاعلي للتأمل"),
    dict(title="سر حارق", author="ستيفان زفايغ", page_count=120, summary="رواية عن نهاية الطفولة"),
    # 16–19: a liked novel (11.1)
    dict(title="موسم الهجرة إلى الشمال", author="الطيب صالح", page_count=170, summary="رواية عن العودة من أوروبا إلى قرية سودانية",
         goodreads_ratings_count=40000),
    dict(title="في العمق: حوارات مع أبرز الوجوه الأدبية", author="خواكين سولير", genre="أدب", page_count=300, summary="حوارات أدبية"),
    dict(title="بندر شاه", author="الطيب صالح", page_count=200, summary="رواية عن قرية سودانية", goodreads_ratings_count=900),
    dict(title="مدن الصدى", author="روائي مشهور", page_count=400, summary="رواية عن الغربة والهوية", goodreads_ratings_count=90000),
    # 20–23: Saramago shorter (1.2)
    dict(title="ثورة الأرض", author="جوزيه ساراماغو", page_count=528, summary="رواية عن الفلاحين"),
    dict(title="قابيل", author="جوزيه ساراماغو", page_count=159, summary="رواية عن قابيل"),
    dict(title="سنة موت ريكاردو ريس", author="جوزيه ساراماغو", page_count=445, summary="رواية عن شاعر"),
    dict(title="رواية طويلة أخرى", author="كاتب رابع", page_count=480, summary="رواية عن مدينة"),
    # 24–25: honesty (40.1), bedtime (19)
    dict(title="كيف أكون صادقًا", author="دار قيم", genre="أطفال", age_min=3, page_count=24, summary="قصة عن الصدق"),
    dict(title="نومًا هنيئًا", author="أندرس روسلوند", page_count=400, keywords='["نوم", "غموض"]', summary="رواية جريمة مظلمة"),
    # 26–27: Animal Farm (9.2)
    dict(title="Animal Farm", author="George Orwell", page_count=140, price=69.63, summary="an allegory", **EN),
    dict(title="مزرعة الحيوان", author="جورج أورويل", page_count=150, price=10.49, summary="رواية رمزية عن الثورة"),
    # 28–31: cheap novels and an allegory (50)
    dict(title="رواية رخيصة أ", author="كاتب خامس", page_count=120, price=6.9, summary="رواية عن صداقة"),
    dict(title="رواية رخيصة ب", author="كاتب سادس", page_count=130, price=8.4, summary="رواية عن بحر"),
    dict(title="نون والقلم", author="جلال آل أحمد", page_count=200, price=7.47, subgenres='["رمزية"]', summary="رواية رمزية"),
    dict(title="ما هو التصوف؟", author="مارتن لينجز", genre="دين", page_count=128, price=12.9, summary="مدخل للتصوف"),
    # 32: a memoir whose title has «تقرأ» (the replay of 2.2)
    dict(title="أن تقرأ لوليتا في طهران", author="آذر نفيسي", genre="سيرة ذاتية", page_count=400, summary="مذكرات أستاذة أدب في طهران"),
    # 33–36: trilogies (QADFIX49 (a))
    dict(title="بين القصرين", author="نجيب محفوظ", page_count=600, series_name="ثلاثية القاهرة", series_position=1, summary="الجزء الأول"),
    dict(title="قصر الشوق", author="نجيب محفوظ", page_count=500, series_name="ثلاثية القاهرة", series_position=2, summary="الجزء الثاني"),
    dict(title="السكرية", author="نجيب محفوظ", page_count=450, series_name="ثلاثية القاهرة", series_position=3, summary="الجزء الثالث"),
    dict(title="ثلاثية", author="يون فوسه", page_count=200, summary="ثلاث روايات قصيرة"),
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
CARDS = lambda r: [b.get("book_id", b.get("id")) for b in (r.get("books") or [])]
_F = lambda name: _g(chat_rules, name, lambda *a, **k: None)
_T = lambda name: _g(topics, name, lambda *a, **k: None)

# ================================================================ helper tables
for t, want in (("كورة القدم", "كرة القدم"), ("كره القدم", "كرة القدم"), ("الزائر يحب كره القدم والسباحة", "الزائر يحب كرة القدم والسباحة"),
                ("الكره الارضيه", "الكره الارضيه")):
    ok(_F("football_word57")(t) == want, f"36.2 table: «{t}» said «{want}»", "tables")
for t, want in (("الاحتراق الوظيفي", "الإرهاق"), ("احتراق نفسي", "الإرهاق"), ("burnout", "الإرهاق"), ("burned out at work", "الإرهاق"),
                ("الإنهاك", "الإرهاق"), ("الاستنزاف العاطفي", "الإرهاق"), ("حرب الاستنزاف", None), ("استنزاف الموارد", None), ("احتراق الغابات", None),
                ("الحرائق", None)):
    ok(_T("burnout57")(t) == want, f"10 table: «{t}» → {want}", "tables")
for t, want in (("وفيه منه نسخة إنجليزية؟", True), ("فيه له طبعة عربية؟", True), ("is there an English copy of it?", True), ("do you have it in English?", True),
                ("عندكم نسخة إنجليزية من مزرعة الحيوان؟", False), ("أبي كتاب عن التوتر", False),
                ("طيب وفيه منها شي لكاتب عربي؟", False), ("وفيه منها بالعربي؟", True)):
    ok(bool(_F("copy_of_it57")(t)) == want, f"10.3 table: «{t}» → {want}", "tables")
for t, want in (("قريت موسم الهجرة إلى الشمال وعلقت فيني، أبي شي يشبهها", True), ("أعجبتني رواية الهدنة وأحب الكتب اللي فيها عمق", True),
                ("Just finished A Thousand Splendid Suns and cried, anything with the same heart?", True), ("I loved Dune, something similar?", True),
                ("عندكم موسم الهجرة إلى الشمال؟", False), ("قريت الخيميائي وما عجبتني، أبي شي ثاني", False), ("كم سعر الهدنة اللي قريتها؟", False)):
    ok(bool(_F("liked57")(t)) == want, f"11 table: «{t}» → {want}", "tables")
for t, want in (("عمق", True), ("كتب غير مشهورة", True), ("التساؤلات العميقة", True), ("الطابع الإنساني", True), ("مو رائجة", True),
                ("not mainstream", True), ("العمق الاستراتيجي", False), ("حقوق الإنسان", False), ("الهجرة", False)):
    ok(bool(_F("quality_words57")(t)) == want, f"11 table: «{t}» describing only → {want}", "tables")
for t, want in (("أبي شي بس مو من الكتب اللي الكل يعرفها", True), ("عمق ومو رائجة", True), ("lesser known books", True), ("أبي رواية مشهورة", False)):
    ok(bool(_F("less_known57")(t)) == want, f"11 table: «{t}» not well known → {want}", "tables")
for t, want in (("طيب وله شي أقصر من ثورة الأرض؟", True), ("عندها أقصر؟", True), ("anything shorter by him?", True), ("أقصر", False), ("وش أقصر رواية عندكم؟", False)):
    ok(bool(_F("his_shorter57")(t)) == want, f"1.2 table: «{t}» → {want}", "tables")
for t, want in (("قبل النوم", True), ("before bed", True), ("النوم", False), ("قصص النوم", False)):
    ok(bool(_F("bedtime57")(t)) == want, f"19 table: «{t}» → {want}", "tables")
for t, want in (("أبي شي رمزي كهدية", True), ("هدية رمزية لصديقي", True), ("a small gift under 15", True), ("أبي رواية رمزية", False)):
    ok(bool(_F("token_gift57")(t)) == want, f"50 table: «{t}» → {want}", "tables")
_fm = _g(topics, "famous_forms57", lambda w, s: set())
ok(bool(_fm("نيوتن", chat_rules.name_skel56)) and not _fm("فالنتينا", chat_rules.name_skel56) and not _fm("الأميرات", chat_rules.name_skel56),
   "2.1 table: Newton is a known figure, «فالنتينا» / «الأميرات» are not", "tables")


# ================================================================ QADFIX53 (a) «ج»: 15 or less — no adult-shelf comic while age comics fit
for q in ("My daughter is 15 and loves graphic novels, anything in English for her?", "She really wants comics, not novels. Any English comic for a 15-year-old?"):
    _r, ids, _gd, _d = run([q], language="en", prefs={"genres": ["قصص مصورة"], "audience": "young_adult"}, copy_language="en")
    ok(set(ids[:2]) == IDS(0, 1) and I[2] not in ids, f"15 «{q[:40]}» → the comics for her age only ({ids[:5]})", "teen15")
_r, ids, _gd, _d = run(["بنتي ١٥ سنة تحب القصص المصورة"], prefs={"genres": ["قصص مصورة"], "audience": "young_adult"})
ok(set(ids[:2]) == IDS(0, 1) and I[2] not in ids, f"15 (Arabic) → comics for her age only ({ids[:4]})", "teen15")
_r, ids, _gd, _d = run(["My son is 16 and loves graphic novels, anything in English?"], language="en",
                       prefs={"genres": ["قصص مصورة"], "audience": "young_adult"}, copy_language="en", reader_age=16)
ok(I[2] in ids, f"16 → the adult-shelf comic still comes after the age ones ({ids[:5]})", "teen15")

# ================================================================ QADFIX49 (a) «ب»: «الثلاثية» alone → ask, naming «ثلاثية القاهرة»
for t, mt in (("عندكم الثلاثية؟", ["الثلاثية"]), ("ابي الثلاثية", [])):
    _r, ids, _gd, _d = run([t], mentioned_titles=mt, intent="about_book" if mt else "recommend")
    ok(not ids and "ثلاثية القاهرة" in _gd, f"«{t}» → a question naming «ثلاثية القاهرة», no book ({ids[:3]})", "trilogy")
_r, ids, _gd, _d = run(["عندكم ثلاثية نجيب محفوظ؟"], mentioned_titles=["ثلاثية نجيب محفوظ"], intent="about_book")
ok(I[33] in ids and "تسأل" not in _gd and "اسأله سؤالًا واحدًا قصيرًا: هل يقصد" not in _gd, f"Mahfouz's trilogy named → its parts ({ids[:4]})", "trilogy")
_r, ids, _gd, _d = run(["عندكم ثلاثية يون فوسه؟"], mentioned_titles=["ثلاثية"], author_request={"mode": "works", "name_as_written": "يون فوسه", "full_name": "يون فوسه"}, intent="about_book")
ok("اسأله سؤالًا واحدًا قصيرًا: هل يقصد" not in _gd, f"Fosse named → no trilogy question ({ids[:4]})", "trilogy")

for k, (p, f) in FAM.items():
    print(f"  {k}: {p} pass / {f} fail")
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
