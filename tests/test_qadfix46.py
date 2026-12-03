"""[QADFIX46] Fixes for the QAD round 2026-11-21 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed):
(1) grave 3.1 / 11.1 (the QADFIX42 6.1 → QADFIX44 1.1 → QADFIX45 2.1 family): "Hemingway or Camus, but only if you have them in English"
    → "What is the author's full name?"; "Do you stock the Brontë sisters at all?" → "I couldn't find an author by this name". Fixed at
    the root: the people named in the visitor's own message are read against the author records whatever the interpreter wrote
    (author_flow.persons_named46 + app.authors_named46). THE TABLE below: 42 ways of asking for one or several authors (English and
    Arabic; "X or Y", "X and Y", "the X sisters", "X's books", "anything by X", «كتب X»، «لـX»، «X ولا Y»، «X أو Y»، a family name
    alone, a full name, Arabic / Latin spelling, with and without a copy language), each run under three readings of the interpreter
    (no name, the visitor's own phrase as the name, no author request at all) on the real author records and their real books;
    plus negatives (a name as a subject, a likeness, a title of ours);
(2) grave 27.1 «جداول عندهم كتب فكر وفلسفة» → «ما لقيت … من جداول»: a publisher named with «عندهم» is the publisher;
(3) grave 35 «ابي Nineteen Eighty-Four بالنسخة الانقليزية» → the Arabic card, then the price of another book: the copy's language read
    in «بالنسخة الانقليزية», the copy in that language asked, and «ها» the copy named;
(4) grave 18.1 / 18.3 «بنيتي» → «للطفل ولا للكبار؟»; «… لعمرها؟» for a girl of 8 → an adult Batman card: her age first, «لعمرها» is hers;
(5) medium 2.1 the Nahda with the bare «النهضة» subject; 20.2 «مو مترجم» for 16 kept on the young shelves; 26.2 «كم سعر المصورة؟»;
(6) minor 37.2 «كرة القدم السعودية» → «كرة القدم».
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
import outside_books
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_pn46 = getattr(author_flow, "persons_named46", lambda *a, **k: [])
_ps46 = getattr(A, "pronoun_said46", lambda *a, **k: None)

# ---------------------------------------------------------------- real records (data/library.db, 2026-11-21), on prototype ids
AUTHORS46 = [[188, 'ألبير كامو', 'Albert Camus', ['ألبير كامي', 'كامو']], [721, 'إرنست همنغواي', 'Ernest Hemingway', ['إرنست همينغوي', 'Ernest Hemingway', 'ارنست هيمنغواي', 'إيرنست هيمنغواي', 'إيرنست هيمنجواي', 'أرسنت همنجواي', 'أرنست همنجواي', 'إرنست همينغواي', 'همنغواي', 'هيمنغواي', 'ارنست هيمنجواى', 'ارنست هيمغواي', 'إرنيست همينغواي', 'Papa', 'Ernest M. Hemingway', 'Ernest Miller Hemmingway', 'إرنست همنيجواي']], [126, 'فرانز كافكا', 'Franz Kafka', ['كافكا', 'فرانتس كافكا']], [4241, 'سينثيا كافكا', 'Cynthia Kafka', []], [500, 'ستيفان زفايغ', 'Stefan Zweig', ['ستيفان تسفايغ', 'ستيفان زفايج', 'ستيفان تسفايج']], [102, 'جورج أورويل', 'George Orwell', ['أورويل']], [1129, 'شارلوت برونتي', 'Charlotte Brontë', []], [1130, 'إميلي برونتي', 'Emily Brontë', []], [1138, 'ألكسندر دوما', 'Alexandre Dumas', ['ألكسندر دوماس الأب']], [711, 'ألكسندر دوما الابن', 'Alexandre Dumas fils', []], [853, 'تشارلز ديكنز', 'Charles Dickens', ['Charles Dickens', 'Boz', 'C. Dickens', 'Dickens', 'چارلز دیکنز', 'ديكنز']], [636, 'فيودور دوستويفسكي', 'Fyodor Dostoevsky', ['دوستويفسكي', 'دستويفسكي', 'فيودور دستويفسكي']], [752, 'هرمان هيسه', 'Hermann Hesse', ['هرمان هسه', 'Hermann Hesse', 'هرمان هس', 'هيرمان هيس', 'Hermann Karl Hesse', 'Hh. Hesse', 'هيرمان هيسه', 'هيرمان هسه']], [128, 'ليو تولستوي', 'Leo Tolstoy', ['تولستوي', 'ليف تولستوي']], [733, 'صوفيا تولستايا', 'Sophia Tolstaya', ['Sophia Tolstaya', 'Sonya Tolstoy', 'Sophia Tolstay', 'Sofia Tolstaya', 'Sofia Tolstói', 'Sofja Andrejewna Tolstaja', 'Sophie Tolstoï', 'صوفيا تولستوي']], [1128, 'جين أوستن', 'Jane Austen', ['جين أوستين']], [627, 'غابرييل غارسيا ماركيز', 'Gabriel García Márquez', ['غابرييل غارثيا ماركيث', 'غارسيّا ماركيز، غابرييل،', 'گابریل گارسیا مارکز', 'جابرييل جارسيا ماركيز', 'غابرييل ماركيز', 'ماركيز', 'غابرييل مارسيا ماركيز']], [1088, 'هاروكي موراكامي', 'Haruki Murakami', ['موراكامي']]]
LINKS46 = [[4836, 188], [4950, 188], [4959, 188], [769, 188], [2509, 188], [2525, 188], [1262, 721], [1341, 721], [2503, 721], [684, 126], [692, 126], [1318, 126], [2181, 4241], [1263, 500], [1282, 500], [1925, 500], [5066, 102], [5070, 102], [633, 102], [1027, 102], [1280, 102], [4972, 1129], [2916, 1129], [4965, 1130], [2930, 1130], [4730, 1130], [5421, 1138], [5491, 1138], [1246, 711], [4726, 711], [4817, 853], [4915, 853], [4946, 853], [1693, 853], [1697, 853], [2168, 853], [4903, 636], [1302, 636], [2876, 636], [2918, 636], [1225, 752], [1256, 752], [1340, 752], [5047, 128], [5062, 128], [696, 128], [1233, 128], [1237, 128], [1298, 733], [4957, 1128], [2887, 1128], [2917, 1128], [2923, 1128], [4810, 627], [4932, 627], [5323, 627], [5359, 627], [5363, 627], [4825, 1088], [4964, 1088], [4973, 1088], [3778, 1088], [3781, 1088], [3782, 1088]]
BOOKS46 = [
    {'book_id': 4836, 'title': 'The Fall', 'author': 'Albert Camus', 'language': 'en', 'original_language': 'fr', 'translator': "Justin O'Brien", 'genre': 'رواية', 'page_count': 147, 'price': 86.93, 'publisher': 'Vintage International', 'original_year': 1956, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ألبير كامو الأخيرة. كلامنس كان يظن نفسه رجلًا فاضلًا ح', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4950, 'title': 'The Stranger', 'author': 'Albert Camus', 'language': 'en', 'original_language': 'fr', 'translator': 'Matthew  Ward', 'genre': 'رواية', 'page_count': 123, 'price': 91.26, 'publisher': 'Vintage International', 'original_year': 1942, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ألبير كامو. مورسو موظف في الجزائر يعيش بلا مبالاة، ويط', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4959, 'title': 'The Plague', 'author': 'Albert Camus', 'language': 'en', 'original_language': 'fr', 'translator': 'Laura Marris', 'genre': 'رواية', 'page_count': 352, 'price': 73.95, 'publisher': 'Vintage International', 'original_year': 1947, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ألبير كامو. الطبيب ريو ورفاقه يقاومون الطاعون يومًا بي', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 769, 'title': 'الغريب', 'author': 'ألبير كامو', 'language': 'ar', 'original_language': 'fr', 'translator': 'محمد آيت حنا', 'genre': 'رواية', 'page_count': None, 'price': 29.99, 'publisher': 'دار الجمل', 'original_year': 1942, 'subgenres': '["كلاسيكيات", "رواية قصيرة"]', 'age_min': None, 'age_max': None, 'summary': 'مورسو، موظف لا يبالي بشيء، يقتل رجلًا على شاطئ في الجزائر، و', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2509, 'title': 'عزيزي السيد جرمان', 'author': 'ألبير كامو', 'language': 'ar', 'original_language': 'fr', 'translator': 'بهاء إيعالي', 'genre': 'مقالات ونصوص', 'page_count': 100, 'price': 26.45, 'publisher': 'منشورات حياة', 'original_year': None, 'subgenres': '["رسائل"]', 'age_min': None, 'age_max': None, 'summary': 'المراسلات بين ألبير كامو ولوي جرمان، معلمه في المدرسة الابتد', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2525, 'title': 'رسائل ألبير كامو إلى ماريا كازاريس', 'author': 'ألبير كامو', 'language': 'ar', 'original_language': 'fr', 'translator': 'سهى بختة', 'genre': 'مقالات ونصوص', 'page_count': 142, 'price': 31.89, 'publisher': 'صفحة سبعة', 'original_year': None, 'subgenres': '["رسائل"]', 'age_min': None, 'age_max': None, 'summary': 'رسائل تبادلها ألبير كامو والممثلة ماريا كازاريس بين 1944 و19', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1262, 'title': 'يملكون ولا يملكون', 'author': 'إرنست همنغواي', 'language': 'ar', 'original_language': 'en', 'translator': 'توفيق الأسدي', 'genre': 'رواية', 'page_count': 415, 'price': 39.61, 'publisher': 'دار المدى', 'original_year': 1937, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'هاري مورغان ربّان قارب تدفعه ضائقة العيش إلى تهريب البضائع و', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1341, 'title': 'العجوز والبحر', 'author': 'إرنست همنغواي', 'language': 'ar', 'original_language': 'en', 'translator': 'محمود حسني', 'genre': 'رواية', 'page_count': None, 'price': 12.9, 'publisher': 'دار آفاق', 'original_year': 1952, 'subgenres': '["رواية قصيرة"]', 'age_min': None, 'age_max': None, 'summary': 'بعد أيام طويلة بلا صيد يبحر سنتياغو، الصياد العجوز، بمفرده، ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2503, 'title': 'مباهج الكتابة وأوجاعها', 'author': 'إرنست همنغواي', 'language': 'ar', 'original_language': 'en', 'translator': 'جوهر عبد المولى', 'genre': 'نقد أدبي', 'page_count': 144, 'price': 32.77, 'publisher': 'منشورات حياة', 'original_year': None, 'subgenres': '["عن الكتابة"]', 'age_min': None, 'age_max': None, 'summary': 'مقتطفات من رسائل همنغواي وكتبه وأحاديثه عن حرفة الكتابة: الو', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 684, 'title': 'التحول', 'author': 'فرانز كافكا', 'language': 'ar', 'original_language': 'de', 'translator': 'مبارك وساط', 'genre': 'رواية', 'page_count': 100, 'price': 20.38, 'publisher': 'دار الجمل', 'original_year': None, 'subgenres': '["كلاسيكيات", "أدب العبث"]', 'age_min': None, 'age_max': None, 'summary': 'يستيقظ غريغور سامسا ذات صباح ليجد نفسه تحول إلى حشرة ضخمة، ف', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 692, 'title': 'لدى بناء سور الصين', 'author': 'فرانز كافكا', 'language': 'ar', 'original_language': 'de', 'translator': 'أحمد فاروق', 'genre': 'قصص قصيرة', 'page_count': 256, 'price': 39.61, 'publisher': 'دار الجمل', 'original_year': None, 'subgenres': '["قصص", "أدب العبث"]', 'age_min': None, 'age_max': None, 'summary': 'قصص قصيرة لكافكا، أشهرها عن بناء سور الصين بأجزاء متفرقة لا ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1318, 'title': 'أمريكا', 'author': 'فرانز كافكا', 'language': 'ar', 'original_language': 'de', 'translator': 'الدسوقى فهمى', 'genre': 'رواية', 'page_count': 367, 'price': 36.39, 'publisher': 'دار آفاق', 'original_year': 1927, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'أولى روايات كافكا، ولها عنوان آخر هو «الرجل الذي اختفى». ألّ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2181, 'title': 'ابتسموا بالكتب', 'author': 'سينثيا كافكا', 'language': 'ar', 'original_language': 'fr', 'translator': 'خالد الماجري', 'genre': 'رواية', 'page_count': 388, 'price': 68.45, 'publisher': 'مسكلياني', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية للفرنسية سينثيا كافكا تدور في ريف دوردونيه حول المكتبا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1263, 'title': 'بناة العالم: هولدرلن - دوستويفسكي - بلزاك - ديكنز - تولستوي - ستندال - كلايست', 'author': 'ستيفان تسفايج', 'language': 'ar', 'original_language': 'de', 'translator': 'محمد جديد', 'genre': 'سيرة ذاتية', 'page_count': 736, 'price': 116.52, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يرسم ستيفان زفايغ ملامح عدد من كبار أدباء أوروبا من خلال حيا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1282, 'title': 'ماجلان قاهر البحار', 'author': 'ستيفان زفايغ', 'language': 'ar', 'original_language': 'de', 'translator': 'اسامة جامجي', 'genre': 'سيرة ذاتية', 'page_count': 167, 'price': 37.2, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'سيرة يكتبها ستيفان زفايغ عن البحّار ماجلان بأسلوب يجمع دقة ا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1925, 'title': 'من يقطف ثمار التغيير؟', 'author': 'ستيفان زفايغ', 'language': 'ar', 'original_language': 'de', 'translator': 'فارس يواكيم', 'genre': 'فكر', 'page_count': 211, 'price': 58.83, 'publisher': 'مسكلياني', 'original_year': None, 'subgenres': '["تاريخ فكري", "سير"]', 'age_min': None, 'age_max': None, 'summary': 'يتأمل زفايغ لحظة مفصلية في التاريخ الأوروبي من خلال صراع فكر', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5066, 'title': 'Animal Farm', 'author': 'George Orwell', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 140, 'price': 69.63, 'publisher': 'Penguin Classics', 'original_year': 1945, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية جورج أورويل الرمزية. الخنازير تقود الثورة ثم تستأثر، و', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5070, 'title': '1984', 'author': 'George Orwell', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 328, 'price': 69.63, 'publisher': 'Penguin Classics', 'original_year': 1949, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يتخيل جورج أورويل مستقبلًا تحكمه رقابة شاملة وقمع سياسي، حيث', 'series_name': None, 'series_position': None, 'quantity': 2},
    {'book_id': 633, 'title': 'متشردًا في باريس ولندن', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'سعدي يوسف', 'genre': 'سيرة ذاتية', 'page_count': 240, 'price': 39.61, 'publisher': 'دار الجمل', 'original_year': 1933, 'subgenres': '["سيرة", "أدب اجتماعي"]', 'age_min': None, 'age_max': None, 'summary': 'أول كتب أورويل: تجربته الحقيقية في الفقر المدقع، عاملًا في م', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1027, 'title': 'ابنة القس', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'نرمين جمعة', 'genre': 'رواية', 'page_count': 424, 'price': 68.45, 'publisher': 'دار العين', 'original_year': 1935, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'ثالث كتب جورج أورويل، صدر عام 1935. دوروثي هير تعيش في فقر و', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1280, 'title': 'رسائل جورج أورويل', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'عماد العتيلي', 'genre': 'سيرة ذاتية', 'page_count': 752, 'price': 116.52, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يجد القارئ في هذه الرسائل أورويل الأديب والناقد السياسي، ويج', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4972, 'title': 'JANE EYRE', 'author': 'Charlotte Bronte', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 590, 'price': 56.65, 'publisher': 'Penguin Classics', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية شارلوت برونتي. جين تروي طفولتها القاسية، ثم عملها في ق', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2916, 'title': 'جين إير', 'author': 'شارلوت برونتي', 'language': 'ar', 'original_language': 'en', 'translator': 'نيفين بشير', 'genre': 'رواية', 'page_count': 736, 'price': 128.01, 'publisher': 'دار آفاق', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'جين إير تكبر في ظروف قاسية وتواجه الصعاب منذ طفولتها، لكنها ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4965, 'title': 'Wuthering heights', 'author': 'emily bronte', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 359, 'price': 56.65, 'publisher': 'Penguin Classics', 'original_year': 1846, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية إميلي برونتي الوحيدة. هيثكليف اللقيط وكاثرين ابنة البي', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2930, 'title': 'مرتفعات ويذرنج', 'author': 'إميلي برونتي', 'language': 'ar', 'original_language': 'en', 'translator': 'أنور الحناوي', 'genre': 'رواية', 'page_count': 511, 'price': 64.58, 'publisher': 'دار آفاق', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الرواية الوحيدة لإميلي برونتي، نُشرت عام 1847. تجري في مروج ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4730, 'title': 'مرتفعات وذرينغ', 'author': 'إميلي برونتي', 'language': 'ar', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 568, 'price': 58.83, 'publisher': 'المركز الثقافي العربي', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'هيثكليف يتيم غامض يكبر مع كاثي في بيت معزول ويحبها، لكن الفو', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5421, 'title': 'كونت مونت كريستو', 'author': 'ألكسندر دوما', 'language': 'ar', 'original_language': 'fr', 'translator': 'محمد أيت حنا', 'genre': 'رواية', 'page_count': 1696, 'price': 257.5, 'publisher': 'التنوير', 'original_year': 1846, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'إدمون دانتس يُسجن ظلمًا يوم عرسه بمكيدة من حاسديه، ويقضي سنو', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5491, 'title': 'الزنبقة السوداء', 'author': 'ألكسندر دوما', 'language': 'ar', 'original_language': 'fr', 'translator': 'فاطمة نجار', 'genre': 'رواية', 'page_count': 304, 'price': 52.3, 'publisher': 'التنوير', 'original_year': 1850, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'كورنيليوس مزارع هولندي مولع بالزنابق يُسجن غدرًا في القرن ال', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1246, 'title': 'غادة الكاميليا', 'author': 'ألكسندر دوما الابن', 'language': 'ar', 'original_language': 'fr', 'translator': None, 'genre': 'رواية', 'page_count': None, 'price': 58.83, 'publisher': 'دار المدى', 'original_year': 1848, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'استوحى ألكسندر دوما الابن روايته من ماري دوبليسيس، الفتاة ال', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4726, 'title': 'غادة الكاميليا', 'author': 'ألكسندر دوما الابن', 'language': 'ar', 'original_language': 'fr', 'translator': None, 'genre': 'رواية', 'page_count': 276, 'price': 49.22, 'publisher': 'المركز الثقافي العربي', 'original_year': 1848, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ألكسندر دوما الابن الكلاسيكية المستوحاة من حياة ماري د', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4817, 'title': 'Bleak House', 'author': 'Charles Dickens', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 1036, 'price': 73.95, 'publisher': 'Penguin Classics', 'original_year': 1853, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ديكنز الكبرى. دعوى في محكمة لندن تمتد أجيالًا، وحولها ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4915, 'title': 'Great Expectations', 'author': 'Charles Dickens', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 514, 'price': 65.3, 'publisher': 'Penguin Classics', 'original_year': 1861, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ديكنز. بيب صبي يربّيه حداد طيب، يلتقي الآنسة هافيشام و', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4946, 'title': 'A Tale of Two Cities', 'author': 'Charles Dickens', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': None, 'price': 52.32, 'publisher': 'Penguin Classics', 'original_year': 1859, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ديكنز التاريخية. طبيب يخرج من الباستيل بعد ثمانية عشر ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1693, 'title': 'أوليفر تويست', 'author': 'تشارلز ديكنز', 'language': 'ar', 'original_language': 'en', 'translator': 'سمير عزت نصار', 'genre': 'يافعين', 'page_count': 216, 'price': 34.8, 'publisher': 'دار الأهلية', 'original_year': 1837, 'subgenres': None, 'age_min': 15, 'age_max': 18, 'summary': 'أوليفر يتيم يهرب من الملجأ إلى لندن فيقع بين أيدي عصابة تستغ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1697, 'title': 'دوريت الصغيرة (1: الفقر، 2: الغنى)', 'author': 'تشارلز ديكنز', 'language': 'ar', 'original_language': 'en', 'translator': 'حسين القبانى', 'genre': 'رواية', 'page_count': 750, 'price': 193.43, 'publisher': 'دار الأهلية', 'original_year': 1857, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ديكنز المنشورة بين 1855 و1857 عن دوريت الصغيرة وأبيها ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2168, 'title': 'مذكرات بكويك', 'author': 'تشارلز ديكنز', 'language': 'ar', 'original_language': 'en', 'translator': 'عباس حافظ', 'genre': 'رواية', 'page_count': 896, 'price': 130.94, 'publisher': 'دار المدى', 'original_year': 1836, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'أعضاء «نادي بكويك» يجوبون إنجلترا أوائل القرن التاسع عشر بحث', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4903, 'title': 'The idiot', 'author': 'Fyodor Dostoevsky', 'language': 'en', 'original_language': 'ru', 'translator': 'David McDuff', 'genre': 'رواية', 'page_count': 732, 'price': 86.93, 'publisher': 'Penguin Classics', 'original_year': 1869, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية دوستويفسكي. ميشكين المصاب بالصرع يرجع إلى بطرسبورغ بعد', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1302, 'title': 'قصص مختارة', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'غائب طعمة فرمان', 'genre': 'قصص قصيرة', 'page_count': 519, 'price': 58.83, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'مختارات من قصص الكاتب الروسي فيودور دوستويفسكي القصيرة، تكشف', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2876, 'title': 'الليالي البيضاء', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'إبراهيم استنبولي', 'genre': 'رواية', 'page_count': None, 'price': 26.52, 'publisher': 'دار آفاق', 'original_year': 1848, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية قصيرة لدوستويفسكي عن شاب وحيد يلتقي فتاة فتنشأ بينهما ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2918, 'title': 'الجريمة والعقاب (1-2)', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'حسن محمود', 'genre': 'رواية', 'page_count': None, 'price': 96.3, 'publisher': 'دار آفاق', 'original_year': 1866, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية دوستويفسكي الشهيرة. راسكولنيكوف يقنع نفسه بأن العظماء ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1225, 'title': 'مسرات الحياة البسيطة', 'author': 'هيرمان هسه', 'language': 'ar', 'original_language': 'de', 'translator': 'أحمد الزناتي', 'genre': 'قصص قصيرة', 'page_count': 204, 'price': 51.75, 'publisher': 'منشورات حياة', 'original_year': 1949, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'مختارات من تأملات هيرمان هسه وحكاياته وقصائده عن القدرة على ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1256, 'title': 'صيف كلينجسور الأخير', 'author': 'هرمان هيسه', 'language': 'ar', 'original_language': 'de', 'translator': 'ستار سعيد زويني', 'genre': 'رواية', 'page_count': 96, 'price': 29.99, 'publisher': 'دار المدى', 'original_year': 1919, 'subgenres': '["رواية قصيرة"]', 'age_min': None, 'age_max': None, 'summary': 'كلنكسر رسام مبدع تسكنه فكرة الزوال، يعيش صيفًا محمومًا بالعم', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1340, 'title': 'الرحلة إلى الشرق', 'author': 'هرمان هيسه', 'language': 'ar', 'original_language': 'de', 'translator': 'سميرة الكيلانى', 'genre': 'رواية', 'page_count': 109, 'price': 12.9, 'publisher': 'دار آفاق', 'original_year': 1932, 'subgenres': '["رواية قصيرة"]', 'age_min': None, 'age_max': None, 'summary': 'الراوي ينضم إلى رابطة روحية تقوم برحلة غامضة إلى «الشرق»، وه', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5047, 'title': 'War and Peace', 'author': 'Leo Tolstoy', 'language': 'en', 'original_language': 'ru', 'translator': 'Anthony Briggs', 'genre': 'رواية', 'page_count': 1440, 'price': 112.89, 'publisher': None, 'original_year': 1869, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية تولستوي الكبرى. بيير الحائر وأندريه المتكبر وناتاشا ال', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5062, 'title': 'Anna karenina', 'author': 'leo tolstoy', 'language': 'en', 'original_language': 'ru', 'translator': 'Richard Pevear and Larissa Volokhonsky', 'genre': 'رواية', 'page_count': 838, 'price': 108.56, 'publisher': None, 'original_year': 1878, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية تولستوي. آنا تترك زوجها وابنها من أجل فرونسكي والمجتمع', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 696, 'title': 'موت إيفان إيليتش', 'author': 'ليو تولستوي', 'language': 'ar', 'original_language': 'ru', 'translator': 'سامر كروم', 'genre': 'رواية', 'page_count': 114, 'price': 49.22, 'publisher': 'دار الجمل', 'original_year': 1886, 'subgenres': '["كلاسيكيات", "رواية قصيرة"]', 'age_min': None, 'age_max': None, 'summary': 'قاضٍ ناجح عاش حياة «لائقة» وفق أعراف مجتمعه يصاب بمرض مميت، ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1233, 'title': 'السيد والخادم', 'author': 'ليو تولستوي', 'language': 'ar', 'original_language': 'ru', 'translator': 'صياح الجهيم', 'genre': 'رواية', 'page_count': 496, 'price': 73.25, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': '["رواية قصيرة"]', 'age_min': None, 'age_max': None, 'summary': 'مجلد يضم قصة «السيد والخادم» ومعها مجموعة من الأقاصيص والحكا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1237, 'title': 'حكايات شعبية', 'author': 'ليو تولستوي', 'language': 'ar', 'original_language': 'ru', 'translator': 'صياح جهيم', 'genre': 'قصص قصيرة', 'page_count': 638, 'price': 94.89, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'عشر حكايات تمثل مرحلة تولستوي الثانية التي غلب عليها همّ الت', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1298, 'title': 'يوميات الكونتيسة صوفيا تولستايا', 'author': 'صوفيا تولستايا', 'language': 'ar', 'original_language': 'ru', 'translator': 'عبد الله حبه', 'genre': 'سيرة ذاتية', 'page_count': 806, 'price': 109.31, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يوميات صوفيا تولستايا، التي عاشت نحو خمسين عامًا زوجة لليف ت', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4957, 'title': 'Pride and Prejudice', 'author': 'Jane Austen', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 435, 'price': 56.65, 'publisher': 'Penguin Classics', 'original_year': 1813, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية جين أوستن. إليزابيث بينيت ذكية حادة اللسان، ومستر دارس', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2887, 'title': 'مانسفيلد بارك', 'author': 'جين أوستن', 'language': 'ar', 'original_language': 'en', 'translator': 'إيناس التركي', 'genre': 'رواية', 'page_count': 704, 'price': 77.27, 'publisher': 'دار آفاق', 'original_year': 1814, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية كلاسيكية لجين أوستن عن فتاة فقيرة تنتقل لتعيش وسط عائل', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2917, 'title': 'كبرياء وهوى', 'author': 'جين أوستن', 'language': 'ar', 'original_language': 'en', 'translator': 'نبيل حلمي إسكندر', 'genre': 'رواية', 'page_count': 574, 'price': 77.27, 'publisher': 'دار آفاق', 'original_year': 1813, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'إليزابيث بينيت شابة ذكية مستقلة، ترى السيد دارسي الثري متكبر', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2923, 'title': 'إيما', 'author': 'جين أوستن', 'language': 'ar', 'original_language': 'en', 'translator': 'صالح زكى', 'genre': 'رواية', 'page_count': None, 'price': 77.27, 'publisher': 'دار آفاق', 'original_year': 1815, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'إيما وودهاوس ذكية ومرتاحة في بيتها بالريف الإنجليزي، وتظن أن', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4810, 'title': 'Chronicle of a Death Foretold', 'author': 'Gabriel García Márquez', 'language': 'en', 'original_language': 'es', 'translator': 'Gregory Rabassa', 'genre': 'رواية', 'page_count': 120, 'price': 95.58, 'publisher': None, 'original_year': 1981, 'subgenres': '["واقعية سحرية", "كلاسيكيات"]', 'age_min': None, 'age_max': None, 'summary': 'راوٍ يعيد بعد سنوات بناء جريمة قتل في بلدة كولومبية صغيرة كا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4932, 'title': 'Love in the time of cholera', 'author': 'Gabriel García Márquez', 'language': 'en', 'original_language': 'es', 'translator': 'Edith Grossman', 'genre': 'رواية', 'page_count': 348, 'price': 95.58, 'publisher': None, 'original_year': 1985, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية غابرييل غارسيا ماركيز. فلورنتينو أريثا يحب فيرمينا داث', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5323, 'title': 'مئة عام من العزلة', 'author': 'غابرييل غارسيا ماركيز', 'language': 'ar', 'original_language': 'es', 'translator': 'صالح علماني', 'genre': 'رواية', 'page_count': 463, 'price': 77.95, 'publisher': 'التنوير', 'original_year': 1967, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ماركيز الأشهر تحكي قصة عائلة بوينديا في قرية ماكوندو ا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5359, 'title': 'الجنرال في متاهته', 'author': 'غابرييل غارسيا ماركيز', 'language': 'ar', 'original_language': 'es', 'translator': 'صالح علماني', 'genre': 'رواية', 'page_count': 272, 'price': 47.17, 'publisher': 'التنوير', 'original_year': 1989, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'ماركيز يتتبع بوليفار، محرر خمس دول في أمريكا الجنوبية، وهو ي', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5363, 'title': 'الحب في زمن الكوليرا', 'author': 'غابرييل غارسيا ماركيز', 'language': 'ar', 'original_language': 'es', 'translator': 'صالح علماني', 'genre': 'رواية', 'page_count': 445, 'price': 77.95, 'publisher': 'التنوير', 'original_year': 1985, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'فلورنتينو أريثا يحب فيرمينا داثا، لكنها تتزوج طبيبًا ثريًّا،', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4825, 'title': '1Q84', 'author': 'Haruki Murakami', 'language': 'en', 'original_language': 'ja', 'translator': 'Jay Rubin and Philip Gabriel', 'genre': 'رواية', 'page_count': 1158, 'price': 112.89, 'publisher': None, 'original_year': 2009, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية هاروكي موراكامي الضخمة. في طوكيو 1984 تتقاطع حياة أوما', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4964, 'title': 'The Wind-up Bird Chronicle', 'author': 'Haruki Murakami', 'language': 'en', 'original_language': 'ja', 'translator': 'Jay Rubin', 'genre': 'رواية', 'page_count': 607, 'price': 82.6, 'publisher': 'Vintage', 'original_year': 1994, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'تورو أوكادا شاب ياباني يبدأ بالبحث عن قط ضائع وينتهي باحثًا ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4973, 'title': 'Kafka on the Shore', 'author': 'Haruki Murakami', 'language': 'en', 'original_language': 'ja', 'translator': 'Philip Gabriel', 'genre': 'رواية', 'page_count': 480, 'price': 73.95, 'publisher': 'Vintage', 'original_year': 2002, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'حكايتان متوازيتان: فتى في الخامسة عشرة يفر من لعنة أبيه، وعج', 'series_name': None, 'series_position': None, 'quantity': 2},
    {'book_id': 3778, 'title': 'مقتل الكومنداتور (2): مجاز يتحول', 'author': 'هاروكي موراكامي', 'language': 'ar', 'original_language': 'ja', 'translator': 'ميسرة عفيفي', 'genre': 'رواية', 'page_count': 479, 'price': 87.68, 'publisher': 'دار الآداب', 'original_year': 2017, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الجزء الثاني من رواية موراكامي، ويواصل حكاية الرسام الذي عثر', 'series_name': 'مقتل الكومنداتور', 'series_position': 2, 'quantity': 3},
    {'book_id': 3781, 'title': 'مهنتي هي الرواية', 'author': 'هاروكي موراكامي', 'language': 'ar', 'original_language': 'ja', 'translator': 'أحمد حسن المعيني', 'genre': 'فكر', 'page_count': 224, 'price': 44.41, 'publisher': 'دار الآداب', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'مقالات كتبها هاروكي موراكامي بمبادرة شخصية عن رحلته الطويلة ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 3782, 'title': 'كافكا على الشاطئ', 'author': 'هاروكي موراكامي', 'language': 'ar', 'original_language': 'ja', 'translator': 'إيمان حرز الله', 'genre': 'رواية', 'page_count': 621, 'price': 78.06, 'publisher': 'دار الآداب', 'original_year': 2002, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'حكايتان متوازيتان: فتى في الخامسة عشرة يفر من لعنة أبيه، وعج', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2899, 'title': '1984', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'شفيق أسعد فريد، عبد الحميد محجوب', 'genre': 'رواية', 'page_count': 447, 'price': 45.55, 'publisher': 'دار آفاق', 'original_year': 1949, 'subgenres': '["ديستوبيا"]', 'age_min': None, 'age_max': None, 'summary': 'رواية جورج أورويل عن دولة شمولية تراقب أفكار الناس وأفعالهم ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2983, 'title': '1984', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'حازم حامد سلامة', 'genre': 'رواية', 'page_count': 407, 'price': 58.83, 'publisher': 'دار الأهلية', 'original_year': 1949, 'subgenres': '["ديستوبيا"]', 'age_min': None, 'age_max': None, 'summary': 'رواية جورج أورويل عن دولة شمولية تراقب أفكار الناس وأفعالهم ', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4920, 'title': "The Handmaid's Tale", 'author': 'Margaret Atwood', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 311, 'price': 73.95, 'publisher': 'Anchor', 'original_year': 1985, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية مارغريت آتوود. بعد انقلاب في أمريكا تُحرم النساء من كل', 'series_name': "The Handmaid's Tale", 'series_position': 1, 'quantity': 3},
    {'book_id': 1882, 'title': 'اللص والكلاب (رواية مصورة)', 'author': 'نجيب محفوظ (سيناريو محمد إسماعيل أمين، رسوم ميجو وآخرين)', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'قصص مصورة', 'page_count': 120, 'price': 54.03, 'publisher': 'دار المحروسة', 'original_year': None, 'subgenres': '["رواية مصورة"]', 'age_min': None, 'age_max': None, 'summary': 'اقتباس مصور لرواية نجيب محفوظ: سعيد مهران يخرج من السجن ليجد', 'series_name': None, 'series_position': None, 'quantity': 5},
    {'book_id': 4195, 'title': 'اللص والكلاب', 'author': 'نجيب محفوظ', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 120, 'price': 24.55, 'publisher': 'دار ديوان', 'original_year': 1961, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية نجيب محفوظ. سعيد مهران لص علّمه مثقف أن السرقة عدل، ثم', 'series_name': None, 'series_position': None, 'quantity': 0},
    {'book_id': 4177, 'title': 'العائش في الحقيقة', 'author': 'نجيب محفوظ', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 160, 'price': 30.25, 'publisher': 'دار ديوان', 'original_year': 1985, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الشاب مري مون يريد أن يعرف حقيقة الفرعون أخناتون وثورته الدي', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4582, 'title': 'دعاء الكروان', 'author': 'طه حسين', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 136, 'price': 22.02, 'publisher': 'دار ديوان', 'original_year': 1934, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'آمنة فتاة من الريف المصري تقع على أسرتها مأساة، فتمضي تطلب ا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 2730, 'title': 'العبرات', 'author': 'مصطفى لطفي المنفلوطي', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'قصص قصيرة', 'page_count': 208, 'price': 34.8, 'publisher': 'دار الأهلية', 'original_year': 1915, 'subgenres': '["تعريب"]', 'age_min': None, 'age_max': None, 'summary': 'مجموعة قصص يغلب عليها الطابع المأساوي، موضوعاتها الحب والفقد', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4584, 'title': 'الأيام', 'author': 'طه حسين', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'سيرة ذاتية', 'page_count': 352, 'price': 41.63, 'publisher': 'دار ديوان', 'original_year': 1927, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'سيرة طه حسين الذاتية: طفولة كفيف في ريف مصر بين الفقر والجهل', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1502, 'title': 'قادة الفكر', 'author': 'طه حسين', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'فكر', 'page_count': 157, 'price': 49.22, 'publisher': 'منشورات الربيع', 'original_year': 1925, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يتتبع طه حسين تطور الفكر الإنساني وجذور الحضارة الأوروبية في', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 5571, 'title': 'إبراهيم الكاتب', 'author': 'إبراهيم عبد القادر المازني', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 99, 'price': 10.35, 'publisher': 'الشروق', 'original_year': 1931, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'إبراهيم يترك ممرضته ماري ويلجأ إلى بيت خالته في الريف، فتتنا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 1459, 'title': 'الشيهانة', 'author': 'مايا الطرابيلي', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 344, 'price': 58.83, 'publisher': 'تنمية', 'original_year': 2022, 'subgenres': '["رواية تاريخية", "فانتازيا"]', 'age_min': None, 'age_max': None, 'summary': 'رحلة غرائبية بين مضارب البدو وعوالم الغجر تبحث فيها بطلة عن ', 'series_name': None, 'series_position': None, 'quantity': 5},
    {'book_id': 685, 'title': 'أضواء سبتمبر', 'author': 'كارلوس ثافون', 'language': 'ar', 'original_language': 'es', 'translator': 'معاوية عبد المجيد', 'genre': 'يافعين', 'page_count': 320, 'price': 49.22, 'publisher': 'دار الجمل', 'original_year': 1995, 'subgenres': '["فانتازيا مظلمة", "أدب اليافعين"]', 'age_min': 12, 'age_max': None, 'summary': 'أرملة وطفلاها ينتقلون إلى قرية ساحلية للعمل عند صانع ألعاب م', 'series_name': 'ثلاثية الضباب', 'series_position': 3, 'quantity': 6},
    {'book_id': 686, 'title': 'قصر منتصف الليل', 'author': 'كارلوس زافون', 'language': 'ar', 'original_language': 'es', 'translator': 'معاوية عبد المجيد', 'genre': 'يافعين', 'page_count': 304, 'price': 39.61, 'publisher': 'دار الجمل', 'original_year': 1994, 'subgenres': '["فانتازيا مظلمة", "أدب اليافعين"]', 'age_min': 12, 'age_max': None, 'summary': 'في كلكتا عام 1932 يقترب بن وأصدقاؤه من الجمعية السرية لـ«قصر', 'series_name': 'ثلاثية الضباب', 'series_position': 2, 'quantity': 6},
    {'book_id': 677, 'title': 'أمير الضباب', 'author': 'كارلوس ثافون', 'language': 'ar', 'original_language': 'es', 'translator': 'معاوية عبد المجيد', 'genre': 'يافعين', 'page_count': 224, 'price': 39.61, 'publisher': 'دار الجمل', 'original_year': 1993, 'subgenres': '["فانتازيا مظلمة", "أدب اليافعين"]', 'age_min': 12, 'age_max': None, 'summary': 'تنتقل عائلة ماكس إلى بلدة ساحلية هربًا من الحرب، فيكتشف حديق', 'series_name': 'ثلاثية الضباب', 'series_position': 1, 'quantity': 10},
    {'book_id': 3229, 'title': 'مومو', 'author': 'ميشائيل إنده', 'language': 'ar', 'original_language': 'de', 'translator': 'بثينة الإبراهيم', 'genre': 'أطفال', 'page_count': 240, 'price': 62.68, 'publisher': 'دار وسم', 'original_year': 1973, 'subgenres': '["فانتازيا", "كلاسيكيات"]', 'age_min': 12, 'age_max': None, 'summary': 'مومو، فتاة صغيرة تجيد الإصغاء، تواجه «الرجال الرماديين» الذي', 'series_name': None, 'series_position': None, 'quantity': 6},
    {'book_id': 2136, 'title': 'باتمان: عودة فارس الظلام', 'author': 'فرانك ميلر', 'language': 'ar', 'original_language': 'en', 'translator': 'محمد عبد الله سامي', 'genre': 'قصص مصورة', 'page_count': 208, 'price': 78.06, 'publisher': 'دار المحروسة', 'original_year': 1986, 'subgenres': '["رواية مصورة", "أبطال خارقون"]', 'age_min': None, 'age_max': None, 'summary': 'بروس واين في الخمسين من عمره، بعد عشر سنوات من اعتزاله، يعود', 'series_name': None, 'series_position': None, 'quantity': 5},
    {'book_id': 2144, 'title': 'باتمان: المزحة القاتلة', 'author': 'آلان مور', 'language': 'ar', 'original_language': 'en', 'translator': 'محمد عبد الله سامي', 'genre': 'قصص مصورة', 'page_count': 112, 'price': 51.62, 'publisher': 'دار المحروسة', 'original_year': 1988, 'subgenres': '["رواية مصورة", "أبطال خارقون"]', 'age_min': None, 'age_max': None, 'summary': 'الجوكر يهرب ويحاول أن يثبت أن يومًا سيئًا واحدًا يكفي ليجن أ', 'series_name': None, 'series_position': None, 'quantity': 5},
    {'book_id': 1897, 'title': 'الحراس', 'author': 'آلان مور (رسوم ديف غيبونز)', 'language': 'ar', 'original_language': 'en', 'translator': 'أحمد جمال سعد الدين', 'genre': 'قصص مصورة', 'page_count': 415, 'price': 150.17, 'publisher': 'دار المحروسة', 'original_year': 1986, 'subgenres': '["رواية مصورة", "أبطال خارقون", "تشويق"]', 'age_min': None, 'age_max': None, 'summary': 'في أمريكا بديلة عام 1985 على شفا حرب نووية، يُقتل بطل مقنّع ', 'series_name': None, 'series_position': None, 'quantity': 5},
    {'book_id': 2313, 'title': 'بائع الكلمات', 'author': 'هيا القاسم', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'أطفال', 'page_count': 32, 'price': 54.28, 'publisher': 'دار الهدهد للاطفال', 'original_year': None, 'subgenres': None, 'age_min': 6, 'age_max': 9, 'summary': 'في قرية الظلال اختفت الابتسامات، فلم يعد أحد يضحك، وخيّم الم', 'series_name': None, 'series_position': None, 'quantity': 4},
    {'book_id': 2283, 'title': 'فلسفة كرة القدم .. ما وراء اللعبة من انجلترا', 'author': 'ستيفن مامفورد', 'language': 'ar', 'original_language': 'en', 'translator': 'محمد عثمان خليفة', 'genre': 'فكر', 'page_count': None, 'price': 24.64, 'publisher': 'دار العربي', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'ينطلق الفيلسوف والمشجع ستيفن مامفورد من أن كرة القدم لعبة بس', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 4760, 'title': 'لغز كرة القدم', 'author': 'مارتن ودمارك', 'language': 'ar', 'original_language': 'sv', 'translator': 'جاسم الولائي', 'genre': 'أطفال', 'page_count': 90, 'price': 85.05, 'publisher': 'المنى', 'original_year': None, 'subgenres': None, 'age_min': 6, 'age_max': 9, 'summary': 'إنها أهم مباراة في السنة بين فريق بلدة فالبي وضيوفه، ورئيس ا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 3004, 'title': 'جدل الحرية والآخر والنهضة', 'author': 'خالد الكركي', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'فكر', 'page_count': 190, 'price': 28.07, 'publisher': 'دار جداول', 'original_year': 2015, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يجمع خالد الكركي أبحاثًا تدور حول ما يواجه الأمة في سعيها إل', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 3005, 'title': 'جدل العدالة الاجتماعية في الفكر الليبرالي', 'author': 'نوفل الحاج لطيف', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'فكر', 'page_count': 344, 'price': 54.99, 'publisher': 'دار جداول', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يدرس نوفل الحاج لطيف الخلاف بين جون رولز والمنفعية حول العدا', 'series_name': None, 'series_position': None, 'quantity': 3},
    {'book_id': 3006, 'title': 'في الفكر السياسي العربي الإسلامي من الإمامة والخلافة .. إلى الدولة: مقاربة في نشأة وتطور النظريتين السياسيتين السنية والشيعية', 'author': 'عبد العزيز العماري', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'فكر', 'page_count': 1096, 'price': 174.2, 'publisher': 'دار جداول', 'original_year': 2015, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يقرأ عبد العزيز العماري الفكر السياسي عند أهل السنة وعند الش', 'series_name': None, 'series_position': None, 'quantity': 2},
    {'book_id': 3008, 'title': 'صحفيون تحت النار: الأخطار النفسية لتغطية الحرب', 'author': 'أنتوني فاينشتاين', 'language': 'ar', 'original_language': 'en', 'translator': 'فؤاد عبد المطلب', 'genre': 'فكر', 'page_count': 320, 'price': 62.68, 'publisher': 'دار جداول', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يدرس الطبيب النفسي أنتوني فاينشتاين ما يتعرض له مراسلو الحرو', 'series_name': None, 'series_position': None, 'quantity': 3},
]

base = [dict(b) for b in A.list_books(only_active=False)][:len(BOOKS46) + 70]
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
def respond(conv, facts_json, guidance, *a, **k):
    facts = json.loads(facts_json); captured.append({"facts": facts, "guidance": guidance})
    return {"reply": "ok", "show_book_ids": [f["id"] for f in facts][:2], "suggestions": [], "unanswered": ""}
A.chat.respond = respond

ID = {}      # real book id -> test book id
books = []
for k, b in enumerate([dict(x) for x in base]):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="رواية عن الحياة اليومية في المدينة",
             hook="", keywords="", subjects="", subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar",
             age_min=None, age_max=None, page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None,
             translator=None, publisher=None, price=50, original_language="ar")
    if k < len(BOOKS46):
        rb = BOOKS46[k]
        ID[rb["book_id"]] = b["book_id"]
        b.update({f: v for f, v in rb.items() if f != "book_id"})
        b["language"] = (b.get("language") or "ar").strip() or "ar"
    books.append(b)
A.list_books = lambda *a, **k: books
A.topics._cache.update(key=None)
A.work_title1115.cache_clear()
A.book_origins = lambda: {}
T = lambda rid: ID[rid]
conn = models.get_connection()
conn.execute("UPDATE books SET quantity = 0")
for b in books:
    conn.execute("UPDATE books SET quantity = ?, active = 1, author = ?, title = ?, language = ? WHERE book_id = ?",
                 (b["quantity"], b["author"], b["title"], b["language"], b["book_id"]))
conn.execute(f"DELETE FROM book_authors WHERE book_id IN ({','.join(str(b['book_id']) for b in books)})")
AID = {}     # real author id -> test author id
for _rid, _ar, _la, _al in AUTHORS46:
    _rec = authors.lookup(_ar, conn=conn, spelling=False)
    if _rec is None:
        _id = conn.execute("INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
                           (_ar, _la, json.dumps(_al, ensure_ascii=False))).lastrowid
    else:
        _id = _rec["author_id"]
        conn.execute("UPDATE authors SET name_latin = ?, aliases = ? WHERE author_id = ?", (_la, json.dumps(_al, ensure_ascii=False), _id))
    AID[_rid] = _id
for _bid, _aid in LINKS46:
    conn.execute("INSERT OR IGNORE INTO book_authors (book_id, author_id, role, position, source) VALUES (?, ?, 'author', 0, 'research')",
                 (T(_bid), AID[_aid]))
honors.ensure_table(conn)
conn.commit(); conn.close()
honors.clear_cache()
getattr(A, "_author_spellings42", None) and A._author_spellings42.cache_clear()
getattr(author_flow, "_IDX46", {}).update(sig=None)
BY = {}      # real author id -> {test book id: copy language}
for _bid, _aid in LINKS46:
    BY.setdefault(_aid, {})[T(_bid)] = next(x["language"] for x in BOOKS46 if x["book_id"] == _bid)


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


# ---------------------------------------------------------------- (1) the author table
CAM, HEM, KAF, ZW, ORW, CB, EB, DUM, DUMF, DIC, DOS, HES, TOL, AUS, MAR = 188, 721, 126, 500, 102, 1129, 1130, 1138, 711, 853, 636, 752, 128, 1128, 627
ROWS = [
    ("en", "Hemingway or Camus, but only if you have them in English", {HEM, CAM}, "en", "Hemingway or Camus"),   # the round's 3.1
    ("en", "Do you stock the Brontë sisters at all?", {CB, EB}, None, "Brontë sisters"),                          # the round's 11.1
    ("en", "Anything by the Brontës?", {CB, EB}, None, "the Brontës"),
    ("en", "Camus and Kafka, please", {CAM, KAF}, None, "Camus and Kafka"),
    ("en", "Camus's books", {CAM}, None, "Camus's"),
    ("en", "anything by orwell in english?", {ORW}, "en", "orwell"),
    ("en", "Got any Dostoevsky?", {DOS}, None, "Dostoevsky"),
    ("en", "Zweig or Orwell, English if possible", {ZW, ORW}, "en", "Zweig or Orwell"),
    ("en", "Do you have Charles Dickens?", {DIC}, None, "Charles Dickens"),
    ("en", "Albert Camus", {CAM}, None, "Albert Camus"),
    ("en", "Books by Ernest Hemingway", {HEM}, None, "Ernest Hemingway"),
    ("en", "Hesse's novels in English", {HES}, "en", "Hesse's"),
    ("en", "Anything by Dumas?", "Q", None, "Dumas"),
    ("en", "Emily Brontë then, an English copy please", {EB}, "en", "Emily Brontë"),
    ("en", "Tolstoy or Dostoevsky?", {TOL, DOS}, None, "Tolstoy or Dostoevsky"),
    ("en", "Do you have anything by Kafka or Hesse? English copies only", {KAF, HES}, "en", "Kafka or Hesse"),
    ("en", "Jane Austen and the Brontë sisters", {AUS, CB, EB}, None, "Jane Austen and the Brontë sisters"),
    ("en", "something by Marquez", {MAR}, None, "Marquez"),
    ("en", "Charlotte or Emily Brontë?", {CB, EB}, None, "Charlotte or Emily Brontë"),
    ("en", "Is there any Zweig?", {ZW}, None, "Zweig"),
    ("en", "Kafka books please", {KAF}, None, "Kafka"),
    ("en", "Brontë?", "Q", None, "Brontë"),
    ("ar", "كتب كامو", {CAM}, None, "كامو"),
    ("ar", "عندكم لكامو؟", {CAM}, None, "لكامو"),
    ("ar", "همنغواي ولا كامو؟", {HEM, CAM}, None, "همنغواي ولا كامو"),
    ("ar", "همنغواي أو كامو بس بالإنجليزي", {HEM, CAM}, "en", "همنغواي أو كامو"),
    ("ar", "أبي شي لأخوات برونتي", {CB, EB}, None, "أخوات برونتي"),
    ("ar", "الأخوات برونتي عندكم؟", {CB, EB}, None, "الأخوات برونتي"),
    ("ar", "روايات دوستويفسكي", {DOS}, None, "دوستويفسكي"),
    ("ar", "كافكا وزفايغ", {KAF, ZW}, None, "كافكا وزفايغ"),
    ("ar", "ستيفان زفايغ أو جورج أورويل", {ZW, ORW}, None, "ستيفان زفايغ أو جورج أورويل"),
    ("ar", "تشارلز ديكنز بالانجليزي", {DIC}, "en", "تشارلز ديكنز"),
    ("ar", "عندكم شي لإرنست همنغواي؟", {HEM}, None, "إرنست همنغواي"),
    ("ar", "Camus عندكم؟", {CAM}, None, "Camus"),
    ("ar", "أبي كتب Orwell بالنسخة الإنجليزية", {ORW}, "en", "Orwell"),
    ("ar", "لكافكا أو لهيسه", {KAF, HES}, None, "كافكا أو هيسه"),
    ("ar", "عندكم دوما؟", "Q", None, "دوما"),
    ("ar", "شارلوت وإميلي برونتي", {CB, EB}, None, "شارلوت وإميلي برونتي"),
    ("ar", "أي شي من تأليف كامو", {CAM}, None, "كامو"),
    ("ar", "برونتي", "Q", None, "برونتي"),
    ("ar", "ماركيز أو تولستوي", {MAR, TOL}, None, "ماركيز أو تولستوي"),
    ("ar", "وش عندكم لجين أوستن وأخوات برونتي؟", {AUS, CB, EB}, None, "جين أوستن وأخوات برونتي"),
]
BAD = re.compile(r"full name|couldn’t find an author|ما لقيت عندنا مؤلف|وش اسم المؤلف|اسم المؤلف كامل|We don’t have an author named|ما عندنا مؤلف باسم"
                 r"|have no books by|ما عندنا الآن كتب لـ|no copies of this author", re.I)
_failed_rows = set()
for ri, (lang, msg, exp, cl, nw) in enumerate(ROWS):
    for vn, it in (("no name", dict(author_request={"name_as_written": "", "full_name": "", "aliases": [], "mode": "works"})),
                   ("own phrase", dict(author_request={"name_as_written": nw, "full_name": "", "aliases": [], "mode": "works"}, copy_language=cl)),
                   ("no request", dict(author_request={"mode": "none"}))):
        _r, ids, _g, _d = run([msg], language=lang, **it)
        rep = _r.get("reply") or ""
        why = ""
        if BAD.search(rep):
            why = "says no such author / asks the full name"
        elif exp == "Q":
            if not ((re.search(r"Do you mean|Which one|تقصد", rep) and len(re.findall(r"«([^»]+)»", rep)) >= 2)
                    or len({a for a in (DUM, DUMF, CB, EB) if set(ids) & set(BY.get(a, {}))}) >= 2):
                why = "no which-one question with two options"
        elif not ids:
            why = "no books"
        else:
            for a in exp:
                if not set(ids) & set(BY.get(a, {})):
                    why = f"none of {a}'s books"
                elif cl == "en" and "en" in BY[a].values() and not any(BY[a].get(i) == "en" for i in ids):
                    why = f"no English copy of {a}"
            if not why and sum(1 for i in ids if any(i in BY.get(a, {}) for a in exp)) < 0.7 * len(ids):
                why = "books of other authors"
        if why:
            _failed_rows.add(ri)
        ok(not why, f"table {ri:2d} ({vn}): «{msg}» → {'the which-one question or both' if exp == 'Q' else 'their books'} ({why or 'ok'}; {rep[:50]})")
ok(not _failed_rows, f"the author table: {len(ROWS) - len(_failed_rows)} / {len(ROWS)} phrasings right under every interpreter reading")

# the people read (unit)
_who = lambda t, **k: [sorted(AID_R.get(a, a) for a in p["ids"]) for p in _pn46(t, authors, **k)]
AID_R = {v: k for k, v in AID.items()}
ok(_who("Hemingway or Camus, but only if you have them in English") == [[HEM], [CAM]]
   and _who("Do you stock the Brontë sisters at all?") == [[CB, EB]] and _who("Charlotte or Emily Brontë") == [[CB], [EB]]
   and _who("شارلوت وإميلي برونتي") == [[CB], [EB]] and _who("أبي شي لأخوات برونتي") == [[CB, EB]],
   "persons: «or» / «sisters» / a first name joined before the family name / «لأخوات»")
ok(_who("كتاب عن كامو") == [] and _who("فن العيش الحكيم") == [] and _who("the king of the north") == [] and _who("رواية حب حزينة") == [],
   "persons negative: a name after «عن», ordinary words, a lower-case common word")
ok(_who("Kafka") == [[KAF]] and len((_pn46("Dumas", authors) or [{}])[0].get("ids") or []) == 2 and (_pn46("Dumas", authors) or [{}])[0].get("ambiguous"),
   "persons: «Kafka» is Franz (3 in stock / 1); «Dumas» two comparable records, a which-one")

# negatives on the whole path
NEG = [("ar", "أبي كتاب عن كامو", {"author_request": {"mode": "none"}}),
       ("en", "A book about Hemingway's life", {"author_request": {"mode": "none"}}),
       ("en", "Something like Kafka", {"author_request": {"mode": "none"}}),
       ("en", "Kafka on the Shore", {"author_request": {"mode": "none"}}),
       ("ar", "كافكا على الشاطئ", {"author_request": {"mode": "none"}}),
       ("ar", "ابي رواية مثل روايات محفوظ", {"author_request": {"mode": "none"}}),
       ("ar", "رواية حب حزينة", {"author_request": {"mode": "none"}}),
       ("ar", "كافكا على الشاطئ لموراكامي عندكم؟", {"author_request": {"name_as_written": "موراكامي", "full_name": "هاروكي موراكامي", "mode": "works"}}),
       ("en", "Something like Camus please", {"author_request": {"name_as_written": "Camus", "mode": "similar"}}),
       ("en", "I loved The Stranger by Camus, what else is like it?", {"author_request": {"mode": "none"}, "mentioned_titles": ["The Stranger"]}),
       ("ar", "رواية عن الحرب لهمنغواي", {"author_request": {"name_as_written": "همنغواي", "full_name": "إرنست همنغواي", "mode": "works"}})]
for lang, msg, it in NEG:
    _r, ids, _g, _d = run([msg], language=lang, **it)
    ok(not _d.get("authors_named46"), f"negative: «{msg}» keeps the interpreter's request ({_d.get('authors_named46')})")

# ---------------------------------------------------------------- (2) 27.1
_AB = {b["book_id"]: b for b in books}
ok((A.find_publisher([], "جداول عندهم كتب فكر وفلسفة حلوة، وش المتوفر منها؟", _AB) or ("", ""))[1] == "دار جداول"
   and (A.find_publisher([], "جداول عندها روايات؟", _AB) or ("", ""))[1] == "دار جداول",
   "27.1: «جداول عندهم / عندها …» is the publisher «دار جداول»")
ok(A.find_publisher([], "عندهم كتب عن جداول الضرب للأطفال", _AB) is None and A.find_publisher([], "عيالي عندهم كتب فكر", _AB) is None,
   "27.1 negative: «عن جداول» is a subject; «عندهم» alone names no publisher")
_r, ids, _g, _d = run(["جداول عندهم كتب فكر وفلسفة حلوة، وش المتوفر منها؟"], prefs={"genres": ["فكر"], "unsupported_requests": ["فلسفة", "جداول"]})
_jad = {T(b["book_id"]) for b in BOOKS46 if "جداول" in (b.get("publisher") or "")}
ok(ids and set(ids) & _jad and "جداول" not in str((_d.get("reference") or {}).get("topic_phrases")),
   f"27.1: the house's books, «جداول» no subject ({ids[:4]})")

# ---------------------------------------------------------------- (3) 35
ok(A.wanted_edition("ابي Nineteen Eighty-Four بالنسخة الانقليزية") == "en" and A.wanted_edition("أبيها بالطبعة الإنجليزية") == "en"
   and A.wanted_edition("النسخة العربية لو سمحت") == "ar" and A.wanted_edition("أبيها بالعربي مو بالنسخة الانجليزية") == "ar",
   "35: «بالنسخة الانقليزية / بالطبعة الإنجليزية / النسخة العربية» are the copy's language; refused after «مو»")
_nt46 = getattr(A, "_num_title46", lambda t: t)
ok(_nt46("Nineteen Eighty-Four") == "1984" and _nt46("Animal Farm") == "Animal Farm", "35: \"Nineteen Eighty-Four\" is «1984»")
_r, ids, _g, _d = run(["ابي Nineteen Eighty-Four بالنسخة الانقليزية"], mentioned_titles=["1984"])
ok(ids[:1] == [T(5070)] and T(2899) not in ids and T(2983) not in ids and "موجود عندنا باللغة الإنجليزية" in _g,
   f"35.1: the English «1984» (5070) first, no Arabic copy, and the reply told it is here in English ({ids[:4]})")
_r, ids, _g, _d = run(["عندكم 1984 لأورويل بالنسخة الانجليزية؟"], mentioned_titles=["1984"], intent="about_book")
ok(ids[:1] == [T(5070)] and T(2899) not in ids, f"fresh: «1984 … بالنسخة الانجليزية» → the English copy ({ids[:3]})")
_r, ids, _g, _d = run(["عندكم 1984 لأورويل؟"], mentioned_titles=["1984"], intent="about_book")
ok(T(2899) in ids[:3], f"35 negative: no language asked → the Arabic copies stay ({ids[:3]})")
_a35 = {"role": "assistant", "content": "عندنا «1984» بالإنجليزية، وأرشّح لك «The Handmaid's Tale».", "book_ids": [T(5070), T(4920)]}
_r, ids, _g, _d = run(["ابي Nineteen Eighty-Four بالنسخة الانقليزية", _a35, "كم سعرها؟"], intent="about_book", mentioned_titles=["The Handmaid's Tale"])
ok(ids[:1] == [T(5070)] and _d.get("pronoun_said46") == T(5070), f"35.2: «كم سعرها؟» is the «1984» he asked for, not the other card ({ids[:2]})")
_a35b = {"role": "assistant", "content": "سعر «The Handmaid's Tale» ٧٣٫٩٥ ريال.", "book_ids": [T(4920)]}
_r, ids, _g, _d = run(["ابي Nineteen Eighty-Four بالنسخة الانقليزية", _a35, "كم سعرها؟", _a35b, "لا اقصد ١٩٨٤ الانجليزية، كم سعرها؟"],
                      intent="about_book", mentioned_titles=["The Handmaid's Tale"])
ok(ids[:1] == [T(5070)] and "نسختنا الإنجليزية" in _g, f"35.3: «١٩٨٤ الانجليزية» is the English copy (69.63), named now ({ids[:2]})")
_a35c = {"role": "assistant", "content": "عندنا «1984» و«The Handmaid's Tale».", "book_ids": [T(2899), T(4920)]}
ok(_ps46(["عندكم شي ديستوبيا؟", "كم سعرها؟"], [T(2899), T(4920)], _AB) is None,
   "35 negative: two cards and nothing that says which → no pronoun book (the model reads it)")

# ---------------------------------------------------------------- (4) 18.1 / 18.3
ok(A.kid_mentioned(["بنيتي مدمنة كوميكس، وش عندكم؟"]) == "f" and A.child_said("فيه شي كذا لعمرها؟")
   and not A.child_said("ابي رواية عن العمر والزمن"), "18: «بنيتي» is a daughter; «لعمرها» points at the child")
_r, ids, _g, _d = run(["بنيتي مدمنة كوميكس، وش عندكم؟"], prefs={"genres": ["قصص مصورة"], "audience": "children"})
ok("كم عمر" in (_r.get("reply") or "") and "للطفل ولا للكبار" not in (_r.get("reply") or ""), f"18.1: her age asked ({(_r.get('reply') or '')[:40]})")
_c18 = ["بنيتي مدمنة كوميكس، وش عندكم؟", {"role": "assistant", "content": "تبي كتب قصص مصورة للطفل ولا للكبار؟", "book_ids": []}, "عمرها ٨",
        {"role": "assistant", "content": "أنصحك بـ«بائع الكلمات» لهيا القاسم، قصة مصورة مناسبة لعمرها وتثير فضولها. بنتك تميل للقصص الخيالية؟",
         "book_ids": [T(2313)]}]   # (the round's own replies)
_r, ids, _g, _d = run(_c18 + ["لا اقصد كوميكس زي مجلات الأبطال، فيه شي كذا لعمرها؟"],
                      prefs={"genres": ["قصص مصورة"], "subgenres": ["أبطال خارقون"], "audience": "children"})
_adult18 = {T(2136), T(2144), T(1897)}
ok(not (set(ids) & _adult18) and _r.get("audience") == "children" and _r.get("audience_age") == 8,
   f"18.3: no adult superhero comic for a girl of 8, her age kept ({ids[:4]}, {_r.get('audience')} {_r.get('audience_age')})")
_r, ids, _g, _d = run(["ولدي عمره ٧ يحب الرسوم", {"role": "assistant", "content": "«بائع الكلمات»", "book_ids": [T(2313)]},
                       "ابي قصص مصورة أبطال تناسب عمره"], prefs={"genres": ["قصص مصورة"], "subgenres": ["أبطال خارقون"], "audience": "children"})
ok(not (set(ids) & _adult18), f"fresh: a boy of 7, superheroes → no Batman / Watchmen ({ids[:4]})")

# ---------------------------------------------------------------- (5) medium
_r, ids, _g, _d = run(["ابي شي من ادب عصر النهضه بالعربي، من اخر القرن ١٩ لين اول القرن ٢٠"],
                      prefs={"unsupported_requests": ["النهضة"], "original_languages": ["ar"]})
ok({T(4582), T(2730), T(4584)} & set(ids) and len({T(4582), T(2730), T(4584), T(5571), T(1502)} & set(ids)) >= 3
   and "النهضه" not in str((_d.get("reference") or {}).get("topic_phrases")), f"2.1: the Nahda years, «النهضة» no subject ({ids[:6]})")
_r, ids, _g, _d = run(["أبي كتب عن النهضة الأوروبية"], prefs={"unsupported_requests": ["النهضة الأوروبية"]})
ok("1866" not in _g, "2.1 negative: the European Renaissance is a subject, no Nahda years")
_a20 = {"role": "assistant", "content": "«أمير الضباب»", "book_ids": [T(677)]}
P20 = {"subgenres": ["فانتازيا", "سحر"], "original_languages": ["ar"], "translated": "no", "audience": "young_adult"}
_r, ids, _g, _d = run(["انا عمري ١٦ وابغى فانتازيا فيها سحر", _a20, "ابي شي عربي مو مترجم"], prefs=P20)
_tr20 = {T(685), T(686), T(3229)}
ok(not (set(ids) & _tr20) and T(1459) in ids, f"20.2: «الشيهانة» (Arabic fantasy), no translated book from the young shelves ({ids[:6]})")
_r, ids, _g, _d = run(["انا عمري ١٦ وابغى فانتازيا فيها سحر"], prefs={"subgenres": ["فانتازيا", "سحر"], "audience": "young_adult"})
ok(set(ids) & _tr20, f"20.2 negative: no language wish → the young shelves' translated fantasy as before ({ids[:5]})")
_a26 = {"role": "assistant", "content": "رواية «اللص والكلاب» لنجيب محفوظ مو متوفرة حاليًا، لكن عندنا «اللص والكلاب (رواية مصورة)» و«العائش في الحقيقة».",
        "book_ids": [T(1882), T(4177)]}
_r, ids, _g, _d = run(["قصة سعيد مهران اللي طلع من السجن ينتقم، لمحفوظ، تقدر تجيبها لي؟", _a26, "كم سعر المصورة؟"],
                      intent="about_book", mentioned_titles=["اللص والكلاب"])
ok(ids[:1] == [T(1882)] and _d.get("pronoun_said46") == T(1882), f"26.2: «المصورة» is the graphic novel shown (54.03) ({ids[:2]})")
_r, ids, _g, _d = run(["قصة سعيد مهران اللي طلع من السجن ينتقم، لمحفوظ، تقدر تجيبها لي؟", _a26, "كم سعرها؟"],
                      intent="about_book", mentioned_titles=["اللص والكلاب"])
ok(ids[:1] == [T(4195)], f"26.2 negative: «كم سعرها؟» is still the original asked for (not in stock) ({ids[:2]})")

# ---------------------------------------------------------------- (6) minor 37.2
_ix = topics.index({i: {"book_id": i, "title": "تاريخ " + str(i), "summary": ("السعوديه" if i == 1 else "رواية عن المدينة"), "subjects": ""}
                   for i in range(1, 41)})   # «السعودية» in one book of forty: a rare word, cut away as a nisba adjective
ok(topics.core_word("كرة القدم السعودية", _ix) == normalize("كرة القدم") and topics.core_word("النماذج اللغوية", _ix) is None,
   "37.2: «كرة القدم السعودية» found nowhere → «كرة القدم»; «النماذج اللغوية» is never cut (QADFIX45)")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
