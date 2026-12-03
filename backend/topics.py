"""Subject search: «كتاب عن الأندلس»، «أترك التسويف»، «خيال علمي عن الفضاء» (2026-10-06).

The interpreter lists the subjects the visitor wants to read about; here they are looked up in
what we store about each book: its title, its subjects and its short summary. Only words that
are specific enough count (a word found in a large share of the catalog, like «تاريخ» or «كتاب»,
says nothing), and every specific word of a subject must be present in the book.
"""
import json
import re
import time

from keyword_prefs import normalize, strip_al

TITLE, SUBJECTS, TEXT = 8, 6, 2          # score by where the subject was found
COMMON_SHARE = 0.06                      # a word in more than this share of books is not a subject
_STOP = {normalize(w) for w in (
    "عن في من الى على مع او و كتاب كتب روايه روايات قصه قصص ادب شي شيء موضوع يتكلم يتحدث تتكلم حول بدون غير "
    "مو ما لا اللي الذي التي هذا هذه كل بعض اكثر اقل جدا مره كثير نوع انواع ممتع ممتعه جميل حلو زين "
    "سرد اسلوب كلام طريقه عملي عمليه سهل بسيط book books about the a an of and or on in for with "
    # QADFIX39 #7 (QAD 2026-11-14 case 46.2): «أبي شي عملي عن خطوات تأسيس شركة ناشئة» → the subject «تاسيس، خطوات» → «ما لقيت»: the steps,
    # stages or basics of a thing say how the book teaches it, never what it is about
    "خطوات خطوه الخطوات مراحل المراحل اساسيات الاساسيات steps "
    # QADFIX45 (replay of QAD 2026-11-20 case 14.1): «وأحداث الحرب الكونية الثانية» → the subject «احداث» alone found «تحليل الأحداث في
    # شمال أفريقيا»، «الصورة: الأحداث الزائفة»: the events of a thing are the thing
    "احداث الاحداث وقائع الوقائع events "
    # QADFIX47 (replay of INBOX1121, «ابي كتاب مؤثر … بطولة نسوية» then «ابي رواية»): «مؤثر» became the subject searched, and only a book
    # whose summary carries the word came: how a book feels is its mood (moods_include), never what it is about
    "مؤثر مؤثره المؤثر المؤثره ملهم ملهمه مبهج مبهجه مفرح مفرحه مشوق مشوقه مضحك مضحكه "
    # QADFIX48 (QAD 2026-11-23 case 49.1, grave): «الإمام محمد بن سعود وبدايات الدولة» → «بدايات الدولة السعودية» found whole nowhere and
    # cut to «بدايات» (the beginnings of the Ottomans, of Iran's parliament) while «ملاحم الدولة السعودية» (3854), «أمشاج تاريخية» (3538)
    # and «تاريخ المنقور» (4381) are on the Saudi state: the beginning or rise of a thing is the thing, never the subject alone;
    # (case 12.2) nor is «إصدارات» (a house's books)
    "بدايات البدايات بدايه البدايه بداية البداية نشاه النشاه نشأة النشأة نشوء النشوء beginnings "
    "اصدارات الاصدارات إصدارات الإصدارات "
    # QADFIX54 (QAD 2026-11-29 case 11.2, grave): «كتاب تاريخ عن النازية نفسها» — «نفسها / ذاتها» (itself) point back at the subject, they are
    # no word of it; and «صعود النازية للحكم» is Nazism, as «بدايات» above («صعود الأمم» stays «الأمم»)
    "نفسها نفسه نفسهم ذاتها ذاته بذاتها بذاته itself صعود الصعود "
    # QADFIX55 (QAD 2026-11-30 case 45.1, grave): «قصص قصيرة جدًا، القصة صفحة أو صفحتين» — «صفحتين» became the subject and emptied the
    # answer: how long a book or a story is (its pages, lines, words) is a length, never what it is about
    "صفحه صفحتين صفحتان صفحات الصفحه الصفحات بصفحه بصفحتين سطر سطرين سطور اسطر كلمه كلمتين page pages lines "
    # (case 6.2) the angle a book takes on its subject — «من وجهة نظر أصحابها / مؤيديها / المدافعين عنها / من الداخل» — is no word of it
    "وجهه نظر منظور زاويه مؤيدي مؤيديها مؤيديه المؤيدين مؤيدين انصار انصارها انصاره اصحابها اصحابه المدافعين مدافعين ينتقدها ينتقده "
    "ينتقد ينتقدون يعرضها يعرضه يشرحها يشرحه الداخل بقلم perspective viewpoint supporters advocates critics "
    # QADFIX56 (QAD 2026-12-01 case 35.1, minor): «كلاسيكية فرنسية … وحجمها معقول» → «ما لقينا كتابًا عن «معقول»»: how big a book is and
    # whether that is reasonable is a length, never a subject; (case 42.1) «بتوثيق علمي» → «ثبت علمي»: how carefully a book is sourced is
    # how it is written, never what it is about
    "معقول معقوله المعقول حجم حجمها حجمه الحجم بحجم وحجمها وحجمه وحجم بحجمها ومعقول مناسب مناسبه المناسب متوسط متوسطه reasonable size sized "
    "توثيق التوثيق بتوثيق موثق موثقه الموثق بالمصادر رصين رصينه documented sourced").split()}
# «حائزة على نوبل»، «أخذ جائزة»: the award words only say «a prize»; the prize's name is the subject
# (library trial, 2026-10-08)
AWARD_WORDS = {normalize(w) for w in (
    "جائزه جائزة جوائز الجائزه الجوائز بجائزه بالجائزه حائز حائزه الحائز الحائزه حايز فائز فائزه الفائز "
    "الفائزه فاز فازت حاصل حاصله الحاصل اخذ اخذت نال نالت award awards prize prizes winning won winner").split()}
_STOP |= AWARD_WORDS
_AWARD_STEMS = {"جائزه", "جوائز", "prize", "award"}
# «البوكر» in our summaries also means poker; the Arabic Booker is written out as its full name
_IPAF = "الجائزه العالميه للروايه العربيه"
_cache = {"key": None, "at": 0.0, "index": None}
# QADFIX41 (QAD 2026-11-16 cases 36.1–36.2, medium): «كتاب ميسّر يعرّفني بالفلسفة الوجودية» → «الوجود والعدم» (مصطفى محمود) and a book on
# Deleuze («الوجود والاختلاف»), then «لفيلسوف وجودي نفسه» → Vetlesen / Cioran, while Camus («أسطورة سيزيف»، «الغريب»), Sartre and Yalom
# («العلاج النفسي الوجودي») are in stock: the school's adjective is not cut to «الوجود» (being), and the books of its own philosophers
# carry the school among their subjects (their author's name is in no title or summary)
_KEEP_ADJ41 = {normalize(w) for w in ("وجودي", "وجوديه")}
_SCHOOL_AUTHORS41 = {
    "وجوديه": tuple(normalize(n) for n in (
        "سارتر", "كامو", "كيركغارد", "كيركجارد", "كيركيغارد", "كيركغور", "كيرككورد", "ياسبرز", "دي بوفوار", "بوفوار", "يالوم",
        "sartre", "camus", "kierkegaard", "jaspers", "beauvoir", "yalom")),
}
_SCHOOL_TOKENS41 = {"وجوديه": {normalize(w) for w in ("وجوديه", "الوجوديه", "وجودي", "الوجودي")}}
_SCHOOL_RX41 = {k: re.compile(r"(?:^| )(?:" + "|".join(re.escape(n) for n in v) + r")(?= |$)") for k, v in _SCHOOL_AUTHORS41.items()}
# «الفلسفة الوجودية» / «المذهب الوجودي»: the word «philosophy / school» before a school's adjective is the frame, not the subject
_SCHOOL_FRAME41 = {normalize(w) for w in "فلسفه الفلسفه بالفلسفه مذهب المذهب مدرسه المدرسه تيار التيار philosophy".split()}
# QADFIX41 (QAD 2026-11-16 case 41.1, grave): «الملك عبدالعزيز» (joined) and the titles' «عهد الملك عبد العزيز» (apart) never met: a
# name made with «عبد» is read in both spellings
_ABD41 = re.compile(r"(?:^| )[وبلف]?(عبد) (ال\S{2,})(?= |$)")
_ABD_JOINED41 = re.compile(r"^[وبلف]?عبد(ال\S{2,})$")
# QADFIX42: «عمر بن عبد العزيز»، «أسماء بنت أبي بكر», "Umar ibn Abd al-Aziz" — a person's name, never cut to one of its words
_PERSON42 = re.compile(r" (?!(?:قهوه|حبوب|coffee) )\S{2,} (?:بن|بنت|ibn|bin|bint) \S{2,} ")
# QADFIX48 (QAD 2026-11-23 case 43.2): «ثريلر نفسي، للولد عمره ١٢» → «نفسي» searched as a subject → a life-skills set («مهارات … نفسك»)
_KIND_PSY48 = re.compile(r"^(?:روايه |روايات |قصه |قصص |فيلم )?(?:ال)?(?:ثريلر|تشويق|اثاره|رعب|غموض|دراما|اكشن|thriller|horror|suspense|drama|mystery)"
                         r" (?:ال)?(?:نفسي|نفسيه|نفساني|psychological)$|^psychological (?:thriller|horror|suspense|drama)s?$")
_METHOD56 = re.compile(r"^(?:ب|و)?(?:ال)?(?:توثيق|منهج|منهجيه|اسلوب|طريقه|بحث|دراسه|طرح|كتابه|لغه) (?:\S+ )?(?:ال)?(?:علمي|علميه|اكاديمي|اكاديميه|موثق|موثقه|رصين|رصينه|محكم|محكمه)$"
                       r"|^(?:ال)?(?:علمي|علميه|اكاديمي|اكاديميه) (?:ال)?(?:موثق|موثقه|رصين|رصينه)$|^(?:scholarly|academic|well documented|well sourced)$")
_HONORIFIC48 = {normalize(w) for w in "الإمام الامام إمام امام الشيخ شيخ الأمير الامير أمير امير السلطان سلطان الخليفة الخليفه".split()}
# «ملوك الطوائف»، «عصر الطوائف»: an era named by its rulers (QADFIX42, case 29.2)
_ERA_NO_CUT42 = re.compile(r" (?:ملوك|دول|دويلات|ممالك|عصر|عهد|زمن) (?:ال)?طوائف "
                           # DECIDE1118 (QADFIX42 (c)): «عصر المرابطين»، «الخلافة العباسية» — never cut to «عصر» / «الخلافه»
                           r"| [وبل]?(?:ال)?(?:عصر|عهد|زمن|دوله|دول|خلافه|حقبه|فتره|ايام|تاريخ|حكم|سلطنه|بني) [وبل]?(?:ال)?"
                           r"(?:مرابط|موحد|مملوك|مماليك|عباس|اموي|اميه|فاطمي|عثماني)\S* ")


def _abd_tokens41(norm_text):
    """QADFIX41: «عبد العزيز» -> the forms of «عبدالعزيز» too; «عبدالعزيز» -> «عبد» and the forms of «العزيز» too."""
    out = set()
    for m in _ABD41.finditer(norm_text):
        out |= {m.group(1) + m.group(2)}
    for w in norm_text.split():
        m = _ABD_JOINED41.match(w)
        if m:
            out |= {"عبد", m.group(1), strip_al(m.group(1)), w[w.index("عبد"):]}
    return out


_RECIPE52 = {normalize(w) for w in ("وصفة وصفه وصفات الوصفة الوصفه الوصفات بالوصفات للوصفات بوصفات ووصفات والوصفات لوصفات فوصفات "
                                    "ووصفة ووصفه").split()}


def stems(word, kaf=True):
    """Forms a word may take in the catalog: without «ال», one attached prefix letter, or a short
    possessive/feminine/plural ending («وقتي» ~ «الوقت», «للتسويف» ~ «التسويف», «اندلسي» ~ «اندلس»).
    kaf=False (a summary's words, QADFIX39 #4): «كحيوان» / «كالحيوان» is a likeness («يُعامل كحيوان»), not the word itself."""
    w = normalize(word).strip()
    # QADFIX50 (INBOX1124): «النائجين» is «الناجين» written with a hamza (a closed list of such typings)
    w = TYPO50.get(w, w)
    if w in _RECIPE52:
        # QADFIX52 (QAD 2026-11-27 case 9.2, medium): «كتاب وصفات طبخ» → «البرق والبريد…» and «شهرزاد أميركا اللاتينية»: «وصفات» (recipes) was
        # cut to «وصف» (a description) and «صفات» (qualities) — words of any summary. A recipe is only a recipe
        return {"وصفه", "وصفات", "الوصفه", "الوصفات"}
    out = {w, strip_al(w)}
    for pre in ("وال", "بال", "فال", "كال", "لل"):
        if pre == "كال" and not kaf:
            continue
        if w.startswith(pre) and len(w) > len(pre) + 2:
            out.add(w[len(pre):])
    # (QADFIX39 #5: the «ف» of «فروسية» is the root's own letter — not «روسية», Russian)
    if len(w) > 4 and w[0] in ("وفبلك" if kaf else "وفبل") and not w.startswith("فروسي") and w not in _KEEP_ADJ41:
        out.add(strip_al(w[1:]))
    for v in list(out):
        for suf in ("يه", "يات", "ات", "ين", "ون", "ها", "هم", "ي"):  # not «ه»: «الغربة» is not «الغرب»
            # the adjective ending needs a longer stem: «الأندلسي» ~ «الأندلس», but «المالي» is not «المال»
            least = 4 if suf in ("ي", "يه") else 3
            if suf in ("ي", "يه") and strip_al(v) in _KEEP_ADJ41:
                continue   # QADFIX41 (case 36.1): «الوجودية» (existentialism) is not «الوجود» (being)
            if v.endswith(suf) and len(strip_al(v)) - len(suf) >= least:
                out.add(v[:-len(suf)])
        # QADFIX41 (QAD 2026-11-16 case 15.1, grave): «يحب يفك الشفرات والرموز» → «ما لقيت» while «جورج والشفرة المنيعة» is in stock:
        # a feminine plural in «ات» is also its singular in «ة» («الشفرات» ~ «الشفرة»، «الكلمات» ~ «الكلمة»)
        if v.endswith("ات") and len(strip_al(v)) - 2 >= 3:
            out.add(v[:-2] + "ه")
    # QADFIX21 (QAD 2026-10-26, case 9.1): «قصة فيها قطط» and the title «حكايات القط الشقي» — a two-letter word written with
    # «ال» («القط») and the plural of a doubled root («قطط») meet on the two letters; a bare two-letter word stays out
    two = {strip_al(w)} if w.startswith("ال") and len(strip_al(w)) == 2 else set()
    two |= {v[:2] for v in out if len(v) == 3 and v[1] == v[2] and not v.startswith("ال")}
    # QADFIX56 (QAD 2026-12-01 cases 46.2, 1.1): «والقط» (a prefix before «ال» on a two-letter word) is «القط» too; and an animal's
    # feminine, plural or pet form is the animal («قطة / قطط / القط»، «الدببة / دبدوب / الدب») — a closed list
    for pre in ("وال", "بال", "فال", "كال", "لل"):
        if (pre != "كال" or kaf) and w.startswith(pre) and len(w) - len(pre) == 2:
            two.add(w[len(pre):])
    for v in list(out):
        _a56 = ANIMAL56.get(strip_al(v))
        if _a56:
            (two if len(_a56) == 2 else out).add(_a56)
    # QADFIX44 (QAD 2026-11-19 case 7.2, grave; the 11-16 15.1 family): «شي عن النمل أو النحل» → «ما لقينا … ولا قريبًا» while «نملة سليمان»
    # is in stock: a collective noun of creatures and plants is also its singular in «ة» («النمل» ~ «نملة»، «النحل» ~ «نحلة»، «الشجر» ~
    # «شجرة»). A closed list only — a bare «ه» is never cut or added («الغربة» is not «الغرب»)
    for v in list(out):
        s = strip_al(v)
        if s in COLLECTIVE44:
            out.add(s + "ه")
        elif s.endswith("ه") and s[:-1] in COLLECTIVE44:
            out.add(s[:-1])
        # QADFIX47 (QAD 2026-11-22 case 18.1, medium): «تحب قصص الرحلات والكنوز» → «ما لقيت كتابًا واضحًا عن الكنوز» while «قصة الباحثين عن
        # الكنز» (2715) and «جورج والبحث عن الكنز الكوني» (5195) are in stock: a broken plural is also its singular, and the singular its
        # plural. A closed list only (no pattern: «عجوز» is not a plural of «عجز»)
        if s in BROKEN47:
            out.add(BROKEN47[s])
        elif s in _BROKEN47_SING:
            out |= _BROKEN47_SING[s]
        # QADFIX49 (QAD 2026-11-24 case 49.1, grave; back from 11-23 49.1): «كتاب عن التراث النجدي» → Palestinian embroidery while «أحوال
        # المرأة النجدية»، «رحلة الحج النجدية»، «رحلة إلى نجد»، «تاريخ نجد الحديث» are in stock: the place's adjective is the place. The
        # three-letter places (and the irregular ones) are a closed list; longer ones are cut by the «ي / ية» ending above
        if s in NISBA49:
            out.add(NISBA49[s])
    # QADFIX50 (QAD 2026-11-25 cases 37.1 / 37.3, medium): «بنتي في الروضة مهووسة بالأميرات» → «سيف الدولة الحمداني» («سيرة الأمير»): a
    # princess (a queen, a sultana) is never her masculine — «أميرة / أميرات» does not reach «أمير / أمراء»
    _fem = {strip_al(v) for v in out} & set(FEMININE50)
    if _fem:
        _masc = {m for f in _fem for m in FEMININE50[f]}
        out = {v for v in out if strip_al(v) not in _masc}
    return {v for v in out if len(v) >= 3} | two


# QADFIX56 (cases 46.2, 1.1): an animal's feminine / plural / pet form (normalized, without «ال») -> the animal (normalized)
ANIMAL56 = {normalize(k): normalize(v) for k, v in {
    "قطة": "قط", "قطط": "قط", "قطوة": "قط", "قطو": "قط", "قطوه": "قط", "بسة": "قط", "بسس": "قط", "قطيطة": "قط", "قطيط": "قط",
    "دببة": "دب", "دبدوب": "دب", "دبة": "دب", "دبب": "دب", "كلبة": "كلب", "جرو": "كلب", "جراء": "كلب", "أرانب": "أرنب", "أرنبة": "أرنب",
    "خيول": "حصان", "أحصنة": "حصان", "ثعالب": "ثعلب", "ذئبة": "ذئب", "فيلة": "فيل", "أفيال": "فيل",
    "لبوة": "أسد", "دلافين": "دلفين", "قرود": "قرد", "قردة": "قرد", "سلاحف": "سلحفاة", "ضفادع": "ضفدع", "فئران": "فأر",
    "فأرة": "فأر", "بطريق": "بطريق", "بطاريق": "بطريق", "عصافير": "عصفور", "نمور": "نمر", "ديناصورات": "ديناصور",
}.items() if normalize(k) != normalize(v)}


TYPO50 = {normalize(k): normalize(v) for k, v in {
    "النائجين": "الناجين", "النائجون": "الناجون", "نائجين": "ناجين", "نائجون": "ناجون", "للنائجين": "للناجين", "والنائجين": "والناجين",
    "النائجيين": "الناجين", "النايجين": "الناجين"}.items()}


FEMININE50 = {normalize(k): {normalize(x) for x in v.split()} for k, v in {
    "أميرة": "أمير أمراء", "ملكة": "ملك ملوك", "سلطانة": "سلطان سلاطين", "شيخة": "شيخ شيوخ"}.items()}


# QADFIX49 (case 49.1): a place's adjective (normalized, without «ال») -> the place, where the ending rule above cannot cut it (a stem of
# three letters, or an irregular form). Places only, never a common word («مدني» civil, «عربي» the language, «فارسي» a knight are left out),
# and none that is also a common family name in our summaries («المصري»، «الشامي»، «بدوي»، «المكي»، «الحضرمي»، «المقدسي»)
NISBA49 = {normalize(k): normalize(v) for k, v in {
    "نجدي": "نجد", "نجدية": "نجد", "نجديون": "نجد", "نجديين": "نجد", "حساوي": "احساء", "حساوية": "احساء", "أحسائي": "احساء",
    "أحسائية": "احساء", "احسائي": "احساء", "احسائيه": "احساء", "يمني": "يمن", "يمنية": "يمن", "تهامي": "تهامة", "تهامية": "تهامة",
    "ينبعاوي": "ينبع", "حجازية": "حجاز", "جنوبية": "جنوب", "شمالية": "شمال", "قصيمية": "قصيم", "عسيرية": "عسير", "جيزاني": "جيزان",
    "جازانية": "جازان", "جيزانية": "جيزان",
}.items()}
# (QADFIX49: the longer place adjectives — cut by the ending rule in stems() — that are the place in core_word)
PLACE_NISBA49 = {normalize(w) for w in "حجازي حجازية قصيمي قصيمية عسيري عسيرية جازاني جيزاني نجراني نجرانية حائلي حائلية تبوكي "
                 "طائفي طائفية قطيفي قطيفية خليجي خليجية جنوبي جنوبية شمالي شمالية".split()}
# (QADFIX49: describing words that never stand for the subject after their noun: «العادات القديمة» is never «القديمة»)
_ADJ49 = {normalize(w) for w in "قديم قديمة قديمه حديث حديثة حديثه جديد جديدة جديده كبير كبيرة كبيره صغير صغيرة صغيره زمان "
          "عامة عامه خاصة خاصه مختلفة مختلفه مشهور مشهورة مشهوره".split()}


# QADFIX47 (case 18.1): broken plurals (normalized, without «ال») -> their singular (normalized). Words of three letters at least on both
# sides; none that is also another common word («الغاز» gas / riddles, «اسود» lions / black, «جزر» islands / carrots are left out)
BROKEN47 = {normalize(k): normalize(v) for k, v in {
    "كنوز": "كنز", "قصور": "قصر", "أشباح": "شبح", "قلاع": "قلعة", "بحار": "بحر", "جبال": "جبل", "نجوم": "نجم", "كواكب": "كوكب",
    "ملوك": "ملك", "فرسان": "فارس", "قراصنة": "قرصان", "أطفال": "طفل", "وحوش": "وحش", "ذئاب": "ذئب", "طيور": "طير", "كهوف": "كهف",
    "سفن": "سفينة", "أساطير": "أسطورة", "شعوب": "شعب", "مدن": "مدينة", "قرى": "قرية", "بيوت": "بيت", "حروب": "حرب", "جيوش": "جيش",
    "سيوف": "سيف", "رسائل": "رسالة", "عجائب": "عجيبة", "أبطال": "بطل", "أصدقاء": "صديق", "كلاب": "كلب", "تنانين": "تنين",
    "عفاريت": "عفريت", "سحرة": "ساحر", "جواسيس": "جاسوس", "خرائط": "خريطة", "جزائر": "جزيرة", "غابات": "غابة", "صحاري": "صحراء",
    "قبائل": "قبيلة", "فراعنة": "فرعون", "مماليك": "مملوك", "أمراء": "أمير", "أميرات": "أميرة", "قصائد": "قصيدة", "أحلام": "حلم",
    "أشجار": "شجرة", "أنهار": "نهر", "بلدان": "بلد", "شياطين": "شيطان", "ملائكة": "ملاك", "مغارات": "مغارة",
}.items()}
_BROKEN47_SING = {}
for _p47, _s47 in BROKEN47.items():
    _BROKEN47_SING.setdefault(_s47, set()).add(_p47)


# QADFIX44 (case 7.2): collective nouns whose one is written with «ة» (normalized «ه»)
# (not «حمام» bath / pigeons, not «جزر» islands / carrots)
COLLECTIVE44 = frozenset({"نمل", "نحل", "شجر", "ورد", "زهر", "تمر", "بقر", "دجاج", "سمك", "جراد", "ذباب", "بعوض", "نخل", "عشب",
                          "سحاب", "غيم", "بط", "يمام", "نعام", "قمح", "بلح", "تفاح", "برتقال", "ليمون", "موز", "رمان", "زيتون", "بصل"})


def _is_year(w):
    return w.isdigit() and len(w) == 4 and 1800 <= int(w) <= 2099


# QADFIX38 #4 (QAD 2026-11-13 case 2.2, medium): «ودي برواية لي عن الحرب العالمية» → «ما لقيت هنا رواية واضحة عن الحرب العالمية» while
# «وقت للحب ووقت للموت» (subjects «الحرب العالمية الثانية»)، «الجندي الطيب شفيك… في الحرب العالمية»، «العندليب» are in stock: «الحرب» and
# «العالمية» are each too common to be a subject, so the phrase was never searched. A world war is one name: it is read as one word
# (with its order, first / second, when said) in our records and in the visitor's words, Arabic or English
WW_TOKEN = "حربعالميه"
_WW_AR38 = re.compile(r"(?:^| )(?:[وبلفك]|وال|بال|فال|كال|لل|ال)?(?:ال)?حرب (?:ال)?(?:عالميه|كونيه)(?: (?:ال)?(اولي|اولى|اول|ثانيه|ثاني))?(?= |$)"
                      r"|(?:^| )(?:[وبلفك]|وال|بال|لل|ال)?(?:ال)?حربين (?:ال)?(?:عالميتين|كونيتين)(?= |$)")
_WW_EN38 = re.compile(r"(?:^| )(first|second) world war(?= |$)|(?:^| )world war(?: (one|two|i|ii|1|2))?(?= |$)|(?:^| )ww ?(i|ii|1|2)(?= |$)")
_WW_ORD38 = {"اولي": "1", "اولى": "1", "اول": "1", "ثانيه": "2", "ثاني": "2", "first": "1", "second": "2", "one": "1", "two": "2",
             "i": "1", "ii": "2", "1": "1", "2": "2"}


def ww_spans(norm_text):
    """«… خلال الحرب العالمية الثانية …» (normalized) -> [(start, end, "2")]; no order said -> ""; «wwii» -> "2" (QADFIX38 #4)."""
    out = []
    t = norm_text or ""
    for m in _WW_AR38.finditer(t):
        out.append((m.start(), m.end(), _WW_ORD38.get(m.group(1) or "", "")))
    for m in _WW_EN38.finditer(t.lower()):
        g = m.group(1) or m.group(2) or m.group(3)
        out.append((m.start(), m.end(), _WW_ORD38.get((g or "").lower(), "")))
    return out


def ww_tokens(norm_text):
    """The world-war words of a normalized text: {WW_TOKEN} and, with its order, WW_TOKEN + "1" / "2" (QADFIX38 #4)."""
    out = set()
    for _s, _e, o in ww_spans(norm_text):
        out.add(WW_TOKEN)
        if o:
            out.add(WW_TOKEN + o)
    return out


# QADFIX51 (QAD 2026-11-26 case 5.1, grave; the QADFIX50 32 family): «رواية عن ذكاء اصطناعي يعيش مع عائلة ويتعلم يحبهم» → two family novels
# while «Klara and the Sun» (keywords "AI", summary «روبوت») and «مدينة القديس أوغسطين» («أنظمة الذكاء الاصطناعي») are in stock: «ذكاء»
# alone is intelligence of any kind, "AI" is two letters (no word of the index) and «روبوت» never met «الذكاء الاصطناعي». An artificial mind
# — «الذكاء الاصطناعي»، «روبوت / روبوتات»، «إنسان آلي»، «أندرويد»، "AI", "robot", "android", "cyborg" — is one word of the subject, in our
# records and in the visitor's words, as a world war is
AI_TOKEN51 = "ذكاءاصطناعي"
_AI51 = re.compile(r"(?:^| )(?:[وبلفك]|وال|بال|فال|لل|ال)?(?:ال)?ذكاء (?:ال)?اصطناعي(?:ه)?(?= |$)"
                   r"|(?:^| )(?:[وبلفك]|وال|بال|فال|لل|ال)?(?:ال)?(?:روبوت|روبوتات|روبوتا|روبوتين|اندرويد|سايبورغ|سايبورج)(?= |$)"
                   # (only «الإنسان الآلي» with its article: «آلي» normalized is «الي», the same as «إلى»)
                   r"|(?:^| )(?:[وبلفك]|وال|بال|لل|ال)?(?:ال)?(?:انسان|رجل) الالي(?= |$)"
                   r"|(?:^| )(?:ai|artificial intelligence|robot|robots|robotic|android|androids|cyborg|cyborgs)(?= |$)"
                   r"|(?:^| )(?:thinking machines?|machines? that (?:think|thinks|feel|feels))(?= |$)")


# QADFIX52 (QAD 2026-11-27 case 4.1, grave; returned from QADFIX51 5.1): «ابغى قصة عن انسان آلي يحاول يفهم مشاعر البشر» → «ما لقيت» +
# «أمل»: «انسان آلي» without the article was no artificial mind. In the visitor's words only (a record's «يدعو الإنسان إلى محبة الناس» is
# no robot), «آلي» without «ال» (normalized «الي», as «إلى» and «اللي») is read so where neither can be meant: at the end of the words
# (or before «و» / a mark), or with the humans it is set against a few words on («… يفهم مشاعر البشر»); «رحلة الإنسان إلى القمر» stays a
# human. Also «روبوط / ربوت» and a thinking machine («آلة تفكر»، "a machine that thinks")
_AI52V = re.compile(r"(?:^| )(?:[وبلفك]|وال|بال|لل|ال)?(?:انسان|انسانه|رجل|كائن|كاين) (?:الي|اليه|اليين|اليون)(?=\s*(?:$|[،,.؟?!؛:]| و))"
                    r"|(?:^| )(?:[وبلفك]|وال|بال|لل|ال)?(?:انسان|انسانه|رجل|كائن|كاين) (?:الي|اليه|اليين|اليون)"
                    r"(?= (?:[^ ]+ ){0,5}[وبل]?(?:ال)?(?:بشر|بشريه|بشريين|انسان|انسانيه|ناس|اناس)(?:[ ،,.؟?!]|$))"
                    r"|(?:^| )(?:بشر|رجال|اناس|ناس) (?:اليين|اليون)(?= |$)"
                    # (the feminine / plural «آلية / آليين» after a person is never «إلى / اللي»)
                    r"|(?:^| )(?:[وبلفك]|وال|بال|لل|ال)?(?:انسان|انسانه|رجل|كائن|كاين|كائنات) (?:اليه|اليين|اليون|اليات)(?= |$)"
                    r"|(?:^| )(?:[وبلفك]|وال|بال|لل|ال)?(?:روبوط|ربوت|روبت|روبوطات|ربوتات|انسالي|انسالات)(?= |$)"
                    r"|(?:^| )(?:[وبلفك]|ال)?(?:اله|الات|الاله|الالات) (?:تفكر|ذكيه|واعيه|تحس|تشعر|مفكره|عاقله)(?= |$)"
                    r"|(?:^| )(?:thinking machines?|machines? that (?:think|thinks|feel|feels))(?= |$)")


def ai_spans51(norm_text, visitor=False):
    """QADFIX51: the spans of an artificial mind's words in a normalized text (QADFIX52: visitor=True for the visitor's own words, which
    also read «انسان آلي» without the article)."""
    t = (norm_text or "").lower()
    out = [(m.start(), m.end()) for m in _AI51.finditer(t)]
    if visitor:
        out += [(m.start(), m.end()) for m in _AI52V.finditer(t) if not any(s <= m.start() < e for s, e in out)]
    return sorted(out)


def ai_tokens51(norm_text, visitor=False):
    return {AI_TOKEN51} if ai_spans51(norm_text, visitor) else set()


def ai_said51(text):
    """QADFIX51: the text names an artificial mind (a robot, an AI, an android)."""
    return bool(ai_spans51(" ".join(normalize(re.sub(r"[؟?!.،,«»()\-]", " ", str(text or ""))).split()), visitor=True))


# QADFIX39 #5 (QAD 2026-11-14 case 26.1, medium): «كتاب عن تاريخ الخيل العربية وأنسابها» → «أبا الخيل .. النسب- التسمية- الفروع» first
# (a family's genealogy, «يتناول الأنساب»): in «أبا الخيل» / «آل سعود» the word after «أبا» / «آل» is a family's name, not a subject
_FAMILY39 = re.compile(r"(?<![^\s«(\"'])(?:أبا|ابا|آل)\s+[^\s.،,:؛\-–—()«»]+")


def _tokens(text, kaf=True):
    out = set()
    text = _FAMILY39.sub(" ", str(text or ""))   # QADFIX39 #5
    out |= ww_tokens(normalize(str(text or "")))   # QADFIX38 #4
    out |= ai_tokens51(" ".join(normalize(re.sub(r"[\-_/]", " ", str(text or ""))).split()))   # QADFIX51 (case 5.1)
    # «آلموت» (a castle) is not «الموت»: a name written with «آل» keeps a mark so the normalizing of «آ» does
    # not turn it into the article + «موت» (QAD 2026-10-14, case 45)
    text = re.sub(r"(?<![^\s«(\"'])آل(?=[^\s]{3,})", "ءال", str(text or ""))
    out |= _abd_tokens41(" ".join(normalize(text).split()))   # QADFIX41 (case 41.1)
    for w in normalize(text).split():
        if _is_year(w):
            out.add(w)              # «البوكر ٢٠٢٢»: the year is part of the subject
        elif len(w) >= 3 and not w.isdigit():
            out |= stems(w, kaf)
    return out


def _json_words(value):
    try:
        items = json.loads(value) if isinstance(value, str) and value.strip().startswith("[") else [value]
    except ValueError:
        items = [value]
    return " ".join(str(x) for x in items if x)


# QADFIX44 (QAD 2026-11-19 cases 13.1–13.2, medium): «عندكم شي عن عمر المختار؟» → «ألبومات عمر طاهر الساخرة» (the title's «عمر» and the
# summary's «مختارات»), and «عمر المختار» was cut to «عمر»: a person's name — a common given name and a name word with «ال» after it
# («عمر المختار»، «محمد الفاتح»، «خالد الفيصل») — is found only as those words side by side, and never cut to one of them
_RAW44 = {}
_GIVEN44 = {normalize(w) for w in (
    "محمد احمد أحمد محمود مصطفى عمر عمرو علي عثمان خالد صلاح طارق حسن حسين ابراهيم إبراهيم يوسف موسى عيسى سليمان داود سعد سعيد "
    "جمال انور أنور فيصل سلطان زايد معاويه معاوية هارون جعفر حمزه حمزة بلال اسامه أسامة زياد مالك عباس عبيده عبيدة نور "
    "عائشه عائشة خديجه خديجة فاطمه فاطمة زينب مريم اسماء أسماء هند رابعه رابعة ليلى سلمى").split()}


def _raw44(text):
    return " " + " ".join(re.sub(r"[^\w\s]", " ", normalize(text or "")).split()) + " "


def person44(phrase):
    """QADFIX44 (case 13.1): «عمر المختار» -> a regex of the name as its words side by side (a joined «و / ب / ل / ال» allowed), else None."""
    words = normalize(phrase or "").split()
    if len(words) != 2:
        return None
    first = words[0][1:] if words[0][:1] in "وبل" and words[0][1:] in _GIVEN44 else words[0]
    if first not in _GIVEN44 or not words[1].startswith("ال") or len(words[1]) < 5 or _NAME2_43.match(" ".join(words)):
        return None
    return re.compile(r" (?:[وبلفك]|لل|ال|وال|بال)?" + re.escape(first) + r" (?:[وبل])?" + re.escape(words[1]) + r" ")


def person48(phrase):
    """QADFIX48 (case 49.1): «الإمام محمد بن سعود» — a person named with an honorific and «بن / بنت»: a regex of the name without the
    honorific, its words side by side («محمد بن سعود», a joined «و / ب / ل / ال» allowed on the first word; «عبد العزيز» or
    «عبدالعزيز»), else None. Never a book that carries «محمد» in one place and «السعودية» in another."""
    words = normalize(phrase or "").split()
    if len(words) < 4 or words[0] not in _HONORIFIC48 or not _PERSON42.search(" " + " ".join(words[1:]) + " "):
        return None
    rx, k, name = "", 1, words[1:]
    parts = []
    while k <= len(name):
        w = name[k - 1]
        if w == "عبد" and k < len(name):
            parts.append(re.escape(w) + " ?" + re.escape(name[k]))
            k += 2
            continue
        m = _ABD_JOINED41.match(w)
        parts.append(re.escape("عبد") + " ?" + re.escape(m.group(1)) if m else re.escape(w))
        k += 1
    rx = r" (?:[وبلفك]|لل|ال|وال|بال)?" + " ".join(parts) + r" "
    return re.compile(rx)


def index(all_books):
    """{book_id: (title words, subject words, summary words)} and the share of books per word.
    Rebuilt when the catalog size changes or after two minutes."""
    key = len(all_books)
    if _cache["index"] is not None and _cache["key"] == key and time.time() - _cache["at"] < 120:
        return _cache["index"]
    books, counts = {}, {}
    for bid, b in all_books.items():
        title = _tokens(b.get("title"))
        # + the library sheet's keywords (SHELF 2026-10-11, Ibrahim «اعتمد الكلمات المفتاحية للبحث والربط»)
        subj = _tokens(_json_words(b.get("subjects")) + " " + _json_words(b.get("subgenres")) + " " + str(b.get("setting") or "")
                       + " " + _json_words(b.get("keywords")))
        _au41 = " " + " ".join(normalize(str(b.get("author") or "")).split()) + " "
        for _school, _rx in _SCHOOL_RX41.items():
            # QADFIX41 (cases 36.1–36.2): the books of a school's own philosophers carry the school
            if _rx.search(_au41):
                subj = subj | _SCHOOL_TOKENS41[_school]
        # QADFIX39 #4 (QAD 2026-11-14 case 12.3): «بيت العقرب» («يكبر وهو يُعامل كحيوان») was a book «about» animals: in a summary a word
        # with the likeness «ك» in front is not that word
        text = _tokens(str(b.get("summary") or "") + " " + str(b.get("hook") or "") + " " + _json_words(b.get("learning_outcomes")), kaf=False)
        books[bid] = (title, subj, text)
        # QADFIX44 (case 13.1): the words in their order, for a person's name (title + subjects / summary)
        _RAW44[bid] = (_raw44(str(b.get("title") or "") + " | " + _json_words(b.get("subjects")) + " | " + _json_words(b.get("keywords"))),
                       _raw44(str(b.get("summary") or "") + " | " + str(b.get("hook") or "")))
        for w in title | subj | text:
            counts[w] = counts.get(w, 0) + 1
    _cache.update(key=key, at=time.time(), index=(books, counts, max(1, len(all_books))))
    return _cache["index"]


# Words a subject may be written with in our data instead of the visitor's word: «تاريخ اللغة» is
# «حول أصل اللغة» (staff chat 2026-10-11). Only near-equivalents; each side finds the other.
_SAME = [("تاريخ", "اصل", "نشاه", "نشوء", "تطور"),
         # «قصص تعلم الطفل يتنظف / النظافة الشخصية» is «الاستحمام» in the summary of «سلسلة روان وريان» (QAD 2026-10-14, case 11)
         ("نظافه", "النظافه", "استحمام", "الاستحمام", "تنظيف", "يتنظف", "تتنظف", "اغتسال", "الاغتسال", "نظيف"),
         ("اسنان", "الاسنان", "اسنانه", "اسنانها", "فرشاه", "تفريش"),
         # «الغوص على اللؤلؤ أيام زمان» is Steinbeck's «اللؤلؤة» (pearl fishers), not «البحر الميت» (QAD 2026-10-15, case 8)
         ("لؤلؤ", "اللؤلؤ", "لؤلؤه", "اللؤلؤه", "لولو", "اللولو", "غوص", "الغوص", "غواص", "غواصين", "الغواصين", "طواش", "الطواشين"),
         # «تخاف من الظلام» → «خووويف» (a boy who is afraid of everything) (QAD 2026-10-15, case 10.2)
         # «سيرة لعالم أو مخترع»: «اكتشاف الراديوم» in the summary of «التلميذة الخالدة: مدام كوري» (QADFIX4, case 3.2)
         ("مخترع", "المخترع", "مخترعه", "مخترعين", "اختراع", "اختراعات", "اكتشاف", "اكتشافات", "مكتشف", "مكتشفه"),
         # QADFIX5 #11 (QAD 2026-10-17, case 10.2): «عن الفضاء للكبار» — the astronomy books speak of «الكون»
         # («عن هذا الكون الفسيح»، «التصميم العظيم») and were never found under «الفضاء»
         ("فضاء", "الفضاء", "كون", "الكون", "فلك", "الفلك", "فلكي", "فلكيه", "كواكب", "الكواكب", "كوكب", "مجره", "المجره",
          "مجرات", "المجرات", "فضائي", "فضائيه"),
         ("خوف", "الخوف", "خائف", "خايف", "خايفه", "يخاف", "تخاف", "مخاوف", "خوويف", "خووويف", "الخواف", "جبان"),
         # QADFIX6 (QAD 2026-10-18, case 12.1): «يحب الألعاب الإلكترونية / ماينكرافت وفورتنايت» — Ready Player One is a
         # quest inside a virtual game world; the subject «الالكترونيه» alone found nothing
         ("الكترونيه", "الالكترونيه", "فيديو", "الفيديو", "ماينكرافت", "فورتنايت", "بلايستيشن", "قيمز", "جيمز", "قيمر", "جيمر",
          "افتراضي", "الافتراضي", "افتراضيه", "الافتراضيه", "gaming", "gamer", "gamers", "videogame", "videogames", "minecraft", "fortnite", "virtual"),
         # QADFIX7 #6 (QAD 2026-10-19, case 11.1): «أحب الرعب بس مو مرعب مرة» at 15 — «كتاب المقبرة» speaks of ghosts, not «رعب»
         ("رعب", "الرعب", "مرعب", "مرعبه", "مخيف", "مخيفه", "اشباح", "الاشباح", "شبح", "مسكون", "مسكونه", "horror", "ghost", "ghosts", "scary", "haunted"),
         # QADFIX33 #1 (QAD 2026-11-10 case 5.1, grave): «يموت على قصص التنانين والسحر» → «ما لقيت هنا كتابًا واضحًا إنه عن التنانين»
         # while «التنين الأبيض وشخصيات منسية أخرى» (732) is in stock and «جيم الزر» (3221) / «جم الزر» (3223) speak of «مدينة
         # التنانين» / «تنين»: the broken plural «تنانين» is not a stem of «تنين» (stems() gives «تنان»), so each finds the other here
         ("تنين", "التنين", "تنانين", "التنانين", "بالتنانين", "والتنانين", "تنينه", "dragon", "dragons"),
         # QADFIX33 #2 (QAD 2026-11-10 case 25.1, grave): «تحب الجرايم الغامضة وتحليل الأدلة» — a crime or a mystery is written «جريمة /
         # جرائم / جرايم / غموض / محقق / بوليسي / من القاتل» in our summaries and "Mystery / Murder" in the keywords of the English
         # young-adult novels. Before the riddle group below, so that «لغز» keeps that group (a crime word leads to «لغز», not back).
         # («تحقيق» is left out: «تحقيق الأهداف» is achieving, not an inquiry)
         ("جريمه", "الجريمه", "جرائم", "الجرائم", "جرايم", "الجرايم", "جنائي", "جنائيه", "بوليسي", "البوليسي", "بوليسيه",
          "البوليسيه", "غموض", "الغموض", "محقق", "المحقق", "القاتل", "لغز", "اللغز",
          "mystery", "mysteries", "murder", "detective", "whodunit", "crime"),
         # QADFIX7 #7 (case 12): «تحب الألغاز» — the children's books are «لغز كرة القدم»، «لغز المدرسة»
         ("الغاز", "لغز", "اللغز", "لغزا", "الالغاز", "احجيه", "احاجي", "puzzle", "puzzles", "riddle", "riddles"),
         # QADFIX9 (QAD 2026-10-20, case 34.1): «الإدمان على الجوال والسوشال ميديا» — the books say «الإنترنت»، «وسائل
         # التواصل»، «الهواتف الذكية» («استرد حياتك من الإنترنت»، «السطحيون»، «دليل الآباء لوسائل التواصل الاجتماعي»)
         ("جوال", "الجوال", "جوالات", "الجوالات", "هاتف", "الهاتف", "هواتف", "الهواتف", "موبايل", "الموبايل", "سوشال", "السوشال",
          "سوشيال", "السوشيال", "انترنت", "الانترنت", "الإنترنت", "التواصل", "شاشات", "الشاشات", "smartphone", "smartphones",
          "phone", "phones", "internet", "social"),
         # QADFIX9 (case 1.1): «ودي أبطل السهر» — «لماذا ننام»، «نوم هانئ»
         ("نوم", "النوم", "ننام", "ينام", "تنام", "انام", "سهر", "السهر", "ارق", "الارق", "sleep", "insomnia"),
         # QADFIX24 (QAD 2026-10-30, case 31.1): «كيف تشتغل الذاكرة» — the science books speak of the brain and its memories
         # («رحلة استكشاف الدماغ»: «نشوء الأفكار والذكريات»); one way only, so «الدماغ» does not find every memoir of «ذكريات»
         ("ذاكره", "الذاكره", "دماغ", "الدماغ", "memory"),
         # QADFIX25 (QAD 2026-10-31, case 50.2): «الأساطير اليونانية» for a boy of 12 — «الإلياذة: رواية مصورة» (Homer's epic of the
         # Trojan war) was in stock and «ما لقيت كتابًا عن الأساطير اليونانية» was said
         ("اساطير", "الاساطير", "اسطوره", "الاسطوره", "ميثولوجيا", "الميثولوجيا", "ملحمه", "الملحمه", "ملاحم", "الملاحم",
          "الالياذه", "الاوديسه", "هوميروس", "mythology", "myths", "myth"),
         ("يونانيه", "اليونانيه", "يوناني", "اليوناني", "اليونان", "اغريقي", "الاغريقي", "اغريقيه", "الاغريقيه", "الاغريق",
          "طرواده", "هوميروس", "greek", "greece",
          # QADFIX26 (QAD 2026-11-02 case 10.1): «تاريخ الفلسفة اليونانية» — the histories of philosophy speak of its philosophers
          "سقراط", "افلاطون", "ارسطو", "ارسطوطاليس", "هيراقليطس", "فيثاغورس", "socrates", "plato", "aristotle"),
         # QADFIX25 (case 32.1): «كتاب يفيده بالإدارة» for a new manager — the leadership books say «القيادة» / "Leaders"
         ("اداره", "الاداره", "بالاداره", "اداري", "الاداري", "قياده", "القياده", "قائد", "القائد", "قاده", "القاده",
          "management", "manager", "managers", "leadership", "leaders", "leader"),
         # QADFIX26 (QAD 2026-11-03 case 36.1, grave): «أبوي يحب سير الخلفاء» — «عمر بن عبد العزيز: خامس الخلفاء» and «الفاروق عمر»
         # speak of «خلافته» / «الخليفة الثاني» (the broken plural is not a stem of the singular); without this the title word
         # alone was taken for another meaning and «ما لقيت» was said
         ("خلفاء", "الخلفاء", "الخليفه", "خلافته", "الخلافه", "caliph", "caliphs", "caliphate"),
         # QADFIX26 (QAD 2026-11-01 case 32, grave): «كيف سقطت غرناطة» — a history of al-Andalus tells it («مختصر تاريخ الأندلس»);
         # its cities lead to al-Andalus, not the other way round (one way, below)
         ("اندلس", "الاندلس", "اندلسي", "الاندلسي", "اندلسيه", "الاندلسيه", "غرناطه", "قرطبه", "اشبيليه", "طليطله", "andalus",
          "andalusia", "granada"),
         # QADFIX39 #2 (QAD 2026-11-14 case 7.2, medium): «رواية تاريخية عن مصر أيام الرهبان والكنيسة القديمة» → «ما لقيت هنا رواية واضحة
         # عن هالموضوع» while «خالتي صفية والدير» (subjects «ثأر في صعيد مصر ودير قبطي»)، «سيرة القبطية» and «البشموري» (الأقباط، الكنيسة) are
         # in stock: monks, a monastery, a church and the Copts are one subject in our records (the Christian monastic / church life)
         ("رهبان", "الرهبان", "راهب", "الراهب", "راهبه", "الراهبه", "راهبات", "الراهبات", "رهبنه", "الرهبنه", "رهبانيه", "الرهبانيه",
          "دير", "الدير", "اديره", "الاديره", "اديار", "الاديار", "كنيسه", "الكنيسه", "كنائس", "الكنائس", "قبطي", "القبطي", "قبطيه",
          "القبطيه", "اقباط", "الاقباط", "monk", "monks", "monastery", "monasteries", "nun", "nuns", "church", "coptic", "copts"),
         # QADFIX39 #5 (QAD 2026-11-14 case 26.1): «تاريخ الخيل العربية وأنسابها» — «The Arabian Horse» says «الحصان العربي», «فروسية» says
         # «الخيل»: horses are one subject («الفرس» is left out: it is also the Persians; «فروسية» keeps its «ف», see stems())
         ("خيل", "الخيل", "خيول", "الخيول", "حصان", "الحصان", "احصنه", "الاحصنه", "فروسيه", "الفروسيه", "horse", "horses", "equine"),
         # QADFIX29 #3 (QAD 2026-11-06 case 8.2, grave): «وعن الحيوانات البحرية؟» for a boy of 5 → «ما لقيت كتابًا متوفرًا عن الحيوانات
         # البحرية» while «سمكة قوس قزح» («أسماك المحيط»)، «كلماتي الأولى - البحر» and «رحلة حص البحر» are in stock: «البحرية» has no
         # stem «بحر» (a three-letter root keeps its «يه»), and the books say the sea, the ocean, a fish. The fish words lead to the sea,
         # not the other way round (one way, below)
         ("بحر", "البحر", "بحري", "البحري", "بحريه", "البحريه", "بحار", "البحار", "محيط", "المحيط", "محيطات", "المحيطات",
          "اسماك", "الاسماك", "سمكه", "السمكه", "سمك", "السمك", "حوت", "الحوت", "حيتان", "الحيتان", "دلفين", "الدلفين",
          "sea", "ocean", "oceans", "marine", "fish"),
         # QADFIX41 (QAD 2026-11-16 case 36.1): existentialism in its forms (its philosophers' books carry it, see index())
         ("وجوديه", "الوجوديه", "وجودي", "الوجودي", "existentialism", "existentialist", "existential"),
         # QADFIX41 (QAD 2026-11-16 case 41.1, grave): «تأسيس المملكة» → «ما عندي تفاصيل كافية» while «ملاحم الدولة السعودية: التأسيس…» is in
         # stock: here «المملكة» is Saudi Arabia, written «السعودية» in our titles (one way: «السعودية» does not lead to every kingdom)
         ("مملكه", "المملكه", "سعوديه", "السعوديه", "saudi"),
         # QADFIX51 (QAD 2026-11-26 case 27.2, medium): «شي عن تاريخ المطبخ أو الأكل الشعبي؟» → «ما لقيت» + two histories of books while
         # «100 مليون عام من الطعام» («مطابخ الشعوب»)، «إضرام النيران - الطبخ الذي جعل منا بشرا» and «أنثروبولوجيا الطعام والجسد» are in
         # stock: the kitchen, cooking, food and dishes are one subject in our records («الأكل» leads to them one way only: «أكل» is also a
         # verb of any summary)
         ("طعام", "الطعام", "اطعمه", "الاطعمه", "طبخ", "الطبخ", "طهي", "الطهي", "مطبخ", "المطبخ", "مطابخ", "المطابخ", "ماكولات",
          "الماكولات", "اكلات", "الاكلات", "غذاء", "الغذاء", "اكل", "الاكل", "food", "cooking", "cuisine", "culinary"),
         # QADFIX51 (QAD 2026-11-26 case 36.2, grave): «تبي شي رومانسي او عن المدرسة» for a girl at high school who reads manga → «مدرسة
         # الحمقى» and «تاريخ المدرسة النصرية بغرناطة» while «I Wanna Be Your Girl Vol. 1» (keywords "Romance", "High-school") is in stock:
         # school life is written «المدرسة / الثانوية / طالبات / تلاميذ» and "school" in our English keywords
         ("مدرسه", "المدرسه", "مدارس", "المدارس", "مدرسي", "المدرسي", "مدرسيه", "المدرسيه", "ثانويه", "الثانويه", "تلاميذ", "التلاميذ",
          "تلميذ", "التلميذ", "تلميذه", "التلميذه", "طالبات", "الطالبات", "school", "schools", "schoolgirl", "schoolboy", "highschool",
          "classmates"),
         # QADFIX53 (QAD 2026-11-28 case 13.3, minor): «طيب كتب عن هتلر؟» after Stalingrad → «ما لقيت … ولا قريب منه» while «هندسة الروح
         # النازية» (keywords «نازية»، «دكتاتورية») is in stock: Hitler and Nazism are one subject in our records
         ("هتلر", "لهتلر", "نازيه", "النازيه", "نازي", "النازي", "نازيين", "النازيين", "نازيون", "النازيون", "الرايخ", "hitler", "nazi",
          "nazis", "nazism"),
         # QADFIX54 (QAD 2026-11-29 case 16.1, minor): «بنوتي بالصف الأول تعشق القطط والأرانب» → one card while «ملصقات فوم: القطّة» (1838) and
         # «أليس في بلاد العجائب» (the white rabbit) are in stock: the broken plurals «قطط / أرانب» are no stems of «قطة / أرنب»
         ("قطط", "القطط", "قطه", "القطه", "قط", "القط", "بسه", "البسه", "بساس", "cat", "cats", "kitten", "kittens"),
         ("ارانب", "الارانب", "ارنب", "الارنب", "ارنبه", "الارنبه", "rabbit", "rabbits", "bunny", "bunnies"),
         # QADFIX55 (QAD 2026-11-30 case 6.2, grave): «وفيه كتاب يعرضها من وجهة نظر أصحابها» about communism → philosophy books while Garaudy's
         # «ماركسية القرن العشرين» (4146) and «قراءة ماركس» (532) are in stock: communism, Marxism and Marx are one subject in our records
         ("شيوعيه", "الشيوعيه", "شيوعي", "الشيوعي", "شيوعيين", "الشيوعيين", "شيوعيون", "الشيوعيون", "ماركسيه", "الماركسيه", "ماركسي",
          "الماركسي", "ماركسيين", "الماركسيين", "ماركس", "communism", "communist", "communists", "marxism", "marxist", "marx"),
         # (case 28.1) spices are one word in our records («التوابل» = «البهارات»); the old trade routes: CONCEPT54 below
         ("توابل", "التوابل", "بهارات", "البهارات", "spices", "spice")]
# QADFIX9 (QAD 2026-10-20, case 41.1): words that lead to a group but that the group does not lead to — «ماينكرافت»
# must not find «المراسلة الإلكترونية» in the summary of «رسالة في قارورة»; «الألعاب الإلكترونية» still finds the games
_ONE_WAY = {normalize(w) for w in ("الكترونيه", "الالكترونيه", "فيديو", "الفيديو", "افتراضي", "الافتراضي", "افتراضيه",
                                    "الافتراضيه", "virtual", "التواصل", "social", "phone", "phones",
                                    "ذاكره", "الذاكره", "memory",
                                    "غرناطه", "قرطبه", "اشبيليه", "طليطله", "granada",
                                    # QADFIX29 #3: a fish is a sea animal; «البحر» does not lead to every fish of a title
                                    "اسماك", "الاسماك", "سمكه", "السمكه", "سمك", "السمك", "حوت", "الحوت", "حيتان", "الحيتان",
                                    "دلفين", "الدلفين", "fish",
                                    "مملكه", "المملكه",   # QADFIX41: «المملكة» leads to «السعودية», not back
                                    "اكل", "الاكل", "اكلات", "الاكلات", "غذاء", "الغذاء")}   # QADFIX51 (27.2): «الأكل» leads to the food books, not back
_SAME_AS = {}
for _group in _SAME:
    for _w in _group:
        _k = normalize(_w)
        _SAME_AS[_k] = {normalize(x) for x in _group if _k in _ONE_WAY or normalize(x) not in _ONE_WAY or normalize(x) == _k}
# QADFIX51 (QAD 2026-11-26 case 35.1, medium): «ولدي عمره ٧ يحب الحشرات والعناكب» → «ما لقينا… ولا قريبًا منه» while «نملة سليمان» is in
# stock: a field's name leads to its members (insects → the ant, the bee, the butterfly, the spider …), never one member to another
# («كتاب عن النحل» is no book on ants). A closed list
FIELD51 = {
    ("حشرات", "الحشرات", "حشره", "الحشره", "insects", "insect", "bugs"):
        ("نمل", "النمل", "نمله", "النمله", "نحل", "النحل", "نحله", "النحله", "فراشه", "الفراشه", "فراشات", "الفراشات", "عنكبوت",
         "العنكبوت", "عناكب", "العناكب", "خنفساء", "الخنفساء", "خنافس", "الخنافس", "جراد", "الجراد", "جراده", "يرقه", "اليرقه", "يرقات",
         "يعسوب", "اليعسوب", "دعسوقه", "الدعسوقه", "صرصور", "الصرصور", "ذبابه", "الذبابه", "بعوضه", "البعوضه", "يراعه", "اليراعه",
         "ant", "ants", "bee", "bees", "butterfly", "butterflies", "spider", "spiders", "beetle", "beetles", "caterpillar", "ladybug"),
    ("عناكب", "العناكب", "عنكبوت", "العنكبوت", "spiders", "spider"): ("عنكبوت", "العنكبوت", "عناكب", "العناكب", "spider", "spiders"),
}
for _gen51, _mem51 in FIELD51.items():
    for _g51 in _gen51:
        _SAME_AS.setdefault(normalize(_g51), set()).update({normalize(x) for x in _gen51 + _mem51})
# QADFIX54 (QAD 2026-11-29 case 28.1, grave): «ليش الأسعار ترتفع؟ أبي كتاب يفهمني التضخم» → a Thomas Mann story («زمن التضخم» in its
# summary) while «الاقتصاد كما أشرحه لابنتي» (5806) is in stock: a concept of a field leads to the field itself (inflation → economics),
# never the field to every concept of it (the field is searched beside the concept: field54). A closed list
CONCEPT54 = {
    "الاقتصاد": {normalize(w) for w in ("تضخم التضخم ركود الركود كساد الكساد بطاله البطاله بورصه البورصه انكماش الانكماش "
                                        "inflation recession deflation unemployment").split()},
}
_CONCEPT_RX54 = {f: re.compile(r"(?:^| )[وبلف]?(?:" + "|".join(sorted((re.escape(w) for w in ws if " " not in w), key=len, reverse=True)) + r")(?= |$)"
                               r"|سعر (?:ال)?فائده|اسعار (?:ال)?فائده|(?:ال)?عرض والطلب|interest rates?|stock market")
                 for f, ws in CONCEPT54.items()}


def field54(phrase):
    """«التضخم»، «ارتفاع الأسعار والتضخم»، "inflation" -> «الاقتصاد» (the field the concept belongs to), else None."""
    t = " " + " ".join(normalize(phrase or "").lower().split()) + " "
    for f, rx in _CONCEPT_RX54.items():
        if rx.search(t) and " " + normalize(f) + " " not in t:
            return f
    if _TRADE55.search(t) and " طريق الحرير " not in t:
        return "طريق الحرير"
    return None


# QADFIX55 (QAD 2026-11-30 case 28.1, grave): «كتاب يحكي قصة البهارات وطرق التجارة القديمة» → «لم أجد» + an unrelated book while 608
# «التاريخ الكامل لطريق الحرير» is in stock: the old trade routes and their goods (spices, incense, silk) lead to the silk road, the
# route our records name (searched beside the words said, one way)
_TRADE55 = re.compile(r" (?:[وب]?(?:ال)?(?:طرق|طريق|دروب|درب|مسارات|خطوط) (?:ال)?(?:تجاره|تجاريه|التجاره|التجاريه|القوافل|التوابل|البهارات|البخور)"
                      r"|[وب]?(?:ال)?تجاره (?:ال)?(?:توابل|بهارات|بخور|حرير|البحريه القديمه|القديمه|العالميه القديمه)"
                      r"|(?:ancient |old )?trade routes?|spice (?:trade|routes?|road)|incense route) ")


# QADFIX34 #2 (QAD 2026-11-11 case 29.1, grave): «رواية تدور في زمن العثمانيين بدون حروب» → «ما عندي حاليًا رواية…» while «الدرويش
# والموت» («البوسنة في العهد العثماني») and «الفتى المتيم والمعلم» are in stock: «العصر العثماني» needed the word «العصر» in the book
# too, and only «عذراء قريش» («مقتل عثمان») had both. The word naming a span of time («عصر / عهد / زمن / أيام / حقبة / فترة») before
# the name of that time is the frame, not the subject: with another word in the subject it is not required
_TIME_FRAME = {normalize(w) for w in ("عصر العصر عهد العهد زمن الزمن زمان الزمان ايام الايام حقبه الحقبه فتره الفتره era period times "
                                      "age days reign").split()}
# QADFIX35 #2 (QAD 2026-11-12 case 12.2, grave): «رواية لي عن الريف والفلاحين» → the subject «حياة الفلاحين» needed «حياة» in the book too
# («الأرض» says «الفلاحين» and «الريف», not «حياة»): «حياة / عيشة / معيشة» before a plural of people («الفلاحين / الصيادين / المهاجرين») is
# the frame, not the subject
_LIFE_FRAME35 = {normalize(w) for w in "حياه الحياه عيشه معيشه life lives".split()}


# QADFIX35 (QAD 2026-11-12 case 47.1, medium): «أبا كتاب أتعلم منه كتابة خط الرقعة بروحي» → chess and Go novels («تعلّم لعبة») while
# «رؤية فنية معاصرة للخط العربي» is in stock: a style of Arabic calligraphy («خط الرقعة / النسخ / الثلث / الديواني / الكوفي») is looked
# for as Arabic calligraphy itself («الخط العربي»)
_CALLI35 = re.compile(r"^(?:ال)?خط (?:ال)?(?:رقعه|نسخ|ثلث|ديواني|كوفي|فارسي|مغربي|تعليق)$")


# QADFIX43 (QAD 2026-11-18 case 48.1, medium): «ودي بروايه فيها روبوتات وسفن فظاء ومستقبل» → «ما لقيت رواية عن سفن الفضاء» while «كوكب
# القردة» (a spaceship lands on a planet) and «أغنية من أجل ليا» (keywords «فضاء») are in stock: «سفن / سفينة / مركبة الفضاء» needed «سفن»
# in the book too. A ship / craft / trip of space is space itself (its group: الفضاء، الكون، الكواكب …); «فظاء» is the same word misspelt
_SPACESHIP43 = re.compile(r"^(?:[وب]?(?:ال)?(?:سفن|سفينه|سفينة|مركبه|مركبة|مركبات|مكوك|مكوكات|رحلات|رحله|رحلة) (?:ال)?(?:فضاء|فظاء|فضائيه|فضائية|فضائي)"
                          r"|[وب]?(?:ال)?(?:فظاء|الفظاء)|space ?ships?|spacecrafts?|space travel|space flight)$")


def content_words(phrase):
    """Every word of a subject that carries meaning, each as its accepted forms."""
    if _CALLI35.search(" ".join(normalize(phrase or "").split())):
        phrase = "الخط العربي"   # QADFIX35 (case 47.1)
    if _SPACESHIP43.search(" ".join(normalize(phrase or "").split()).lower()):
        phrase = "الفضاء"   # QADFIX43 (case 48.1)
    if _KIND_PSY48.match(" ".join(normalize(phrase or "").split()).lower()):
        return []   # QADFIX48 (case 43.2): «ثريلر نفسي» is a kind of story (the subgenre), never the subject «نفسي»
    if _METHOD56.match(" ".join(normalize(phrase or "").split()).lower()):
        return []   # QADFIX56 (case 42.1): «توثيق علمي»، «بأسلوب علمي رصين» is how a book is written, never the subject «علمي»
    out = []
    _ww = ww_spans(normalize(phrase or ""))
    if _ww:
        # QADFIX38 #4: «الحرب العالمية (الثانية)» is one word of the subject (with its order when said); the rest is read as before
        _np, _cut = normalize(phrase or ""), []
        for s, e, o in sorted(_ww, reverse=True):
            _np = _np[:s] + " " + _np[e:]
            _cut.append({WW_TOKEN + o} if o else {WW_TOKEN})
        out += list(reversed(_cut))
        phrase = _np
    _ai = ai_spans51(" ".join(normalize(phrase or "").split()), visitor=True)   # QADFIX52: the visitor's words
    if _ai:
        # QADFIX51 (case 5.1): an artificial mind is one word of the subject («الذكاء الاصطناعي» ~ "AI" ~ «روبوت»)
        _np = " ".join(normalize(phrase or "").split()).lower()
        for s, e in sorted(_ai, reverse=True):
            _np = _np[:s] + " " + _np[e:]
        out.append({AI_TOKEN51})
        phrase = _np
    _all34 = [w for w in normalize(phrase).split()
              if len(w) >= 3 and w not in _STOP and strip_al(w) not in _STOP and not w.isdigit()]
    # (only before the adjective of a dynasty or an age — «العثماني / العثمانيين / العباسي / الفيكتوري»; «عصر النهضة» keeps both words)
    _framed34 = len(_all34) >= 2 and any(w not in _TIME_FRAME and re.search(r"(?:ي|يه|يين|يون|ian|an)$", w) for w in _all34)
    _pw48 = normalize(phrase).split()
    # QADFIX48 (case 49.1): «الإمام محمد بن سعود»، «الشيخ محمد بن عبد الوهاب» — the honorific before a person's name made with «بن» is no
    # word the book must carry (our summaries write «محمد بن سعود»)
    _hon48 = bool(_pw48) and _pw48[0] in _HONORIFIC48 and bool(_PERSON42.search(" " + " ".join(_pw48[1:]) + " "))
    for _k48, w in enumerate(_pw48):
        if _hon48 and _k48 == 0:
            continue
        if _is_year(w):
            out.append({w})
            continue
        if len(w) < 3 or w in _STOP or strip_al(w) in _STOP or w.isdigit():
            continue
        if _framed34 and w in _TIME_FRAME:
            continue
        if (w in _LIFE_FRAME35 and len(_all34) == 2 and _all34[0] == w
                and re.search(r"(?:ين|ون|ers|men)$", _all34[1]) and _all34[1] not in _LIFE_FRAME35):
            continue   # QADFIX35 #2: «حياة الفلاحين» = «الفلاحين»
        if (w in _SCHOOL_FRAME41 and len(_all34) == 2 and _all34[0] == w and _all34[1] not in _SCHOOL_FRAME41
                and strip_al(_all34[1]) in _KEEP_ADJ41):
            continue   # QADFIX41 (case 36.1): «الفلسفة الوجودية» = «الوجودية» (not «الفلسفة الإسلامية» = «الإسلامية»)
        forms = stems(w)
        for f in list(forms):
            for alt in _SAME_AS.get(f, ()):
                forms |= stems(alt)
        if forms:
            out.append(forms)
    return out


def specific_words(phrase, idx):
    """The words of a subject that can identify a book (not found in a large share of the catalog)."""
    _, counts, total = idx
    return [forms for forms in content_words(phrase)
            if max(counts.get(f, 0) for f in forms) <= COMMON_SHARE * total]


def _variants(phrase):
    """The ways a subject may be written in our data. «البوكر» needs a prize word beside it (poker
    is «البوكر» too) or the Arabic Booker's full name; «حائز على جائزة» alone is any prize."""
    words = normalize(phrase).split()
    years = [w for w in words if _is_year(w)]
    if any("بوكر" in w or w == "booker" for w in words):
        rest = " ".join(w for w in words if "بوكر" not in w and w != "booker")
        return [("booker", rest), ("text", _IPAF + " " + " ".join(years))]
    if not content_words(phrase) and any(w in AWARD_WORDS or strip_al(w) in AWARD_WORDS for w in words):
        return [("award", "")]
    if person44(phrase) or person48(phrase):
        return [("person", phrase)]   # QADFIX44 (case 13.1); QADFIX48 (case 49.1): an honorific + a name with «بن»
    _n43 = _NAME2_43.match(" ".join(words))
    if _n43:
        # QADFIX43 (case 4.1): «صلاح الدين الأيوبي» is also «صلاح الدين» in a title or the book's own subjects
        return [("text", phrase), ("name2", _n43.group(1))]
    return [("text", phrase)]


# QADFIX43 (QAD 2026-11-18 case 4.1, grave family): «عندكم شي عن صلاح الدين الأيوبي؟» missed 963 «صلاح الدين - النسر الأحمر» (no «الأيوبي»
# anywhere in it): a person's name made of a compound first name («X الدين / X الله / X الرحمن») and a family adjective («الأيوبي»، «الأفغاني»)
# is also found by its first two words — only in a title or the book's own subjects, never in a summary alone
_NAME2_43 = re.compile(r"^(\S{3,} (?:الدين|الله|الرحمن)) (ال\S{2,}ي)$")


def _award_in(tokens):
    return bool(tokens & _AWARD_STEMS)


_KIND_WORDS = "انشطه الانشطه نشاط النشاط نشاطات تلوين التلوين لون لوّن ملصقات الملصقات تمارين التمارين متاهات المتاهات كلمات متقاطعه"
_KIND_FORMS = set()
for _w in _KIND_WORDS.split():
    _KIND_FORMS |= {normalize(_w)} | set(stems(normalize(_w)))


# CHATFIX30c (3), real chat c-mvvfgqji (2026-10-30 23:33): «ابغى روايات تاريخية عن الاسلام في اوروبا» offered «مسيرة الفيل»
# (a journey across Europe, nothing of Islam) and missed 3647 «باري» (the Emirate of Bari, Muslims in Italy). A subject IN a
# region is one subject: a book must carry both — the region itself or one of its places — or a place where that subject
# happened in that region (the Islamic places of Europe stand for «الإسلام في أوروبا» on their own).
REGION_PLACES = {
    "اوروبا": ("اسبانيا إسبانيا ايطاليا إيطاليا فرنسا البرتغال اليونان قبرص صقليه صقلية البلقان البوسنه البوسنة سراييفو المانيا "
               "ألمانيا بريطانيا انجلترا إنجلترا روسيا النمسا فيينا المجر بولندا هولندا بلجيكا سويسرا السويد النرويج الدنمارك "
               "البانيا ألبانيا كرواتيا صربيا بلغاريا رومانيا مالطه مالطة لشبونه لشبونة مدريد روما باريس لندن برلين"),
}
REGION_WORDS = {"اوروبا": "اوروبا أوروبا اوروبي أوروبي اوروبيه أوروبية الاوروبيه الأوروبية القاره العجوز europe european"}
# a subject that happened in a region, and the places that stand for it on their own
PAIRED_PLACES = [
    ("اسلام الاسلام إسلام الإسلام اسلامي إسلامي اسلاميه إسلامية مسلم مسلمين المسلمين مسلمون المسلمون العرب الموريسكيين "
     "موريسكي المورسكيين عثماني العثماني العثمانيين العثمانية muslims islam islamic moors",
     "اوروبا",
     ("الاندلس الأندلس اندلس أندلس اندلسي أندلسي قرطبه قرطبة غرناطه غرناطة اشبيليه إشبيلية طليطله طليطلة بلنسيه بلنسية "
      "سرقسطه سرقسطة صقليه صقلية باري البوسنه البوسنة سراييفو موريسكي الموريسكيين المورسكيين بلاط_الشهداء بواتييه")),
]


def _norm_words(text):
    return {strip_al(normalize(w)) for w in str(text).split() if w}


_REGION_FORMS = {k: _norm_words(v) for k, v in REGION_WORDS.items()}
_REGION_PLACE_FORMS = {k: _norm_words(v) for k, v in REGION_PLACES.items()}
_PAIRS = [(_norm_words(s), r, [p.split("_") for p in places.split()]) for s, r, places in PAIRED_PLACES]   # «_» joins a place of two words


def region_of(phrase):
    """«أوروبا»، «في أوروبا» -> the region key, when the phrase is only a region; else None."""
    ws = {strip_al(w) for w in normalize(phrase).split() if strip_al(w) not in {"في", "من", "عن"}}
    for k, forms in _REGION_FORMS.items():
        if ws and ws <= forms:
            return k
    return None


def split_region(phrases):
    """[«الإسلام في أوروبا»] or [«الإسلام»، «أوروبا»] -> (the other subjects, region keys); no region -> (phrases, [])."""
    others, regions = [], []
    for p in phrases:
        r = region_of(p)
        if r:
            regions.append(r)
            continue
        ws = normalize(p).split()
        hit = [k for k, forms in _REGION_FORMS.items() if any(strip_al(w) in forms for w in ws)]
        if hit and len(ws) >= 2:
            rest = " ".join(w for w in ws if strip_al(w) not in _REGION_FORMS[hit[0]] and w not in ("في", "من", "عن"))
            if rest.strip():
                others.append(rest)
                regions.append(hit[0])
                continue
        others.append(p)
    return others, list(dict.fromkeys(regions))


def _tokens_have(tokens, words):
    """Do these normalized words all stand among the book's tokens (each in any of its forms)?"""
    return all(stems(w) & tokens for w in words)


def _match_region(others, regions, book_id, idx):
    entry = idx[0].get(book_id)
    if not entry:
        return 0, [], []
    title, subj, text = entry
    s, about, mentioned = _match_plain(others, book_id, idx)
    others_words = {strip_al(w) for p in others for w in normalize(p).split()}
    for region in regions:
        # a place where this subject happened in this region stands for the whole («الأندلس» for «الإسلام في أوروبا»)
        for sub_forms, r, places in _PAIRS:
            if r == region and others_words & sub_forms:
                for where, score in ((title, TITLE), (subj, SUBJECTS), (title | subj | text, TEXT)):
                    if score == TEXT and not (about or mentioned):
                        break   # a place named only in a summary («باري» a character's name) needs the subject beside it
                    if any(_tokens_have(where, pl) for pl in places):
                        lab = list(dict.fromkeys(others + [region]))
                        return (score * len(lab), lab, []) if score > TEXT else (score * len(lab), [], lab)
        if not (about or mentioned):
            return 0, [], []
        # … otherwise the subject AND the region (or one of its places), at least one of them in the title or the book's own
        # subjects: a summary that only mentions both in passing is not a book on «الإسلام في أوروبا»
        forms = _REGION_FORMS[region] | _REGION_PLACE_FORMS.get(region, set())
        for where, score in ((title | subj, SUBJECTS), (title | subj | text, TEXT)):
            if any(stems(w) & where for w in forms):
                if score == TEXT and not about:
                    return 0, [], []
                return s + score, about + ([region] if score > TEXT else []), mentioned + ([] if score > TEXT else [region])
        return 0, [], []
    return s, about, mentioned


def match(phrases, book_id, idx):
    """CHATFIX30c (3): a subject in a region («الإسلام في أوروبا») is matched as one (see _match_region); else _match_plain."""
    others, regions = split_region(phrases)
    if regions and others:
        s, a, m = _match_region(others, regions, book_id, idx)
        if not s:
            return 0, [], []
        # the visitor's own phrases are the labels (the callers compare them with the subjects asked for)
        return (s, list(phrases), []) if a else (s, [], list(phrases))
    return _match_plain(phrases, book_id, idx)


def _match_plain(phrases, book_id, idx):
    """-> (score, subjects the book is about, subjects its summary only mentions) for one book.
    A subject needs at least one specific word and counts where ALL its words are found
    («معنى الحياة» needs both). In the title or the listed subjects the book is about it; in the
    summary alone it is only mentioned, which ranks lower and is worded as such."""
    entry = idx[0].get(book_id)
    if not entry:
        return 0, [], []
    title, subj, text = entry
    score, about, mentioned = 0, [], []
    for phrase in phrases:
        for kind, v in _variants(phrase):
            if kind == "award":
                words = []
                if not _award_in(title | subj | text):
                    continue
            elif kind == "booker":
                words = [{"بوكر", "booker"}] + content_words(v)
                if not (all(forms & (title | subj | text) for forms in words) and _award_in(title | subj | text)):
                    continue
            elif kind == "person":
                # QADFIX44 (case 13.1): the name's words side by side, in the title / subjects (about) or the summary (mentioned)
                _rx44, _raw = person44(v) or person48(v), _RAW44.get(book_id)
                if not _raw or not (_rx44.search(_raw[0]) or _rx44.search(_raw[1])):
                    continue
                score += TITLE if _rx44.search(_raw[0]) else TEXT
                (about if _rx44.search(_raw[0]) else mentioned).append(phrase)
                break
            elif kind == "name2":
                words = content_words(v)   # QADFIX43 (case 4.1): the first two words of a name, in the title or subjects only
                if not words or not all(forms & (title | subj) for forms in words):
                    continue
            else:
                if not specific_words(v, idx):
                    continue
                words = content_words(v)
                if not all(forms & (title | subj | text) for forms in words):
                    continue
                if (all(forms & _KIND_FORMS for forms in words)
                        and not all(forms & (title | subj) for forms in words)):
                    # «كتب أنشطة وتلوين»: a story whose summary mentions «الأنشطة» is not an activity book
                    # (QADFIX4, QAD 2026-10-16 case 11.1)
                    continue
            if words and all(forms & title for forms in words):
                score += TITLE
                about.append(phrase)
            elif words and all(forms & (title | subj) for forms in words):
                score += SUBJECTS
                about.append(phrase)
            else:
                score += TEXT
                mentioned.append(phrase)
            break
    return score, about, mentioned


def title_only(phrase, book_id, idx):
    """The subject's words are in the title but nowhere in the book's subjects or summary, which do say
    something: «الأبراج» in «الحياة في الأبراج الرملية» (towers, a crime novel) or «أبراج بابل» (a history of
    translation) for a visitor asking about the zodiac (staff chat 2026-10-13). The word may mean something
    else there; the caller checks the meaning before calling the book «about» it."""
    entry = idx[0].get(book_id)
    if not entry:
        return False
    title, subj, text = entry
    words = content_words(phrase)
    if not words or not (subj or text) or len(subj | text) < 6:
        return False
    return all(forms & title for forms in words) and not any(forms & (subj | text) for forms in words)


def words_found40(phrase, book_id, idx):
    """QADFIX40 (QAD 2026-11-15 case 5.1): how many of a subject's words a book carries anywhere (title, subjects, summary) —
    «الخيل العربية الأصيلة»: «The Arabian Horse» («الحصان العربي») carries two, «فروسية» one."""
    entry = idx[0].get(book_id)
    if not entry:
        return 0
    have = entry[0] | entry[1] | entry[2]
    # (an adjective's two genders are one word here: «العربية» of «الخيل العربية» ~ «العربي» of «الحصان العربي»)
    have = have | {w[:-1] for w in have if w.endswith("ه") and len(w) > 4}
    return sum(1 for forms in content_words(phrase)
               if (forms | {f[:-1] for f in forms if f.endswith("ه") and len(f) > 4}) & have)


_PLAN40 = {normalize(w) for w in "خطه خطط خطة plan plans planning".split()}
_PLAN_OBJ40 = {normalize(w) for w in "عمل اعمال أعمال مشروع مشاريع مشروعي مشروعك كتابه كتابة اعداد إعداد business businesses project "
                                     "writing".split()}


# QADFIX45: fixed compounds (normalized) never cut to one word, and the event nouns that need the name after them
_COMPOUND45 = {normalize(w) for w in ("كرة القدم", "كره القدم", "الكرة الطائرة", "كرة السلة", "كرة اليد", "كرة الطائرة", "كرة المضرب",
                                      "الذكاء الاصطناعي", "ذكاء اصطناعي", "النماذج اللغوية", "نماذج اللغة", "تعلم الآلة", "علم النفس",
                                      "علم الاجتماع", "الأمن السيبراني", "الشرق الأوسط", "الوطن العربي", "الوطن العربى")}
_EVENT_HEADS45 = {strip_al(normalize(w)) for w in "معركه معارك موقعه غزوه حرب حروب حصار ثوره مجزره انتفاضه".split()}


def core_word(phrase, idx):
    """The rarest specific word of a subject of two words or more («سقوط غرناطة» -> «غرناطة»), used
    only when no book in stock has the whole subject (QA 2026-10-08), else None."""
    _, counts, total = idx
    _ww = ww_spans(normalize(phrase or ""))
    if _ww:
        # QADFIX38 #4: a world war is never cut to «العالمية» or «الحرب»; with its order asked and none found, the war itself
        return "الحرب العالميه" if any(o for _s, _e, o in _ww) else None
    if ai_spans51(" ".join(normalize(phrase or "").split()), visitor=True) and len(normalize(phrase or "").split()) > 1:
        # QADFIX52 (case 4.1): «انسان آلي يحاول يفهم مشاعر البشر» found nowhere as a whole falls back to the artificial mind itself (the
        # one word of it), never to «يفهم» or «البشر»
        return "الذكاء الاصطناعي"
    best = None
    _flat = " " + " ".join(normalize(phrase or "").split()) + " "
    if _PERSON42.search(_flat) or _ERA_NO_CUT42.search(_flat) or person44(phrase):   # QADFIX44: «عمر المختار» is never «عمر»
        # QADFIX42 (QAD 2026-11-17 cases 32.2 and 29.2, grave): «عمر بن عبد العزيز» was cut to «العزيز» (the Saudi-state books came first) and
        # «ملوك الطوائف» to «الطوائف» (a genealogy of a family): a person's name made with «بن / ابن / بنت» and an era named by its rulers
        # are one subject, never one of their words
        return None
    # «الملك عبد العزيز»: «عبد» and the word after it are one name word («عبدالعزيز»), never «العزيز» alone (QADFIX42)
    _flat = _ABD41.sub(lambda m: " " + m.group(1) + m.group(2), _flat)
    words = [w for w in _flat.split() if len(w) >= 3 and w not in _STOP and strip_al(w) not in _STOP and not w.isdigit()]
    if len(words) < 2:
        return None
    # QADFIX45 (QAD 2026-11-20 cases 28.1, 37.2, 14.1): «النماذج اللغوية» was cut to «اللغويه» (two books of Arabic rhetoric), «كرة القدم» to
    # «القدم» («قدم العالم لأرسطوطاليس»), «معركة ستالينغراد» to «معركه» (every battle). A fixed compound is one subject, never one of its
    # words; a nisba adjective («اللغوية»، «الفرنسية») is never the subject without its noun; an event noun («معركة»، «حرب»، «حصار»)
    # is never the subject without the name after it
    _inner45 = None
    for _c45 in _COMPOUND45:
        if " " + _c45 + " " in " " + " ".join(_flat.split()) + " ":
            _cw45 = set(_c45.split())
            words = [w for w in words if w not in _cw45]
            if _c45 != " ".join(_flat.split()):
                _inner45 = _c45   # «أندية كرة القدم» found nowhere falls back to «كرة القدم», never to «القدم»
    if _inner45:
        _iw45 = [w for w in words if 0 < max(counts.get(f, 0) for f in stems(w)) <= COMMON_SHARE * total]
        if not _iw45:
            return _inner45
    _ws45 = _flat.split()
    # QADFIX49 (case 49.1): a place's adjective («النجدي»، «الحجازية»، «الحساوي») is the place, the subject itself — never cut away as a
    # nisba of a noun; a plain describing word («القديمة»، «الحديثة») after its noun is never the subject alone
    words = [w for i, w in enumerate(words)
             if not (w.startswith("ال") and re.search(r"(?:ي|يه|يون|يين|يات)$", w) and w in _ws45 and _ws45.index(w) > 0
                     and not (strip_al(w) in NISBA49 or strip_al(w) in PLACE_NISBA49)
                     # QADFIX54 (QAD 2026-11-29 case 11.2, grave; QADFIX53 13.3 back): «صعود النازية للحكم» found nowhere whole was cut to
                     # «صعود» (two books on the rise of nations) — «النازية» was dropped as a describing adjective;
                     # an ideology / movement («النازية»، «الفاشية»، «الشيوعية» …) is the subject itself, never a describing word
                     and strip_al(w) not in IDEOLOGY54)
             and not (strip_al(w) in _EVENT_HEADS45 and w in _ws45 and _ws45.index(w) < len(_ws45) - 1)
             and not (strip_al(w) in _ADJ49 and w in _ws45 and _ws45.index(w) > 0)]
    if not words:
        # QADFIX46 (QAD 2026-11-21 case 37.2, minor): «تاريخ الكورة السعودية» → «كرة القدم السعودية» found nowhere → «ولا موضوع قريب
        # منه» while «كرة القدم» books are in stock: with only a nisba adjective left beside a fixed compound, the compound is the subject
        return _inner45
    if any(stems(w) & _PLAN40 for w in words):
        # QADFIX40 (QAD 2026-11-15 case 6.1): «خطة العمل» was cut to «خطه» (no book on «a plan»): the plan is never the subject alone,
        # nor a business in general or its writing («العمل / لمشروعي / كتابة»); the thing planned is («خطة تسويق» -> «تسويق»)
        words = [w for w in words if not (stems(w) & (_PLAN40 | _PLAN_OBJ40))]
        if not words:
            return None
    for w in words:
        # with the near-equivalents too: «النظافة الشخصية» -> «النظافة», found as «الاستحمام» (QAD 2026-10-14, case 11.2)
        forms = set(stems(w))
        for f in list(forms):
            for alt in _SAME_AS.get(f, ()):
                forms |= stems(alt)
        n = max(counts.get(f, 0) for f in forms) if forms else 0
        # a word of a curated subject group («الخوف» in «الخوف من الظلام») is the subject itself and wins over
        # a rarer companion word («الظلام») (QAD 2026-10-15, case 10.2)
        grouped = any(f in _SAME_AS for f in stems(w))
        # QADFIX49 (QAD 2026-11-24 case 5.1, medium; the QADFIX47 18.1 family): «قصص القراصنة والكنوز المدفونة» for twins of 9 → «ما لقيت
        # كتابًا واضحًا عن الكنوز» while «قصة الباحثين عن الكنز» (9–11) is in stock: «كنوز مدفونة» was cut to «مدفونة», a rarer word of
        # the summaries. A thing of the curated plural / collective lists («كنوز»، «قصور»، «أشباح»، «النمل» …) is the subject itself and
        # wins over its describing word, as a word of a curated subject group does
        grouped = grouped or any(strip_al(f) in BROKEN47 or strip_al(f) in _BROKEN47_SING or strip_al(f) in COLLECTIVE44 for f in stems(w))
        # (QADFIX49, case 49.1: «التراث النجدي» found nowhere whole → the place, «النجدي», not the heritage of anywhere)
        grouped = grouped or strip_al(w) in NISBA49 or strip_al(w) in PLACE_NISBA49
        if 0 < n <= COMMON_SHARE * total and (best is None or (grouped, -n) > (best[2], -best[0])):
            best = (n, w, grouped)
    return best[1] if best else None


IDEOLOGY54 = {strip_al(normalize(w)) for w in (
    "النازية نازية النازي نازي النازيين النازيون الفاشية فاشية الفاشي الشيوعية شيوعية الشيوعي الماركسية ماركسية الاشتراكية اشتراكية "
    "الرأسمالية رأسمالية الليبرالية ليبرالية النيوليبرالية الصهيونية صهيونية الوجودية وجودية العدمية عدمية الرواقية رواقية "
    "الصوفية صوفية السريالية سريالية الدادائية التكعيبية الانطباعية البلشفية بلشفية الستالينية الفوضوية النسوية نسوية").split()}
# QADFIX56 (case 6.1): the ideas a book can be for or against (an angle56 stance needs one of them, said now or before)
IDEAS56 = IDEOLOGY54 | {strip_al(normalize(w)) for w in (
    "العلمانية الديمقراطية الديموقراطية العولمة الامبريالية الإمبريالية الاستعمار الحداثة الفردانية الموضوعية الإلحاد الالحاد "
    "الأناركية القومية العروبة الاشتراكيه الرأسمالي الراسمالي الشيوعي الماركسي الليبرالي "
    "capitalism socialism communism marxism liberalism feminism secularism democracy globalization nationalism atheism individualism "
    "capitalist socialist communist marxist").split()}


# QADFIX54 (QAD 2026-11-29 cases 39.1–39.2, grave): "my boy is ten, mad about the premier league" → «couldn't find», then space and city
# picture books, while «لغز كرة القدم» (4760) is in stock: a league, its clubs and players, a cup are football itself in our records
# (the books say «كرة القدم»). Only words that name football and nothing else («نادي» alone is also a book club: with football only)
_FOOTBALL54 = re.compile(r"(?:^| )(?:[وبل]?(?:ال)?دوري (?:ال)?(?:انجليزي|انكليزي|اسباني|ايطالي|الماني|فرنسي|سعودي|ممتاز|ابطال|روشن)"
                         r"|[وبل]?(?:ال)?(?:بريميرليغ|بريميرليج|بريمرليج|بريمرليغ|بريميير ليغ|بريمير ليغ|البريمرليق|بريمرليق)"
                         r"|premier league|champions league|la liga|laliga|serie a|bundesliga|football|soccer|footballers?|world cup"
                         r"|[وبل]?(?:ال)?(?:كوره|الكوره)|[وبل]?(?:ال)?اندي[هة] (?:ال)?(?:كره|كرة|كوره|رياضي[هة]|انجليزي[هة])|[وبل]?(?:ال)?(?:لاعبي|لاعبو|لاعبين) (?:ال)?(?:كره|كرة|كوره)"
                         r"|[وبل]?كاس (?:ال)?عالم|[وبل]?(?:ال)?مونديال|[وبل]?(?:ال)?(?:ميسي|رونالدو|صلاح محمد|محمد صلاح))(?= |$)")


def football54(phrase):
    """«الدوري الإنجليزي الممتاز»، «أندية كرة القدم»، "premier league", «كأس العالم» -> «كرة القدم», else None."""
    t = " " + " ".join(normalize(phrase or "").lower().split()) + " "
    if " كره القدم " in t or " كرة القدم " in t:
        return None   # said already
    return "كرة القدم" if _FOOTBALL54.search(t) else None


_PLAYER55 = re.compile(r"(?:^| )[وبل]?(?:ال)?(?:ميسي|رونالدو|نيمار|مبابي|هالاند|زيدان|مارادونا|بيليه|صلاح|messi|ronaldo|neymar|mbappe|haaland|zidane|maradona|pele|salah)(?= |$)")


def football_person55(phrase):
    """QADFIX55 (case 8.2): «ميسي»، «ليونيل ميسي» — a player is football AND a person: the phrase stays a subject beside «كرة القدم»
    (his own life story first), never replaced by the game."""
    t = " " + " ".join(normalize(phrase or "").lower().split()) + " "
    return bool(_PLAYER55.search(t))


def searchable(phrases, idx):
    """The subjects that have at least one specific word (the others cannot be searched)."""
    _o, _r = split_region(phrases)
    if _o and _r:
        return list(phrases)   # CHATFIX30c (3): «الإسلام» + «أوروبا» are searched together, as one subject
    return [p for p in phrases
            if any(kind != "text" or specific_words(v, idx) for kind, v in _variants(p))]


# QADFIX57 (QAD 2026-12-02 case 2.1, grave): well-known figures a young reader may name who are not authors of ours (Newton is in the
# title of 3446 «لم تسقط التفاحة على رأس نيوتن»). A closed list of family / known names — scientists, inventors, explorers, leaders,
# artists, players; read through chat_rules.name_skel56, so spellings with or without long vowels and hamza meet
FAMOUS57 = tuple(
    "نيوتن اينشتاين أينشتاين آينشتاين أينشتين داروين دارون غاليليو جاليليو اديسون إديسون تسلا باستير باستور كوبرنيكوس كبلر "
    "هوكينج هوكينغ أرخميدس ارخميدس فيثاغورس الخوارزمي البيروني الرازي الزهراوي الهيثم الإدريسي الادريسي بطوطة جبير الفارابي "
    "نابليون غاندي مانديلا لنكولن تشرشل كولومبوس ماجلان موتسارت موزارت بيتهوفن دافنشي بيكاسو شكسبير كيلر "
    "ميسي رونالدو نيمار مبابي مارادونا بيليه هالاند "
    "newton einstein darwin galileo edison tesla curie pasteur copernicus kepler hawking archimedes pythagoras napoleon gandhi mandela "
    "lincoln churchill columbus magellan mozart beethoven picasso shakespeare messi ronaldo neymar mbappe maradona pele".split())


def famous_forms57(word, skel):
    """A word the visitor wrote that is a figure of FAMOUS57 (by the skeleton of chat_rules.name_skel56) -> the listed spellings of that
    figure (normalized, without «ال»), which a record must carry as a word; else an empty set."""
    k = skel(word)
    return {strip_al(normalize(w)).lower() for w in FAMOUS57 if skel(w) == k} if k else set()


# QADFIX57 (QAD 2026-12-02 case 10.1, grave; INBOX1201 open item 1): «الاحتراق الوظيفي / احتراق نفسي / burnout / الاستنزاف / الإنهاك» is
# exhaustion and stress in our records (5369 «هل أنت مستنزفة؟ دليلك نحو الفكاك من أسر التوتر», 3061 «استراحة نفسية»), never a book whose
# title burns something («احرق بعد الكتابة»، «سر حارق»): the phrase becomes «الإرهاق» and the words of exhaustion are one subject
_BURNOUT57 = re.compile(r"(?:^| )(?:[وبل]?(?:ال)?احتراق (?:ال)?(?:وظيفي|نفسي|مهني|عاطفي|ذهني)|[وبل]?(?:ال)?احتراق في (?:ال)?(?:عمل|شغل|وظيفه|دوام)"
                        r"|burn ?out|burnt out|burned out|[وبل]?(?:ال)?(?:استنزاف|انهاك) (?:ال)?(?:وظيفي|نفسي|مهني|عاطفي)"
                        r"|[وبل]?(?:ال)?(?:استنزاف|انهاك)|[وبل]?(?:ال)?(?:مستنزف|مستنزفه|منهك|منهكه)|exhaustion|exhausted)(?= |$)")


def burnout57(phrase):
    """«الاحتراق الوظيفي»، "burnout"، «الاستنزاف»، «الإنهاك» -> «الإرهاق», else None."""
    t = " ".join(normalize(phrase or "").lower().replace("-", " ").split())
    if re.search(r"(?:^| )(?:ال)?حرب (?:ال)?استنزاف|استنزاف (?:ال)?(?:موارد|مياه|ثروات|ثروه|نفط|بيئه|تربه|طاقه)", t):
        return None   # (the War of Attrition, a depletion of resources: no burnout)
    return "الإرهاق" if _BURNOUT57.search(t) else None


_SAME.append(("ارهاق", "الارهاق", "انهاك", "الانهاك", "استنزاف", "الاستنزاف", "مستنزف", "مستنزفه", "منهك", "منهكه", "burnout",
              "exhaustion", "exhausted"))
for _w57 in _SAME[-1]:
    _k57 = normalize(_w57)
    # («الاستنزاف» leads to the group, not back: «حرب الاستنزاف» in a summary is no exhaustion)
    _SAME_AS[_k57] = {normalize(x) for x in _SAME[-1] if normalize(x) not in ("استنزاف", "الاستنزاف") or normalize(x) == _k57}


# QADFIX57 (QAD 2026-12-02 case 40.1, minor): «كتاب أطفال عن الأمانة، الولد لقى شي مو له ورجّعه» → «ما لقيت» while 1841 «كيف أكون صادقًا» is in
# stock: honesty and truthfulness are one value in our children's records
_SAME.append(("امانه", "الامانه", "بامانه", "صدق", "الصدق", "صادقا", "صادقه", "honesty", "honest", "truthful", "truthfulness"))
for _w57 in _SAME[-1]:
    _SAME_AS[normalize(_w57)] = {normalize(x) for x in _SAME[-1]}
