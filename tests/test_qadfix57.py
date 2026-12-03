"""[QADFIX57] Fixes for the QAD round 2026-12-02 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed).
The root of three grave cases: the person / subject / kind rules for a young reader stopped at 12. One school-age path (≤ 17): the
reader is searched for on every shelf by the person, subject or kind he asks, the books for his age first, the adult-shelf ones after
(6.1–6.2 English comics for 15; 36.2–36.3 football, Messi / Ronaldo for 13 who refuses horror; 2.1 Newton, a figure who is no author of
ours). 10.1 / 10.3 burnout is exhaustion, never a title that burns; «منه نسخة إنجليزية» is the book just shown. 11.1–11.2 / INBOX1201: a
title the visitor has read and liked is the model of the books wanted (no card, no author question); depth / «not well known» are no
subjects. Medium: 1.2 «له أقصر من X»; 4.2 «وأقصرها» after the longest under a bound; 9.2 «وبكم؟»; 34.3 «أقصر» keeps Arabic copies.
Minor: 19 «قبل النوم» no subject; 40.1 honesty ~ truthfulness; 50 «شي رمزي كهدية» a cheap gift, not allegory.
Every family runs on the full chat path (_run_chat_once over the synthetic catalog, the interpreter's readings given), with negatives."""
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

# ================================================================ (6.1–6.2) comics for a girl of 15, on every shelf
for q in ("My daughter is 15 and loves graphic novels, anything in English for her?", "She really wants comics, not novels. Any English comic for a 15-year-old?"):
    _r, ids, _gd, _d = run([q], language="en", prefs={"genres": ["قصص مصورة"], "audience": "young_adult"}, copy_language="en")
    # (DECIDE1203, Ibrahim 2026-12-03 on QADFIX53 (a) «ج»: 15 or less — the adult-shelf comic only when no comic for her age fits)
    ok(set(ids[:2]) == IDS(0, 1) and I[2] not in ids and not set(ids[:2]) & IDS(3, 4), f"6 «{q[:40]}» → the comics for her age ({ids[:5]})", "school")
_r, ids, _gd, _d = run(["بنتي ١٥ سنة تحب القصص المصورة"], prefs={"genres": ["قصص مصورة"], "audience": "young_adult"})
ok(set(ids[:2]) == IDS(0, 1), f"6 (Arabic wording) → comics first ({ids[:4]})", "school")
_r, ids, _gd, _d = run(["ولد اختي ١٥ يبي رواية مغامرة"], language="ar", prefs={"genres": ["رواية"], "audience": "young_adult"})
ok(not _d.get("kind57"), f"6 negative: a novel asked → no comics rule ({ids[:4]})", "school")

# ================================================================ (36.2–36.3) football, Messi / Ronaldo for a boy of 13 who refuses horror
H36 = ["ولد خالي عمره ١٣ ونجاحه قرّب، وش أهديه؟", asst("…", [8, 9])]
for t, pr in (("هو ما يحب الرعب ولا الغموض، يحب كورة القدم", {"unsupported_requests": ["لاعبو كرة القدم"], "audience": "young_adult",
                                                                   "avoid_content": ["horror"], "subgenres_exclude": ["رعب", "غموض"]}),
              ("ما يحب الرعب، يحب الكورة", {"unsupported_requests": ["كورة القدم"], "audience": "young_adult", "avoid_content": ["horror"]})):
    _r, ids, _gd, _d = run(H36 + [t], prefs=pr)
    ok(len(set(ids[:3]) & IDS(5, 6, 7)) >= 2 and "كره القدم" not in _gd, f"36.2 «{t}» → football books, «كرة القدم» said ({ids[:4]})", "school")
for pr in ({"unsupported_requests": ["ميسي", "رونالدو"], "audience": "young_adult", "avoid_content": ["horror"], "subgenres_exclude": ["رعب", "غموض"]},
           {"genres": ["سيرة ذاتية", "رواية"], "unsupported_requests": ["ليونيل ميسي", "كرة القدم"], "audience": "young_adult", "avoid_content": ["horror"]}):
    _r, ids, _gd, _d = run(H36 + ["هو ما يحب الرعب، يحب الكورة", asst("…", [8]), "فيه كتاب عن ميسي أو رونالدو؟"], prefs=pr)
    ok(IDS(5, 6) & set(ids[:2]) and not IDS(9) & set(ids[:2]), f"36.3 {pr['unsupported_requests']} → Messi / Ronaldo first ({ids[:4]})", "school")

# ================================================================ (2.1) Newton for a girl of 11 — a figure who is no author of ours
for t, sub in (("بنتي ١١ سنة مهووسة بنيوتن والجاذبية، فيه كتاب عنه يناسبها؟", ["نيوتن", "الجاذبية"]), ("ولدي ١٠ يحب نيوتن", ["نيوتن"])):
    _r, ids, _gd, _d = run([t], prefs={"genres": ["علوم"], "unsupported_requests": sub, "audience": "children"}, reader_age=11)
    ok(I[10] in ids and (not _d.get("kid_person55") or "رف الكبار" in _gd) and I[12] not in ids[:4],
       f"2.1 «{t}» → the Newton book (with the adult-shelf word when the person rule brings it), no «فالنتينا» ({ids[:5]})", "school")
# (the replay, deepseek's readings: Newton left out of the subjects; then the parent's allowance, «تقرا» is no person)
_r, ids, _gd, _d = run(["بنتي ١١ سنة مهووسة بنيوتن والجاذبية، فيه كتاب عنه يناسبها؟"], prefs={"genres": ["علوم"], "audience": "children",
                       "unsupported_requests": ["الجاذبية", "الفيزياء", "العلماء"]}, reader_age=11)
ok(I[10] in ids, f"2.1 (replay reading, no Newton in the subjects) → the Newton book from his own words ({ids[:4]})", "school")
_r, ids, _gd, _d = run(["بنتي ١١ سنة مهووسة بنيوتن والجاذبية", asst("…", [11]), "عادي لو كتاب للكبار، هي تقرا كويس وأنا أساعدها"],
                       prefs={"genres": ["علوم"], "unsupported_requests": ["نيوتن", "الجاذبية"], "audience": "children"}, reader_age=11)
ok(I[10] in ids and I[32] not in ids, f"2.2 (replay) → the Newton book, no memoir for «تقرا» ({ids[:4]})", "school")
_r, ids, _gd, _d = run(["بنتي ٨ تحب القطارات"], prefs={"unsupported_requests": ["القطارات"], "audience": "children"}, reader_age=8)
ok(not _d.get("kid_person56"), f"2 negative: a thing, no person ({ids[:4]})", "school")

# ================================================================ (10.1 / 10.3) burnout
for t, sub in (("حاس إني وصلت لمرحلة الاحتراق الوظيفي، فيه كتاب يساعدني؟", ["الاحتراق الوظيفي", "ضغوط العمل"]), ("كتب عن الاحتراق الوظيفي", ["الإرهاق النفسي", "ضغط العمل"]),
               ("I'm burned out at work", ["burnout"])):
    _r, ids, _gd, _d = run([t], language="en" if t[0].isascii() else "ar", prefs={"unsupported_requests": sub})
    ok(ids[:1] == [I[13]] and not IDS(14, 15) & set(ids), f"10 «{t}» → «هل أنت مستنزفة؟», no «احرق / حارق» ({ids[:4]})", "burnout")
_r, ids, _gd, _d = run(["أبي كتاب عن الإرهاق", asst("…", [13]), "وفيه منه نسخة إنجليزية؟"], prefs={"unsupported_requests": ["الإرهاق"]})
ok(ids[:1] == [I[13]] and "نسخة باللغة الإنجليزية" in _gd, f"10.3 «وفيه منه نسخة إنجليزية؟» → about the book shown ({ids[:3]})", "burnout")

# ================================================================ (11.1–11.2) a liked title is the model, depth is no subject
Q11 = "قريت موسم الهجرة إلى الشمال وعلقت فيني، أبي شي يشبهها في عمقها بس مو من الكتب اللي الكل يعرفها"
_r, ids, _gd, _d = run([Q11], prefs={"unsupported_requests": ["عمق", "كتب غير مشهورة"]}, mentioned_titles=["موسم الهجرة إلى الشمال"])
ok(I[16] not in CARDS(_r) and I[17] not in ids and "«عمق»" not in _gd, f"11.1 → no interviews, the book read no card ({ids[:4]}; cards {CARDS(_r)})", "liked")
ok(_d.get("liked57") == [I[16]] and _d.get("less_known57"), f"11.1: liked and «not well known» read ({_d.get('liked57')}, {_d.get('less_known57')})", "liked")
ok(ids.index(I[18]) < ids.index(I[19]) if I[18] in ids and I[19] in ids else I[19] not in ids[:2],
   f"11.1: the less read before the most read ({ids[:5]})", "liked")
_r, ids, _gd, _d = run([Q11, asst("…", [17]), "لا ما أبي حوارات أدبية، أبي رواية مثلها"], prefs={"genres": ["رواية"]}, mentioned_titles=["موسم الهجرة إلى الشمال"])
ok(I[16] not in CARDS(_r) and "لا تعرضه هو" in _gd, f"11.2 → novels like it, the book read no card, no invented link ({CARDS(_r)})", "liked")
_AR11 = {"name_as_written": "الطيب صالح", "full_name": "الطيب صالح", "aliases": [], "mode": "works", "style": {}}
_r, ids, _gd, _d = run(["أعجبتني رواية عرس الزين وأحب الكتب اللي فيها عمق ومو رائجة"], prefs={"authors": ["الطيب صالح"]}, author_request=_AR11)
ok(_d.get("liked_author57") or (_d.get("author_request") or {}).get("mode") == "similar", f"INBOX1201 2: a liked title is no «his books?» ({ids[:3]})", "liked")
_r, ids, _gd, _d = run(["عندكم موسم الهجرة إلى الشمال؟"], prefs={}, mentioned_titles=["موسم الهجرة إلى الشمال"], intent="about_book")
ok(I[16] in CARDS(_r) and not _d.get("liked57"), f"11 negative: «عندكم …؟» → its card ({CARDS(_r)})", "liked")

# ================================================================ medium
_r, ids, _gd, _d = run(["ابي رواية بنفس روح ساراماغو", asst("…", [20]), "طيب وله شي أقصر من ثورة الأرض؟ خمسمية صفحة كثير علي"], prefs={"genres": ["رواية"]},
                       intent="compare")
ok(ids[:2] == [I[21], I[22]], f"1.2 «وله شي أقصر من ثورة الأرض؟» → his shortest first ({[(i, PG(i)) for i in ids[:3]]})", "medium")
_r, ids, _gd, _d = run(["Animal Farm لأورويل، النسخة الانقليزية متوفرة؟", asst("…", [26]), "وبكم؟"], mentioned_titles=["مزرعة الحيوان"], intent="about_book")
ok(ids[:1] == [I[26]], f"9.2 «وبكم؟» → the English copy shown ({ids[:3]})", "medium")

# ================================================================ minor
_r, ids, _gd, _d = run(["مرة مضغوطة، أبغى حاجة تهدي أعصابي قبل النوم", asst("…", [28]), "أبغى رواية هادية"], prefs={"genres": ["رواية"],
                       "unsupported_requests": ["قبل النوم"], "moods_include": ["comforting"]})
ok(I[25] not in ids[:4] and _d.get("calm57"), f"19 «قبل النوم» → no «نومًا هنيئًا» ({ids[:4]})", "minor")
_r, ids, _gd, _d = run(["كتاب أطفال عن الأمانة، الولد لقى شي مو له ورجّعه"], prefs={"genres": ["أطفال"], "unsupported_requests": ["الأمانة"],
                       "audience": "children"}, reader_age=6)
ok(I[24] in ids[:2], f"40.1 الأمانة → «كيف أكون صادقًا» ({ids[:3]})", "minor")
_r, ids, _gd, _d = run(["أبي شي رمزي كهدية، أي كتاب سعره تحت ١٥ ريال", asst("…", [30]), "أبي رواية بس، وبنفس الحدود"],
                       prefs={"genres": ["رواية"], "subgenres": ["رمزية"], "use_cases": ["gift"]})
ok(len(set(ids[:3]) & IDS(28, 29)) >= 1 and _d.get("gift_cheap57"), f"50 «شي رمزي كهدية» → cheap novels, no allegory kind ({ids[:4]})", "minor")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
