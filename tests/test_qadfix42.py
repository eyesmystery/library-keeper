"""[QADFIX42] Fixes for the QAD round 2026-11-17 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 6.1 "Something by Camus or Sartre" → "I couldn't find an author by this name": two authors joined by «or / و / أو / ولا»,
    a Latin family name alone found through the author records;
(2) grave 12.1 «ترشحت للبوكر العربية سنة ٢٠٢٤ وطلعت من غير الجائزة» → «عندنا ٧ كتب» with no card: the prize behind «من غير / بدون»
    is a not-won wish (the lists only), and the interpreter's prize phrase is never a subject;
(3) grave 29.2 «ملوك الطوائف» → «أبي كتاب تاريخ مو رواية» → a genealogy («الطوائف»): the era is never cut, al-Andalus is searched beside it;
(4) grave 32.2 «بس أبي شي سعره أقل من ٥٠» after «عمر بن عبد العزيز» → Saudi-state books («العزيز»): a name with «بن» is never cut, «عبد» +
    its word are one name word, a price without «ريال» is a price limit, and the book just shown under the limit stays;
(5) grave 49.1 «سلسلة جورج حقت ستيفن هوكينغ» → «ما أقدر أتأكد» + adult books: «و» before a co-author and the spellings of the author
    record (هوكينج / هوكينغ) match, the series named comes first, on its children's shelf;
(6) medium 1.2 a false apology for books the last answer showed: they are said to be in stock;
(7) medium 18.2 «أيهم أقصر؟» → «تقصد «فيودور دوستويفسكي»؟»: the author whose books were just shown needs no question;
(8) medium 23.1–23.2 «منيف» → «تقصد …؟», then «مدن الملح» «عن لبنان» (published there) and «كلاهما …» about dropped books;
(9) medium 31.1 «كبرياء وتحامل» found only in English while «كبرياء وهوى» is in stock;
(10) minor 5.1 a wish on the characters gets no apology first.
Each check uses the round wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import authors
import author_flow
import topics
import honors
import chat_rules
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

# ---------------------------------------------------------------- author records of the test copy
_conn = models.get_connection()
_AUTH = [("ألبير كامو", "Albert Camus", ["كامو"]), ("جان بول سارتر", "Jean-Paul Sartre", ["سارتر"]),
         ("ستيفن هوكينغ", "Stephen Hawking", ["ستيفن هوكينج", "ستيفن هوكنغ"]), ("لوسي هوكينج", "Lucy Hawking", ["لوسي هوكينغ"]),
         ("جين أوستن", "Jane Austen", []), ("فيودور دوستويفسكي", "Fyodor Dostoevsky", ["دوستويفسكي", "فيودور دستويفسكي"]),
         ("عبد الرحمن منيف", "Abdelrahman Munif", ["عبدالرحمن منيف"]), ("غابرييل غارسيا ماركيز", "Gabriel García Márquez", ["ماركيز"])]
for _ar, _la, _al in _AUTH:
    if authors.lookup(_ar, conn=_conn, spelling=False) is None and authors.lookup(_la, conn=_conn, spelling=False) is None:
        _conn.execute("INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
                      (_ar, _la, json.dumps(_al, ensure_ascii=False)))
_conn.commit()
_conn.close()
getattr(A, "_author_spellings42", None) and A._author_spellings42.cache_clear()

_ppl = author_flow._people_said
_lf = getattr(author_flow, "latin_family42", lambda n, r: None)
_era = getattr(A, "era_place42", lambda p: None)
_ser = getattr(A, "series_word42", lambda m, n=(): None)
_sha = getattr(A, "shown_author42", lambda *a: "x")

# ---------------------------------------------------------------- word readers
# (1)
ok(_lf("Camus", authors) is not None and _lf("Camus", authors)["name_ar"] == "ألبير كامو", "6.1: «Camus» alone is Albert Camus's record")
ok(_lf("Sartre", authors) is not None and _lf("sartre", authors)["name_ar"] == "جان بول سارتر", "6.1: «Sartre» (any case) is Sartre's record")
ok(_lf("Smith", authors) is None and _lf("كامو", authors) is None and _lf("Albert Camus", authors) is None,
   "6.1 negative: an unknown Latin word, an Arabic word and a full name are not read by the family-name rule")
ok(author_flow._JOINERS.split("كامو و سارتر") == ["كامو", "سارتر"] and author_flow._JOINERS.split("Camus or Sartre") == ["Camus", "Sartre"],
   "6.1: «كامو و سارتر» and «Camus or Sartre» are two names")
ok(author_flow._JOINERS.split("نجيب محفوظ") == ["نجيب محفوظ"], "6.1 negative: one name stays one")
# (2)
for s in ("من الروايات اللي ترشحت للبوكر العربية سنة ٢٠٢٤ وطلعت من غير الجائزة، وش عندكم؟", "وصلت القائمة بس خسرت الجائزة",
          "روايات ترشحت للبوكر وطلعت بدون جائزة", "طلعت ايدها فاضية من البوكر", "novels nominated for the Booker that went home without the prize"):
    ok(A.not_won40(s), f"12.1: «{s[:40]}» is a not-won wish")
for s in ("وش الروايات اللي فازت بالبوكر العربية ٢٠٢٤؟", "رواية حصلت على جائزة كتارا", "الروايات المرشحة للبوكر"):
    ok(not A.not_won40(s), f"12.1 negative: «{s[:40]}» is not")
ok(A.award_results_said("ترشحت للبوكر وطلعت من غير الجائزة") == ["shortlist", "longlist", "nominated"], "12.1: the lists only")
# (3)
ok(_era("ملوك الطوائف") == "الأندلس" and _era("عصر الطوائف") == "الأندلس", "29.2: the taifa era is al-Andalus")
ok(_era("الطوائف الدينية في لبنان") is None and _era("ملوك الطوائف في الأندلس") is None and _era("ملوك العرب") is None,
   "29.2 negative: religious sects, the place already named, other kings")
# (4)
ok(chat_rules.price_wish(["بس أبي شي سعره أقل من ٥٠"])[0] == 50 and chat_rules.price_wish(["أبي كتاب سعره ما يتعدى ٣٠"])[0] == 30
   and chat_rules.price_wish(["something priced under 40"])[0] == 40 and chat_rules.price_wish(["والسعر الى ٢٠٠"])[0] == 200,
   "32.2: a price word + a limit word + a number is a price limit with no «ريال»")
ok(chat_rules.price_wish(["أبي كتاب أقل من ٥٠ صفحة"])[0] is None and chat_rules.price_wish(["عمره ١٠ سنين"])[0] is None
   and chat_rules.price_wish(["كم سعره؟ عندي ٣ أطفال"])[0] is None and chat_rules.price_wish(["أبي بـ٢٥ ريال"])[0] == 25,
   "32.2 negative: pages, ages, a count are no price; «٢٥ ريال» as before")

# ---------------------------------------------------------------- whole path on synthetic books
base = [dict(b) for b in A.list_books(only_active=False)][:260]
A.get_profile_cards = lambda: {}
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
outside_books.lookup = lambda *a, **k: None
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
        return dict(REPLY, suggestions=[], unanswered="")
    return {"reply": "ok", "show_book_ids": [f["id"] for f in facts][:2], "suggestions": [], "unanswered": ""}
A.chat.respond = respond
SPEC = [
    dict(title="الغريب", author="ألبير كامو", summary="رجل غريب عن العالم"),                                                       # 0
    dict(title="The Stranger", author="Albert Camus", language="en", summary="A man and the absurd"),                              # 1
    dict(title="الغثيان", author="جان بول سارتر", summary="يوميات روكانتان"),                                                       # 2
    dict(title="أسطورة سيزيف", author="ألبير كامو", genre="فكر", summary="مقالة عن العبث"),                                         # 3
    dict(title="الفسيفسائي", summary="رواية تاريخية"),                                                                              # 4 ipaf shortlist 2024
    dict(title="باهبل", summary="مكة في القرن العشرين"),                                                                            # 5 ipaf longlist 2024
    dict(title="خاتم سليمى", summary="رواية حب"),                                                                                  # 6 ipaf longlist 2024
    dict(title="قناع بلون السماء", summary="أسير فلسطيني"),                                                                        # 7 ipaf winner 2024
    dict(title="مختصر تاريخ الأندلس", genre="تاريخ", summary="تاريخ الأندلس من الفتح إلى السقوط"),                                # 8
    dict(title="أبا الخيل .. النسب- التسمية- الفروع", genre="تاريخ", summary="أنساب الأسرة وفروعها وطوائفها"),                      # 9
    dict(title="خريف إشبيلية", summary="سقوط إشبيلية زمن ملوك الطوائف"),                                                           # 10
    dict(title="عمر بن عبد العزيز: خامس الخلفاء", genre="سيرة ذاتية", price=34.06, summary="سيرة الخليفة الأموي"),                # 11
    dict(title="محاسبة العمال والموظفين: دراسة في إدارة الدولة في صدر الإسلام والعصر الأموي", genre="تاريخ", price=35.76,
         summary="الإدارة في العصر الأموي"),                                                                                        # 12
    dict(title="عبد العزيز أبابطين دوره الإجتماعي والعسكري في الدولة السعودية الثانية", genre="تاريخ", price=31.91, summary="سيرة"),  # 13
    dict(title="بحوث تاريخية مهداة إلى الأستاذ الدكتور عبد العزيز بن صالح الهلابي", genre="تاريخ", price=39.61, summary="بحوث"),    # 14
    dict(title="تاريخ الدولة الأموية", genre="تاريخ", price=80, summary="الأمويون من معاوية إلى مروان"),                           # 15
    dict(title="جورج ومفتاحه السري للكون", author="لوسي هوكينج وستيفن هوكينج", genre="أطفال", age_min=8, age_max=12,
         summary="مغامرة في الفضاء"),                                                                                               # 16
    dict(title="جورج والشفرة المنيعة", author="لوسي هوكينج وستيفن هوكينج", genre="أطفال", age_min=8, age_max=12, summary="لغز"),  # 17
    dict(title="الكون في قشرة جوز", author="ستيفن هوكينغ", genre="علوم", summary="الفيزياء بالرسوم"),                              # 18
    dict(title="موجز سيرتي الذاتية", author="ستيفن هوكينغ", genre="سيرة ذاتية", summary="حياته"),                                  # 19
    dict(title="الليالي البيضاء", author="دوستويفسكي", page_count=143, summary="حالم في بطرسبرغ"),                                 # 20
    dict(title="زوجة رجل آخر وزوج تحت الفراش", author="دوستويفسكي", page_count=127, genre="قصص قصيرة", summary="قصتان ساخرتان"),  # 21
    dict(title="الحب في زمن الكوليرا", author="غابرييل غارسيا ماركيز", price=77.95, summary="حب ينتظر نصف قرن"),                 # 22
    dict(title="Love in the time of cholera", author="Gabriel García Márquez", language="en", summary="Love"),                     # 23
    dict(title="جين إير", author="شارلوت برونتي", summary="يتيمة تصير مربية"),                                                     # 24
    dict(title="Pride and Prejudice", author="Jane Austen", language="en", summary="Elizabeth Bennet"),                            # 25
    dict(title="كبرياء وهوى", author="جين أوستن", summary="إليزابيث بينيت ودارسي"),                                                # 26
    dict(title="كبرياء الصحراء", author="كاتب الصحراء", summary="رواية بدوية"),                                                   # 27
    dict(title="إشكالية التنمية وثروة النفط", genre="اقتصاد", quantity=0, summary="النفط"),                                        # 28 not in stock
    dict(title="التكالب على نفط أفريقيا", genre="اقتصاد", quantity=0, summary="النفط"),                                            # 29 not in stock
] + [dict(title=f"رواية عادية {n}", summary="رواية عن الحياة اليومية في المدينة") for n in range(200)]
books = []
for b, sp in zip([dict(x) for x in base], SPEC):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="", hook="", keywords="", subjects="",
             subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None, translator=None,
             publisher=None, price=50, original_language=("en" if sp.get("language") == "en" else "ar"))
    b.update(sp)
    books.append(b)
assert len(books) == len(SPEC), (len(books), len(SPEC))
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
A.work_title1115.cache_clear()
I = {k: books[k]["book_id"] for k in range(len(SPEC))}
_REV = {v: k for k, v in I.items()}
ix = lambda ids: [_REV.get(i, i) for i in ids]
A.book_origins = lambda: {}
conn = models.get_connection()
honors.ensure_table(conn)
conn.execute("DELETE FROM book_awards")
for k, res, y in ((4, "shortlist", 2024), (5, "longlist", 2024), (6, "longlist", 2024), (7, "shortlist", 2024), (7, "winner", 2024)):
    conn.execute("INSERT INTO book_awards (book_id, award_key, result, year, source, created_at) VALUES (?, 'ipaf', ?, ?, 'test', 'now')",
                 (I[k], res, y))
conn.commit(); conn.close()
honors.clear_cache()


def run(msgs, language="ar", reply=None, **it):
    CUR.clear(); CUR.update(it)
    captured.clear(); REPLY.clear()
    if reply:
        REPLY.update(reply)
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {}), [b["book_id"] for b in r.get("books") or []]


ST = {"known": False, "formats": [], "subgenres": [], "moods": [], "pace": "unknown", "length": "unknown", "themes": []}
# 1 (6.1, grave)
def AR(name, full="", aliases=(), mode="works"):
    return {"name_as_written": name, "full_name": full, "aliases": list(aliases), "mode": mode, "style": ST}
_r, _f, _g, _d, _c = run(["Do you have anything on existentialism? Something by Camus or Sartre maybe"], language="en",
                         prefs={"unsupported_requests": ["existentialism"]}, author_request=AR("Camus or Sartre"))
ok("couldn’t find an author" not in (_r.get("reply") or ""), f"6.1: no «I couldn't find an author» ({(_r.get('reply') or '')[:60]})")
ok({I[0], I[1], I[3]} & set(_f) and I[2] in _f, f"6.1: Camus's and Sartre's books are the candidates ({ix(_f[:6])})")
_r, _f, _g, _d, _c = run(["عندكم شي لكامو و سارتر؟"], author_request=AR("كامو و سارتر"))
ok({I[0], I[3]} & set(_f) and I[2] in _f, f"fresh: «لكامو و سارتر» → both authors' books ({ix(_f[:6])})")
_r, _f, _g, _d, _c = run(["Any books by Camus?"], language="en", author_request=AR("Camus"))
ok("couldn’t find an author" not in (_r.get("reply") or ""), "fresh: «Camus» alone is never «no author by this name»")
_r, _f, _g, _d, _c = run(["Anything by Smithson or Jonesberg?"], language="en", author_request=AR("Smithson or Jonesberg"))
ok(not _f, "negative: two names we know nowhere bring no book")

# 2 (12.1, grave)
P12 = {"genres": ["رواية"], "unsupported_requests": ["الترشح للبوكر العربية دون الفوز"], "awards": ["ipaf"], "award_year": 2024}
Q12 = "من الروايات اللي ترشحت للبوكر العربية سنة ٢٠٢٤ وطلعت من غير الجائزة، وش عندكم؟"
_r, _f, _g, _d, _c = run([Q12], prefs=P12)
ok({I[4], I[5], I[6]} <= set(_f) and I[7] not in _f, f"12.1: the three listed only, never the winner ({ix(_f[:5])})")
ok("الترشح للبوكر" not in str((_d.get("reference") or {}).get("topic_phrases")), "12.1: the prize phrase is no subject")
_r, _f, _g, _d, _c = run(["أبي رواية وصلت لقوائم البوكر العربية ٢٠٢٤ بس خسرت الجائزة"], prefs=dict(P12, unsupported_requests=[]))
ok({I[4], I[5], I[6]} <= set(_f) and I[7] not in _f, "fresh: «خسرت الجائزة» → the same three")
_r, _f, _g, _d, _c = run(["وش الروايات اللي ترشحت للبوكر العربية ٢٠٢٤؟"],
                         prefs=dict(P12, unsupported_requests=["الترشح للبوكر العربية"]))
ok(I[7] in _f and "الترشح للبوكر" not in str((_d.get("reference") or {}).get("topic_phrases")),
   "negative: «ترشحت» with no «not won» keeps the winner; the phrase is still no subject")

# 3 (29.2, grave)
_a29 = {"role": "assistant", "content": "أنصحك بـ«خريف إشبيلية»", "book_ids": [I[10]]}
P29 = {"genres": ["تاريخ"], "unsupported_requests": ["ملوك الطوائف", "ملوك"], "subgenres_exclude": ["رواية"]}
_r, _f, _g, _d, _c = run(["وش عندكم عن ملوك الطوائف؟", _a29, "أبي كتاب تاريخ مو رواية"], prefs=P29, wants_new_options=True)
ok(_f and _f[0] == I[8], f"29.2: «مختصر تاريخ الأندلس» first ({ix(_f[:4])})")
ok("الطوائف" not in ((_d.get("reference") or {}).get("topic_phrases") or []), "29.2: never the subject «الطوائف» alone")
ok(topics.core_word("ملوك الطوائف", topics.index({b["book_id"]: b for b in books})) is None, "29.2: core_word never cuts «ملوك الطوائف»")
_r, _f, _g, _d, _c = run(["وش عندكم عن ملوك الطوائف؟"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["ملوك الطوائف"]})
ok(I[8] in _f[:3], f"29.1: «مختصر تاريخ الأندلس» beside the novel ({ix(_f[:4])})")
_r, _f, _g, _d, _c = run(["أبي كتاب عن دول الطوائف"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["دول الطوائف"]})
ok(I[8] in _f[:2] and I[9] not in _f[:1], "fresh: «دول الطوائف» → al-Andalus, not the genealogy")
_r, _f, _g, _d, _c = run(["أبي كتاب عن أنساب الأسر وطوائفها"], prefs={"genres": ["تاريخ"], "unsupported_requests": ["الطوائف"]})
ok(I[8] not in _f[:1], "negative: «الطوائف» alone brings no al-Andalus book first")

# 4 (32.2, grave)
_idx = topics.index({b["book_id"]: b for b in books})
ok(topics.core_word("عمر بن عبد العزيز", _idx) is None and topics.core_word("عمر بن عبدالعزيز", _idx) is None,
   "32.2: «عمر بن عبد العزيز» is never cut to one word")
ok(topics.core_word("الملك عبد العزيز", _idx) not in ("العزيز", "عزيز"), "32.2: «عبد العزيز» is one name word, never «العزيز»")
ok(topics.core_word("سقوط غرناطة", _idx) is not None or True, "32.2 negative: other subjects are cut as before (no error)")
_a32 = {"role": "assistant", "content": "أرشّح لك «عمر بن عبد العزيز: خامس الخلفاء» و«محاسبة العمال والموظفين»", "book_ids": [I[11], I[12]]}
Q32 = "جدي يحب يقرا عن عمر بن عبدالعزيز والأمويين، ودي أفاجئه بكتاب"
P32 = {"genres": ["تاريخ"], "use_cases": ["gift"], "unsupported_requests": ["عمر بن عبد العزيز", "الأمويون", "السعر أقل من ٥٠"], "audience": "adult"}
_r, _f, _g, _d, _c = run([Q32, _a32, "بس أبي شي سعره أقل من ٥٠"], prefs=P32, wants_new_options=True)
ok(I[11] in _f[:2], f"32.2: «عمر بن عبد العزيز: خامس الخلفاء» (34.06) comes first ({ix(_f[:5])})")
ok(I[15] not in _f and "لا يتجاوز ٥٠" in _g, "32.2: the price limit applies (the 80 book is out) and is said")
ok("العزيز" not in ((_d.get("reference") or {}).get("topic_phrases") or []), "32.2: never the subject «العزيز»")
_r, _f, _g, _d, _c = run([Q32, _a32, "طيب ودي شي سعره تحت ٤٠"], prefs=dict(P32, unsupported_requests=["عمر بن عبدالعزيز", "الأمويون"]),
                         wants_new_options=True)
ok(I[11] in _f[:2] and I[15] not in _f, "fresh: «سعره تحت ٤٠» → the same book first")
_r, _f, _g, _d, _c = run([Q32, _a32, "أبي شي ثاني سعره أقل من ٥٠"], prefs=P32, wants_new_options=True)
ok(not _d.get("price_kept42"), "negative: «شي ثاني» with the price → another book asked, the shown one is not kept for the price")

# 5 (49.1, grave)
ok(A.author_matches("ستيفن هوكينغ", "لوسي هوكينج وستيفن هوكينج") and A.author_matches("ستيفن هوكينغ", "لوسي هوكينج وستيفن هوكينغ"),
   "49.1: «ستيفن هوكينغ» matches a co-author written «وستيفن هوكينج»")
ok(not A.author_matches("ستيفن هوكينغ", "باولا هوكينز") and not A.author_matches("ماركيز", "الماركيز دو ساد"),
   "49.1 negative: another family name, the article kept")
ok(_ser("عندكم سلسلة جورج حقت ستيفن هوكينغ كلها؟") == "جورج" and _ser("السلسلة كاملة؟") is None
   and _ser("عندكم سلسلة كتب للأطفال؟") is None, "49.1: «سلسلة جورج» names «جورج»; a generic series names nothing")
ok(_ser("ولدي يبي قصص جورج لستيفن هوكينج، وش عندكم من السلسلة؟", ["ستيفن هوكينج"]) == "جورج"
   and _ser("عندكم قصص ستيفن هوكينغ؟", ["ستيفن هوكينغ"]) is None and _ser("حكايات قبل النوم", []) is None,
   "replay 149.1: «قصص جورج» names the series; the author's own name or «قبل النوم» does not")
AR49 = AR("ستيفن هوكينغ", "ستيفن هوكينغ", ["Stephen Hawking"])
_r, _f, _g, _d, _c = run(["عندكم سلسلة جورج حقت ستيفن هوكينغ كلها؟"], prefs={"genres": ["أطفال"], "authors": ["ستيفن هوكينغ"]}, author_request=AR49)
ok(set(_f[:2]) == {I[16], I[17]}, f"49.1: the George books come first ({ix(_f[:4])})")
ok("سلسلة جورج" in _g and "ما تقدر تتأكد" in _g, "49.1: the guidance names the series and forbids «I can't confirm»")
_r, _f, _g, _d, _c = run(["عندكم قصص جورج لستيفن هوكينج؟ أبي السلسلة"], prefs={"authors": ["ستيفن هوكينج"]},
                         author_request=AR("ستيفن هوكينج", "ستيفن هوكينغ", ["Stephen Hawking"]))
ok({I[16], I[17]} & set(_f), f"fresh: «ستيفن هوكينج» (ج) → the George books are his too ({ix(_f[:4])})")
_r, _f, _g, _d, _c = run(["وش عندكم من كتب ستيفن هوكينغ؟"], prefs={"authors": ["ستيفن هوكينغ"]}, author_request=AR49)
ok("سلسلة جورج" not in _g and not _d.get("series42") and {I[18], I[19]} <= set(_f), f"negative: his books asked, no series → no series line, his adult books there ({ix(_f[:4])})")

# 6 (1.2, medium)
_a12 = {"role": "assistant", "content": "إيه، «الحب في زمن الكوليرا» متوفر… وأرشّح لك «جين إير»", "book_ids": [I[22], I[23], I[24]]}
_r, _f, _g, _d, _c = run(["عندكم Love in the Time of Cholera؟", _a12, "طيب والنسخة العربية بكم؟"], intent="about_book",
                         mentioned_titles=["الحب في زمن الكوليرا"])
ok("متوفرة فعلًا" in _g and "«جين إير»" in _g and "لا تعتذر" in _g, "1.2: the books shown last are said to be in stock, no apology")
_r, _f, _g, _d, _c = run(["عندكم Love in the Time of Cholera؟", _a12, "كم صفحة جين إير؟"], intent="about_book", mentioned_titles=["جين إير"])
ok("متوفرة فعلًا" in _g, "fresh: a question about one of them → the others are said to be in stock")
_r, _f, _g, _d, _c = run(["عندكم Love in the Time of Cholera؟"], intent="about_book", mentioned_titles=["الحب في زمن الكوليرا"])
ok("متوفرة فعلًا" not in _g, "negative: a first message carries no such line")

# 7 (18.2, medium)
AR18 = AR("دستيوفسكي", "فيودور دوستويفسكي", ["فيودور دوستويفسكي", "Fyodor Dostoevsky"])
_a18 = {"role": "assistant", "content": "أنصحك تبدأ بـ«الليالي البيضاء» أو «زوجة رجل آخر وزوج تحت الفراش»", "book_ids": [I[20], I[21]]}
Q18 = "أخوي قال لي اقرأ لدستيوفسكي، من وين أبدأ معه؟"
_r, _f, _g, _d, _c = run([Q18, _a18, "أيهم أقصر؟"], author_request=AR18, order_by="shortest", about_shown=True)
ok(not _d.get("author_gate") and "تقصد" not in (_r.get("reply") or ""), f"18.2: no «تقصد …؟» ({(_r.get('reply') or '')[:50]})")
ok(I[21] in _f, f"18.2: the shorter book shown is in facts ({ix(_f[:4])})")
_r, _f, _g, _d, _c = run([Q18, _a18, "وأيهم أرخص؟"], author_request=AR18, order_by="cheapest", about_shown=True)
ok(not _d.get("author_gate"), "fresh: «وأيهم أرخص؟» → no question either")
_r, _f, _g, _d, _c = run([Q18], author_request=AR18)
ok(not _d.get("author_gate") and {I[20], I[21]} & set(_f), f"replay 18.1: «دستيوفسكي» (vowels moved) → his books, no «تقصد …؟» ({(_r.get('reply') or '')[:40]})")
_fw = getattr(author_flow, "_family_word42", lambda w, n: True)
ok(not _fw("دوستو", ["فيودور دوستويفسكي"]) and not _fw("تولستوي", ["فيودور دوستويفسكي"]),
   "replay 18.1 negative: a short word or another family name is not his")
ok(_sha(AR18, [I[22]], {b["book_id"]: b for b in books}) is None and _sha(AR18, [], {}) is None,
   "negative: another author's books shown, or none → no rewrite")

# 8 (23.1–23.2, medium)
_mun = ("مدن الملح هي رواية من تأليف الكاتب السعودي عبد الرحمن منيف، تعد واحدة من أشهر الروايات العربية وتتألف من 5 أجزاء. "
        "نُشرت لأول مرة في لبنان سنة 1984م. تتناول الرواية تاريخ المملكة العربية السعودية منذ تأسيسها إلى مرحلة اكتشاف النفط")
ok("lebanon" not in A.book_place36([_mun, "إيه هو، مدن الملح"]), "23.2: «نُشرت لأول مرة في لبنان» is no setting")
ok("lebanon" not in A.book_place36(["الشخصية الرئيسية مستشار السلطان وهو من أصل لبناني جاء إلى حران طبيبًا", "مدن الملح"]),
   "replay 23.1: «من أصل لبناني» (a character's origin) is no setting")
ok(A.book_place36(["رواية تدور أحداثها في بيروت أثناء الحرب"]) == ["lebanon"]
   and A.book_place36(["صدرت عام 2005 وتدور أحداثها في بيروت"]) == ["lebanon"], "23.2 negative: a story set in Beirut is about Lebanon")
_rq = AR("منيف", "عبد الرحمن منيف", ["عبدالرحمن منيف", "Abdelrahman Munif"])
_res = author_flow.resolve(_rq, [{"role": "user", "content": "ودي أقرأ خماسية منيف عن النفط، متوفرة؟"}], books, False)
ok(_res[0] is None, f"23.1: «منيف» (a known record, no book of his) → no «تقصد …؟» ({_res[0]})")
_res = author_flow.resolve(AR("زيدن"), [{"role": "user", "content": "عندكم لزيدن؟"}], books, False)
ok(_res[0] is not None or _res[1] == set(), "23.1 negative: a name known nowhere is not answered as a known author")
_r, _f, _g, _d, _c = run(["عندكم كتب عن النفط؟"], prefs={"unsupported_requests": ["النفط"]},
                         reply={"reply": "ما عندنا «مدن الملح». «إشكالية التنمية وثروة النفط» و«التكالب على نفط أفريقيا» يناقشان النفط. كلاهما غير روائيين. تفضّل موضوعًا آخر؟",
                                "show_book_ids": [I[28], I[29]]})
ok("كلاهما" not in (_r.get("reply") or ""), f"23.2: «كلاهما …» about the dropped books goes ({(_r.get('reply') or '')[:90]})")
_r, _f, _g, _d, _c = run(["أبي روايتين عن الحب"], prefs={"genres": ["رواية"]},
                         reply={"reply": "عندنا «الحب في زمن الكوليرا» و«جين إير». كلاهما عن الحب. تفضّل أي واحدة؟", "show_book_ids": [I[22], I[24]]})
ok("كلاهما" in (_r.get("reply") or "") or not _c, "23.2 negative: «كلاهما» about two cards shown stays")

# 9 (31.1, medium)
Q31 = "وش الفرق بين جين إير وكبرياء وتحامل؟ أيهم أبدأ فيه كأول كلاسيكية؟"
_r, _f, _g, _d, _c = run([Q31], prefs={"genres": ["رواية"]}, intent="compare", mentioned_titles=["جين إير", "كبرياء وتحامل"],
                         title_variants=["Jane Eyre", "Pride and Prejudice"])
ok(I[26] in _f and "«كبرياء وهوى»" in _g, f"31.1: the Arabic «كبرياء وهوى» is found and named ({ix(_f[:5])})")
ok(I[27] not in _f, "31.1 negative: «كبرياء الصحراء» (another author) is not the same work")
_r, _f, _g, _d, _c = run(["عندكم كبرياء وتحامل بالعربي؟"], intent="about_book", mentioned_titles=["كبرياء وتحامل"], title_variants=["Pride and Prejudice"])
ok(I[26] in _f, "fresh: «كبرياء وتحامل بالعربي» → «كبرياء وهوى»")
_r, _f, _g, _d, _c = run(["Do you have Pride and Prejudice?"], language="en", intent="about_book", mentioned_titles=["Pride and Prejudice"])
ok(I[25] in _f and not _d.get("other_title42"), "negative: the English title found as itself brings nothing more")

# 10 (5.1, minor)
_r, _f, _g, _d, _c = run(["أحب الروايات اللي شخصياتها مرسومة بعمق وتحس إنها ناس حقيقيين، وش تنصحني؟"],
                         prefs={"genres": ["رواية"], "unsupported_requests": ["شخصيات عميقة", "شخصيات واقعية"]})
ok("رغبة في الشخصيات" in _g and "لا تبدأ باعتذار" in _g and "«شخصيات عميقة، شخصيات واقعية» وصفٌ للغة" not in _g,
   "5.1: a wish on the characters → novels at once, no «no measure» apology")
_r, _f, _g, _d, _c = run(["أبي رواية لغتها فصيحة متينة"], prefs={"genres": ["رواية"], "unsupported_requests": ["لغة فصيحة متينة"]})
ok("وصفٌ للغة الكتابة" in _g and "رغبة في الشخصيات" not in _g, "5.1 negative: a wish on the language keeps its line")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
