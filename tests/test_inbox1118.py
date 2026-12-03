"""[INBOX1118] The library's real conversations of 2026-11-18 (data/inbox_received/20261118-210954-daily.md):
(a) §8.1 / §8.5: after «فاجئيني بكتب جديدة» every question on ONE book shown («قولي لي عن الرحلة»، «عطني ملخص…»، «قولي لي سعره»،
    «وش تقييم قرّائه؟») repeated «من الكتب الصادرة من ٢٠٢٣؛ صدر سنة ٢٠٢٦» — the carried new-release note is for recommendations only;
(b) §3: «قضايا اجتماعية»، «الصيدلة»، «صيدلانية»، «الصين»، «الصين القديمة» were logged «موضوع ما لقينا عنه كتابًا» while the turn showed
    books on them — no open question for a subject when the turn showed books and did not say it found none.
Each check uses the conversation's wording and a fresh one, with negatives."""
import json, os, re, sys
sys.path.insert(0, os.getcwd())
os.environ["LIBRARY_KEEPER_LLM"] = "off"
import models; models.init_db()
import app as A
import outside_books
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

base = [dict(b) for b in A.list_books(only_active=False)][:240]
A.get_profile_cards = lambda: {}
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
outside_books.lookup = lambda *a, **k: None
A.outside_books.lookup = lambda *a, **k: None
A.llm.complete_json = lambda *a, **k: (_ for _ in ()).throw(AssertionError("unexpected live-model call"))
REC = []
A.open_questions.record = lambda kind, phrase, book_title=None: REC.append((kind, phrase))
CUR, REPLY, captured = {}, {}, []
def interp(*a, **k):
    it = {"intent": "recommend", "mentioned_titles": [], "title_variants": [], "wants_new_options": False, "references": [],
          "author_request": {}, "order_by": None, "about_shown": False, "reader_age": None}
    s = dict(CUR)
    it["prefs"] = A.llm.clean_prefs(s.pop("prefs", {}))
    it.update(s)
    return it
A.chat.interpret = interp
def respond(conv, facts_json, guidance, *a, **k):
    facts = json.loads(facts_json); captured.append({"facts": facts, "guidance": guidance})
    if REPLY:
        return dict(REPLY, suggestions=[], unanswered="")
    return {"reply": "ok", "show_book_ids": [f["id"] for f in facts][:2], "suggestions": [], "unanswered": ""}
A.chat.respond = respond
SPEC = [
    dict(title="تحت سطح العالم", author="غادة لبيب", genre="أدب رحلات", publication_year=2026, summary="رحلتها إلى أستراليا"),          # 0
    dict(title="طرق متنوعة لقتل النمل", author="محمد الفولي", publication_year=2025, summary="قصص ساخرة"),                              # 1
    dict(title="حتى لا تنهار البيوت", author="علاء عبد الحميد", genre="أسرة", publication_year=2026, summary="العلاقات الزوجية"),     # 2
    dict(title="وشم أزرق", author="شيماء سمير", publication_year=2025, summary="حكايات نساء في مساحة علاجية"),                         # 3
] + [dict(title=f"رواية عادية {n}", summary="رواية عن الحياة اليومية في المدينة", publication_year=2015 + n % 12) for n in range(200)]
books = []
for b, sp in zip([dict(x) for x in base], SPEC):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="", hook="", keywords="", subjects="",
             subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar", age_min=None, age_max=None,
             page_count=200, genre="رواية", setting=None, volumes=None, set_kind=None, translator=None,
             publisher=None, price=50, original_language="ar")
    b.update(sp)
    books.append(b)
assert len(books) == len(SPEC), (len(books), len(SPEC))
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
A.work_title1115.cache_clear()
I = {k: books[k]["book_id"] for k in range(len(SPEC))}
A.book_origins = lambda: {}


def run(msgs, language="ar", reply=None, **it):
    CUR.clear(); CUR.update(it); captured.clear(); REPLY.clear(); REC.clear()
    if reply:
        REPLY.update(reply)
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


NOTE = ("من الكتب الصادرة من", "الزائر يبغى كتبًا منشورة")
# (a) §8.1 / §8.5
Q0 = "فاجئيني بكتب جديدة"
_a1 = {"role": "assistant", "content": "أرشّح لك «طرق متنوعة لقتل النمل»، و«تحت سطح العالم»", "book_ids": [I[1], I[0]]}
_r, _f, _g, _d = run([Q0, _a1, "قولي لي عن الرحلة"], intent="about_book", mentioned_titles=["تحت سطح العالم"], about_shown=True)
ok(I[0] in _f and not any(n in _g for n in NOTE), f"(a) 8.1: «قولي لي عن الرحلة» → no new-release note ({[n for n in NOTE if n in _g]})")
_a5 = {"role": "assistant", "content": "عندنا «حتى لا تنهار البيوت» و«وشم أزرق»", "book_ids": [I[2], I[3]]}
_c5 = [Q0, {"role": "assistant", "content": "…", "book_ids": [I[1], I[0]]}, "قضايا اجتماعية أكثر", _a5]
_r, _f, _g, _d = run(_c5 + ["عطني ملخص كتاب حتى لا تنهار البيوت"], intent="about_book", mentioned_titles=["حتى لا تنهار البيوت"])
ok(I[2] in _f and not any(n in _g for n in NOTE), "(a) 8.5: «عطني ملخص كتاب …» → no new-release note")
_a5b = {"role": "assistant", "content": "«حتى لا تنهار البيوت» يتناول العلاقات الزوجية", "book_ids": [I[2]]}
_r, _f, _g, _d = run(_c5 + ["عطني ملخص كتاب حتى لا تنهار البيوت", _a5b, "قولي لي سعره"], intent="about_book", mentioned_titles=[])
ok(not any(n in _g for n in NOTE), "(a) 8.5: «قولي لي سعره» → no new-release note")
_r, _f, _g, _d = run(_c5 + ["عطني ملخص كتاب حتى لا تنهار البيوت", _a5b, "وش تقييم قرّائه؟"], intent="about_book",
                     mentioned_titles=["حتى لا تنهار البيوت"])
ok(not any(n in _g for n in NOTE), "(a) 8.5: «وش تقييم قرّائه؟» → no new-release note")
_r, _f, _g, _d = run([Q0, _a1, "كم صفحة تحت سطح العالم؟"], intent="about_book", mentioned_titles=["تحت سطح العالم"])
ok(not any(n in _g for n in NOTE), "fresh (a): «كم صفحة …؟» → no new-release note")
_r, _f, _g, _d = run([Q0, _a1, "احب اقرأ الكتب الاجتماعية"], prefs={"unsupported_requests": ["الكتب الاجتماعية"]})
ok("من الكتب الصادرة من" in _g, "(a) negative: a new recommendation keeps «من الكتب الصادرة من …»")
_r, _f, _g, _d = run([Q0, _a1, "أيهم أقصر؟"], intent="compare", mentioned_titles=["طرق متنوعة لقتل النمل", "تحت سطح العالم"])
ok("من الكتب الصادرة من" in _g or "الزائر يبغى كتبًا منشورة" in _g, "(a) negative: a question on two books keeps the note")

# (b) §3
_ab = {"role": "assistant", "content": "من الكتب الاجتماعية…", "book_ids": [I[3]]}
_r, _f, _g, _d = run(["احب اقرأ الكتب الاجتماعية", _ab, "قضايا اجتماعية أكثر"], prefs={"unsupported_requests": ["قضايا اجتماعية"]},
                     reply={"reply": "فهمت إنك تحب كتبًا تناقش الأسرة والعلاقات: «حتى لا تنهار البيوت» و«وشم أزرق». تميل لكتاب تأملي أو رواية؟",
                            "show_book_ids": [I[2], I[3]]})
ok(("topic", "قضايا اجتماعية") not in REC, f"(b) §3 #1: books shown on it → no «موضوع ما لقينا عنه كتابًا» ({REC})")
_r, _f, _g, _d = run(["ودي في مانجا عن صيدلانيه في العهد الصيني"], prefs={"unsupported_requests": ["صيدلانية", "الصين القديمة"]},
                     reply={"reply": "تقصد مانجا «يوميات الصيدلانية»؟ عندنا «تحت سطح العالم».", "show_book_ids": [I[0]]})
ok(not [x for x in REC if x[0] == "topic"], f"fresh (b) §3 #4–5: «صيدلانية»، «الصين القديمة» with a card shown → not logged ({REC})")
_r, _f, _g, _d = run(["أبي كتاب عن الصيدلة"], prefs={"unsupported_requests": ["الصيدلة"]},
                     reply={"reply": "ما لقيت كتابًا عن الصيدلة هنا. تحب موضوعًا قريبًا؟", "show_book_ids": []})
ok(("topic", "الصيدلة") in REC, f"(b) negative: no card and «ما لقيت» → still logged ({REC})")
_r, _f, _g, _d = run(["أبي كتاب عن الصيدلة"], prefs={"unsupported_requests": ["الصيدلة"]},
                     reply={"reply": "ما لقيت كتابًا عن الصيدلة هنا، لكن عندنا «وشم أزرق» من نفس التصنيف.", "show_book_ids": [I[3]]})
ok(("topic", "الصيدلة") in REC, f"(b) negative: a card shown but «ما لقيت كتابًا عن الصيدلة» said → still logged ({REC})")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
