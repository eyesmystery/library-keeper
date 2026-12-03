"""Relations between books (card v2 §12.5, approved 2026-09-28).

Computed, never researched: they come only from bibliographic facts (author, series) and from
card values, and every relation stores the reason it was made. Visitors are only offered
targets that are in stock and suitable (checked where they are used, see app.py).

Types: same_author, series_prev, series_next, similar, lighter_alternative,
shorter_alternative, easier_alternative. Rebuilt in full by rebuild() (cheap: only books with
known authors/series or a researched card take part).
"""
import json
import re
from datetime import datetime, timezone

import book_sets
from models import get_connection

LENGTH = ["very_short", "short", "medium", "long", "very_long"]
WEIGHT = ["light", "medium", "heavy", "intense"]
LANG = ["very_easy", "easy", "medium", "advanced"]
LENGTH_AR = {"very_short": "قصير جدًا", "short": "قصير", "medium": "متوسط الطول", "long": "طويل", "very_long": "طويل جدًا"}
WEIGHT_AR = {"light": "خفيف", "medium": "متوسط", "heavy": "ثقيل", "intense": "شديد"}
LANG_AR = {"very_easy": "سهلة جدًا", "easy": "سهلة", "medium": "متوسطة", "advanced": "متقدمة"}
MOOD_AR = {"comforting": "مريحة", "warm": "دافئة", "funny": "مرحة", "suspenseful": "مشوقة", "mysterious": "غامضة",
           "inspiring": "ملهمة", "contemplative": "تأملية", "romantic": "رومانسية", "tense": "متوترة",
           "dark": "قاتمة", "sad": "حزينة", "uplifting": "مبهجة"}
TYPES_AR = {"same_author": "للمؤلف نفسه", "series_prev": "الجزء السابق", "series_next": "الجزء التالي",
            "similar": "مشابه", "lighter_alternative": "بديل أخف", "shorter_alternative": "بديل أقصر",
            "easier_alternative": "بديل بلغة أسهل", "same_topic": "موضوع قريب"}
PER_TYPE = {"same_author": 5, "similar": 4, "lighter_alternative": 2, "shorter_alternative": 2, "easier_alternative": 2,
            "same_topic": 3}
CARD_STATUSES = ("enriched", "needs_review", "approved")


def _norm(text):
    t = re.sub(r"[ً-ْـ]", "", str(text or "")).strip().lower()
    t = re.sub("[إأآٱ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", t)).strip()


def _jl(v):
    try:
        x = json.loads(v or "[]")
        return x if isinstance(x, list) else []
    except ValueError:
        return []


def _order(scale, v):
    return scale.index(v) if v in scale else None


def _shared_text(themes, moods):
    parts = []
    if themes:
        parts.append("يتقاطعان في: " + "، ".join(themes[:3]))
    if moods:
        parts.append("أجواء " + "، ".join(MOOD_AR.get(m, m) for m in moods[:2]))
    return "؛ ".join(parts)


def compute(books, profiles):
    """-> list of (source_id, target_id, type, reason_ar, confidence)."""
    out = []
    # same author
    by_author = {}
    for b in books:
        a = _norm(b.get("author"))
        if a and a not in ("غير معروف", "unknown"):
            by_author.setdefault(a, []).append(b)
    for group in by_author.values():
        for s in group:
            for t in group:
                if s["book_id"] != t["book_id"] and _norm(s["title"]) != _norm(t["title"]):
                    out.append((s["book_id"], t["book_id"], "same_author", f"من كتب {t['author']} أيضًا", 0.9))
    # series
    by_series = {}
    for b in books:
        if b.get("series_name") and isinstance(b.get("series_position"), int):
            by_series.setdefault(_norm(b["series_name"]), []).append(b)
    for group in by_series.values():
        for s in group:
            for t in group:
                if t["series_position"] == s["series_position"] - 1:
                    out.append((s["book_id"], t["book_id"], "series_prev", f"الجزء {t['series_position']} من {t['series_name']}", 0.9))
                if t["series_position"] == s["series_position"] + 1:
                    out.append((s["book_id"], t["book_id"], "series_next", f"الجزء {t['series_position']} من {t['series_name']}", 0.9))
    # card-based: only researched cards, same format
    # QADFIX47 (Ibrahim 2026-11-22: «ابغى رواية من نفس الشعور لرواية 1984» never brought «عالم جديد شجاع», three editions in stock): (1) the
    # themes were compared as written — «الديستوبيا» (4717) never met «ديستوبيا» (5310 «1984», 3641, 4098): they are compared without «ال»
    # (the reason still shows the target's own words); (2) two of its editions (2430, 1694) and two of «1984» (2899, 2983) have a card with
    # no themes and no moods: such a card is read with the themes and moods of another edition of the same work (same author, the same
    # title or one that begins with it)
    _ed47 = {}
    for b in books:
        p = profiles.get(b["book_id"])
        if p and p.get("overall_status") in CARD_STATUSES and (_jl(p.get("themes")) or _jl(p.get("moods"))):
            _ed47.setdefault(_norm(b.get("author")), []).append((_norm(b.get("title")), p))
    own47 = set()

    def _work_card47(b, p):
        if _jl(p.get("themes")) or _jl(p.get("moods")):
            own47.add(b["book_id"])
            return set(_jl(p.get("themes"))), set(_jl(p.get("moods")))
        t = _norm(b.get("title"))
        for k, q in _ed47.get(_norm(b.get("author")), []):
            if k and t and (k == t or t.startswith(k + " ") or k.startswith(t + " ")):
                return set(_jl(q.get("themes"))), set(_jl(q.get("moods")))
        return set(), set()
    carded = []
    for b in books:
        p = profiles.get(b["book_id"])
        if p and p.get("overall_status") in CARD_STATUSES and p.get("format") \
                and p.get("series_dependency") != "requires_previous":  # a later volume is never an alternative
            _th47, _mo47 = _work_card47(b, p)
            carded.append((b, p, _th47, _mo47))
    by_format = {}
    for item in carded:
        by_format.setdefault(item[1]["format"], []).append(item)
    for group in by_format.values():
        for sb, sp, sth, smo in group:
            for tb, tp, tth, tmo in group:
                if sb["book_id"] == tb["book_id"] or _norm(sb["title"]) == _norm(tb["title"]):
                    continue
                if (sb.get("language") or "ar") != (tb.get("language") or "ar"):
                    continue  # a visitor reading this edition is offered books in the same language
                _stk = {_theme_key47(x) for x in sth}
                th, mo = sorted(x for x in tth if _theme_key47(x) in _stk), sorted(smo & tmo)
                score = 2 * len(th) + len(mo) + int(bool(sp.get("pace")) and sp.get("pace") == tp.get("pace")) \
                    + int(bool(sp.get("emotional_weight")) and sp.get("emotional_weight") == tp.get("emotional_weight"))
                if score >= 3 and (th or len(mo) >= 2):
                    out.append((sb["book_id"], tb["book_id"], "similar", _shared_text(th, mo) or "قريب منه في الأجواء", round(min(0.6 + 0.05 * score, 0.85), 2)))
                if not (th or len(mo) >= 2):
                    continue  # an alternative must share a theme or at least two moods
                link = _shared_text(th, mo)
                sw, tw = _order(WEIGHT, sp.get("emotional_weight")), _order(WEIGHT, tp.get("emotional_weight"))
                if sw is not None and tw is not None and tw < sw:
                    out.append((sb["book_id"], tb["book_id"], "lighter_alternative", f"أخف عاطفيًا ({WEIGHT_AR[tp['emotional_weight']]} بدل {WEIGHT_AR[sp['emotional_weight']]})؛ {link}", 0.7))
                sl, tl = _order(LENGTH, sp.get("perceived_length")), _order(LENGTH, tp.get("perceived_length"))
                if book_sets.is_set(sb) or book_sets.is_set(tb):
                    sl = tl = None   # SETS (2026-11-13): a record of several books is no shorter or longer alternative
                if sl is not None and tl is not None and tl < sl:
                    out.append((sb["book_id"], tb["book_id"], "shorter_alternative", f"أقصر ({LENGTH_AR[tp['perceived_length']]} بدل {LENGTH_AR[sp['perceived_length']]})؛ {link}", 0.7))
                sd, td = _order(LANG, sp.get("language_difficulty")), _order(LANG, tp.get("language_difficulty"))
                if sd is not None and td is not None and td < sd:
                    out.append((sb["book_id"], tb["book_id"], "easier_alternative", f"لغته {LANG_AR[tp['language_difficulty']]} بدل {LANG_AR[sp['language_difficulty']]}؛ {link}", 0.7))
    out += _same_topic(books, profiles, {(r[0], r[1]) for r in out if r[2] == "similar"})
    # keep the strongest few per (source, type)
    # ties by target: the same relations kept in every run, whatever the string hashing (AUDFIX 2026-10-15)
    # QADFIX47: equal strength goes to the work written closest in time to the source's (1984 / 1949: «عالم جديد شجاع» 1932 before
    # «حكاية الجارية» 1985), an edition with its own card before one read with another edition's, and one edition of a work per source
    by_id = {b["book_id"]: b for b in books}

    def _yr(i):
        y = (by_id.get(i) or {}).get("original_year")
        return y if isinstance(y, int) else None

    def _yd(r):
        a, b_ = _yr(r[0]), _yr(r[1])
        return abs(a - b_) if (a is not None and b_ is not None) else 9999

    def _work(i):
        b = by_id.get(i) or {}
        return (_norm(b.get("author")), _yr(i) or _norm(b.get("title")))
    out.sort(key=lambda r: (r[0], r[2], -r[4], r[2] in ("same_author", "series_prev", "series_next") or r[1] not in own47,
                            0 if r[2] in ("same_author", "series_prev", "series_next") else _yd(r), r[1]))
    kept, count, works = [], {}, set()
    for r in out:
        k = (r[0], r[2])
        if r[2] not in ("same_author", "series_prev", "series_next"):
            wk = (r[0], r[2], _work(r[1]))
            if wk in works:
                continue
            works.add(wk)
        if count.get(k, 0) < PER_TYPE.get(r[2], 3):
            kept.append(r)
            count[k] = count.get(k, 0) + 1
    return kept


def _theme_key47(theme):
    """QADFIX47: a theme compared without «ال» on its words («الديستوبيا» = «ديستوبيا»)."""
    return " ".join(w[2:] if w.startswith("ال") and len(w) > 4 else w for w in _norm(theme).split())


TOPIC_COMMON_SHARE = 0.015  # a keyword on more than this share of the keyworded books says nothing («رواية»، «مصر»)


def _same_topic(books, profiles, already):
    """Books of the same genre and language that share at least two specific keywords of the library
    sheet (SHELF 2026-10-11, Ibrahim «اعتمد الكلمات المفتاحية للبحث والربط»). A later volume that
    needs the earlier ones is never offered; a pair already linked as «similar» is not repeated."""
    words = {}
    for b in books:
        if (profiles.get(b["book_id"]) or {}).get("series_dependency") == "requires_previous":
            continue
        ks = {_norm(k) for k in _jl(b.get("keywords")) if _norm(k)}
        if ks:
            words[b["book_id"]] = (b, ks)
    if not words:
        return []
    df = {}
    for _b, ks in words.values():
        for k in ks:
            df[k] = df.get(k, 0) + 1
    limit = max(3, int(TOPIC_COMMON_SHARE * len(words)))
    posting = {}
    for bid, (_b, ks) in words.items():
        for k in ks:
            if df[k] <= limit:
                posting.setdefault(k, []).append(bid)
    shared = {}
    for k, ids in posting.items():
        for s in ids:
            for t in ids:
                if s != t:
                    shared.setdefault((s, t), []).append(k)
    label = {}
    for b, _ks in words.values():
        for k in _jl(b.get("keywords")):
            label.setdefault(_norm(k), k)
    out = []
    for (s, t), ks in shared.items():
        if len(ks) < 2 or (s, t) in already:
            continue
        sb, tb = words[s][0], words[t][0]
        if _norm(sb["title"]) == _norm(tb["title"]) or (sb.get("language") or "ar") != (tb.get("language") or "ar"):
            continue
        if not sb.get("genre") or sb.get("genre") != tb.get("genre"):
            continue
        ks = sorted(ks, key=lambda k: (df[k], k))  # ties by the word itself: the same reason in every run (AUDFIX)
        out.append((s, t, "same_topic", "يتقاطعان في: " + "، ".join(label[k] for k in ks[:3]),
                    round(min(0.5 + 0.05 * len(ks), 0.65), 2)))
    return out


def rebuild():
    conn = get_connection()
    try:
        books = [dict(r) for r in conn.execute("SELECT * FROM books")]
        profiles = {r["book_id"]: dict(r) for r in conn.execute("SELECT * FROM book_profiles")}
        rows = compute(books, profiles)
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        conn.execute("BEGIN")
        conn.execute("DELETE FROM book_relations WHERE source = 'computed'")
        conn.executemany("""INSERT INTO book_relations (source_book_id, target_book_id, relation_type, reason_ar,
                            confidence, source, created_at) VALUES (?, ?, ?, ?, ?, 'computed', ?)""",
                         [(*r, now) for r in rows])
        conn.commit()
        return len(rows)
    finally:
        conn.close()


def for_books(book_ids):
    """-> {source_id: [relation rows with target_title]} for several books at once."""
    ids = [int(i) for i in book_ids]
    if not ids:
        return {}
    conn = get_connection()
    try:
        try:
            rows = conn.execute(
                f"""SELECT r.*, b.title AS target_title FROM book_relations r JOIN books b ON b.book_id = r.target_book_id
                    WHERE r.source_book_id IN ({','.join('?' * len(ids))}) ORDER BY r.confidence DESC""", ids).fetchall()
        except Exception:  # table missing on a database that was never migrated
            return {}
        sets = book_sets.set_ids(conn)
        out = {}
        for r in rows:
            if r["relation_type"] == "shorter_alternative" and (r["source_book_id"] in sets or r["target_book_id"] in sets):
                continue   # SETS: a relation stored before the record was known as a set
            out.setdefault(r["source_book_id"], []).append(dict(r))
        return out
    finally:
        conn.close()


def for_book(book_id, conn=None):
    own = conn is None
    conn = conn or get_connection()
    try:
        sets = book_sets.set_ids(conn)
        return [dict(r) for r in conn.execute(
            """SELECT r.*, b.title AS target_title FROM book_relations r JOIN books b ON b.book_id = r.target_book_id
               WHERE r.source_book_id = ? ORDER BY r.relation_type, r.confidence DESC""", (book_id,))
                if not (r["relation_type"] == "shorter_alternative" and (book_id in sets or r["target_book_id"] in sets))]
    finally:
        if own:
            conn.close()
