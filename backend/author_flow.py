"""Author clarification and catalog-only selection, independent of response generation."""
import re
import unicodedata


def key(text):
    text = unicodedata.normalize('NFKD', str(text or '')).casefold()
    text = ''.join(c for c in text if not unicodedata.combining(c))
    return ' '.join(re.findall(r'\w+', text.translate(str.maketrans('أإآى', 'اااي'))))


def list_name_from_message(message):
    """Return an explicitly requested author-name listing, if this is one.

    This is deliberately deterministic: a request such as «مين مؤلفين عندكم
    اسمهم أسامة؟» should not depend on an LLM deciding whether it is still a
    book recommendation request.
    """
    text = str(message or '').strip()
    patterns = (
        r'(?:مين|من|وش|ايش)\s+(?:هم\s+)?(?:المؤلفين|المؤلفون|مؤلفين|الكتّاب|الكتاب).*?(?:اسمهم|اسمه|باسم)\s+(.+)',
        r'(?:اعرض|ورني|ورّني|أبغى|ابغى)\s+(?:لي\s+)?(?:المؤلفين|المؤلفون|مؤلفين|الكتّاب|الكتاب).*?(?:اسمهم|اسمه|باسم)\s+(.+)',
        r'(?:which|who)\s+(?:authors?|writers?).*?(?:named|called)\s+(.+)',
        r'(?:show|list)\s+(?:me\s+)?(?:authors?|writers?).*?(?:named|called)\s+(.+)',
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            name = match.group(1).strip(" ؟?!.،,. ")
            if name:
                return name[:100]
    return ''


def list_reply(name, catalog, english=False):
    requested = set(key(name).split())
    if not requested:
        return ('What name should I search for?' if english else 'وش الاسم اللي تبغاني أبحث عنه؟')
    matches = sorted({author for author in catalog if requested <= set(key(author).split())}, key=key)
    if not matches:
        return (f'I couldn’t find an author named “{name}” in the current catalog. Try the full name?'
                if english else f'ما لقيت مؤلف باسم «{name}» في الكتالوج الحالي. جرّب الاسم الكامل؟')
    # QADFIX47 (QADFIX45 (c) = (ب)): in English, each name with its record's Latin name
    joined = ', '.join((latin_label47(m) if latin_label47(m) != '«' + m + '»' else m) for m in matches[:6]) if english else '، '.join(matches[:6])
    if english:
        label = 'author' if len(matches) == 1 else 'authors'
        return f'I found {label} named “{name}”: {joined}. Which one do you mean?'
    label = 'مؤلف واحد' if len(matches) == 1 else 'مؤلفين'
    return f'عندنا {label} باسم «{name}»: {joined}. أي واحد تقصد؟'


NO = {'لا', 'مو هو', 'no', 'لا ولا واحد', 'ولا واحد', 'مو منهم', 'none', 'neither'}
YES = {'نعم', 'ايه', 'اي', 'ايوه', 'صحيح', 'هو', 'yes', 'correct', 'نعم اقصده'}
_YES_FIRST = {'نعم', 'ايه', 'ايوه', 'ايوا', 'اكيد', 'صح', 'صحيح', 'بالضبط', 'هو', 'yes', 'yeah', 'yep', 'correct', 'exactly'}


def is_yes(reply):
    """«ايه، وش أسهل كتاب له؟» confirms too: a short message that begins with a yes word (QA 2026-10-08)."""
    words = key(reply).split()
    return key(reply) in YES or (bool(words) and words[0] in _YES_FIRST and len(words) <= 12)
ORDINALS = {'الاول': 0, 'اول': 0, 'الاولى': 0, 'first': 0, '1': 0, 'الثاني': 1, 'ثاني': 1, 'الثانيه': 1, 'second': 1, '2': 1,
            'الثالث': 2, 'ثالث': 2, 'third': 2, '3': 2, 'الرابع': 3, 'fourth': 3, '4': 3, 'الخامس': 4, 'fifth': 4, '5': 4}


def display(author):
    """Catalog author string without role notes: «آلان مور (رسوم …)» -> «آلان مور»."""
    text = re.sub(r'\s*\([^)]*\)', '', str(author or '')).strip()
    # an academic title is not part of the name: «د. عمرو عبد العزيز منير» = «عمرو عبد العزيز منير»
    text = re.sub(r'^(?:أ\.\s*د\.|د\.|الدكتور|الدكتورة|دكتور|Dr\.?|Prof\.?)\s*', '', text).strip()
    return text or str(author or '')


def latin_label47(option):
    """QADFIX47 (Ibrahim 2026-11-22 on QADFIX45 (c) = (ب)): an option of an English which-one question with its record's Latin name —
    "Alexandre Dumas («ألكسندر دوما»)"; the name as it is when the record holds no Latin name (never a made-up transliteration) or the
    option is already in Latin letters. The Arabic name stays between «» (the answer to the question is read from it)."""
    o = str(option or '')
    if re.search(r'[A-Za-z]', o):
        return '«' + o + '»'
    try:
        import authors as _ar
        rec = _ar.lookup(o, spelling=False)
    except Exception:  # noqa: BLE001
        rec = None
    la = str((rec or {}).get('name_latin') or '').strip()
    return f'{la} («{o}»)' if la and re.search(r'[A-Za-z]', la) else '«' + o + '»'


def _record_keys47(option):
    """The keys of every name of the option's record (Latin name, aliases) — the visitor may answer in any of them."""
    try:
        import authors as _ar
        rec = _ar.lookup(option, spelling=False)
        return {key(n) for n in _ar.names_of(rec) if n and key(n)} if rec else set()
    except Exception:  # noqa: BLE001
        return set()


def choice_question(options, english=False):
    q = [latin_label47(o) if english else '«' + o + '»' for o in options]
    if english:
        return f'Do you mean {q[0]} or {q[1]}?' if len(q) == 2 else f'Which one do you mean: {", ".join(q[:-1])} or {q[-1]}?'
    return f'تقصد {q[0]} ولا {q[1]}؟' if len(q) == 2 else f'تقصد مين: {"، ".join(q[:-1])} ولا {q[-1]}؟'


def _picked(reply, options):
    """Which offered author the visitor chose: by ordinal, full name, or a word only that name has."""
    r = key(reply)
    words = set(r.split())
    for w, idx in ORDINALS.items():
        if (r == w or w in words and len(words) <= 3) and idx < len(options):
            return options[idx]
    for o in options:
        if key(o) == r or key(o) in r:
            return o
    # QADFIX47: "Alexandre Dumas fils" to "Alexandre Dumas («ألكسندر دوما») or Alexandre Dumas fils («ألكسندر دوما الابن»)?" — the
    # record's other names (the Latin one shown) count; the longest name found wins («Dumas fils» over «Dumas»)
    _hit47 = []
    for o in options:
        ln = max((len(n) for n in _record_keys47(o) if n and (' ' + n + ' ') in (' ' + r + ' ')), default=0)
        if ln:
            _hit47.append((ln, o))
    _hit47.sort(reverse=True)
    if _hit47 and (len(_hit47) == 1 or _hit47[0][0] > _hit47[1][0]):
        return _hit47[0][1]
    common = set.intersection(*(set(key(o).split()) for o in options)) if options else set()
    hits = [o for o in options if words & (set(key(o).split()) - common)]
    if len(hits) == 1:
        return hits[0]
    return _picked_by_record(r, options)


_KNOWN = re.compile(r'(?:^| )(?:ال)?(?:معروف|مشهور|مشهوره|معروفه|الكبير|famous|well known|known)(?: |$)')
_PICK_STOP = {key(w) for w in 'الكاتب الكاتبه كاتب المؤلف مؤلف اللي الي ابي ابغى ابغي شي شيء له لها عن في من و او مو مش '
              'هو هي اقصد قصدي يعني ايه ايوه نعم لا كتاب كتب the writer author i mean'.split()}


def _picked_by_record(reply, options):
    """«الكاتب المصري، ابي شي له عن الإيمان والعلم» after «تقصد مصطفى محمود ولا مصطفى محمود عواض؟»: the one
    whose record fits what the visitor said — its country, what it is known for — or, for «المعروف», the one
    with clearly more of our books (QAD 2026-10-13, case 27: the same question came back twice)."""
    # QADFIX35 (QAD 2026-11-12 case 20.1, minor): «وش عندكم للروائي الكولومبي ماركس؟ صاحب العزلة» → «تقصد مين: ماركيز، كارل ماركس ولا كارل
    # مارسي؟» — «الروائي / صاحب …» introduce the clue too (his country, his known work)
    if not re.search(r'(?:^| )(?:ال)?(?:كاتب|كاتبه|مؤلف|مؤلفه|اديب|شاعر|شاعره|دكتور|روائي|روائيه|فيلسوف|مفكر)(?: |$)|(?:^| )صاحب(?:ه)? '
                     r'|اقصد|قصدي|writer|author|mean|novelist|poet', reply) \
            and not _KNOWN.search(reply):
        return None   # a new request after the question («رواية رعب») is not an answer to it
    try:
        import authors
        recs = [(o, authors.lookup(o)) for o in options]
    except Exception:
        return None
    if not all(r for _, r in recs):
        return None
    words = {w for w in reply.split() if w not in _PICK_STOP and len(w) >= 3}
    stems = {w[2:] if w.startswith('ال') and len(w) > 4 else w for w in words}
    def _fits(rec):
        text = key(' '.join([rec.get('origin') or ''] + [str(x) for x in (rec.get('known_for') or [])]
                            + [str(x) for x in (rec.get('themes') or [])] + [rec.get('style_note_ar') or '']))
        tw = set(text.split()) | {w[2:] if w.startswith('ال') and len(w) > 4 else w for w in text.split()}
        return sum(1 for w in stems if w in tw or any(w in t or t in w for t in tw if len(t) >= 4 and len(w) >= 4))
    scores = [(_fits(r), o) for o, r in recs]
    best = max(s for s, _ in scores)
    if best > 0 and sum(1 for s, _ in scores if s == best) == 1:
        return next(o for s, o in scores if s == best)
    if _KNOWN.search(reply) or {'الكاتب', 'كاتب'} & set(reply.split()):
        counts = sorted(((len(authors.book_ids(r['author_id'])), o) for o, r in recs), reverse=True)
        if len(counts) >= 2 and counts[0][0] >= 3 and counts[0][0] >= 2 * max(1, counts[1][0]):
            return counts[0][1]
    return None


def _choice_made(conversation):
    """The latest author choice the visitor answered in this conversation -> name or None."""
    chosen = None
    for i, c in enumerate(conversation[:-1]):
        if c['role'] != 'assistant' or not re.match(r'^(تقصد|Do you mean|Which one do you mean)', c['content']):
            continue
        options = re.findall(r'«([^»]+)»', c['content'])
        if len(options) < 2 or conversation[i + 1]['role'] != 'user':
            continue
        chosen = _picked(conversation[i + 1]['content'], options) or chosen
    return chosen


def _variant(a, b):
    """Same name, spelling differs only (بارغاس/فارغاس); an extra or different name is another person."""
    import authors  # spelling rules shared with the admin duplicate suggestions
    wa, wb = authors.key(a).split(), authors.key(b).split()
    return len(wa) == len(wb) >= 2 and wa != wb and all(authors._same_word(x, y) for x, y in zip(wa, wb))


# ---------------------------------------------------------------------------
# «تقصد …؟» for a name we do not have (Ibrahim, 2026-10-02). Rules he approved:
# 1. only when the written name is found nowhere (no catalog author, no stored author record);
# 2. the shared part must be the distinctive one: the family name (last word) of the written
#    name, equal (never merely similar) to a non-first word or a stored alias of a catalog author;
#    common names and particles never count;
# 3. the visitor is asked and nothing is shown until they confirm; the name is never replaced silently;
# 4. one to five suggestions, authors with available books first; more than five people with that
#    family name -> the visitor is asked for the full name once instead of a long list;
# 5. no close candidate -> the usual «we don't have this author» answer.
# ---------------------------------------------------------------------------
_COMMON_NAMES = {key(w) for w in (
    "محمد أحمد محمود مصطفى علي عمر عثمان حسن حسين إبراهيم يوسف خالد سعد سعيد صالح ناصر فهد سلمان سليمان "
    "عبد الله عبدالله عبدالرحمن عبدالعزيز الرحمن العزيز الدين بن ابن بنت أبو ابو أم ام آل ال ولد "
    "الأول الثاني الثالث الابن الأب الصغير الكبير "
    "de la le van von der dos da di del al el bin ibn the jr sr ii iii").split()}
NEAR_MAX_AUTHORS = 5   # more catalog people than this with the same family name: ask for the full name instead of listing
NEAR_RE = re.compile(r'^(?:ما عندنا (?:مؤلف باسم |كتب لـ ?)(?P<ar>[^«»]+?)(?: الآن)?، |We don’t have (?:an author named |books by )(?P<en>[^«»]+?)(?: right now)?\. )'
                     r'(?:تقصد|Do you mean|Which one do you mean)')


TOO_MANY = ['*']  # marker: the family name is carried by too many catalog people to list


def _lev(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def _family_spelling(written, names):
    """QADFIX17: the one word the visitor wrote is the family name of one of these names, as spelled there or in another
    common spelling («تشيكوف» / «تشيخوف»; "Gibran" in "Kahlil Gibran")."""
    w = _bare(key(written))
    for n in names:
        parts = key(n).split()
        if not parts:
            continue
        last = _bare(parts[-1])
        if w == last or (len(w) >= 4 and len(last) >= 4 and _lev(w, last) <= 1 + (len(last) >= 6)):
            return True
    return False


def _family_word42(written, names):
    """QADFIX42: the one word written (six letters or more) is the family name of one of these names by authors._same_word."""
    w = _bare(key(written))
    if len(w) < 6 or ' ' in w:
        return False
    try:
        import authors as _ar
    except Exception:
        return False
    for n in names:
        parts = key(n).split()
        if parts and len(_bare(parts[-1])) >= 6 and _ar._same_word(w, _bare(parts[-1])):
            return True
    return False


def same_name_spelling(written, full):
    """CHATFIX30: «روي ياكوبسون» / «روي ياكوبسن» — two or more name words, the same count, each pair the same word spelt
    differently (authors._same_word), and not the very same spelling."""
    if not written or not full:
        return False
    try:
        import authors as _ar
        wa, wb = _ar.key(written).split(), _ar.key(full).split()
        if bool(re.search(r'[A-Za-z]', written)) != bool(re.search(r'[A-Za-z]', full)):
            # «روي ياكوبسون» / "Roy Jacobsen" (the replay after the fix): the model wrote the same name in Latin letters
            return len(wa) == len(wb) >= 2
        return (len(wa) == len(wb) >= 2 and wa != wb and all(_ar._same_word(_bare(x), _bare(y)) for x, y in zip(wa, wb)))
    except Exception:
        return False


def _bare(word):
    """«العقاد» and «عقاد» are the same family name."""
    return word[2:] if word.startswith('ال') and len(word) > 4 else word


def near_authors(written, by_display, books):
    """Catalog authors (display names) the visitor may mean by a name we do not have -> up to 5,
    or TOO_MANY when more people than that carry the family name."""
    words = key(written).split()
    if len(words) == 1 and len(words[0]) >= 4 and words[0] not in _COMMON_NAMES and not words[0].isdigit():
        # «ابي كتب زافوون»: one misspelt family name (a letter written twice) whose spelling variant is the
        # family name of a catalog author -> «تقصد «كارلوس زافون»؟» (QAD 2026-10-14, case 13)
        try:
            import authors as _ar
            w = _bare(_ar.key(words[0]))
            # INBOX1112 (inbox 2026-11-11 §3, item 24 «علي عزت بيغوفيتش»): «بيجوفيتش» → «ما عندنا مؤلف باسم بيجوفيتش، تقصد «دافيد
            # ب»؟» — a catalog family name of one letter (David B., co-author of 5265) is an initial, and _same_word lets an initial
            # stand for any word with its first letter; it is never the one name the visitor wrote misspelt
            one = {d for d in by_display if len(key(d).split()) >= 2 and len(_bare(_ar.key(d).split()[-1])) > 1
                   and (_bare(key(d).split()[-1]) == w or _ar._same_word(w, _bare(_ar.key(d).split()[-1])))}
        except Exception:
            one = set()
        if 1 <= len(one) <= NEAR_MAX_AUTHORS:
            return sorted(one, key=key)
        return []
    if len(words) < 2:
        return []
    family = words[-1]
    if len(family) < 3 or family in _COMMON_NAMES or family.isdigit():
        return []
    # the candidate must carry it as its own family name (last word), not as a middle name
    hits = {d for d in by_display if len(key(d).split()) >= 2 and _bare(key(d).split()[-1]) == _bare(family)}
    # a misspelt family name («أسامة الشازلي» for «أسامة عبد الرءوف الشاذلي»: ز/ذ, a long or short vowel)
    # counts only with the same first name too (Ibrahim, 2026-10-09: «يتعرف عالاخطاء الاملائية ويسأله»)
    try:
        import authors as _ar
        fam, first = _ar.key(words[-1]), _ar.key(words[0])
        for d in by_display:
            dw = _ar.key(d).split()
            if (len(dw) >= 2 and d not in hits and _ar._same_word(_bare(fam), _bare(dw[-1]))
                    and _ar._same_word(first, dw[0])):
                hits.add(d)
    except Exception:
        pass
    try:  # a stored alias that is exactly this family name («العقاد» -> عباس محمود العقاد)
        import authors as author_records
        rec = author_records.lookup(words[-1]) or author_records.lookup(written.split()[-1])
        if rec:
            stored = {key(n) for n in author_records.names_of(rec)}
            hits |= {d for d in by_display if key(d) in stored}
    except Exception:
        author_records = None
    if not hits:
        return []
    available = {}
    for b in books:
        if b.get('active', 1) and (b.get('quantity') or 0) > 0:
            d = display(b.get('author', ''))
            available[d] = available.get(d, 0) + 1
    # one person catalogued under two spellings (فرانز/فرانتس كافكا, Arabic/Latin) is offered once:
    # the stored canonical name when the catalog shows it, else the spelling with more available books
    people = {}
    for d in sorted(hits, key=lambda d: (-available.get(d, 0), key(d))):
        try:
            rec = author_records.lookup(d) if author_records else None
        except Exception:
            rec = None
        pid = ('rec', rec['author_id']) if rec else ('name', key(d))
        if pid not in people or (rec and key(d) == key(rec['name_ar'])):
            people[pid] = d
    if len(people) > NEAR_MAX_AUTHORS:
        return TOO_MANY
    return sorted(people.values(), key=lambda d: (-available.get(d, 0), key(d)))[:NEAR_MAX_AUTHORS]


def near_question(written, options, english=False):
    # QADFIX5 #12 (QAD 2026-10-17, case 42.1): a full name («يوسف زيدان») is a real writer we have no book of —
    # «ما عندنا كتب لـيوسف زيدان الآن»، not «ما عندنا مؤلف باسم …» (Ibrahim 2026-10-12: a known author is said to be known)
    full = len(str(written).split()) >= 2
    if english:
        lead = f'We don’t have books by {written} right now. ' if full else f'We don’t have an author named {written}. '
    else:
        lead = f'ما عندنا كتب لـ{written} الآن، ' if full else f'ما عندنا مؤلف باسم {written}، '
    if len(options) == 1:
        return lead + (f'Do you mean {latin_label47(options[0])}?' if english else f'تقصد «{options[0]}»؟')
    return lead + choice_question(options, english)


def _respelt_by_visitor(written, conversation):
    """The visitor wrote this full name (first + family) again after an earlier message of his named the same first name
    with a family name spelt close to it («يوسف زيدن» then «يوسف زيدان»)."""
    words = key(written).split()
    if len(words) < 2:
        return False
    try:
        import authors as _ar
        same = _ar._same_word
    except Exception:
        def same(a, b): return a == b
    first, fam = words[0], _bare(words[-1])
    for c in conversation[:-1]:
        if c.get('role') != 'user':
            continue
        ws = key(c.get('content') or '').split()
        for i, w in enumerate(ws[:-1]):
            if w == first and (same(fam, _bare(ws[i + 1])) or _bare(ws[i + 1]) == fam):
                return True
    return False


def _near_answer(conversation):
    """The visitor's answer to the latest «ما عندنا مؤلف باسم …، تقصد …؟» -> (asked name, chosen or None, declined)."""
    asked, chosen, declined = None, None, False
    for i, c in enumerate(conversation[:-1]):
        m = NEAR_RE.match(c['content']) if c['role'] == 'assistant' else None
        if not m or conversation[i + 1]['role'] != 'user':
            continue
        options = re.findall(r'«([^»]+)»', c['content'])
        reply = key(conversation[i + 1]['content'])
        asked, chosen, declined = (m.group('ar') or m.group('en')), None, False
        if reply in NO:
            declined = True
        elif len(options) == 1 and (is_yes(reply) or key(options[0]) in reply
                                    or any(n and (' ' + n + ' ') in (' ' + reply + ' ') for n in _record_keys47(options[0])) or
                                    (set(reply.split()) - _COMMON_NAMES) & (set(key(options[0]).split()) - _COMMON_NAMES)):
            chosen = options[0]
        elif len(options) > 1:
            chosen = _picked(conversation[i + 1]['content'], options)
    return asked, chosen, declined



def _people(author_text):
    """«أ، ب و ج» -> the single names; one name stays as it is."""
    try:
        import authors as author_records
        names = [display(n) for n in author_records._split_names(author_text)]
    except Exception:
        names = []
    return [n for n in names if n] or [author_text]


def _canonical_names():
    """-> function: a catalog spelling -> the stored canonical name of that person (else unchanged)."""
    try:
        import authors as author_records
        conn = author_records.get_connection()
        try:
            index = author_records._index(conn)
            name = {r[0]: r[1] for r in conn.execute("SELECT author_id, name_ar FROM authors")}
        finally:
            conn.close()
        return lambda d: name.get(index.get(author_records.key(d))) or d
    except Exception:  # no authors table (old database)
        return lambda d: d


# QADFIX42 (QAD 2026-11-17 case 6.1): «كامو و سارتر» with a free-standing «و» joins two names too
_JOINERS = re.compile(r'\s*(?:،|,|&|;)\s*|\s+(?:او|أو|ولا|و|or|and)\s+', re.IGNORECASE)


# QADFIX45 (QAD 2026-11-20 case 1.1, minor): "Anything by Dumas?" → the father's two books only, while «ألكسندر دوما الابن» (Alexandre
# Dumas fils, two in stock) is a record too: a generation word after the family name («fils», «père», "Jr.", "Sr.", «II») is not it
_GEN45 = {"fils", "pere", "père", "jr", "sr", "junior", "senior", "ii", "iii", "iv", "elder", "younger"}


def _latin_family45(latin):
    """«Alexandre Dumas fils» -> «dumas»; «Franz Kafka» -> «kafka»; '' when none."""
    ws = [x.replace('-', '') for x in key(latin).split()]
    while len(ws) > 1 and ws[-1] in _GEN45:
        ws = ws[:-1]
    return ws[-1] if ws else ''


def latin_family42(name, author_records):
    """QADFIX42 (QAD 2026-11-17 case 6.1, grave): "Something by Camus or Sartre" — one Latin word that is the family name (the
    last word of the Latin name) of exactly one author record -> that record, else None («Camus» -> «ألبير كامو»)."""
    w = key(name)
    if not w or ' ' in w or not re.fullmatch(r'[a-z\-]{3,}', w):
        return None
    try:
        conn = author_records.get_connection()
        try:
            rows = conn.execute("SELECT author_id, name_latin FROM authors WHERE name_latin IS NOT NULL AND name_latin != ''").fetchall()
        finally:
            conn.close()
    except Exception:
        return None
    hits = {r[0] for r in rows if _latin_family45(r[1]) == w.replace('-', '')}
    if len(hits) != 1:
        # QADFIX44 (QAD 2026-11-19 case 1.1, grave): "Kafka or Hesse" → "We have no Kafka books" while 12 of Franz Kafka's are in stock:
        # «Kafka» ends two records (Franz Kafka, Cynthia Kafka). Of several records with this family name, the one whose books in stock
        # are clearly the most (the only one with books in stock, or three or more and three times the next) is the person meant;
        # comparable ones stay unresolved
        ranked = latin_family_all44(name, author_records)
        if len(ranked) >= 2 and ranked[0][1] >= 1 and (ranked[1][1] == 0 or (ranked[0][1] >= 3 and ranked[0][1] >= 3 * ranked[1][1])):
            return ranked[0][0]
        return None
    return author_records.lookup(key(next(r[1] for r in rows if r[0] in hits)))


def latin_family_all44(name, author_records):
    """QADFIX44 (case 1.1): every author record whose Latin name ends in this one Latin word, with its books in stock, the most first:
    [(record, in-stock count)]; [] for a word of two words or more or not in Latin letters."""
    w = key(name)
    if not w or ' ' in w or not re.fullmatch(r'[a-z\-]{3,}', w):
        return []
    try:
        conn = author_records.get_connection()
        try:
            rows = conn.execute("SELECT author_id, name_latin FROM authors WHERE name_latin IS NOT NULL AND name_latin != ''").fetchall()
            ids = [r[0] for r in rows if _latin_family45(r[1]) == w.replace('-', '')]
            if not ids:
                return []
            stock = dict(conn.execute(
                f"SELECT ba.author_id, COUNT(DISTINCT b.book_id) FROM book_authors ba JOIN books b ON b.book_id = ba.book_id"
                f" WHERE ba.role = 'author' AND b.active = 1 AND b.quantity > 0 AND ba.author_id IN ({','.join('?' * len(ids))})"
                f" GROUP BY ba.author_id", ids).fetchall())
        finally:
            conn.close()
    except Exception:
        return []
    out = []
    for r in rows:
        if r[0] in ids:
            rec = author_records.lookup(key(r[1]))
            if rec and rec.get('author_id') == r[0]:
                out.append((rec, stock.get(r[0], 0)))
    return sorted(out, key=lambda x: -x[1])


def _catalog_for(name, by_display, author_records):
    """Catalog author strings of one person named by the visitor («لغازي القصيبي» too), or empty."""
    for n in (name, name[1:] if name.startswith('ل') and len(name.split()[0]) > 3 else None):
        if not n:
            continue
        rec = author_records.lookup(n) or latin_family42(n, author_records)
        if rec:
            stored = {key(x) for x in author_records.names_of(rec)}
            return {a for d, strings in by_display.items() if key(d) in stored for a in strings}
        # QADFIX44 (case 1.1): a Latin family name of several records with comparable books in stock («Brontë»: Charlotte, Emily) is
        # each of them — never «we have none of his books»
        _all44 = [r for r, k in latin_family_all44(n, author_records) if k]
        if len(_all44) >= 2:
            stored = {key(x) for r in _all44 for x in author_records.names_of(r)}
            return {a for d, strings in by_display.items() if key(d) in stored for a in strings}
        words = set(key(n).split())
        if len(words) >= 2:
            hits = [d for d in by_display if words <= set(key(d).split())]
            if len(hits) == 1:
                return set(by_display[hits[0]])
    return set()


def _people_said(written, by_display, author_records):
    """«غازي القصيبي أو تركي الحمد» -> two names; «نجيب محفوظ وماركيز» -> two names when each half
    is a known person and the whole is not. One name -> [that name]."""
    def known(n):
        return bool(_catalog_for(n, by_display, author_records)) or bool(author_records.lookup(n))
    out = []
    for part in _JOINERS.split(str(written or '')):
        part = part.strip(' ؟?!.')
        if not part:
            continue
        words = part.split()
        split = None
        if not known(part):
            for i in range(1, len(words)):
                if words[i].startswith('و') and len(words[i]) > 3:
                    left, right = ' '.join(words[:i]), ' '.join([words[i][1:]] + words[i + 1:])
                    if known(left) and known(right):
                        split = [left, right]
                        break
        out += split or [part]
    return out


def _named_before(name, earlier, author_records):
    """Did the visitor himself write this (multi-word) name, allowing for spelling, in an earlier message?"""
    want = author_records.key(name).split()
    if len(want) < 2:
        return False
    for c in earlier:
        if c['role'] != 'user':
            continue
        said = author_records.key(c['content']).split()
        if all(any(author_records._same_word(w, x) for x in said) for w in want):
            return True
    return False


def _spoken_of(proposal, written, earlier, question):
    """The assistant itself named this author in full earlier in the conversation (not inside a
    «تقصد …؟» question), and the visitor now writes his family name."""
    want, said = key(proposal), key(written).split()
    if len(want.split()) < 2 or not said:
        return False
    last = said[-1][1:] if said[-1].startswith('ل') and said[-1][1:] == want.split()[-1] else said[-1]
    if last != want.split()[-1]:
        return False
    for c in earlier:
        text = c['content']
        if c['role'] != 'assistant' or text == question or NEAR_RE.match(text) or re.match(r'^(تقصد|Do you mean|Which one do you mean)', text):
            continue
        if ' ' + want + ' ' in ' ' + key(text) + ' ' or ' ل' + want + ' ' in ' ' + key(text) + ' ':
            return True
    return False


def resolve(request, conversation, books, english=False):
    """Return (reply or None, allowed author names or None, direct-works mode)."""
    mode = request.get('mode')
    last_message = conversation[-1]['content'] if conversation else ''
    explicit_list_name = list_name_from_message(last_message)
    if mode not in ('works', 'similar', 'both', 'list') and not explicit_list_name:
        return None, None, False
    written = str(request.get('name_as_written') or '').strip()[:100]
    full = str(request.get('full_name') or '').strip()[:100]
    # «طيب أي شي باسم معلوف عندكم؟» after «أمين معلوف»: the interpreter carries the full name on, but the visitor now
    # names only the family name (QADFIX4 re-run, case 19.2)
    _fam = re.search(r'(?:^| )(?:باسم|بأسم|اسمه|اسمها|اسم|عائله|لقب|لقبه|عيله)\s+(?:ال)?(\S{3,})', key(last_message))
    if _fam and full and len(key(written or full).split()) >= 2 and _bare(_fam.group(1)) in {_bare(x) for x in key(full).split()[1:]}:
        written = _fam.group(1)
    aliases = request.get('aliases') or []
    raw_names = [v for v in [written, full] + (aliases[:8] if isinstance(aliases, list) else []) if isinstance(v, str) and v.strip()]
    # Stored spellings of the same person (authors table, 2026-09-30): «زافون» or «فارغاس يوسا»
    # reach the canonical record, whose name is what the catalog shows.
    import authors as author_records
    # QADFIX45 (replay of QAD 2026-11-20 case 2.3): "Which of those two is shorter?" after two Zweig books → «Do you mean «جورج أورويل» or
    # «ستيفان زفايغ»?»: the interpreter put Orwell's names among Zweig's aliases. An alias that is the record of ANOTHER person than the
    # one named is no spelling of him
    try:
        _r45 = author_records.lookup(written) or (author_records.lookup(full) if full else None)
    except Exception:  # noqa: BLE001
        _r45 = None
    if _r45 and isinstance(aliases, list):
        def _other45(a):
            try:
                x = author_records.lookup(a)
            except Exception:  # noqa: BLE001
                return False
            return bool(x) and x.get('author_id') != _r45.get('author_id')
        raw_names = [v for v in raw_names if v in (written, full) or not _other45(v)]
    known_record = False
    record_keys = set()
    for n in list(raw_names):
        rec = author_records.lookup(n) or latin_family42(n, author_records)   # QADFIX42: "Camus" alone
        if rec:
            known_record = True
            record_keys |= {key(x) for x in author_records.names_of(rec)}
            raw_names += [x for x in author_records.names_of(rec) if x not in raw_names]
            full = rec['name_ar']  # the stored canonical name, not the model's spelling
        elif n == written:
            # QADFIX44 (case 1.1): "by Brontë" — several records of this Latin family name with books in stock are the options
            # (a which-one question), not a name we cannot find
            for r44, k44 in latin_family_all44(n, author_records):
                if k44:
                    raw_names += [x for x in author_records.names_of(r44) if x not in raw_names]
    names = {key(v) for v in raw_names}
    catalog = {b.get('author', '') for b in books}
    # An explicit listing request in the visitor's last message always wins over
    # an older, cumulative "works" request.
    if explicit_list_name or mode == 'list':
        return list_reply(explicit_list_name or written, catalog, english), None, False
    # Options are people, not catalog strings (Ibrahim, 2026-10-02): a co-authored book
    # («طلال أسد، جوديث بتلر، ويندي براون، صبا محمود») counts for each of its authors and is never
    # offered as a name; one person catalogued under two spellings (Dan Brown / دان براون) is one
    # option under the stored canonical name.
    canon = _canonical_names()
    by_display = {}
    for a in catalog:
        if a and key(a) not in {'غير معروف', 'unknown'}:
            for person in _people(display(a)):
                by_display.setdefault(canon(person), set()).add(a)
    exact = {d for d in by_display if key(d) in names or key(by_display[d] and next(iter(by_display[d]))) in names}
    # Similar names the visitor may mean (Ibrahim, 2026-09-30): the written name inside a longer
    # catalog name (إبراهيم عيسى / إبراهيم أحمد عيسى) or the same name spelled differently.
    partial = {d for d in by_display if written and set(key(written).split()) <= set(key(d).split())}
    variant = {d for d in by_display if any(_variant(n, d) for n in raw_names)}
    options = sorted(exact | partial | variant, key=lambda d: (d not in exact, key(d)))
    last = key(last_message)
    previous = conversation[-2]['content'] if len(conversation) > 1 and conversation[-2]['role'] == 'assistant' else ''

    def allowed(d):
        return set(by_display.get(d, {d}))

    # the interpreter gave no name at all («عندكم لرجاء عالم او ليلى الجهني؟» -> name_as_written ""): the
    # catalog authors written out in full in the visitor's message are the request (QAFIX re-run, case 21)
    if mode == 'works' and not written:
        msg = ' ' + key(last_message) + ' '
        said = [d for d in by_display if len(key(d).split()) >= 2
                and any(' ' + p + key(d) + ' ' in msg for p in ('', 'ل', 'و', 'ب'))]
        said = [d for d in said if not any(d != e and key(d) in key(e) for e in said)]
        if said:
            written = ' أو '.join(said)
            request['name_as_written'] = written
            if len(said) == 1:
                return None, allowed(said[0]), True

    # «لغازي القصيبي أو تركي الحمد»، «نجيب محفوظ وماركيز»: several authors asked for in one message
    # are looked up one by one, never as one name (QA2 2026-10-09, cases 21 and 33). The caller
    # reads request['people'] ({name as said: catalog author strings}) to say which have no books.
    if mode == 'works':
        people = _people_said(written, by_display, author_records)
        if len(people) == 1:
            # the interpreter kept only one of them («ونجيب محفوظ وماركيز؟» -> «ماركيز»): another
            # catalog author written out in full in the visitor's message joins him (QA2 re-run, case 33)
            mine = _catalog_for(people[0], by_display, author_records)
            msg = ' ' + key(last_message) + ' '
            for d, strings in by_display.items():
                kd = key(d)
                if (len(kd.split()) >= 2 and (' ' + kd + ' ' in msg or ' و' + kd + ' ' in msg or ' ل' + kd + ' ' in msg)
                        # QADFIX21 (QAD 2026-10-26, case 16.3): «رواية لسينويه عن حياة ابن سينا» — a person the book is ABOUT is
                        # its subject, not a second author asked for
                        and not re.search(r'(?:^| )(?:عن|حول|بخصوص|about|on)\s+(?:\S+\s+)?' + re.escape(kd) + r'(?: |$)', msg)
                        and not (set(strings) & mine) and kd not in [key(x) for x in people]
                        and kd not in ' | '.join(key(x) for x in [written, full] + sorted(mine))):
                    people.append(d)
            # a name found inside a longer one found too («خالد توفيق» in «أحمد خالد توفيق») is not a person
            people = [p for p in people if not any(p != q and key(p) in key(q) for q in people)]
        if len(people) >= 2:
            per = {p: _catalog_for(p, by_display, author_records) for p in people}
            # QADFIX21 (case 16.3): «سينويه» alone is the person the model named in full («جيلبير سينويه»): his books are
            # looked up under the full name and its stored spellings, never «we have none» for his family name
            for p in list(per):
                if not per[p] and key(p) == key(written or '') and len(key(p).split()) == 1:
                    for alt in [full] + [a for a in (request.get('aliases') or []) if isinstance(a, str)]:
                        if alt and _catalog_for(alt, by_display, author_records):
                            per[p] = _catalog_for(alt, by_display, author_records)
                            break
            if any(per.values()):
                request['people'] = {p: sorted(v) for p, v in per.items()}
                return None, set().union(*per.values()), True

    # QADFIX56 (QAD 2026-12-01 case 12.1, grave; the QADFIX55 10.1 family): «بنفس جو موراكامي، غريب وهادئ» → the interpreter wrote «هاروكي
    # موراكامي أو أسامة غريب أو إيمان هادي أو ياسر هادي» and the likeness was answered «ما عندنا كتب لـ… تقصد إيمان هادي ولا ياسر هادي؟»
    # (QADFIX55 settled only two catalog options of one name; a compound name in a likeness was never split). In a likeness the names are
    # read one by one: the ones with books in stock are the likeness, a name we hold nothing of never turns it into «we have none»
    if mode in ('similar', 'both') and written:
        _parts56 = [p.strip(' ؟?!.') for p in _JOINERS.split(written) if p.strip(' ؟?!.')]
        if len(_parts56) >= 2:
            _have56 = [p for p in _parts56 if _catalog_for(p, by_display, author_records)]
            if _have56 and len(_have56) < len(_parts56):
                request['dropped56'] = [p for p in _parts56 if p not in _have56]
                if len(_have56) == 1:
                    request.update(name_as_written=_have56[0], full_name=_have56[0], aliases=[])
                else:
                    request['name_as_written'] = ' و'.join(_have56)
                return None, None, False
    # A choice the visitor already made between offered authors stays valid for this author.
    chosen = _choice_made(conversation)
    if chosen and (chosen in options or key(chosen) in names):
        if mode in ('similar', 'both'):
            return None, None, False
        return None, allowed(chosen), True
    # «أحب دوستويفسكي وتولستوي، وش يشبههم؟»: several authors named together for likeness are not a
    # which-one question; the similarity search takes them all (2026-10-06)
    if (mode in ('similar', 'both') and len(exact) >= 2
            and re.search(r'\sو\S|،|,|&|\sand\s|\sاو\s|\sأو\s', written)):
        return None, None, False
    if len(options) >= 2:
        # «الكاتب المصري، ابي شي له عن الإيمان والعلم»: the message itself says which one (QAD 2026-10-13, case 27.2)
        said_one = _picked_by_record(last, options[:5])
        if not said_one and written:
            # QADFIX35 (replay of QAD 2026-11-12 case 20.2): «ماركيز طبعا» right after the reply named «غابرييل غارسيا ماركيز» and showed his
            # books asked «تقصد مين: …» again: the one the reply itself named in full, whose family name the visitor writes now, is the one
            _sp35 = [o for o in options[:5] if _spoken_of(o, written, conversation[:-1], None)]
            said_one = _sp35[0] if len(_sp35) == 1 else None
        if not said_one and written and len(key(written).split()) == 1:
            # QADFIX43 (replay of QAD 2026-11-18 case 5.1, fresh «أبي كل أجزاء لعبة العروش لمارتن»): «تقصد مين: جورج ر. ر. مارتن،
            # فولفغانغ مارتن روت، مارتن إنديك …؟» — the one word written is the FAMILY name of one option only (a first name of the
            # others), and that option is the person the interpreter named in full: he is the one
            _fam43 = [o for o in options if _family_spelling(written, [o])]
            if len(_fam43) == 1 and _fam43[0] in exact:
                said_one = _fam43[0]
        if not said_one and mode in ('similar', 'both') and written and len(exact) == 1:
            # QADFIX55 (QAD 2026-11-30 case 10.1, medium): «أبي شي بنفس أجواء كافكا، غرابة وكوابيس» → «تقصد فرانز كافكا ولا سينثيا كافكا؟»:
            # in a likeness («بنفس أجواء X»، «زي X») the name the interpreter read in full (our record of him) settles it when he is clearly
            # the better known of the two in our records — twice the books in stock or five times their readers' ratings; asked only
            # when they are close
            _ex55 = next(iter(exact))
            _bl55 = list(books)
            def _w55(d):
                _a = allowed(d)
                _bs = [b for b in _bl55 if b.get('author') in _a]
                return len(_bs), sum(int(b.get('goodreads_ratings_count') or 0) for b in _bs)
            _e55 = _w55(_ex55)
            _o55 = [_w55(o) for o in options[:5] if o != _ex55]
            if _o55 and all(_e55[0] >= 2 * max(1, n) or (_e55[1] >= 5 * max(1, r) and _e55[0] >= n) for n, r in _o55):
                said_one = _ex55
        if said_one:
            request.update(name_as_written=said_one, full_name=said_one, aliases=[])
            if mode in ('similar', 'both'):
                return None, None, False
            return None, allowed(said_one), True
        question = choice_question(options[:5], english)
        if re.findall(r'«([^»]+)»', previous) and previous.startswith(question.split('«')[0]) and last in NO:
            return ('What is the author’s full name?' if english else 'وش اسم المؤلف كامل؟'), None, mode == 'works'
        return question, None, mode == 'works'

    # A name we do not have at all, whose family name a catalog author carries: ask, never replace.
    if not options and not known_record and written:
        asked, near_chosen, near_declined = _near_answer(conversation)
        same = asked is not None and key(asked) == key(written)
        if same and near_chosen in by_display:
            # the confirmed author replaces the unknown name for the rest of the turn (the caller
            # reads the same request dict for «كتب تشبه فلان»)
            request.update(name_as_written=near_chosen, full_name=near_chosen, aliases=[])
            if mode in ('similar', 'both'):
                return None, None, False
            return None, allowed(near_chosen), True
        # QADFIX20 (QAD 2026-10-25, case 28.2; AGY-20261025-01 e): «روايات يوسف زيدن» → «ما لقيت مؤلفًا بهذا الاسم» → «أقصد يوسف
        # زيدان، صاحب عزازيل» — the visitor is correcting his own spelling of the same person (same first name, a family
        # name written close to the earlier one): we have no books by him; never «تقصد جرجي زيدان ولا رشا زيدان؟», others who
        # only share the family name
        if not (same and near_declined) and not _respelt_by_visitor(written, conversation):
            near = near_authors(written, by_display, books)
            _ww = key(written).split()
            if near is TOO_MANY and (len(_ww) >= 3 or (len(_ww) == 2 and _ww[0] not in ('عبد', 'ابو', 'ابن', 'بن', 'ام', 'ال')))\
                    and (not full or key(full) == key(written) or same_name_spelling(written, full)):
                # QADFIX25 (QAD 2026-10-31, case 25.2): «طيب عندكم أي شي لعمرو عبد الحميد؟» — the visitor wrote the full name;
                # «وعندنا أكثر من مؤلف بنفس اللقب. وش اسم المؤلف كامل؟» asked for what he had just given. We have none of his
                # books: the caller says so under his name and offers close books
                near = []
            if near is TOO_MANY:
                many = (f'We don’t have an author named {written}, and several of our authors share that family name. What is the full name of the author you mean?'
                        if english else (f'ما عندنا كتب لـ{written} الآن، ' if len(str(written).split()) >= 2 else f'ما عندنا مؤلف باسم {written}، ') + 'وعندنا أكثر من مؤلف بنفس اللقب. وش اسم المؤلف اللي تقصده كامل؟')
                if not any(c['role'] == 'assistant' and c['content'] == many for c in conversation):
                    return many, None, mode == 'works'
            elif near:
                _n0 = sorted(near)[0] if not isinstance(near, (list, tuple)) else near[0]
                if (len(near) == 1 and len(key(written).split()) == 1 and len(_bare(key(written))) >= 6
                        and _family_spelling(written, [_n0])
                        and (not full or key(full) in ({key(_n0)} | {key(a) for a in allowed(_n0)}) or _family_spelling(full, [_n0]))):
                    # QADFIX25 (QAD 2026-10-31, case 22.1): «موركامي عندكم له شي؟» -> «تقصد «هاروكي موراكامي»؟» while «دستوفسكي»
                    # and «كونديره» were answered at once: one catalog author whose family name is the visitor's word with one
                    # letter off (QADFIX17's rule for a family name in another spelling) — his books are shown, no question
                    request.update(name_as_written=_n0, full_name=_n0, aliases=[])
                    if mode in ('similar', 'both'):
                        return None, None, False
                    return None, allowed(_n0), True
                return near_question(written, near, english), None, mode == 'works'

    # «أي شي باسم معلوف؟» right after «أمين معلوف» (none of whose books we have): the family name alone is now the
    # request, and the catalog authors who carry it are offered by name before anything «like Amin Maalouf»
    # (QADFIX4, Ibrahim 2026-10-16: «ليه ما استخدم اسم العائلة وسأل اذا يقصد ديفيد معلوف»; QAD case 19.2)
    if written and len(key(written).split()) == 1 and full and key(full) != key(written) and options and not exact:
        fam = [d for d in options if _bare(key(written)) in {_bare(x) for x in key(d).split()}]
        if fam:
            if english:
                q = (f'We have no books by {full}, but we have «{fam[0]}», with the same family name. Do you mean him?' if len(fam) == 1
                     else f'We have no books by {full}, but other authors share that family name. ' + choice_question(fam[:5], english))
            else:
                q = (f'ما عندنا كتب لـ{full}، لكن عندنا «{fam[0]}» بنفس اسم العائلة. تقصده؟' if len(fam) == 1
                     else f'ما عندنا كتب لـ{full}، لكن عندنا مؤلفين بنفس اسم العائلة. ' + choice_question(fam[:5], english))
            if previous == q:
                if len(fam) == 1 and is_yes(last):
                    request.update(name_as_written=fam[0], full_name=fam[0], aliases=[], mode='works')
                    return None, allowed(fam[0]), True
                picked = _picked_by_record(last, fam[:5]) if len(fam) > 1 else None
                if picked:
                    request.update(name_as_written=picked, full_name=picked, aliases=[], mode='works')
                    return None, allowed(picked), True
            else:
                return q, None, False
    matches = set(options)
    # One candidate: ask with the model's full name only when the catalog holds that very name
    # (or its alias); a longer or differently written catalog name is proposed as it is written.
    proposal = (full if (full and exact) else '') or (options[0] if options else full)
    question = (f'Do you mean {latin_label47(proposal)}?' if english else f'تقصد «{proposal}»؟') if proposal else (
        'What is the author’s full name?' if english else 'وش اسم المؤلف كامل؟')
    # Confirmation remains valid across later turns, but only for this proposal.
    confirmed = any(c['role'] == 'assistant' and c['content'] == question and
                    i + 1 < len(conversation) and is_yes(conversation[i+1]['content'])
                    for i, c in enumerate(conversation))
    # «ايه اقصد موراكامي» after the visitor wrote «هاروكي موركامي» himself earlier: the full name is
    # already his, no «تقصد …؟» again (QA2 2026-10-09, case 18)
    confirmed = confirmed or bool(proposal and _named_before(proposal, conversation[:-1], author_records))
    # «وش عندكم لمحفوظ غيرها؟» right after Manar herself spoke of «نجيب محفوظ»: the conversation already
    # says who is meant, no «تقصد نجيب محفوظ؟» (QAFIX 2026-10-11, case 26)
    confirmed = confirmed or bool(proposal and _spoken_of(proposal, written, conversation[:-1], question))
    if previous == question and last in NO:
        return ('What is the author’s full name?' if english else 'وش اسم المؤلف كامل؟'), None, mode == 'works'
    # INBOX1112 (inbox 2026-11-11 §3, item 24 «علي عزت بيغوفيتش»; test conversation 8.13): «بيجوفيتش» → «تقصد «علي عزت بيجوفيتش»؟» →
    # «هروبي إلى الحرية» (his own book: the visitor's way of saying yes) → the same «تقصد …؟» again, and again. The question is not
    # asked twice for one person: an answer that is not «no» while the model still reads that author is taken as yes, then and
    # later in the conversation (the «نعم» to «تبغى أقترح لك كتبًا قريبة؟» after it brought the question back)
    for _i, _c in enumerate(conversation[:-1] if (proposal and not confirmed) else []):
        _pq = re.fullmatch(r'(?:تقصد «([^»]+)»؟|Do you mean (?:[^«»?]* \()?«([^»]+)»\)?\?)', (_c.get('content') or '').strip()) if _c['role'] == 'assistant' else None
        _pn = (_pq.group(1) or _pq.group(2)) if _pq else None
        _ans = key(conversation[_i + 1].get('content') or '') if (_pn and conversation[_i + 1]['role'] == 'user') else ''
        if (_pn and _ans and _ans not in NO and (_ans.split() or [''])[0] not in {'لا', 'مو', 'مش', 'no', 'not', 'nope'}
                and (key(_pn) == key(proposal) or same_name_spelling(_pn, proposal))):
            confirmed = True
    ambiguous = len(key(written).split()) < 2 or (proposal and key(written) != key(proposal) and not exact
                                                   # "Nizar Qabbani" is a stored spelling of «نزار قباني»: no «Do you mean …?» (2026-10-12)
                                                   and key(written) not in record_keys)
    # QADFIX20 (QAD 2026-10-25, case 26.1; AGY-20261025-01 e): "any books by Paulo Koelo in english?" — our author records know
    # the name the model read («باولو كويلو») and we have none of his books: «Do you mean …?» changes nothing; the answer is that
    # his books are not here, under the name as the records hold it
    if ambiguous and not options and known_record and full and len(key(written).split()) >= 2:
        ambiguous = False
        written = full
        request['name_as_written'] = full
    # QADFIX42 (QAD 2026-11-17 case 23.1): «ودي أقرأ خماسية منيف عن النفط» → «تقصد «عبدالرحمن منيف»؟» — the family name alone of a person
    # our author records know (rule 1 above: the question is only for a name found nowhere), no catalog author near it: we have none of
    # his books, said at once under his full name (the caller), no question first
    if (ambiguous and not options and known_record and full and len(key(written).split()) == 1 and len(_bare(key(written))) >= 4
            and key(full).split() and _bare(key(written)) == _bare(key(full).split()[-1])):
        ambiguous = False
        written = full
        request['name_as_written'] = full
    # QADFIX45 (QAD 2026-11-20 case 23.2, medium): "Anything else by Coelho then?" → "Do you mean «باولو كويلو»?" — a one-option question
    # in Arabic script in an English conversation, for a person none of whose books we have. The Latin family name of the one record
    # it ends (latin_family42) is that person, as the Arabic family name is above: we have none of his books, said at once
    if (ambiguous and not options and known_record and full and len(key(written).split()) == 1
            and re.fullmatch(r'[a-z\-]{3,}', key(written))):
        _lf45 = latin_family42(written, author_records)
        if _lf45 and key(full) in {key(x) for x in author_records.names_of(_lf45)}:
            ambiguous = False
            written = full
            request['name_as_written'] = full
    # CHATFIX30 (library inbox 2026-10-29, conversation 8.1): «عندكم كتب روي ياكوبسون؟» -> «تقصد «روي ياكوبسن»؟» -> «صحيح» -> «ما
    # عندنا الآن كتب لـروي ياكوبسن». The model's full name is the visitor's own name in another spelling (every word the same word,
    # spelt differently) and no catalog author is near it: the question changes nothing and wastes a turn. The answer is at once
    # that we have none of his books now (the caller says so under that name and offers close books, and logs it). «تقصد …؟» stays
    # when the corrected name leads to books we hold (options) or the two names are different people
    if ambiguous and not options and same_name_spelling(written, full):
        ambiguous = False
        request['spelling_of'] = written
        if re.search(r'[A-Za-z]', full) and not re.search(r'[A-Za-z]', written):
            # the Arabic answer names him as the visitor wrote him; the Latin spelling is kept for an English answer
            request['aliases'] = [a for a in (request.get('aliases') or []) if isinstance(a, str)] + [full]
            request['full_name'] = full = written
        written = full
        request['name_as_written'] = full
    # «وش عندكم لموراكامي؟»: a family name alone that only one catalog author carries needs no
    # «تقصد هاروكي موراكامي؟» — his books are shown at once; with two or more authors of that name
    # the question stays (Ibrahim 2026-10-15, QAD case 19.1)
    if (ambiguous and written and len(options) == 1 and len(key(written).split()) == 1
            and (_bare(key(written)) == _bare(key(options[0]).split()[-1])
                 or any(_bare(key(written)) == _bare(key(a).split()[-1]) for a in allowed(options[0]) if key(a).split()))):
        ambiguous = False
    # QADFIX17 (QAD 2026-10-24, cases 27.1, 33.2): «تشيكوف» for «أنطون تشيخوف», "Gibran" for «جبران خليل جبران» — one catalog
    # author, the very one the model named, and the visitor wrote his family name in another spelling or script: his books
    # are shown at once, no «تقصد …؟»
    if (ambiguous and written and len(options) == 1 and full and len(key(written).split()) == 1
            and key(full) in ({key(options[0])} | {key(a) for a in allowed(options[0])})
            and (_family_spelling(written, [full, options[0]] + [a for a in (request.get('aliases') or []) if isinstance(a, str)])
                 # QADFIX42 (replay of QAD 2026-11-17 case 18.1): «دستيوفسكي» for «دوستويفسكي» — two vowels moved, the same name word
                 # by the authors' spelling rule (a long family name only)
                 or _family_word42(written, [full, options[0]]))):
        ambiguous = False
    # QADFIX44 (QAD 2026-11-19 case 1.1, fresh "Anything by Kafka?" / "by Hesse?" → «Do you mean «فرانز كافكا»?»): a Latin family name
    # alone that is the record of the one catalog author found (latin_family42: its only record, or the one clearly most in stock)
    # is that author — his books at once, no question
    if (ambiguous and written and len(options) == 1 and options[0] in exact and len(key(written).split()) == 1
            and re.fullmatch(r'[a-z\-]{3,}', key(written))):
        _lf44 = latin_family42(written, author_records)
        _rn44 = {key(x) for x in author_records.names_of(_lf44)} if _lf44 else set()
        if _rn44 and any(key(a) in _rn44 for a in allowed(options[0]) | {options[0]}):
            ambiguous = False
    # «أحب ماركيز، عطني شي بنفس الجو»: for likeness, a name our author records know needs no
    # «تقصد فلان؟» first; a request for his own books still confirms a one-word name (2026-10-07)
    if written and mode in ('similar', 'both') and known_record and len(options) <= 1:
        return None, None, False
    if (not written and full and len(options) == 1 and key(full) in ({key(options[0])} | {key(a) for a in allowed(options[0])})
            and any(c['role'] == 'assistant' and any((' ' + p + key(full) + ' ') in (' ' + key(c['content']) + ' ') for p in ('', 'ل'))
                    for c in conversation[:-1])):
        # QADFIX17 (QAD 2026-10-24, case 12.2): «فيه شي ثاني لنفس الكاتب؟» right after Manar named «يان مارتل»: the conversation
        # says who is meant, no «تقصد يان مارتل؟»
        written, confirmed = full, True
        request['name_as_written'] = full
    if (not written and full and known_record and len(options) == 1 and options[0] in exact
            and key(full) in ({key(options[0])} | {key(a) for a in allowed(options[0])} | record_keys)):
        # QADFIX47 (QAD 2026-11-22 case 20.1, medium): «الكاتب الروسي اللي كتب الاخوة كرامازوف، وش عندكم له غيرها؟» → «تقصد «فيودور
        # دوستويفسكي»؟» — the visitor wrote no name; the interpreter knew the author from his work and gave his full name, which is the
        # record of the one catalog author found: a question with that one option changes nothing. His books are shown at once
        written, confirmed, ambiguous = full, True, False
        request['name_as_written'] = full
    if not written or (ambiguous and not confirmed):
        return question, None, mode == 'works'
    if mode in ('similar', 'both'):
        return None, None, False
    return None, {a for d in matches for a in allowed(d)}, True


# ---------------------------------------------------------------------------
# QADFIX46 (QAD 2026-11-21 cases 3.1 and 11.1, grave; the QADFIX42 6.1 → QADFIX44 1.1 → QADFIX45 2.1 family): "Hemingway or Camus, but
# only if you have them in English" → "What is the author’s full name?" (the interpreter gave an author request with no name) and "Do you
# stock the Brontë sisters at all?" → "I couldn’t find an author by this name" (it gave «Brontë sisters» as the name). Each earlier fix
# mended one way the interpreter can write the names. The root: the people named in the visitor's own message are read from it against
# the author records — whatever the interpreter wrote — every full name, Latin or Arabic spelling, alias, family name alone (Latin or
# Arabic), «لـX / وX / بX», "X's", "the X sisters / the Brontës", «أخوات / الأخوات X», "Charlotte or Emily Brontë", «X ولا / أو / و Y».
# A name after «عن / حول / about» is a subject (the person a book is about), and one after «مثل / زي / like» a likeness.
# ---------------------------------------------------------------------------
_GROUP46 = {'sisters', 'sister', 'brothers', 'siblings', 'family', 'اخوات', 'الاخوات', 'اخوه', 'الاخوه', 'الاخوين', 'اخوين',
            'الاختين', 'الاختان', 'الاخوات', 'عائله', 'العائله'}
_ABOUT46 = {'about', 'عن', 'حول', 'بخصوص', 'biography', 'سيره', 'سيرة'}
_LIKE46 = {'like', 'similar', 'مثل', 'زي', 'يشبه', 'تشبه', 'يشبهون', 'شبه', 'باسلوب', 'اسلوب', 'style', 'resembling'}
_JOIN46 = {'or', 'and', 'او', 'و', 'ولا', 'والا', 'plus', 'nor'}
_PREFIX46 = ('ول', 'وب', 'لل', 'ل', 'و', 'ب', 'ف')
# «كتب كامو»، «روايات دوستويفسكي»، "Kafka books": a word that says the name is an author's
_CUE46 = {'كتب', 'روايات', 'اعمال', 'مؤلفات', 'قصص', 'دواوين', 'ديوان', 'شعر', 'مسرحيات', 'تاليف', 'للكاتب', 'الكاتب', 'للمؤلف',
          'books', 'novels', 'works', 'stories', 'poems', 'plays', 'titles'}
# Latin words that are also family names of records (Brown, King, Wood …) are names only when written with a capital or asked as an
# author («by king» is still read where the interpreter said it is an author request: strict=False)
_LATIN_WORDS46 = set('''the a an and or of in on by for to with from at as is it its any anything something some books book novels novel
stories story copy copies english arabic only please have has got do does you your we our stock stocked carry also more other else
then too but if them their his her him she he they love hope rose may june april bell wood woods green brown black white king queen
young old new long short little small great good best well will can just still even ever never there here what which who whom whose
mean meant read reading author authors writer writers poet poems poetry collected works work complete edition editions version
translation translated original sisters brothers family sister brother price cost pages page shelf shelves library bookshop store
'''.split())
_IDX46 = {'sig': None}


# ---------------------------------------------------------------------------
# QADFIX56 (QAD 2026-12-01 case 12.1, grave): «عطوني شي بنفس جو موراكامي، غريب وهادئ» — the interpreter read the two describing words as
# authors («أسامة غريب»، «إيمان هادي»). A name is an author asked for only when the visitor's own words carry it as a name: a part of the
# name whose words in his message are only common describing words (strange, quiet, beautiful, sad …), with no «لـ / كتب / للكاتب» before
# them, is a mood the interpreter turned into a person
# ---------------------------------------------------------------------------
_ADJ56 = {key(w) for w in (
    "غريب غريبه غريبة غرابه غرابة هادئ هادئه هادئة هادي هاديه هادية هدوء جميل جميله جميلة جمال حزين حزينه حزينة حزن سعيد سعيده سعيدة "
    "لطيف لطيفه لطيفة خفيف خفيفه خفيفة ثقيل ثقيله ثقيلة عميق عميقه عميقة كئيب كئيبه كئيبة مظلم مظلمه مظلمة مرعب مرعبه مرعبة ساحر ساحره "
    "ساحرة سحر حالم حالمه حالمة بسيط بسيطه بسيطة طويل طويله طويلة قصير قصيره قصيرة رائع رائعه رائعة ممتع ممتعه ممتعة مشوق مشوقه مشوقة "
    "دافئ دافئه دافئة غامض غامضه غامضة غموض ساخر ساخره ساخرة مضحك مضحكه مضحكة رومانسي رومانسيه رومانسية شاعري شاعريه شاعرية ناعم "
    "ناعمه ناعمة صادق صادقه صادقة سريع سريعه سريعة بطيء بطيئه بطيئة كبير كبيره كبيرة صغير صغيره صغيرة جديد جديده جديدة قديم قديمه "
    "قديمة حلو حلوه حلوة عذب عذبه عذبة مؤثر مؤثره مؤثرة مؤلم مؤلمه مؤلمة قاسي قاسيه قاسية حنون حنونه حنونة رقيق رقيقه رقيقة صافي "
    "صافيه صافية نقي نقيه نقية كريم كريمه كريمة سلس سلسه سلسة شفاف شفافه شفافة وحيد وحيده وحيدة منعزل هاديء "
    "strange weird quiet calm sad dark gentle beautiful slow soft dreamy").split()}
_NAME_CUE56 = {key(w) for w in "كتب روايات اعمال أعمال مؤلفات للكاتب الكاتب للكاتبه الكاتبه للمؤلف المؤلف by".split()}


def adjective_names56(written, visitor_text):
    """-> (the parts of the name the visitor's words carry, the parts made of his describing words only)."""
    raw = key(visitor_text).split()
    keep, drop = [], []
    for part in _JOINERS.split(str(written or '')):
        p = part.strip(' ؟?!.،')
        if not p:
            continue
        said, named = [], False
        for w in key(p).split():
            for i, x in enumerate(raw):
                if x == w:
                    pre = ''
                elif x[:2] in ('ول', 'وب', 'لل') and x[2:] == w:
                    pre = x[:2]
                elif x[:1] in 'وبلف' and x[1:] == w:
                    pre = x[:1]
                else:
                    continue
                said.append(w)
                if pre.endswith('ل') or (i and raw[i - 1] in _NAME_CUE56):
                    named = True   # «لغريب»، «كتب غريب»: the word is written as a name
        if said and not named and all(w in _ADJ56 for w in said):
            drop.append(p)
        else:
            keep.append(p)
    return keep, drop


def _load46(value):
    import json
    try:
        v = json.loads(value or '[]')
        return v if isinstance(v, list) else []
    except (TypeError, ValueError):
        return []


# QADFIX50 (QAD 2026-11-25 case 10.1, grave): «حتى لو مترجمة للعربي» was read as Taha Hussein — his alias «عميد الأدب العربي» gave the
# family name «العربي». A title of honour («عميد الأدب العربي»، «أمير الشعراء»، «شاعر النيل»، «سيدة الرواية العربية») is an alias for the
# whole phrase only, never a family name; nor is a language word after a translation word («مترجمة للعربي»، «بالإنجليزي»)
_EPITHET_HEAD50 = {key(w) for w in "عميد عميدة أمير أميرة شاعر شاعرة سيد سيدة رائد رائدة ملك ملكة شيخ فيلسوف حكيم عملاق أديب كاتب "
                   "مؤرخ عاشق فارس نابغة أستاذ معلم".split()}
_LANG_WORD50 = {key(w) for w in "العربي العربية عربي عربية الإنجليزي الانجليزي الإنجليزية الانجليزية انجليزي إنجليزي الانقليزي الفرنسي "
                "الفرنسية فرنسي الألماني الالماني الروسي الإسباني الاسباني الإيطالي الايطالي التركي الفارسي العبري الصيني الياباني الكوري "
                "الأردو".split()}


def epithet50(name):
    """QADFIX50: an alias that is a title of honour («عميد الأدب العربي»)."""
    ws = key(name or '').split()
    return len(ws) >= 2 and (ws[0] in _EPITHET_HEAD50 or _bare(ws[0]) in _EPITHET_HEAD50)


def _index46(author_records):
    """Name keys of the author records (cached until the authors / book_authors tables change)."""
    conn = author_records.get_connection()
    try:
        sig = tuple(conn.execute("SELECT COUNT(*), COALESCE(MAX(author_id), 0), COALESCE(SUM(LENGTH(name_ar) + LENGTH(COALESCE(name_latin, ''))"
                                 " + LENGTH(COALESCE(aliases, ''))), 0) FROM authors").fetchone())
        sig += tuple(conn.execute("SELECT COUNT(*), COALESCE(SUM(author_id * 7 + book_id), 0) FROM book_authors").fetchone())
        if _IDX46['sig'] == sig:
            return _IDX46
        rows = conn.execute("SELECT author_id, name_ar, name_latin, aliases FROM authors").fetchall()
        linked = {r[0] for r in conn.execute("SELECT DISTINCT author_id FROM book_authors WHERE role = 'author'")}
    finally:
        conn.close()
    k = author_records.key
    full, fam_lat, fam_ar, first, names = {}, {}, {}, {}, {}
    for aid, ar, la, al in rows:
        names[aid] = (ar, la)
        spellings = [ar, la] + [a for a in _load46(al) if isinstance(a, str)]
        for n in spellings:
            if n and k(n):
                full.setdefault(k(n), set()).add(aid)
        if aid not in linked:
            continue   # a family name alone means a person with books here (a full name finds any record)
        for n in [la] + [a for a in spellings[2:] if re.search(r'[A-Za-z]', a)]:
            if n and re.search(r'[A-Za-z]', n):
                f = _latin_family45(n)
                ws = k(n).split()
                if len(f) >= 3 and len(ws) >= 2:
                    fam_lat.setdefault(f, set()).add(aid)
                    first.setdefault((f, ws[0]), set()).add(aid)
        for n in [ar] + [a for a in spellings[2:] if not re.search(r'[A-Za-z]', a)]:
            ws = k(n or '').split()
            if len(ws) >= 2 and epithet50(n):
                continue   # QADFIX50: «عميد الأدب العربي» is a title of honour — its last word («العربي») is no family name
            if len(ws) >= 2:
                f = _bare(ws[-1])
                if ws[-1] in ('الابن', 'الاب', 'الصغير', 'الكبير', 'ابن', 'الاول', 'الثاني') and len(ws) >= 3:
                    f = _bare(ws[-2])
                if len(f) >= 4 and f not in _COMMON_NAMES and k(f) not in _COMMON_NAMES:
                    fam_ar.setdefault(f, set()).add(aid)
                    first.setdefault((f, ws[0]), set()).add(aid)
    _IDX46.update(sig=sig, full=full, fam_lat=fam_lat, fam_ar=fam_ar, first=first, names=names)
    return _IDX46


def _stock46(ids, author_records):
    if not ids:
        return {}
    conn = author_records.get_connection()
    try:
        return dict(conn.execute(
            f"SELECT ba.author_id, COUNT(DISTINCT b.book_id) FROM book_authors ba JOIN books b ON b.book_id = ba.book_id"
            f" WHERE ba.role = 'author' AND b.active = 1 AND b.quantity > 0 AND ba.author_id IN ({','.join('?' * len(ids))})"
            f" GROUP BY ba.author_id", list(ids)).fetchall())
    finally:
        conn.close()


def persons_named46(text, author_records, strict=True, title_count=None):
    """The people named in this text -> [{'ids': [author_id …], 'said': words as written (keyed), 'kind': 'by' | 'like',
    'group': the X sisters / brothers, 'ambiguous': a family name alone carried by comparable records}], in the message's order.
    strict: a one-word Latin name that is also a common English word counts only with a capital letter; title_count(word) -> how
    many titles in stock carry an Arabic word (a one-word Arabic family name in more than two titles is a word, not a name,
    unless «لـ» is written before it)."""
    raw = re.sub(r"(?<=\w)[’'`]s\b", '', str(text or ''))
    raw = re.sub(r"(?<=[A-Za-z])[’'`](?=\s|$)", '', raw)   # «the Brontës’»
    k = author_records.key
    capital = {k(w) for w in re.findall(r"\b[A-Z][A-Za-zÀ-ɏ\-]+", raw)}
    toks = k(raw).split()
    if not toks:
        return []
    try:
        idx = _index46(author_records)
    except Exception:  # noqa: BLE001  (no authors table)
        return []
    out, used, i = [], set(), 0

    def _latin(w):
        return bool(re.fullmatch(r'[a-z\-]{3,}', w))

    lower_only = not re.search(r'[A-Z]', raw)

    def _one_ok(w, lam, pos):
        """A one-word name: long enough, and not an ordinary word (strict: written as a name — a capital, «by X», «لـX» —
        or joined by «or / and / أو / و» to another name)."""
        p = toks[pos - 1] if pos >= 1 else ''
        nx = toks[pos + 1] if pos + 1 < len(toks) else ''
        if _latin(w):
            if len(w) < 4 or w in {'sisters', 'brothers'}:
                return False
            if not strict:
                return w not in _LATIN_WORDS46 or w in capital
            return w in capital or (w not in _LATIN_WORDS46 and (p in ('by', 'any') or p in _JOIN46 or nx in _JOIN46 or nx in _CUE46
                                                                   or lower_only and len(toks) <= 4))
        if len(_bare(w)) < 4 or w in _COMMON_NAMES or _bare(w) in _COMMON_NAMES:
            return False
        return (lam or not strict or title_count is None or title_count(w) <= 2 or p in _JOIN46 or nx in _JOIN46 or nx.startswith('و')
                or p in _CUE46 or p.startswith('و') and p[1:] in _CUE46)

    while i < len(toks):
        hit = None
        for n in range(min(5, len(toks) - i), 0, -1):
            gram = toks[i:i + n]
            forms = [(' '.join(gram), False)]
            if re.match(r'[؀-ۿ]', gram[0]):
                for p in _PREFIX46:
                    if gram[0].startswith(p) and len(gram[0]) - len(p) >= (2 if n >= 2 else 3):
                        forms.append((' '.join([gram[0][len(p):]] + gram[1:]), p.endswith('ل')))
            for f, lam in forms:
                ids = idx['full'].get(f)
                if ids and (n >= 2 or _one_ok(f, lam, i)):
                    hit = (n, set(ids), False, False, lam)
                    break
                if n == 1:
                    plural = False
                    if _latin(f):
                        fam = idx['fam_lat'].get(f.replace('-', ''))
                        if not fam and f.endswith('s') and len(f) >= 5:
                            fam = idx['fam_lat'].get(f[:-1])   # "the Brontës"
                            plural = bool(fam) and len(fam) >= 2
                            fam = fam if plural else None
                    else:
                        fam = idx['fam_ar'].get(_bare(f))
                    if fam and (plural or _one_ok(f, lam, i)):
                        hit = (1, set(fam), True, plural, lam)
                        break
            if hit:
                break
        if not hit or any(j in used for j in range(i, i + hit[0])):
            i += 1
            continue
        n, ids, family_only, plural, lam = hit
        before = toks[max(0, i - 3):i]
        prev = before[-1] if before else ''
        if n == 1 and any(f in _LANG_WORD50 or _bare(f) in {_bare(x) for x in _LANG_WORD50}
                          for f in [toks[i]] + [toks[i][len(p):] for p in _PREFIX46 if toks[i].startswith(p)]):
            i += 1
            continue   # QADFIX50: «مترجمة للعربي»، «بالإنجليزي» — a language, never a one-word name
        after = toks[i + n] if i + n < len(toks) else ''
        if prev in _ABOUT46 or (len(before) >= 2 and before[-2] in _ABOUT46 and prev in ('the', 'ال')):
            used |= set(range(i, i + n))
            i += n
            continue   # «كتاب عن كامو»: the person a book is about
        kind = 'like' if (set(before[-2:]) & _LIKE46 or any(w.startswith(('مثل', 'زي')) for w in before[-1:])) else 'by'
        _pv = [prev] + [prev[len(p):] for p in _PREFIX46 if prev.startswith(p) and len(prev) - len(p) >= 4]
        group = plural or after in _GROUP46 or bool(set(_pv) & _GROUP46) or (prev == 'ال' and not _latin(toks[i]))
        if family_only and len(ids) >= 2:
            stock = _stock46(ids, author_records)
            ranked = sorted(ids, key=lambda a: -stock.get(a, 0))
            with_books = [a for a in ranked if stock.get(a, 0)] or ranked
            top = stock.get(ranked[0], 0)
            nxt = stock.get(ranked[1], 0)
            if not group and top >= 1 and (nxt == 0 or (top >= 3 and top >= 3 * nxt)):
                ids, ambiguous = [ranked[0]], False       # Franz Kafka 12 / Cynthia Kafka 1
            else:
                ids, ambiguous = with_books, not group   # Charlotte / Emily Brontë: both, or a which-one question
        else:
            ids, ambiguous = sorted(ids), False
        _by = lam or prev == 'by' or (len(before) >= 2 and before[-2] == 'by') or bool(set(before[-2:]) & {'تاليف', 'للكاتب', 'للمؤلف'})
        found = [{'ids': list(ids), 'said': ' '.join(toks[i:i + n]), 'kind': kind, 'group': group, 'ambiguous': ambiguous, 'by': _by,
                  'start': i, 'end': i + n}]
        # "Charlotte or Emily Brontë", «شارلوت وإميلي برونتي»: a first name joined before the full name shares its family name
        fam_word = _bare(toks[i + n - 1]) if not _latin(toks[i + n - 1]) else toks[i + n - 1].replace('-', '')
        j = i - 1
        lead = toks[i]
        joined = prev in _JOIN46 or (lead.startswith('و') and not _latin(lead) and n >= 2)
        if joined and n >= 2:
            j = i - 2 if prev in _JOIN46 else i - 1
            if j >= 0 and j not in used:
                other = idx['first'].get((fam_word, toks[j]))
                if other and not (set(other) & set(ids)):
                    found.insert(0, {'ids': sorted(other), 'said': toks[j] + ' ' + fam_word, 'kind': kind, 'group': False, 'ambiguous': False,
                                     'by': _by, 'start': j, 'end': j + 1, 'joined': True})
                    found[1]['joined'] = True
                    used.add(j)
        out += found
        used |= set(range(i, i + n))
        i += n
    # two names with only «or / and / أو / ولا / و» between them were asked together («همنغواي ولا كامو»، «كافكا وزفايغ»)
    for a, b in zip(out, out[1:]):
        gap = toks[a['end']:b['start']]
        if (all(w in _JOIN46 or w in _GROUP46 or w[1:] in _GROUP46 or w in ('the', 'ال') for w in gap)
                and (any(w in _JOIN46 or w.startswith('و') for w in gap) or toks[b['start']].startswith('و'))):
            a['joined'] = b['joined'] = True
    # the same person twice («Camus … Albert Camus») is one
    seen, uniq = set(), []
    for p in out:
        key_ = tuple(p['ids'])
        if key_ not in seen:
            seen.add(key_)
            uniq.append(p)
    return uniq


def person_names46(ids, author_records, english=False):
    """Record ids -> the names to put in an author request (the Latin name in an English conversation, else the Arabic one)."""
    try:
        idx = _index46(author_records)
    except Exception:  # noqa: BLE001
        return []
    out = []
    for a in ids:
        ar, la = idx['names'].get(a, (None, None))
        n = (la if english and la else ar) or la
        if n and n not in out:
            out.append(n)
    return out
