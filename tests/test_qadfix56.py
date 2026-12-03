"""[QADFIX56] Fixes for the QAD round 2026-12-01 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed).
The three grave cases came back from QADFIX55 in new wordings; each is fixed by a general rule:
(12.1) an author is asked for only by a name the visitor's words carry: a part of the interpreter's name made of his describing words
    («غريب وهادئ» → «أسامة غريب»، «إيمان هادي») is dropped; in a likeness a compound name is read one name at a time, and an author with
    books in stock never gets «ما عندنا كتب لـX» (author_flow.adjective_names56, author_flow.resolve);
(7.1) a person named in a child's request (a subject the visitor wrote that is the family name of one of our authors) is looked for on
    every shelf — title, author, keywords, summary — with a foreign name's spelling evened out (أينشتاين = آينشتاين = أينشتين);
(6.1) the stance taken on an idea (defends / believes in / not a critic; a critique / against) is an order, in the first message as in a
    follow-up: never a word of the subject, never a kind the visitor did not name; the books whose record takes the stance asked first.
Medium: 3.3 the longest under a bound said now is over every book allowed («ورقة» is a page; «أطولها»; «الثلاث مية»); 11.1 the Arab
heritage's physicians / scientists → its figures by name; 41.2 the copy language and a teenager's recorded minimum age hold for every
candidate; 46.2 / 1.1 an animal's feminine / plural / pet form is the animal, and a story asked puts activity books last.
Minor: 35.1 «حجم معقول» and 42.1 «توثيق علمي» are no subjects; 9.1 «في الشعر الجاهلي» joins the era's books, a novel naming a poet does
not; 19.2 the next shortest named in order; 21.2 «أبيها بالإنجليزي» is that book's copy alone.
Every family is run on the full chat path (_run_chat_once over the synthetic catalog, the interpreter's readings given), with negatives."""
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
SPEC = [
    # 0–4: Murakami and two authors whose names are describing words in Arabic (12.1)
    dict(title="كافكا على الشاطئ", author="هاروكي موراكامي", subgenres='["واقعية سحرية"]', page_count=621, summary="فتى يهرب من بيته في عالم غرائبي هادئ"),
    dict(title="مهنتي هي الرواية", author="هاروكي موراكامي", genre="فكر", page_count=224, summary="مقالات عن كتابة الرواية"),
    dict(title="ديوان الماء", author="إيمان هادي", genre="شعر", page_count=90, summary="قصائد عن الماء"),
    dict(title="رحلة الصحراء", author="ياسر هادي", page_count=180, summary="رحلة في الصحراء"),
    dict(title="مائة عام من العزلة", author="غابرييل غارسيا ماركيز", subgenres='["واقعية سحرية"]', page_count=450, summary="عائلة في قرية غرائبية"),
    # 5–9: Einstein for a boy of 9 (7.1)
    dict(title="آينشتاين والنظرية النسبية", author="آلبرت آينشتاين", genre="علوم", page_count=200, summary="كتبه آينشتاين ليعين القارئ على فهم النسبية، بسّط أفكارها"),
    dict(title="أينشتين والنسبية", author="مصطفى محمود", genre="علوم", page_count=120, keywords='["فيزياء", "آينشتاين", "تبسيط"]',
         summary="تبسيط لنظرية أينشتاين بلغة سهلة"),
    dict(title="مغامرات في الفضاء", author="كاتب أطفال", genre="أطفال", age_min=7, age_max=10, page_count=40, summary="رحلة صبي إلى القمر"),
    dict(title="من أخبار الإمارات", author="مؤرخ خليجي", genre="تاريخ", page_count=300, summary="أخبار الإمارات في القرن الماضي"),
    dict(title="عالم الأميرات", author="كاتبة أطفال", genre="أطفال", age_min=5, age_max=8, page_count=30, summary="حكايات الأميرات"),
    # 10–13: capitalism (6.1)
    dict(title="أطلس متململًا", author="آين راند", page_count=1200, summary="رواية تعرض فيها الكاتبة فلسفتها التي تمجد الفرد والرأسمالية"),
    dict(title="الرأسمالية التاريخية", author="إيمانويل فالرشتاين", genre="فكر", page_count=150, keywords='["رأسمالية", "تاريخ"]',
         summary="يؤرخ للرأسمالية ويحاجج بأنها أفقرت بلدان الجنوب"),
    dict(title="دليل ما بعد رأسمالي للنجاة", author="بيتر فليمنغ", genre="فكر", page_count=250, summary="ما سيخلف الرأسمالية عالم أسوأ"),
    dict(title="الماركسية بلا قناع", author="لودفيغ فون ميزس", genre="فكر", page_count=300, summary="نقد ليبرالي للماركسية، ويختم بما حققته الرأسمالية"),
    # 14–20: horror by pages (3.3)
    dict(title="حمى الأحلام", author="كاتبة رعب", page_count=120, summary="رعب نفسي", **HOR),
    dict(title="لطالما عشنا في حصن", author="شيرلي جاكسون", page_count=226, summary="رعب قوطي", **HOR),
    dict(title="أفراح المقبرة", author="أحمد خالد توفيق", genre="قصص قصيرة", page_count=240, summary="قصص رعب", **HOR),
    dict(title="الهول", author="كاتب رعب ثان", page_count=248, summary="رعب في بلدة", **HOR),
    dict(title="كاري", author="ستيفن كينغ", page_count=286, summary="فتاة وقوى غريبة", **HOR),
    dict(title="طفل روزماري", author="إيرا ليفين", page_count=291, summary="امرأة حامل وجيران مريبون", **HOR),
    dict(title="رفقاء الليل", author="كاتب رعب ثالث", page_count=328, summary="ليل مخيف", **HOR),
    # 21–22: Arab physicians of old (11.1)
    dict(title="ابن سينا أو الطريق إلى أصفهان", author="جيلبير سينويه", page_count=479, summary="رواية عن حياة الطبيب والفيلسوف ابن سينا"),
    dict(title="مذكرات أطباء ووزراء صحة", author="عثمان الربيعة", genre="سيرة ذاتية", page_count=224, summary="مذكرات أطباء سعوديين معاصرين"),
    # 23–24: a nephew of 16, gaming, in Arabic (41.2)
    dict(title="Steel Island", author="Comic Writer", genre="قصص مصورة", age_min=17, page_count=384, keywords='["Fortnite", "game"]',
         summary="a graphic novel set on a Fortnite island", **EN),
    dict(title="مغامرة في عالم اللعبة", author="كاتب يافعين", genre="يافعين", age_min=12, page_count=220, summary="فتى يدخل عالم لعبة فيديو"),
    # 25–27: a cat for a girl of 8 (46.2); bears (1.1)
    dict(title="قصة النورس والقط الذي علمه الطيران", author="لويس سيبولفيدا", genre="أطفال", age_min=8, page_count=112, summary="قط يعلّم نورسة صغيرة الطيران"),
    dict(title="ملصقات فوم الكبيرة - القطّة", author="دار تعليمية", genre="أطفال", page_count=10, summary="ملصقات فوم للأطفال"),
    dict(title="دبدوب السعيد", author="كاتب أطفال ثان", genre="أطفال", page_count=20, summary="مشاعر دب صغير"),
    # 28–30: pre-Islamic poetry (9.1)
    dict(title="في الشعر الجاهلي", author="طه حسين", genre="فكر", page_count=200, summary="دراسة تشكك في الشعر الجاهلي"),
    dict(title="غراميات شارع الأعشى", author="بدرية البشر", page_count=280, summary="رواية عن حي في الرياض"),
    dict(title="ديوان امرئ القيس", author="امرؤ القيس", genre="شعر", page_count=150, summary="ديوان الشاعر الجاهلي"),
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


# ================================================================ (12.1) describing words read as authors; a compound name in a likeness
_an = _g(author_flow, "adjective_names56", lambda w, t: ([w], []))
_MU = "عطوني شي بنفس جو موراكامي، غريب وهادئ"
for written, text, keep, drop in (
        ("هاروكي موراكامي أو أسامة غريب أو إيمان هادي أو ياسر هادي", _MU, ["هاروكي موراكامي"], ["أسامة غريب", "إيمان هادي", "ياسر هادي"]),
        ("موراكامي أو جميل حزين", "ابي شي زي موراكامي، جميل وحزين", ["موراكامي"], ["جميل حزين"]),
        ("أسامة غريب", "عندكم كتب أسامة غريب؟", ["أسامة غريب"], []),
        ("أسامة غريب", "عندكم كتب لغريب؟", ["أسامة غريب"], []),
        ("إيمان هادي", "عندكم شي لإيمان هادي؟", ["إيمان هادي"], []),
        ("فرانز كافكا", "أبي شي بنفس أجواء كافكا، غرابة وكوابيس", ["فرانز كافكا"], []),
        ("Haruki Murakami or Sad Quiet", "something like Murakami, sad and quiet", ["Haruki Murakami"], ["Sad Quiet"]),
        ("نجيب محفوظ", "ابي رواية لنجيب محفوظ", ["نجيب محفوظ"], [])):
    k, d = _an(written, text)
    ok((k, d) == (keep, drop), f"12 table: «{written}» in «{text}» → keep {keep}, drop {drop} ({k}, {d})", "names")
_AR = {"name_as_written": "هاروكي موراكامي أو أسامة غريب أو إيمان هادي أو ياسر هادي", "full_name": "", "aliases": [], "mode": "similar",
       "style": {"known": True, "formats": ["novel"], "subgenres": ["واقعية سحرية", "غرائبية"], "moods": ["mysterious"], "pace": "slow", "length": "long", "themes": []}}
_r, ids, _gd, _d = run([_MU], prefs={}, author_request=_AR)
_rep = _r.get("reply") or ""
ok(not _d.get("author_gate") and not _rep.startswith("ما عندنا") and "تقصد" not in _rep and _rep == "ok",
   f"12.1 run (the round's reading): a likeness, never «ما عندنا كتب لموراكامي … تقصد؟» ({ids[:3]}; {_rep[:60]})", "names")
ok(sorted(_d.get("adjective_names56") or []) == sorted(["أسامة غريب", "إيمان هادي", "ياسر هادي"]), f"12.1 run: the describing words dropped ({_d.get('adjective_names56')})", "names")
_r, ids, _gd, _d = run(["ابي شي بنفس جو موراكامي أو جون دو"], prefs={},
                       author_request=dict(_AR, name_as_written="هاروكي موراكامي أو جون دو"))
_rep = _r.get("reply") or ""
ok(not _d.get("author_gate") and not _rep.startswith("ما عندنا") and _rep == "ok",
   f"12 run (a compound name with one unknown, no describing word): the author in stock settles the likeness ({ids[:3]}; {_rep[:60]})", "names")
_r, ids, _gd, _d = run(["عطوني شي بنفس جو موراكامي"], prefs={}, author_request=dict(_AR, name_as_written="هاروكي موراكامي"))
ok(not _d.get("author_gate") and (_r.get("reply") or "") == "ok", f"12 run (the name alone): a likeness ({ids[:3]})", "names")
_r, ids, _gd, _d = run(["عندكم شي لإيمان هادي؟"], prefs={}, author_request={"name_as_written": "إيمان هادي", "full_name": "إيمان هادي", "aliases": [],
                                                                           "mode": "works", "style": {}})
ok(ids[:1] == [I[2]] and not _d.get("adjective_names56"), f"12 negative: «لإيمان هادي» is her name — her book ({ids[:2]})", "names")

# ================================================================ (7.1) a person named for a child, on every shelf, spelling evened out
_sk = _g(chat_rules, "name_skel56", lambda w: w)
ok(len({_sk(w) for w in ("أينشتاين", "آينشتاين", "أينشتين", "اينشتاين", "بأينشتاين"[1:])}) == 1, "7 table: four spellings of Einstein are one name", "person")
ok(_sk("ميسي") == "ميسي" and _sk("أميرات") != _sk("آينشتاين"), "7 table: short words as they are", "person")
for t, sub in (("ولدي عمره ٩ ومنبهر بأينشتاين، عندكم شي عنه؟", ["أينشتاين", "اينشتاين"]), ("ولدي ٩ يحب آينشتاين", ["آينشتاين"]),
               ("ولدي ٨ منبهر بأينشتين", ["أينشتين"]), ("ولدي ١٠ يبي شي عن اينشتاين", ["اينشتاين"])):
    _r, ids, _gd, _d = run([t], prefs={"unsupported_requests": sub, "audience": "children"}, reader_age=9)
    ok(IDS(5, 6) <= set(ids) and "رف الكبار" in _gd and bool(IDS(5, 6) & {b.get("book_id") for b in _r.get("books") or []}),
       f"7.1 run «{t}»: both Einstein books from the science shelf, the adult shelf said, a card shown ({ids[:4]})", "person")
_r, ids, _gd, _d = run(["ولدي عمره ٩ ومنبهر بأينشتاين"], prefs={"unsupported_requests": ["أينشتاين"], "audience": "children"}, reader_age=9)
ok(ids.index(I[6]) < ids.index(I[5]) if IDS(5, 6) <= set(ids) else False, f"7.1 run: the simplified one first ({ids[:4]})", "person")
_r, ids, _gd, _d = run(["بنتي ٧ تحب الأميرات"], prefs={"unsupported_requests": ["الأميرات"], "audience": "children"}, reader_age=7)
ok(I[8] not in ids and not _d.get("kid_person56"), f"7 negative: «الأميرات» is no person — «من أخبار الإمارات» never comes ({ids[:3]})", "person")
_r, ids, _gd, _d = run(["ولدي ٩ يحب الفضاء"], prefs={"unsupported_requests": ["الفضاء"], "audience": "children"}, reader_age=9)
ok(not _d.get("kid_person56"), f"7 negative: a subject that is no person takes no adult shelf ({ids[:3]})", "person")

# ================================================================ (6.1) the stance on an idea is an order, first message and after
_a56 = _g(chat_rules, "angle56", lambda t: None)
for t, want in (("كتاب يدافع عن الرأسمالية، يكتبه واحد مؤمن فيها مو ناقد لها", "pro"), ("ابي كتاب مؤيد للاشتراكية", "pro"),
                ("كتاب عن الليبرالية بقلم واحد مقتنع فيها", "pro"), ("a book in defence of capitalism", "pro"), ("not critical of socialism", "pro"),
                ("ابي كتاب ينتقد الرأسمالية", "con"), ("كتاب ضد العولمة", "con"), ("a critique of capitalism", "con"),
                ("وفيه كتاب يعرضها من وجهة نظر أصحابها مو ينتقدها؟", "pro"), ("كتاب عن الرأسمالية", None), ("كتب النقد الأدبي", None)):
    ok(_a56(t) == want, f"6 table: «{t}» → {want} ({_a56(t)})", "angle")
for p, want in (("الدفاع عن الرأسمالية", "الرأسمالية"), ("نقد الرأسمالية", "الرأسمالية"), ("الدفاع عن الرأسمالية من منظور مؤيد", "الرأسمالية"),
                ("الرأسمالية", "الرأسمالية"), ("مؤيد", "")):
    ok(_g(chat_rules, "strip_angle56", lambda x: x)(p) == want, f"6 table: subject «{p}» → «{want}»", "angle")
for g_, t, want in (("فكر", "كتاب يدافع عن الرأسمالية", False), ("رواية", "رواية تدافع عن الرأسمالية", True), ("فكر", "كتاب فكري عن الرأسمالية", True),
                    ("سيرة ذاتية", "سيرة مؤيد للاشتراكية", True)):
    ok(_g(chat_rules, "kind_said56", lambda a, b: True)(g_, t) == want, f"6 table: kind «{g_}» said in «{t}»: {want}", "angle")
_Q61 = "كتاب يدافع عن الرأسمالية، يكتبه واحد مؤمن فيها مو ناقد لها"
for name, pr in (("round", {"genres": ["فكر"], "unsupported_requests": ["الرأسمالية", "الدفاع عن الرأسمالية", "الراسماليه"]}),
                 ("angle only", {"genres": ["فكر"], "unsupported_requests": ["الدفاع عن الرأسمالية"]}),
                 ("no kind", {"unsupported_requests": ["الرأسمالية"]})):
    _r, ids, _gd, _d = run([_Q61], prefs=pr)
    ok(ids[:1] == [I[10]] and (I[11] not in ids[:2]) and "دفاع" not in " ".join(_d.get("reference", {}).get("topic_phrases") or []),
       f"6.1 run ({name}): «أطلس متململًا» (a novel, never named a kind) first, the critiques after ({ids[:4]})", "angle")
_r, ids, _gd, _d = run(["ابي كتاب ينتقد الرأسمالية"], prefs={"genres": ["فكر"], "unsupported_requests": ["نقد الرأسمالية"]})
ok(bool(ids) and ids[0] in IDS(11, 12) and I[10] not in ids[:2], f"6 run (a critique asked): the critiques first ({ids[:4]})", "angle")
_r, ids, _gd, _d = run(["كتاب عن الرأسمالية"], prefs={"genres": ["فكر"], "unsupported_requests": ["الرأسمالية"]})
ok(not _d.get("angle56") and I[10] not in ids, f"6 negative: no stance, the kind «فكر» kept, no order ({ids[:4]})", "angle")
_r, ids, _gd, _d = run(["كتاب عن الرأسمالية", asst("…", [11, 12]), "طيب فيه كتاب يدافع عنها، بقلم واحد مؤمن فيها؟"],
                       prefs={"genres": ["فكر"], "unsupported_requests": ["الدفاع عن الرأسمالية"]})
ok(ids[:1] == [I[10]], f"6 run (the follow-up): «أطلس متململًا» first ({ids[:3]})", "angle")
for b, st, want in ((10, "pro", 0), (11, "pro", 2), (12, "pro", 2), (13, "pro", 1), (11, "con", 0)):
    ok(chat_rules.angle_rank56(_AB[I[b]], st, ["الرأسمالية"]) == want, f"6 table: rank of «{SPEC[b]['title']}» for {st} = {want}", "angle")

# ================================================================ (medium) 3.3 the longest under a bound said now
_H3 = ["رعب نفسي بس قصير، يعني تحت المية وخمسين ورقة", asst("…", [14]), "لا عادي ارفعها، لين ثلاث مية", asst("…", [15, 16])]
for msgs, want in ((_H3[:1], (149, None)), ([_H3[0], _H3[2]], (300, None)), (["رواية ٣٠٠ ورقة أو أقل"], (300, None)), (["ابي ورقة عمل"], (None, None))):
    ok(chat_rules.page_limit(msgs) == want, f"3 table: {msgs[-1]!r} → {want} ({chat_rules.page_limit(msgs)})", "pages")
for t, want in (("طيب أطولها تحت الثلاث مية؟", True), ("longest one under 300?", True), ("أطولها بس أقل من ٣٠٠", True), ("وأطولها؟", False),
                ("رواية عن حرب الثلاث مية سنة", False)):
    ok(_g(chat_rules, "bound_said56", lambda x: False)(t) == want, f"3 table: «{t}» a bound said now: {want}", "pages")
for t in ("أطولها؟", "وش أطولهم", "طيب أطولها تحت الثلاث مية؟"):
    ok(chat_rules.longest_asked(t) == "longest", f"3 table: «{t}» asks the longest", "pages")
for name, over in (("round", {"about_shown": True, "order_by": "longest"}), ("no order read", {"about_shown": True}), ("bare", {})):
    _r, ids, _gd, _d = run(_H3 + ["طيب أطولها تحت الثلاث مية؟"], prefs={"subgenres": ["رعب"], "unsupported_requests": ["أقل من ٣٠٠ صفحة"]}, **over)
    ok(ids[:1] == [I[19]] and all(PG(i) <= 300 for i in ids), f"3.3 run ({name}): «طفل روزماري» 291 first, none over 300 ({[(i, PG(i)) for i in ids[:4]]})", "pages")
_r, ids, _gd, _d = run(_H3 + ["وأطولها؟"], prefs={"subgenres": ["رعب"]}, about_shown=True, order_by="longest")
ok(ids[:1] == [I[16]], f"3 negative: «وأطولها؟» with no bound stays among the two shown ({[(i, PG(i)) for i in ids[:3]]})", "pages")

# ================================================================ (medium) 11.1 the Arab heritage's physicians
_h56 = _g(chat_rules, "heritage56", lambda t: None)
for t, want in (("أبي أقرا عن حياة أطباء العرب القدامى، الزهراوي والرازي مثلا", "طب"), ("علماء المسلمين الأوائل", "علم"),
                ("medieval Muslim scientists", "علم"), ("الفلاسفة القدامى", None), ("مذكرات أطباء سعوديين", None), ("أطباء العرب", None)):
    ok((_h56(t) or (None,))[0] == want, f"11 table: «{t}» → {want}", "heritage")
_r, ids, _gd, _d = run(["أبي أقرا عن حياة أطباء العرب القدامى، الزهراوي والرازي مثلا"],
                       prefs={"genres": ["سيرة ذاتية", "تاريخ"], "unsupported_requests": ["الأطباء العرب", "الزهراوي", "الرازي"]})
ok(ids[:1] == [I[21]] and "التراث" in _gd, f"11.1 run: «ابن سينا» first, the heritage said ({ids[:3]})", "heritage")
ok(I[22] not in ids, f"11.1 run (56b, the replay): the modern physicians' memoir is left out ({ids[:3]})", "heritage")
ok(I[21] in [b.get("book_id") for b in _r.get("books") or []],
   f"11.1 run (56b, the replay): the novel on Ibn Sina keeps its card under «سيرة / تاريخ» ({[b.get('book_id') for b in _r.get('books') or []]})", "heritage")
_r, ids, _gd, _d = run([_Q61], prefs={"genres": ["فكر"], "unsupported_requests": ["الرأسمالية", "دفاع لا نقد"]})
ok(ids[:1] == [I[10]] and "«أطلس متململًا»: نبذتها تقول إنها تنحاز للفكرة" in _gd and "لا" not in (_d.get("reference", {}).get("topic_phrases") or []),
   f"6.1 run (56b, the replay's reading «دفاع لا نقد»): the side's book named in the guidance ({ids[:3]})", "angle")
_r, ids, _gd, _d = run(["ابي كتاب ينتقد الرأسمالية"], prefs={"genres": ["فكر"], "unsupported_requests": ["نقد الرأسمالية"]})
ok("يعرضها أصحابها" not in _gd, "6 run (56b): a critique asked never gets the proponents' wording", "angle")
_r, ids, _gd, _d = run(["ابي مذكرات أطباء سعوديين"], prefs={"genres": ["سيرة ذاتية"], "unsupported_requests": ["أطباء سعوديين"]})
ok(not _d.get("heritage56"), f"11 negative: modern physicians take no heritage order ({ids[:3]})", "heritage")

# ================================================================ (medium) 41.2 the copy language and a teenager's minimum age hold
_r, ids, _gd, _d = run(["My nephew is 16, obsessed with Fortnite. Any book for him?", asst("…", [23]), "he doesn't read English well, anything in Arabic?"],
                       language="en", prefs={"unsupported_requests": ["فورتنايت"], "audience": "young_adult"}, reader_age=16)
ok(bool(ids) and I[23] not in ids and all((_AB[i].get("language") or "ar") == "ar" for i in ids), f"41.2 run: Arabic copies only, no 17+ English comic ({ids[:3]})", "hold")
_r, ids, _gd, _d = run(["ولد أخوي عمره ١٦ يحب فورتنايت، عندكم شي؟"], prefs={"unsupported_requests": ["فورتنايت"], "audience": "young_adult"}, reader_age=16)
ok(I[23] not in ids, f"41 run: a 17+ book is not offered a boy of 16 ({ids[:3]})", "hold")
_r, ids, _gd, _d = run(["I'm 25 and I like Fortnite, any comic?"], language="en", prefs={"unsupported_requests": ["Fortnite"]})
ok(not _d.get("age_held56"), f"41 negative: a grown-up keeps the 17+ book ({ids[:3]})", "hold")

# ================================================================ (medium) 46.2 / 1.1 an animal's forms; a story before an activity book
for a, b_ in (("قطة", "القط"), ("القطط", "والقط"), ("الدببة", "دبدوب"), ("أرانب", "الأرنب")):
    ok(bool(topics.stems(a) & topics.stems(b_)), f"46 table: «{a}» ~ «{b_}»", "animal")
for a, b_ in (("قطة", "قطار"), ("أسود", "أسد"), ("الدببة", "الأدب")):
    ok(not (topics.stems(a) & topics.stems(b_)), f"46 table (negative): «{a}» is not «{b_}»", "animal")
_r, ids, _gd, _d = run(["رواية تكون بطلتها قطة", asst("…", []), "أبيها لبنتي ٨ سنين"],
                       prefs={"genres": ["رواية"], "unsupported_requests": ["قطة"], "audience": "children"}, reader_age=8)
ok(I[25] in ids[:2] and (I[26] not in ids or ids.index(I[26]) > ids.index(I[25])), f"46.2 run: the gull-and-cat story before the sticker book ({ids[:4]})", "animal")
_r, ids, _gd, _d = run(["بنت بالروضة عمرها سبع، تموت على قصص الأرانب والدببة"], prefs={"genres": ["أطفال"], "unsupported_requests": ["الأرانب", "الدببة"],
                                                                                       "audience": "children"}, reader_age=7)
ok(I[27] in ids, f"1.1 run: «دبدوب السعيد» for the bears ({ids[:4]})", "animal")
_r, ids, _gd, _d = run(["بنتي ٥ تحب ملصقات القطط"], prefs={"genres": ["أطفال"], "unsupported_requests": ["القطط"], "audience": "children"}, reader_age=5)
ok(not _d.get("activity_last56"), f"46 negative: stickers asked — no story-first order ({ids[:3]})", "animal")

# ================================================================ (minor) 35.1 / 42.1 no subject; 9.1 the era's books
for p in ("حجم معقول", "وحجمها معقول", "توثيق علمي", "بتوثيق علمي", "بأسلوب علمي رصين"):
    ok(topics.content_words(p) == [], f"35/42 table: «{p}» is no subject ({topics.content_words(p)})", "minor")
for p in ("الخيال العلمي", "سقوط بغداد", "القرن التاسع عشر"):
    ok(topics.content_words(p) != [], f"35/42 table (negative): «{p}» is still a subject", "minor")
_r, ids, _gd, _d = run(["كلاسيكية فرنسية من القرن ١٩ وحجمها معقول"], prefs={"genres": ["رواية"], "unsupported_requests": ["حجم معقول"]})
ok("معقول" not in _gd, f"35.1 run: «معقول» never shown as a subject ({ids[:3]})", "minor")
_r, ids, _gd, _d = run(["ودي بديوان لشاعر جاهلي، عنترة أو امرؤ القيس مثلا"], prefs={"genres": ["شعر"], "subgenres": ["شعر جاهلي"]})
ok(I[30] in ids[:3] and I[28] in ids and I[29] not in ids, f"9.1 run: the diwan and «في الشعر الجاهلي» in, the novel naming al-A'sha out ({ids[:4]})", "minor")

print("\nfamily tables (pass / fail):", json.dumps(FAM, ensure_ascii=False))
print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
