"""[QADFIX47] Fixes for the QAD round 2026-11-22 (Ibrahim's standing word 2026-11-06: fixes go ahead, doubtful ones are listed), with
Ibrahim's decision of 2026-11-22 on QADFIX45 (c) and the library inbox item INBOX1121:
(1) grave 1.2–1.3 (the QADFIX42 6.1 → 44 1.1 → 45 2.1 → 46 3.1 / 11.1 family, the fifth time): after the Brontë cards, "Which one is
    shorter, and how much is it?" → "What is the author's full name?" twice (an author request carried from the turn before, «Brontës», no
    full name). Fixed at the root: a question about the books just shown never goes through the author gate (app.shown_followup47), and a
    carried author request is read from the visitor's own earlier words (app.carried_author47). THE TABLE below: follow-up phrasings
    (Arabic and English) after the cards of four conversations, each under three readings of the interpreter (a carried name the
    records do not hold, no name, the family name alone) and two intents;
(2) grave 33.1 «بين عالم صوفي وتاريخ الفلسفة الغربية لراسل» → «مو موجود عندنا»: «تاريخ الفلسفة الغربية 1/3» (5379) first among the titles;
(3) medium 12.1 longest on «الصحراء والبدو»; 18.1 «الكنوز» (a broken plural); 20.1 the author known from his work (no one-option
    question); 26.1 the publisher said by the first answer kept; 46.1 «أغنية الجليد والنار» is «A Song of Ice and Fire»;
(4) minor 4.1 «المتوسط حقهم دواوين شعر؟» → no «للطفل ولا للكبار؟» first;
(5) Ibrahim 2026-11-22 (QADFIX45 (c) = (ب)): English which-one questions carry the records' Latin names;
(6) INBOX1121: the female lead kept on «ابي رواية», read from the summaries (not «بطل النساء»), and no «كلها حزينة»;
(7) Ibrahim's «نفس الشعور لرواية 1984»: «عالم جديد شجاع» among the like-books (relations: themes without «ال», an edition's empty card
    read from another edition, equal strength to the work closest in time, one edition per work).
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
import relations
import second_look
import chat_rules
from keyword_prefs import normalize
P = F = 0
def ok(cond, msg):
    global P, F
    print(("PASS " if cond else "FAIL ") + msg); P += bool(cond); F += (not cond)

_g = lambda name, default: getattr(A, name, default)
shown_followup47 = _g("shown_followup47", lambda *a, **k: False)
female_lead_wish47 = _g("female_lead_wish47", lambda *a, **k: None)
female_lead47 = _g("female_lead47", lambda *a, **k: False)
_vol_tail47 = _g("_vol_tail47", lambda *a, **k: False)
latin_label47 = getattr(author_flow, "latin_label47", lambda o: "«" + o + "»")
series_alias47 = getattr(chat_rules, "series_alias47", lambda m: None)
_theme_key47 = getattr(relations, "_theme_key47", lambda t: t)

# ---------------------------------------------------------------- real records (data/library.db, 2026-11-22), on prototype ids
AUTHORS47 = [[1129, 'شارلوت برونتي', 'Charlotte Brontë', []], [1130, 'إميلي برونتي', 'Emily Brontë', []],
             [636, 'فيودور دوستويفسكي', 'Fyodor Dostoevsky', ['دوستويفسكي', 'دستويفسكي', 'فيودور دستويفسكي']],
             [466, 'برتراند راسل', 'Bertrand Russell', ['برتراند رسل']], [854, 'ألدوس هكسلي', 'Aldous Huxley', ['Aldous Huxley', 'هكسلي']],
             [102, 'جورج أورويل', 'George Orwell', ['أورويل']], [188, 'ألبير كامو', 'Albert Camus', ['ألبير كامي', 'كامو']],
             [1138, 'ألكسندر دوما', 'Alexandre Dumas', ['ألكسندر دوماس الأب']], [711, 'ألكسندر دوما الابن', 'Alexandre Dumas fils', []],
             [490, 'طه حسين', 'Taha Hussein', ['Taha Hussein', 'عميد الأدب العربي']]]
LINKS47 = [[4972, 1129], [2916, 1129], [4965, 1130], [2930, 1130], [4730, 1130], [1302, 636], [2876, 636], [4903, 636], [2918, 636],
           [5418, 636], [5379, 466], [2430, 854], [4717, 854], [1694, 854], [2899, 102], [2983, 102], [5310, 102], [5070, 102],
           [4836, 188], [4950, 188], [4959, 188], [769, 188], [5421, 1138], [5491, 1138], [1246, 711], [4726, 711], [4584, 490]]
EXTRA47 = [
    {'book_id': 4836, 'title': 'The Fall', 'author': 'Albert Camus', 'language': 'en', 'original_language': 'fr', 'genre': 'رواية', 'page_count': 147, 'price': 86.93, 'original_year': 1956, 'summary': 'رواية ألبير كامو الأخيرة. كلامنس كان يظن نفسه رجلًا فاضلًا', 'quantity': 3},
    {'book_id': 4950, 'title': 'The Stranger', 'author': 'Albert Camus', 'language': 'en', 'original_language': 'fr', 'genre': 'رواية', 'page_count': 123, 'price': 91.26, 'original_year': 1942, 'summary': 'رواية ألبير كامو. مورسو موظف في الجزائر يعيش بلا مبالاة', 'quantity': 3},
    {'book_id': 4959, 'title': 'The Plague', 'author': 'Albert Camus', 'language': 'en', 'original_language': 'fr', 'genre': 'رواية', 'page_count': 352, 'price': 73.95, 'original_year': 1947, 'summary': 'رواية ألبير كامو. الطبيب ريو ورفاقه يقاومون الطاعون', 'quantity': 3},
    {'book_id': 769, 'title': 'الغريب', 'author': 'ألبير كامو', 'language': 'ar', 'original_language': 'fr', 'genre': 'رواية', 'page_count': None, 'price': 29.99, 'original_year': 1942, 'summary': 'مورسو، موظف لا يبالي بشيء، يقتل رجلًا على شاطئ في الجزائر', 'quantity': 3},
    {'book_id': 5421, 'title': 'كونت مونت كريستو', 'author': 'ألكسندر دوما', 'language': 'ar', 'original_language': 'fr', 'genre': 'رواية', 'page_count': 1696, 'price': 257.5, 'original_year': 1846, 'summary': 'إدمون دانتس يُسجن ظلمًا يوم عرسه', 'quantity': 3},
    {'book_id': 5491, 'title': 'الزنبقة السوداء', 'author': 'ألكسندر دوما', 'language': 'ar', 'original_language': 'fr', 'genre': 'رواية', 'page_count': 304, 'price': 52.3, 'original_year': 1850, 'summary': 'كورنيليوس مزارع هولندي مولع بالزنابق', 'quantity': 3},
    {'book_id': 1246, 'title': 'غادة الكاميليا', 'author': 'ألكسندر دوما الابن', 'language': 'ar', 'original_language': 'fr', 'genre': 'رواية', 'page_count': None, 'price': 58.83, 'original_year': 1848, 'summary': 'استوحى ألكسندر دوما الابن روايته من ماري دوبليسيس', 'quantity': 3},
    {'book_id': 4584, 'title': 'الأيام', 'author': 'طه حسين', 'language': 'ar', 'original_language': 'ar', 'genre': 'سيرة ذاتية', 'page_count': 352, 'price': 41.63, 'original_year': 1927, 'summary': 'سيرة طه حسين الذاتية: طفولة كفيف في ريف مصر', 'quantity': 3},
    {'book_id': 4726, 'title': 'غادة الكاميليا', 'author': 'ألكسندر دوما الابن', 'language': 'ar', 'original_language': 'fr', 'genre': 'رواية', 'page_count': 276, 'price': 49.22, 'original_year': 1848, 'summary': 'رواية ألكسندر دوما الابن الكلاسيكية', 'quantity': 3},
]
BOOKS47 = [
    {'book_id': 5379, 'title': 'تاريخ الفلسفة الغربية 1/3', 'author': 'برتراند رسل', 'language': 'ar', 'original_language': 'en', 'translator': 'زكي نجيب محمود', 'genre': 'فكر', 'page_count': 885, 'price': 129.25, 'publisher': 'التنوير', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'برتراند رسل يروي تاريخ الفلسفة منذ الإغريق حتى التحليل المنطقي، بأسلوب واضح لا يخلو من ظرف. يربط أفكار الفلاسفة بظروف عصورهم. مرجع كلاسيكي يعكس آراء صاحبه، ومنها مواقفه من الدين.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': 3, 'set_kind': 'one_work'},
    {'book_id': 538, 'title': 'تاريخ الفلسفة مج 9', 'author': 'فريدريك كوبلستون', 'language': 'ar', 'original_language': 'en', 'translator': 'إمام عبدالفتاح إمام، محمود سيد أحمد', 'genre': 'فكر', 'page_count': None, 'price': 44.52, 'publisher': 'المركز القومي للترجمة', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'المجلد التاسع من تاريخ الفلسفة لكوبلستون، ويتناول الفلسفة في فرنسا منذ الثورة الفرنسية. ينقسم إلى ثلاثة أجزاء: من الثورة إلى أوجست كونت، ومن كونت إلى برجسون، ومن برجسون إلى سارتر وميرلو-بونتي، ويعرّف ', 'series_name': 'تاريخ الفلسفة', 'series_position': 9, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 589, 'title': 'تاريخ الفلسفة ج11', 'author': 'فريدريك كوبلستون', 'language': 'ar', 'original_language': 'en', 'translator': 'محمود سيد أحمد', 'genre': 'فكر', 'page_count': None, 'price': 40.91, 'publisher': 'المركز القومي للترجمة', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الجزء الحادي عشر من موسوعة فريدريك كوبلستون في تاريخ الفلسفة الغربية، يواصل فيه عرض المذاهب الفلسفية وأعلامها بأسلوب تعليمي واضح.', 'series_name': 'تاريخ الفلسفة', 'series_position': 11, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4778, 'title': 'عالم صوفي (طبعة مصرية)', 'author': 'جوستاين غاردر', 'language': 'ar', 'original_language': 'no', 'translator': 'حياة الحويك عطية', 'genre': 'رواية', 'page_count': 551, 'price': 121.76, 'publisher': 'المنى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'صوفي فتاة في الرابعة عشرة تتلقى رسائل غامضة تسألها: من أنتِ؟ ومن أين جاء العالم؟ ثم يأخذها معلم مجهول في رحلة عبر الفلسفة الغربية من اليونان إلى العصر الحديث. تعرض آراء الفلاسفة على اختلافها، فتناسب ا', 'series_name': None, 'series_position': None, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4785, 'title': 'عالم صوفي: رواية مصورة عن تاريخ الفلسفة', 'author': 'فنسنت زابوس ونيكوبي', 'language': 'ar', 'original_language': 'fr', 'translator': 'علاء الدين أبو زينة', 'genre': 'يافعين', 'page_count': None, 'price': 142.74, 'publisher': 'المنى', 'original_year': None, 'subgenres': None, 'age_min': 15, 'age_max': None, 'summary': 'تحويل رواية جوستاين غاردر الشهيرة إلى رسوم بأسلوب مرح. صوفي ذات الأربعة عشر عامًا تتعرف مع مرشد غامض إلى سقراط وديكارت وسبينوزا وهيغل وغيرهم. مدخل مبسط إلى تاريخ الفلسفة لليافعين.', 'series_name': None, 'series_position': None, 'quantity': 1, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 1302, 'title': 'قصص مختارة', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'غائب طعمة فرمان', 'genre': 'قصص قصيرة', 'page_count': 519, 'price': 58.83, 'publisher': 'دار المدى', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'مختارات من قصص الكاتب الروسي فيودور دوستويفسكي القصيرة، تكشف عالمه النفسي الذي عُرف به في رواياته الكبرى: الفقراء والحالمون والمعذبون وأسئلة الضمير.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2876, 'title': 'الليالي البيضاء', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'إبراهيم استنبولي', 'genre': 'رواية', 'page_count': None, 'price': 26.52, 'publisher': 'دار آفاق', 'original_year': 1848, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية قصيرة لدوستويفسكي عن شاب وحيد يلتقي فتاة فتنشأ بينهما مودة تتأرجح بين الحب والصداقة. يحلل الكاتب بدقة مشاعر من يحب شخصًا قلبه معلّق بغيره.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4903, 'title': 'The idiot', 'author': 'Fyodor Dostoevsky', 'language': 'en', 'original_language': 'ru', 'translator': 'David McDuff', 'genre': 'رواية', 'page_count': 732, 'price': 86.93, 'publisher': 'Penguin Classics', 'original_year': 1869, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية دوستويفسكي. ميشكين المصاب بالصرع يرجع إلى بطرسبورغ بعد علاج طويل، فيقع بين امرأتين وبين رجال تحركهم الشهوة والمال. محاولة الكاتب لتصوير إنسان كامل الخير وما يحدث له (النسخة بالإنجليزية).', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2918, 'title': 'الجريمة والعقاب (1-2)', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'حسن محمود', 'genre': 'رواية', 'page_count': None, 'price': 96.3, 'publisher': 'دار آفاق', 'original_year': 1866, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية دوستويفسكي الشهيرة. راسكولنيكوف يقنع نفسه بأن العظماء فوق القانون، ثم يبدأ عقابه الحقيقي في داخله، والمحقق بورفيري يحاصره بهدوء. رواية عن الذنب والكبرياء والخلاص.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': 2, 'set_kind': 'one_work'},
    {'book_id': 1732, 'title': 'بل في الصحراء', 'author': 'آلان غولد', 'language': 'ar', 'original_language': 'en', 'translator': 'لمى عمار', 'genre': 'رواية', 'page_count': 664, 'price': 73.25, 'publisher': 'دار الجمل', 'original_year': 2014, 'subgenres': '["رواية تاريخية"]', 'age_min': None, 'age_max': None, 'summary': 'رواية تاريخية عن غيرترود بيل ودورها في المشرق بعد انهيار الدولة العثمانية، مع لورنس والهاشميين وقيام الانتداب البريطاني وتأسيس العراق.', 'series_name': None, 'series_position': None, 'quantity': 5, 'subjects': '["غيرترود بيل", "لورنس العرب", "الهاشميون", "تأسيس العراق"]', 'volumes': None, 'set_kind': None},
    {'book_id': 3427, 'title': 'طعم الصحراء', 'author': 'إيفيغينيا ثيوذورو', 'language': 'ar', 'original_language': 'el', 'translator': 'خالد رؤوف', 'genre': 'رواية', 'page_count': 384, 'price': 50.48, 'publisher': 'دار صفصافة', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'بطلة الرواية تهرب من حياتها بحثًا عن نفسها، مقتفية أثر جين ديغبي التي سافرت إلى صحراء سوريا في القرن التاسع عشر. يتضافر الخيال مع القصة الحقيقية في عمل تاريخي ونفسي.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 5433, 'title': 'البدوي الأبيض', 'author': 'معتز البدر', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 288, 'price': 52.3, 'publisher': 'التنوير', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'بيتر ريك شاب بائس في لندن الثورة الصناعية، تجذبه أفكار التنوير ثم الصحراء العربية. ينتهي سجينًا في جدة، ويخلّصه بدوي يأخذه إلى قبيلته حيث يعرف الصداقة لأول مرة. رواية تاريخية.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 3601, 'title': 'حيث لا تسقط الأمطار', 'author': 'أمجد ناصر', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 263, 'price': 49.22, 'publisher': 'دار الآداب', 'original_year': 2010, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية عن رجل مغترب انشطر إلى شخصين، يونس وأدهم، وعن جيل من المثقفين العرب انتهت أحلامه الكبيرة بالخيبة. تتابع عودة البطل إلى بلده في رحلة يتداخل فيها الواقع بالمتخيل والذكرى بالحلم، وتتأمل الحب والفقد', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4221, 'title': 'طعم الذئب', 'author': 'عبد الله البصيص', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 221, 'price': 44.41, 'publisher': 'المركز الثقافي العربي', 'original_year': 2016, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية الكويتي عبد الله البصيص. ذيبان شاعر ربابة يسخر منه قومه، يتورط في دم فيهرب وحده. في الخلاء، بين الجوع والخوف والذئب، يكتشف نفسه. رواية قصيرة مشدودة عن البادية.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 3800, 'title': 'الخباء', 'author': 'ميرال الطحاوي', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 150, 'price': 34.8, 'publisher': 'دار الآداب', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'تستحضر ميرال الطحاوي عالم البادية بلهجته ونظرته الخاصة إلى الوجود، في نص حافل بالرموز. ترتاد الرواية منطقة جديدة على السرد المصري، حيث يلتقي البدو بالفلاحين وتطل من بعيد حضارة الفراعنة.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2715, 'title': 'قصة الباحثين عن الكنز', 'author': 'إديث نسبيت', 'language': 'ar', 'original_language': 'en', 'translator': 'عماد إبراهيم عبده', 'genre': 'أطفال', 'page_count': 264, 'price': 58.83, 'publisher': 'دار الأهلية', 'original_year': 1899, 'subgenres': None, 'age_min': 9, 'age_max': 11, 'summary': 'رواية إديث نسبيت الكلاسيكية للأطفال. أبناء باستابل يجربون كل طريقة يعرفونها من الكتب ليجدوا كنزًا: الحفر والصحافة والتحري. يرويها أحدهم بظرف. مناسبة لليافعين.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 5195, 'title': 'جورج والبحث عن الكنز الكوني', 'author': 'لوسي هوكينج وستيفن هوكينج', 'language': 'ar', 'original_language': 'en', 'translator': 'أحمد سمير سعد', 'genre': 'أطفال', 'page_count': 352, 'price': 30.0, 'publisher': 'AFAQ', 'original_year': 2009, 'subgenres': None, 'age_min': 8, 'age_max': 12, 'summary': 'الجزء الثاني من سلسلة جورج العلمية للأطفال واليافعين. جورج وآني ينطلقان في مهمة استكشافية عبر الكون بحثًا عن كنز من نوع خاص، ويتعلمان في الطريق أسرارًا جديدة عن الفضاء.', 'series_name': 'سلسلة جورج', 'series_position': 2, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 5726, 'title': 'رحلة حص البحر', 'author': 'لمى الخيال', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'أطفال', 'page_count': None, 'price': 35.0, 'publisher': 'أطفال لمى الخيال', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': '', 'series_name': None, 'series_position': None, 'quantity': 5, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2335, 'title': 'رحلة ماما', 'author': 'مادونا وديع', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'أطفال', 'page_count': 32, 'price': 54.28, 'publisher': 'دار الهدهد للاطفال', 'original_year': None, 'subgenres': None, 'age_min': 3, 'age_max': 6, 'summary': 'تخرج الأسرة في نزهة إلى حديقة الحيوانات، وهناك تواجه الأم بعض الصعوبات. بمساعدة ابنتها سارة وتشجيع الأب يتبدل الموقف. قصة مصورة عن الدعم داخل الأسرة.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 3084, 'title': 'كوب قهوة في جزيرة الكنز', 'author': 'أروى خميس', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'أطفال', 'page_count': 133, 'price': 58.08, 'publisher': 'دار أروى العربية', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الجزء الثاني بعد «حفلة شاي في قصر سندريلا». إحدى عشرة شخصية من القصص المعروفة، مثل سيلفر وجاك وطرزان والجميلة والحورية الصغيرة، تجتمع في جزيرة الكنز وتحكي عن نفسها.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4887, 'title': 'A Game of Thrones', 'author': 'George R. R. Martin', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 704, 'price': 108.56, 'publisher': 'Bantam', 'original_year': 1996, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الكتاب الأول من ملحمة جورج مارتن. آل ستارك وآل لانستر وغيرهم في لعبة سلطة دموية، ووريثة منفية وراء البحر. فانتازيا واقعية قاسية، فيها عنف ومشاهد جنسية كثيرة، للبالغين (النسخة بالإنجليزية).', 'series_name': 'A Song of Ice and Fire', 'series_position': 1, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4848, 'title': 'A Clash of Kings', 'author': 'George R. R. Martin', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 768, 'price': 112.89, 'publisher': 'Bantam', 'original_year': 1998, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الكتاب الثاني من ملحمة جورج مارتن. بعد أحداث الجزء الأول تتمزق المملكة بين مطالبين كثر، والحرب تأكل الجميع. يُقرأ بعد الأول، وفيه عنف ومشاهد جنسية، للبالغين (النسخة بالإنجليزية).', 'series_name': 'A Song of Ice and Fire', 'series_position': 2, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4944, 'title': 'A Storm of Swords', 'author': 'George R. R. Martin', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 992, 'price': 112.89, 'publisher': 'Bantam', 'original_year': 2000, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الكتاب الثالث من ملحمة جورج مارتن، ويعدّه كثيرون أقوى أجزائها. أعراس وخيانات ومحاكمات تغيّر مصائر الشخصيات الكبرى. يُقرأ بعد الجزأين السابقين، وفيه عنف شديد، للبالغين (النسخة بالإنجليزية).', 'series_name': 'A Song of Ice and Fire', 'series_position': 3, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4842, 'title': 'A Feast for Crows', 'author': 'George R.R. Martin', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 1060, 'price': 56.65, 'publisher': 'Bantam', 'original_year': 2005, 'subgenres': '["فانتازيا ملحمية"]', 'age_min': None, 'age_max': None, 'summary': 'بعد حرب مدمرة تدخل الممالك السبع هدنة هشة، يتصارع فيها الناجون والطامحون على السلطة وسط مؤامرات سياسية وتطرف ديني وثأر شخصي.', 'series_name': 'A Song of Ice and Fire', 'series_position': 4, 'quantity': 3, 'subjects': '["صراع على العرش", "التطرف الديني", "ما بعد الحرب"]', 'volumes': None, 'set_kind': None},
    {'book_id': 4845, 'title': 'A Dance With Dragons', 'author': 'George R. R. Martin', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 1056, 'price': 56.65, 'publisher': 'Bantam', 'original_year': 2011, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الكتاب الخامس من ملحمة جورج مارتن. يتابع جون سنو على الجدار ودينيريس في مدينتها وتيريون الهارب، في زمن يوازي الجزء الرابع ثم يتجاوزه. يُقرأ بعد ما سبقه، وفيه عنف ومشاهد جنسية (النسخة بالإنجليزية).', 'series_name': 'A Song of Ice and Fire', 'series_position': 5, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2868, 'title': 'بنت عطشة', 'author': 'أمل الفاران', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 118, 'price': 20.13, 'publisher': 'دار ديوان', 'original_year': 2025, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'بنت عطشة فتاة قوية الشخصية تقود رفاقها وأخاها في ألعاب وطقوس طريفة من اختراعها. تتابع أمل الفاران انتقالها من اللعب إلى الوعي، وتحوّل القرية النجدية مع وصول المدنيّة، بلغة فيها براءة وسخرية.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 763, 'title': 'الحدث', 'author': 'آني إرنو', 'language': 'ar', 'original_language': 'fr', 'translator': 'سحر ستالة', 'genre': 'رواية', 'page_count': 99, 'price': 20.38, 'publisher': 'دار الجمل', 'original_year': None, 'subgenres': '["سيرة ذاتية"]', 'age_min': None, 'age_max': None, 'summary': 'إرنو تروي تجربتها عام 1963 حين كانت طالبة حاملًا تبحث عن إجهاض سري في زمن كان فيه ممنوعًا في فرنسا.', 'series_name': None, 'series_position': None, 'quantity': 5, 'subjects': '["إجهاض سري", "فرنسا 1963"]', 'volumes': None, 'set_kind': None},
    {'book_id': 1029, 'title': 'بيت الجاز', 'author': 'نورا ناجي', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': 208, 'price': 34.8, 'publisher': 'دار الشروق', 'original_year': 2025, 'subgenres': '["ميتا رواية"]', 'age_min': None, 'age_max': None, 'summary': 'تتشابك حيوات ثلاث نساء: رضوى الكاتبة، ويمنى الطبيبة، ومرمر الطفلة التي سُلبت طفولتها. تلقي جريمة رمي رضيع من شباك مستشفى في طنطا بظلها عليهن، في رواية متعددة الأصوات عن ألم النساء في مجتمع يخفي عاره. ', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4816, 'title': 'Beach Read', 'author': 'Emily Henry', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 384, 'price': 73.95, 'publisher': 'Berkley', 'original_year': 2020, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية إيميلي هنري. جانيواري فقدت إيمانها بالنهايات السعيدة بعد موت أبيها، وجارها على البحيرة خصمها القديم من أيام الجامعة. يتراهنان: تكتب هي رواية قاتمة ويكتب هو قصة حب. كوميديا رومانسية فيها مشاهد جن', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 3244, 'title': 'عينا مونا', 'author': 'توما شليسر', 'language': 'ar', 'original_language': 'fr', 'translator': 'روز مخلوف', 'genre': 'رواية', 'page_count': 480, 'price': 62.68, 'publisher': 'دار وسم', 'original_year': None, 'subgenres': '["رواية فنية"]', 'age_min': None, 'age_max': None, 'summary': 'مونا، ذات العشر سنوات، مهددة بفقدان بصرها، فيأخذها جدها كل أسبوع إلى متحف ليريها عملًا فنيًا واحدًا، في رحلة عبر 52 لوحة وتمثالًا ودروس الحياة.', 'series_name': None, 'series_position': None, 'quantity': 6, 'subjects': '["جد وحفيدة", "متحف اللوفر", "52 عملًا فنيًا"]', 'volumes': None, 'set_kind': None},
    {'book_id': 5673, 'title': 'كل أزرق السماء', 'author': 'ميليسا دا كوستا', 'language': 'ar', 'original_language': 'fr', 'translator': 'روز مخلوف', 'genre': 'رواية', 'page_count': 850, 'price': 80.0, 'publisher': 'دار وسم', 'original_year': 2019, 'subgenres': '["رواية معاصرة", "أدب الرحلة"]', 'age_min': None, 'age_max': None, 'summary': 'إميل، شاب في السادسة والعشرين أصيب بالزهايمر المبكر، ينشر إعلانًا يبحث فيه عن رفيق لرحلته الأخيرة، فتجيبه جوان، امرأة غامضة قليلة الكلام، وتبدأ رحلة تغيّر الاثنين.', 'series_name': None, 'series_position': None, 'quantity': 12, 'subjects': '["شاب مصاب بالزهايمر المبكر", "رحلة في جبال البرانس", "رفيقة سفر مجهولة"]', 'volumes': None, 'set_kind': None},
    {'book_id': 896, 'title': 'بطل النساء', 'author': 'أدولفو بيوي كاساريس', 'language': 'ar', 'original_language': 'es', 'translator': 'رفعت عطفة', 'genre': 'رواية', 'page_count': 189, 'price': 29.99, 'publisher': 'دار الجمل', 'original_year': None, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'مجموعة قصص للكاتب الأرجنتيني أدولفو بيوي كاساريس، تمزج السخرية بالغرابة والخيال، ويدور كثير منها حول الحب والعلاقات بين الرجال والنساء.', 'series_name': None, 'series_position': None, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 1434, 'title': 'صلاح الدين الأيوبي', 'author': 'جرجي زيدان', 'language': 'ar', 'original_language': 'ar', 'translator': None, 'genre': 'رواية', 'page_count': None, 'price': 54.03, 'publisher': 'تنمية', 'original_year': None, 'subgenres': '["رواية تاريخية"]', 'age_min': None, 'age_max': None, 'summary': 'من روايات تاريخ الإسلام لجرجي زيدان: صعود صلاح الدين في مصر وسقوط الدولة الفاطمية، مع مؤامرات الحشاشين وقصة حب.', 'series_name': 'روايات تاريخ الإسلام', 'series_position': None, 'quantity': 5, 'subjects': '["صلاح الدين", "الدولة الفاطمية"]', 'volumes': None, 'set_kind': None},
    {'book_id': 786, 'title': 'بنين', 'author': 'فلاديمير نابوكوف', 'language': 'ar', 'original_language': 'en', 'translator': 'محمد جليد', 'genre': 'رواية', 'page_count': 200, 'price': 29.99, 'publisher': 'دار الجمل', 'original_year': 1957, 'subgenres': '["رواية ساخرة"]', 'age_min': None, 'age_max': None, 'summary': 'تيموفي بنين، أستاذ روسي منفي يدرّس في جامعة أمريكية، يواجه بلطف ساذج سلسلة من المواقف المضحكة والمؤلمة في عالم لا يفهمه.', 'series_name': None, 'series_position': None, 'quantity': 5, 'subjects': '["أستاذ روسي منفي", "جامعة أمريكية"]', 'volumes': None, 'set_kind': None},
    {'book_id': 5418, 'title': 'الليالي البيضاء', 'author': 'فيودور دوستويفسكي', 'language': 'ar', 'original_language': 'ru', 'translator': 'سامي الدروبي', 'genre': 'رواية', 'page_count': 144, 'price': 31.78, 'publisher': 'التنوير', 'original_year': 1848, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'حالم وحيد يلتقي فتاة على جسر في بطرسبورغ، ويعيش معها ليالي قليلة بين الصداقة والحب. قصة قصيرة شجية عن العاطفة التي لا تجد مكانها.', 'series_name': None, 'series_position': None, 'quantity': 1, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 3614, 'title': 'مسيو إبراهيم وزهور القرآن', 'author': 'إريك-إيمانويل شميت', 'language': 'ar', 'original_language': 'fr', 'translator': 'محمد سلماوي', 'genre': 'رواية', 'page_count': 96, 'price': 10.55, 'publisher': 'دار الكرمة', 'original_year': 2001, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'في الستينيات يصادق مومو البقّال العجوز إبراهيم الذي يعرف أسرار السعادة. قصة صداقة غير مألوفة، قصيرة ودافئة، وهي أشهر أعمال إريك إيمانويل شميت. تحولت إلى فيلم من بطولة عمر الشريف.', 'series_name': None, 'series_position': None, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2916, 'title': 'جين إير', 'author': 'شارلوت برونتي', 'language': 'ar', 'original_language': 'en', 'translator': 'نيفين بشير', 'genre': 'رواية', 'page_count': 736, 'price': 128.01, 'publisher': 'دار آفاق', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'جين إير تكبر في ظروف قاسية وتواجه الصعاب منذ طفولتها، لكنها تبني شخصية مستقلة قوية. رواية شارلوت برونتي الكلاسيكية عن الحب والاستقلال والبحث عن الذات.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4972, 'title': 'JANE EYRE', 'author': 'Charlotte Bronte', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 590, 'price': 56.65, 'publisher': 'Penguin Classics', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية شارلوت برونتي. جين تروي طفولتها القاسية، ثم عملها في قصر ثورنفيلد عند مستر روتشستر، والسر الذي في الطابق العلوي. عن الكرامة والاستقلال (النسخة بالإنجليزية).', 'series_name': None, 'series_position': None, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4965, 'title': 'Wuthering heights', 'author': 'emily bronte', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 359, 'price': 56.65, 'publisher': 'Penguin Classics', 'original_year': 1846, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية إميلي برونتي الوحيدة. هيثكليف اللقيط وكاثرين ابنة البيت يتعلقان ببعضهما، ثم تتزوج غيره فيعود لينتقم. رواية قاتمة عن الهوى والقسوة (النسخة بالإنجليزية).', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2930, 'title': 'مرتفعات ويذرنج', 'author': 'إميلي برونتي', 'language': 'ar', 'original_language': 'en', 'translator': 'أنور الحناوي', 'genre': 'رواية', 'page_count': 511, 'price': 64.58, 'publisher': 'دار آفاق', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'الرواية الوحيدة لإميلي برونتي، نُشرت عام 1847. تجري في مروج يوركشاير وتحكي عن العاطفة المدمّرة بين هيثكليف، الصبي اللقيط، وكاثرين ابنة الأسرة الميسورة، وما تجرّه من صراع بين الطبقات ورغبة في الثأر.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4730, 'title': 'مرتفعات وذرينغ', 'author': 'إميلي برونتي', 'language': 'ar', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 568, 'price': 58.83, 'publisher': 'المركز الثقافي العربي', 'original_year': 1847, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'هيثكليف يتيم غامض يكبر مع كاثي في بيت معزول ويحبها، لكن الفوارق الطبقية تفرّق بينهما فيتحول الحب إلى رغبة في الانتقام. رواية إميلي برونتي الوحيدة، نُشرت عام 1847 وهي من كلاسيكيات الأدب الإنجليزي.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2899, 'title': '1984', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'شفيق أسعد فريد، عبد الحميد محجوب', 'genre': 'رواية', 'page_count': 447, 'price': 45.55, 'publisher': 'دار آفاق', 'original_year': 1949, 'subgenres': '["ديستوبيا"]', 'age_min': None, 'age_max': None, 'summary': 'رواية جورج أورويل عن دولة شمولية تراقب أفكار الناس وأفعالهم وتعيد كتابة الحقائق كما تشاء. من خلال حكاية متوترة تتناول الرقابة وتزييف التاريخ وقمع الحريات. من أشهر روايات المستقبل القاتم.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2983, 'title': '1984', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'حازم حامد سلامة', 'genre': 'رواية', 'page_count': 407, 'price': 58.83, 'publisher': 'دار الأهلية', 'original_year': 1949, 'subgenres': '["ديستوبيا"]', 'age_min': None, 'age_max': None, 'summary': 'رواية جورج أورويل عن دولة شمولية تراقب أفكار الناس وأفعالهم وتعيد كتابة الحقائق كما تشاء. من خلال حكاية متوترة تتناول الرقابة وتزييف التاريخ وقمع الحريات. من أشهر روايات المستقبل القاتم.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 5310, 'title': '1984', 'author': 'جورج أورويل', 'language': 'ar', 'original_language': 'en', 'translator': 'الحارث محمد النبهان', 'genre': 'رواية', 'page_count': 312, 'price': 52.3, 'publisher': 'التنوير', 'original_year': 1949, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'ونستون سميث موظف في دولة شمولية تراقب كل حركة وفكرة وتعيد كتابة التاريخ كل يوم. حين يجرؤ على التفكير بحرية وعلى الحب يبدأ الخطر. رواية جورج أورويل التي صارت مرجعًا في الحديث عن الاستبداد. فيها تعذيب و', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 5070, 'title': '1984', 'author': 'George Orwell', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 328, 'price': 69.63, 'publisher': 'Penguin Classics', 'original_year': 1949, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'يتخيل جورج أورويل مستقبلًا تحكمه رقابة شاملة وقمع سياسي، حيث الحرية وهم والحقيقة تتبدل كما تشاء السلطة. من خلال بطله يكشف طبيعة السلطة المطلقة وأثر الخوف في تشويه الإنسان، ويسأل عن إمكان المقاومة. من ', 'series_name': None, 'series_position': None, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 2430, 'title': 'عالم جديد شجاع', 'author': 'ألدوس هكسلي', 'language': 'ar', 'original_language': 'en', 'translator': 'حسام محمد', 'genre': 'رواية', 'page_count': 143, 'price': 68.45, 'publisher': 'دار الأهلية', 'original_year': 1932, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية خيال علمي عن عالم مستقبلي منظّم بإحكام، يُصاغ فيه الإنسان ومشاعره وعلاقاته بحسب ما يريده المجتمع. تَعِد هذه الدولة أهلها بالسعادة والاستقرار، والثمن حقهم في الاختيار. من أهم روايات المستقبل القا', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4717, 'title': 'عالم جديد شجاع', 'author': 'الدوس هكسلي', 'language': 'ar', 'original_language': 'en', 'translator': 'الجيلالي مويري', 'genre': 'رواية', 'page_count': 320, 'price': 58.83, 'publisher': 'المركز الثقافي العربي', 'original_year': 1932, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية ألدوس هكسلي الشهيرة عن عالم مستقبلي يُصنع فيه البشر ويُكيَّفون ليرضوا بأدوارهم. الاستقرار والمتعة مضمونان، والثمن هو المشاعر والاختيار والذاكرة. من كلاسيكيات الأدب الديستوبي، وفيها إباحية اجتماع', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 1694, 'title': 'عالم جديد شجاع والعودة إلى عالم جديد شجاع', 'author': 'ألدوس هكسلي', 'language': 'ar', 'original_language': 'en', 'translator': 'حسام محمد', 'genre': 'رواية', 'page_count': None, 'price': 73.25, 'publisher': 'دار الأهلية', 'original_year': 1932, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'ألدوس هكسلي يرسم مجتمع المستقبل شديد التنظيم، حيث همّشت التكنولوجيا والهندسة الاجتماعية الدين والأخلاق والفن. تضم الطبعة أيضًا مقالته اللاحقة التي راجع فيها نبوءاته. من أشهر الروايات الديستوبية، وفيها', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 3641, 'title': 'حكاية الجارية', 'author': 'مارغريت آتوود', 'language': 'ar', 'original_language': 'en', 'translator': 'أحمد العلي', 'genre': 'رواية', 'page_count': 408, 'price': 42.26, 'publisher': 'دار الكرمة', 'original_year': 1985, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'أوفرِد جارية في جمهورية جلعاد، وظيفتها أن تنجب للرئيس الذي تخدم في بيته. تتذكر زوجها وابنتها وعملها قبل أن تسلبها الثورة كل شيء. رواية مارغريت آتوود التحذيرية، وفيها مشاهد جنسية ونقد حاد للتشدد الديني', 'series_name': 'حكاية الجارية', 'series_position': 1, 'quantity': 2, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4098, 'title': 'في بلاد الأشياء الأخيرة', 'author': 'بول أوستر', 'language': 'ar', 'original_language': 'en', 'translator': 'شارل شهوان', 'genre': 'رواية', 'page_count': 212, 'price': 39.61, 'publisher': 'دار الآداب', 'original_year': 1987, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية بول أوستر. آنا بلوم تكتب رسالة من مكان بلا اسم، كل شيء فيه يختفي: البيوت والطعام والكلمات. تحكي كيف تعيش وتحب وسط الخراب. رواية قاتمة قصيرة عن البقاء.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 5208, 'title': 'النائم يستيقظ', 'author': 'هربرت جورج ويلز', 'language': 'ar', 'original_language': 'en', 'translator': 'شهرت العالم', 'genre': 'رواية', 'page_count': 328, 'price': 30.0, 'publisher': 'AFAQ', 'original_year': 1899, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'جراهام رجل أنهكه الأرق، ينام أخيرًا ولا يفيق إلا بعد قرنين. يجد أن ثروته تضخمت حتى صار أغنى إنسان، وأن مجلسًا يحكم باسمه عالمًا قاسيًا. رواية مبكرة لويلز عن المستقبل والظلم الاجتماعي.', 'series_name': None, 'series_position': None, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
    {'book_id': 4920, 'title': "The Handmaid's Tale", 'author': 'Margaret Atwood', 'language': 'en', 'original_language': 'en', 'translator': None, 'genre': 'رواية', 'page_count': 311, 'price': 73.95, 'publisher': 'Anchor', 'original_year': 1985, 'subgenres': None, 'age_min': None, 'age_max': None, 'summary': 'رواية مارغريت آتوود. بعد انقلاب في أمريكا تُحرم النساء من كل حق، وأوفريد جارية وظيفتها الحمل. تروي يومها وما تتذكره من حياتها السابقة. ديستوبيا شهيرة (النسخة بالإنجليزية).', 'series_name': "The Handmaid's Tale", 'series_position': 1, 'quantity': 3, 'subjects': None, 'volumes': None, 'set_kind': None},
]
PROFILES47 = [
    {'book_id': 2899, 'overall_status': 'approved', 'format': 'novel', 'moods': '[]', 'themes': '[]', 'pace': 'unknown', 'emotional_weight': 'unknown', 'perceived_length': 'unknown', 'series_dependency': None},
    {'book_id': 2983, 'overall_status': 'approved', 'format': 'novel', 'moods': '[]', 'themes': '[]', 'pace': 'unknown', 'emotional_weight': 'unknown', 'perceived_length': 'unknown', 'series_dependency': None},
    {'book_id': 5310, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["الشمولية", "الأخ الكبير", "ديستوبيا"]', 'pace': None, 'emotional_weight': 'heavy', 'perceived_length': 'medium', 'series_dependency': None},
    {'book_id': 2430, 'overall_status': 'enriched', 'format': 'novel', 'moods': '[]', 'themes': '[]', 'pace': None, 'emotional_weight': None, 'perceived_length': None, 'series_dependency': None},
    {'book_id': 4717, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["الديستوبيا", "الاستنساخ", "السعادة المصطنعة"]', 'pace': None, 'emotional_weight': None, 'perceived_length': 'medium', 'series_dependency': None},
    {'book_id': 1694, 'overall_status': 'enriched', 'format': 'novel', 'moods': '[]', 'themes': '[]', 'pace': None, 'emotional_weight': None, 'perceived_length': None, 'series_dependency': None},
    {'book_id': 3641, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["ديستوبيا", "قمع النساء", "الاستبداد الديني"]', 'pace': None, 'emotional_weight': None, 'perceived_length': 'medium', 'series_dependency': None},
    {'book_id': 4098, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["ديستوبيا", "ما بعد الكارثة", "البقاء"]', 'pace': None, 'emotional_weight': 'heavy', 'perceived_length': 'short', 'series_dependency': None},
    {'book_id': 5208, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["نوم قرنين", "ديستوبيا"]', 'pace': None, 'emotional_weight': None, 'perceived_length': 'medium', 'series_dependency': None},
    {'book_id': 4920, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["جلعاد", "الديستوبيا", "المرأة"]', 'pace': None, 'emotional_weight': None, 'perceived_length': 'medium', 'series_dependency': None},
    {'book_id': 5070, 'overall_status': 'enriched', 'format': 'novel', 'moods': '["dark"]', 'themes': '["الشمولية", "الرقابة", "الديستوبيا"]', 'pace': None, 'emotional_weight': None, 'perceived_length': None, 'series_dependency': None},
]

ALL47 = BOOKS47 + EXTRA47
# synthetic records (prototype books, no real counterpart) for the publisher and the desert checks
SYN47 = [dict(title="رحلة في الصحراء مع البدو", summary="حياة البدو في الصحراء وترحالهم بين الآبار", page_count=300, genre="رواية"),
         dict(title="خيمة في الرمال", summary="أسرة من البدو تعبر الصحراء بحثًا عن الماء", page_count=250, genre="رواية"),
         dict(title="قافلة البدو في الصحراء", summary="رحلة قافلة عبر الرمال", page_count=230, genre="رواية"),
         dict(title="نهار طويل", summary="رواية عن مدينة كبيرة", publisher="نهضة مصر", genre="رواية"),
         dict(title="ليل قصير", summary="رواية عن قرية صغيرة", publisher="نهضة مصر", genre="رواية"),
         dict(title="ديوان الريح", summary="قصائد عن البحر", publisher="دار المتوسط", genre="شعر"),
         dict(title="ديوان الملح", summary="قصائد عن المدن", publisher="دار المتوسط", genre="شعر"),
         dict(title="أغاني صغيرة", summary="أناشيد للأطفال", publisher="دار الهدهد للاطفال", genre="أطفال", age_min=5, age_max=8),
         dict(title="بيت الأرنب", summary="قصة مصورة عن أرنب صغير", publisher="دار الهدهد للاطفال", genre="أطفال", age_min=5, age_max=8),
         dict(title="الشعر العربي الحديث", genre="نقد أدبي"), dict(title="تاريخ الأدب العربي", genre="نقد أدبي"),
         dict(title="المطبخ العربي", genre="طبخ")]
base = [dict(b) for b in A.list_books(only_active=False)][:len(ALL47) + len(SYN47) + 70]
A.get_profile_cards = lambda: {}
A.embeddings.embed = lambda *a, **k: None
A.embeddings.search = lambda *a, **k: {}
A.embeddings.similar_to = lambda *a, **k: []
A.embeddings.similar_to_book = lambda *a, **k: []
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
SYN = []     # test ids of the synthetic records
books = []
for k, b in enumerate([dict(x) for x in base]):
    b.update(quantity=3, active=1, author="كاتب " + str(b["book_id"]), original_year=None, summary="رواية عن الحياة اليومية في المدينة",
             hook="", keywords="", subjects="", subgenres=None, series_name=None, series_position=None, goodreads_url=None, language="ar",
             age_min=None, age_max=None, page_count=200, genre="رواية", publication_year=2015, setting=None, volumes=None, set_kind=None,
             translator=None, publisher=None, price=50, original_language="ar")
    if k < len(ALL47):
        rb = ALL47[k]
        ID[rb["book_id"]] = b["book_id"]
        b.update({f: v for f, v in rb.items() if f != "book_id"})
        b["language"] = (b.get("language") or "ar").strip() or "ar"
    elif k < len(ALL47) + len(SYN47):
        b.update(SYN47[k - len(ALL47)])
        SYN.append(b["book_id"])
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
for _rid, _ar, _la, _al in AUTHORS47:
    _rec = authors.lookup(_ar, conn=conn, spelling=False)
    if _rec is None:
        _id = conn.execute("INSERT INTO authors (name_ar, name_latin, aliases, research_status, created_at, updated_at) VALUES (?, ?, ?, 'researched', 'now', 'now')",
                           (_ar, _la, json.dumps(_al, ensure_ascii=False))).lastrowid
    else:
        _id = _rec["author_id"]
        conn.execute("UPDATE authors SET name_latin = ?, aliases = ? WHERE author_id = ?", (_la, json.dumps(_al, ensure_ascii=False), _id))
    AID[_rid] = _id
for _bid, _aid in LINKS47:
    conn.execute("INSERT OR IGNORE INTO book_authors (book_id, author_id, role, position, source) VALUES (?, ?, 'author', 0, 'research')",
                 (T(_bid), AID[_aid]))
honors.ensure_table(conn)
conn.commit(); conn.close()
honors.clear_cache()
getattr(A, "_author_spellings42", None) and A._author_spellings42.cache_clear()
getattr(author_flow, "_IDX46", {}).update(sig=None)
BY = {}      # real author id -> {test book id}
for _bid, _aid in LINKS47:
    BY.setdefault(_aid, set()).add(T(_bid))
_AB = {b["book_id"]: b for b in books}


def run(msgs, language="ar", **it):
    CUR.clear(); CUR.update(it); captured.clear()
    m = [{"role": "user", "content": x} if isinstance(x, str) else x for x in msgs]
    r = A._run_chat_once(m, active=("synthetic", "no-network"), language=language)
    c = captured[0] if captured else {"facts": [], "guidance": ""}
    return r, [f["id"] for f in c["facts"]], c["guidance"], (r.get("_debug") or {})


GATE = re.compile(r"full name|couldn’t find an author|Do you mean|Which one do you mean|تقصد|وش اسم المؤلف|اسم المؤلف كامل"
                  r"|We don’t have an author named|ما عندنا مؤلف باسم|ما لقيت مؤلف", re.I)

# ---------------------------------------------------------------- (1) the follow-up table
CB, EB, DOS, CAM = 1129, 1130, 636, 188
CONVS = {   # name: (language, first message, shown real ids, authors, a carried name the records do not hold, the family name alone)
    "bronte_en": ("en", "Got any of the Brontës' novels? English copies preferred", [4965, 4972], {CB, EB}, "Brontës", "Brontë"),
    "camus_en": ("en", "Anything by Camus in English?", [4950, 4959], {CAM}, "Camuss", "Camus"),
    "bronte_ar": ("ar", "عندكم روايات الأخوات برونتي؟", [2916, 2930], {CB, EB}, "البرونتيات", "برونتي"),
    "dos_ar": ("ar", "عندكم روايات دوستويفسكي؟", [5418, 2918], {DOS}, "دستوفسكيات", "دوستويفسكي"),
}
FOLLOW_EN = ["Which one is shorter, and how much is it?", "Which of them is cheaper?", "How many pages is the first one?",
             "What's the price of each?", "Which one would you start with?", "Which is longer?", "How much are they?",
             "ok and which of those two is the easier read?"]
FOLLOW_AR = ["أيهم أقصر؟", "ايها ارخص؟", "كم عدد صفحات كل وحدة؟", "مين فيهم أطول؟", "وش الفرق بينهم؟", "أي واحد أنصح فيه؟",
             "كم سعر الأولى؟", "طيب ايهم اخف؟", "بكم الثنتين؟"]
SPECIFIC = {"bronte_en": ["I mean Jane Eyre and Wuthering Heights, which of them is shorter?"],
            "bronte_ar": ["أقصد جين إير ومرتفعات ويذرنج، أيهم أقصر؟"]}
TITLES = {"bronte_en": ["Jane Eyre", "Wuthering Heights"], "bronte_ar": ["جين إير", "مرتفعات ويذرنج"]}
_tab_fail, _tab_rows, _tab_runs, _tab_bad = set(), 0, 0, 0
ONE = {"bronte_en": "Charlotte Brontë", "camus_en": "Albert Camus", "bronte_ar": "شارلوت برونتي", "dos_ar": "فيودور دوستويفسكي"}
for cn, (lang, first, shown, auth, badname, family) in CONVS.items():
    one = ONE[cn]
    a1 = {"role": "assistant", "content": "«" + "» / «".join(_AB[T(i)]["title"] for i in shown) + "»", "book_ids": [T(i) for i in shown]}
    phr = (FOLLOW_EN if lang == "en" else FOLLOW_AR) + SPECIFIC.get(cn, [])
    for q in phr:
        _tab_rows += 1
        _mt = TITLES[cn] if q in SPECIFIC.get(cn, []) else []
        for rn, ar in (("carried bad name", {"name_as_written": badname, "full_name": "", "aliases": [], "mode": "works"}),
                       ("no name", {"name_as_written": "", "full_name": "", "aliases": [], "mode": "works"}),
                       ("family name", {"name_as_written": family, "full_name": "", "aliases": [], "mode": "works"}),
                       # (the replay's reading: one of the people, the other among the aliases — «شارلوت برونتي» with Emily)
                       ("one of them", {"name_as_written": one, "full_name": one, "aliases": ["Emily Brontë", "إميلي برونتي"], "mode": "works"})):
            for intent, about in (("compare", True), ("recommend", False)):
                _tab_runs += 1
                _r, ids, _gd, _d = run([first, a1, q], language=lang, intent=intent, about_shown=about, author_request=ar,
                                       mentioned_titles=(_mt or (TITLES.get(cn, []) if rn == "one of them" else [])),
                                       copy_language=("en" if lang == "en" else None))
                rep = _r.get("reply") or ""
                why = ""
                if GATE.search(rep) and not ids:
                    why = "the author gate («" + rep[:40] + "»)"
                elif not ids:
                    why = "no books"
                elif not ({chat_rules.title_key(_AB[T(i)]["title"]) for i in shown}
                          <= {chat_rules.title_key(_AB[i]["title"]) for i in ids[:4] if i in _AB}):
                    why = f"not both books shown, as themselves or another edition ({ids[:4]})"
                if why:
                    _tab_fail.add((cn, q)); _tab_bad += 1
                ok(not why, f"follow-up {cn} ({rn}, {intent}): «{q}» → the books shown ({why or 'ok'})")
ok(not _tab_fail, f"the follow-up table: {_tab_rows - len(_tab_fail)} / {_tab_rows} phrasings right under every reading; "
                  f"{_tab_runs - _tab_bad} / {_tab_runs} runs")
print(f"TABLE47 rows={_tab_rows} rows_failed={len(_tab_fail)} runs={_tab_runs} runs_failed={_tab_bad}")

# units: what a follow-up about the shown books is
_sh = [T(4965), T(4972)]
ok(shown_followup47("Which one is shorter, and how much is it?", [], _sh, _AB) and shown_followup47("أيهم أقصر؟", [], _sh, _AB)
   and shown_followup47("I mean them", ["Jane Eyre", "Wuthering Heights"], _sh, _AB),
   "follow-up: «which one / أيهم» and the shown titles named are about the books shown")
ok(not shown_followup47("anything else by them?", [], _sh, _AB) and not shown_followup47("أبي شي ثاني غيرها", [], _sh, _AB)
   and not shown_followup47("Which one is shorter?", [], [], _AB) and not shown_followup47("عندكم روايات حزينة؟", [], _sh, _AB),
   "follow-up negative: a new search («anything else / شي ثاني»), nothing shown, a new request")

_ca = _g("carried_author47", lambda *a, **k: None)(["عندكم شي للأخوات برونتي بالعربي؟", "أيهم أقصر؟"],
                         {"name_as_written": "البرونتيات", "full_name": "", "aliases": [], "mode": "works"}, "ar", _AB)
ok(_ca and "برونتي" in _ca["name_as_written"] and "طه" not in _ca["name_as_written"],
   f"carried: the Brontës from the first message — «بالعربي» is no «عميد الأدب العربي» ({(_ca or {}).get('name_as_written')})")
_r, ids, _gd, _d = run(["Do you have any Dostoevsky in English?", {"role": "assistant", "content": "«The idiot»", "book_ids": [T(4903)]},
                        "Which one is shorter?"], language="en", intent="compare",
                       author_request={"name_as_written": "Fyodor Dostoevsky", "full_name": "Fyodor Dostoevsky", "aliases": [], "mode": "works"})
ok(not _d.get("shown_followup47") and ids and set(ids) <= BY[DOS],
   f"negative (replay 2.2): one book shown and his name resolved → his books as before, no «these three» comparison set ({ids[:3]})")
# negatives on the whole path
_a1 = {"role": "assistant", "content": "«Wuthering heights» / «JANE EYRE»", "book_ids": [T(4965), T(4972)]}
_r, ids, _gd, _d = run(["Got any of the Brontës' novels? English copies preferred", _a1, "Anything else by them?"], language="en",
                       author_request={"name_as_written": "Brontës", "full_name": "", "aliases": [], "mode": "works"})
ok(not _d.get("shown_followup47") and ids and set(ids) <= (BY[CB] | BY[EB]) and not GATE.search(_r.get("reply") or ""),
   f"negative: «anything else by them?» keeps the Brontës (read from the first message), not a follow-up ({ids[:4]})")
_r, ids, _gd, _d = run(["Do you have anything by Zqxworth?"], language="en",
                       author_request={"name_as_written": "Zqxworth", "full_name": "", "aliases": [], "mode": "works"})
ok(not ids and not _d.get("shown_followup47"), "negative: a first message naming nobody we know still goes to the author flow")

# ---------------------------------------------------------------- (2) 33.1
_f = [b["book_id"] for b in A.match_titles(["تاريخ الفلسفة الغربية"], _AB)]
ok(_f[:1] == [T(5379)], f"33.1: «تاريخ الفلسفة الغربية» → «تاريخ الفلسفة الغربية 1/3» first ({_f[:3]})")
_f = [b["book_id"] for b in A.match_titles(["تاريخ الفلسفة"], _AB)]
ok(T(538) in _f or T(589) in _f, f"33.1 negative: «تاريخ الفلسفة» still finds Copleston's «تاريخ الفلسفة مج 9 / ج11» ({_f[:3]})")
ok(_vol_tail47(" 1 3") and _vol_tail47("ج1") and _vol_tail47("الجزء الأول") and _vol_tail47("مج 2")
   and not _vol_tail47("وتكوين التيار الراديكالي") and not _vol_tail47(""), "33.1: a volume tail («1/3»، «ج1»، «الجزء الأول») is no longer title")
_r, ids, _gd, _d = run(["بين عالم صوفي وتاريخ الفلسفة الغربية لراسل، ايهم ادخل فيه؟"], intent="compare",
                       mentioned_titles=["عالم صوفي", "تاريخ الفلسفة الغربية"], prefs={"genres": ["فكر"]},
                       author_request={"name_as_written": "راسل", "full_name": "برتراند راسل", "aliases": ["Bertrand Russell"], "mode": "none"})
ok(T(5379) in ids[:4] and T(4778) in ids[:4] and "عنوانه يبدأ بهذه الكلمات فقط" not in _gd,
   f"33.1: Russell's «تاريخ الفلسفة الغربية 1/3» compared with «عالم صوفي», not called another work ({ids[:5]})")
_r, ids, _gd, _d = run(["أيهما أنسب لمبتدئ: عالم صوفي ولا تاريخ الفلسفة الغربية؟"], intent="compare",
                       mentioned_titles=["عالم صوفي", "تاريخ الفلسفة الغربية"], prefs={"genres": ["فكر"]})
ok(T(5379) in ids[:4], f"fresh: the comparison without the author's name ({ids[:5]})")

# ---------------------------------------------------------------- (3) medium
# 12.1 the longest on «الصحراء والبدو»
P12 = {"genres": ["رواية"], "length": "long", "unsupported_requests": ["الصحراء", "البدو"]}
_r, ids, _gd, _d = run(["وش اكبر رواية عندكم عن الصحراء والبدو؟ كل ما طالت احسن"], order_by="longest", prefs=P12)
ok(T(1732) in ids and "وأطولها «بل في الصحراء»" not in _gd and "وأطول منها كلها «بل في الصحراء» (٦٦٤ صفحة)، لكنه عن «الصحراء» فقط" in _gd,
   f"12.1: the novels on both words first, then «بل في الصحراء» (664 p.) named as the longest on «الصحراء» alone ({ids[:6]})")
_r, ids, _gd, _d = run(["ابي اطول رواية عندكم عن الصحراء"], order_by="longest",
                       prefs={"genres": ["رواية"], "length": "long", "unsupported_requests": ["الصحراء"]})
ok("وأطولها «بل في الصحراء»" in _gd and "وأطول منها كلها" not in _gd, f"12.1 negative: one subject word → «بل في الصحراء» is the longest itself ({ids[:3]})")
# 18.1 «الكنوز»
ok("كنز" in topics.stems("الكنوز") and "كنوز" in topics.stems("الكنز") and "قصر" in topics.stems("القصور")
   and "شبح" in topics.stems("الأشباح") and not ({"عجز"} & topics.stems("عجوز")),
   "18.1: a broken plural is its singular («الكنوز» ~ «كنز»، «القصور» ~ «قصر»، «الأشباح» ~ «شبح»); «عجوز» is not «عجز»")
A.topics._cache.update(key=None)
_r, ids, _gd, _d = run(["بنت اختي في الصف الرابع، تحب قصص الرحلات والكنوز"],
                       prefs={"genres": ["أطفال"], "subgenres": ["مغامرة"], "unsupported_requests": ["الرحلات", "الكنوز"], "audience": "children"},
                       reader_age=9)
ok({T(2715), T(5195)} <= set(ids) and "الكنوز" not in (_gd.split("البحث لا يستطيع")[1][:80] if "البحث لا يستطيع" in _gd else ""),
   f"18.1: «قصة الباحثين عن الكنز» and «جورج والبحث عن الكنز الكوني» for treasures ({ids[:6]})")
_r, ids, _gd, _d = run(["ابي قصة عن القصور للأطفال"], prefs={"genres": ["أطفال"], "unsupported_requests": ["القصور"], "audience": "children"},
                       reader_age=9)
ok(T(2715) not in ids[:2], "18.1 negative: «القصور» does not bring the treasure books")
# 20.1 the author known from his work
AR20 = {"name_as_written": "", "full_name": "فيودور دوستويفسكي", "aliases": ["Fyodor Dostoevsky"], "mode": "works"}
_r, ids, _gd, _d = run(["الكاتب الروسي اللي كتب الاخوة كرامازوف، وش عندكم له غيرها؟"], author_request=AR20)
ok(ids and set(ids) <= BY[DOS] and "تقصد" not in (_r.get("reply") or ""), f"20.1: his books at once, no «تقصد «فيودور دوستويفسكي»؟» ({ids[:4]})")
_r, ids, _gd, _d = run(["The French writer who wrote The Count of Monte Cristo — what else do you have by him?"], language="en",
                       author_request={"name_as_written": "", "full_name": "ألكسندر دوما", "aliases": ["Alexandre Dumas"], "mode": "works"})
ok(ids and set(ids) <= BY[1138] and not GATE.search(_r.get("reply") or ""), f"fresh (en): Dumas père known from his work ({ids[:4]})")
_r, ids, _gd, _d = run(["الكاتب اللي كتب رواية عن البحر، وش عندكم له؟"],
                       author_request={"name_as_written": "", "full_name": "زكريا تامر الوهمي", "aliases": [], "mode": "works"})
ok(not ids or not (set(ids) & BY[DOS]), "20.1 negative: a full name with no record of ours is not taken as a catalog author")
# 26.1 the publisher said by the first answer stays
_first = {"understanding": "ai", "reply": "ما فيه من إصدارات نهضة مصر المعروضة ما يطابق طلبك. أرشّح لبنتك «الكذبة الكبيرة».",
          "books": [{"book_id": 1, "title": "x"}], "_debug": {"intent": "recommend", "publisher_left47": "نهضة مصر"}}
_msgs = [{"role": "user", "content": "نهضة مصر حقهم قصص صغار؟ بنتي ٧"}]
ok(not second_look.needed(_first, _msgs), "26.1: the first answer that said the publisher has none fitting stands (no second look)")
_first2 = dict(_first, _debug={"intent": "recommend"})
ok(second_look.needed(_first2, _msgs) == second_look.needed(dict(_first2), _msgs) and
   second_look.needed({"understanding": "ai", "reply": "ما لقيت كتابًا عن هذا", "books": [], "_debug": {"intent": "recommend", "publisher_left47": "x"}}, _msgs),
   "26.1 negative: without our records' word (or with no books offered) the second look is as before")
_r, ids, _gd, _d = run(["نهضة مصر حقهم قصص صغار؟ بنتي ٧"], prefs={"genres": ["أطفال"], "audience": "children"}, reader_age=7)
ok(_d.get("publisher_left47") == "نهضة مصر" and "نهضة مصر" in _gd, f"26.1: «نهضة مصر» has no children's book: said, and marked ({_d.get('publisher_left47')})")
ok("لا تقل إن ما عندنا إصدارات منها" in _gd, "26.1 (replay): its books in stock are counted — never «we have none of its books»")
# 46.1 «أغنية الجليد والنار»
ok(series_alias47("أغنية الجليد والنار") == "A Song of Ice and Fire" and series_alias47("سلسلة اغنية الجليد والنار") == "A Song of Ice and Fire"
   and series_alias47("عداء المتاهة") == "The Maze Runner" and series_alias47("أغنية") is None and series_alias47("الأساس") is None,
   "46.1: the series' Arabic published names; one word is never a series")
_r, ids, _gd, _d = run(["عندكم اغنية الجليد والنار؟ من وين ابدأ؟"], intent="about_book", mentioned_titles=["أغنية الجليد والنار"])
ok(ids[:5] == [T(i) for i in (4887, 4848, 4944, 4842, 4845)], f"46.1: the five parts in order, from the first answer ({ids[:6]})")
_r, ids, _gd, _d = run(["فيه عندكم سلسلة أغنية الثلج والنار كاملة؟"], intent="about_book", mentioned_titles=["أغنية الثلج والنار"])
ok(ids[:2] == [T(4887), T(4848)], f"fresh: «أغنية الثلج والنار» → the same series ({ids[:3]})")
_r, ids, _gd, _d = run(["عندكم A Game of Thrones؟"], intent="about_book", mentioned_titles=["A Game of Thrones"])
ok(ids[:1] == [T(4887)] and not _d.get("series_alias47"), "46.1 negative: a part asked by its own title is that part")

# ---------------------------------------------------------------- (4) minor 4.1
_r, ids, _gd, _d = run(["المتوسط حقهم دواوين شعر؟ وش المتوفر منها"], prefs={"genres": ["شعر"], "audience": "young_adult"})
ok("للطفل ولا للكبار" not in (_r.get("reply") or "") and not _d.get("audience_question"),
   f"4.1: a publisher's poetry asked about → no «للطفل ولا للكبار؟» first ({(_r.get('reply') or '')[:40]})")

# ---------------------------------------------------------------- (5) Latin names in English which-one questions (QADFIX45 (c) = (ب))
_q = author_flow.choice_question(["ألكسندر دوما", "ألكسندر دوما الابن"], english=True)
ok("Alexandre Dumas («ألكسندر دوما»)" in _q and "Alexandre Dumas fils («ألكسندر دوما الابن»)" in _q,
   f"QADFIX45 (c): the English which-one question names each record's Latin name ({_q})")
ok(author_flow.choice_question(["ألكسندر دوما", "ألكسندر دوما الابن"]) == "تقصد «ألكسندر دوما» ولا «ألكسندر دوما الابن»؟"
   and latin_label47("كاتب لا سجل له") == "«كاتب لا سجل له»" and latin_label47("George Orwell") == "«George Orwell»",
   "QADFIX45 (c) negative: Arabic unchanged; no record → the name as it is (no made-up spelling); a Latin name as it is")
_o = ["ألكسندر دوما", "ألكسندر دوما الابن"]
ok(author_flow._picked("Alexandre Dumas fils", _o) == "ألكسندر دوما الابن" and author_flow._picked("Alexandre Dumas please", _o) == "ألكسندر دوما",
   "QADFIX45 (c): the answer in the Latin name picks the right one («Dumas fils» over «Dumas»)")
_r, ids, _gd, _d = run(["Anything by Dumas?"], language="en",
                       author_request={"name_as_written": "Dumas", "full_name": "", "aliases": [], "mode": "works"})
_rep = _r.get("reply") or ""
ok(("Alexandre Dumas («" in _rep and "Alexandre Dumas fils («" in _rep) or (set(ids) & BY[1138] and set(ids) & BY[711]),
   f"QADFIX45 (c): 'Anything by Dumas?' → the question with the Latin names ({_rep[:90]})")
if "Do you mean" in _rep:
    _r2, ids2, _g2, _d2 = run(["Anything by Dumas?", {"role": "assistant", "content": _rep, "book_ids": []}, "Alexandre Dumas fils"], language="en",
                              author_request={"name_as_written": "Dumas", "full_name": "", "aliases": [], "mode": "works"})
    ok(ids2 and set(ids2) <= BY[711], f"QADFIX45 (c): «Alexandre Dumas fils» answers it → his books ({ids2[:3]})")

# ---------------------------------------------------------------- (6) INBOX1121
ok(female_lead_wish47(["ابي كتاب مؤثر مو طويل بطولة نسوية وسعيد"]) and female_lead_wish47(["ابي كتاب مؤثر مو طويل بطولة نسوية وسعيد", "ابي رواية"])
   and female_lead_wish47(["أبي رواية بطلتها امرأة قوية"]) and female_lead_wish47(["a novel with a strong female lead"])
   and female_lead_wish47(["رواية عن بنت تتحدى مجتمعها"]),
   "INBOX1121: «بطولة نسوية»، «بطلتها امرأة قوية»، 'strong female lead'، «عن بنت» — and kept on «ابي رواية»")
ok(not female_lead_wish47(["رواية عن الحرب"]) and not female_lead_wish47(["بطولة نسوية", "مو لازم بطلة، عادي"])
   and not female_lead_wish47(["قصة لبنتي عمرها ٧"]) and not female_lead_wish47(["ابي رواية عن البطولة والشجاعة"]),
   "INBOX1121 negative: no woman asked, refused later, «لبنتي» (the reader), «البطولة» (heroism)")
ok(not A.women_wish("أبي رواية بطلتها امرأة قوية ونهايتها سعيدة") and not A.women_wish("a novel with a strong female lead")
   and A.women_wish("روايات لكاتبات سعوديات") and A.women_wish("أبي رواية لامرأة كاتبة، بطلتها امرأة قوية"),
   "INBOX1121: a woman in the story is no wish for women authors; «لكاتبات» still is")
_fem = [2868, 2916, 763, 1029, 4816, 3427, 4098, 4778]
_not = [5673, 896, 1434, 786, 5418, 2876, 5433]
ok(all(female_lead47(_AB[T(i)]) for i in _fem), "INBOX1121: summaries that open on a woman or a girl ({})".format(
   [i for i in _fem if not female_lead47(_AB[T(i)])]))
ok(not any(female_lead47(_AB[T(i)]) for i in _not), "INBOX1121 negative: a man's lead, a woman met later, a story collection ({})".format(
   [i for i in _not if female_lead47(_AB[T(i)])]))
P1 = {"genres": ["رواية"], "length": "short", "moods_include": ["uplifting", "comforting"], "unsupported_requests": ["بطولة نسوية"]}
_r, ids, _gd, _d = run(["ابي كتاب مؤثر مو طويل بطولة نسوية وسعيد"], prefs=P1)
_femt = {T(i) for i in _fem}
_isf = lambda ids: bool(ids) and all(female_lead47(_AB[i]) for i in ids)
ok(_isf(ids[:2]) and "كلها حزينة" in _gd and "لا تقل عن المكتبة كلها" in _gd,
   f"INBOX1121 turn 1: women's leads first, and no «all we have is sad» from a few cards ({ids[:4]})")
_a10 = {"role": "assistant", "content": "«الحدث» و«بيت الجاز»", "book_ids": [T(763), T(1029)]}
P2 = {"genres": ["رواية"], "length": "short", "moods_include": ["inspiring", "uplifting"], "unsupported_requests": ["بطولة نسوية"]}
_r, ids, _gd, _d = run(["ابي كتاب مؤثر مو طويل بطولة نسوية وسعيد", _a10, "ابي رواية"], prefs=P2)
ok(T(896) not in ids and T(1434) not in ids and _isf(ids[:2])
   and "بطوله" not in str((_d.get("reference") or {}).get("topic_phrases")) and "قالها في رسالة سابقة" in _gd,
   f"INBOX1121 turn 2: «ابي رواية» keeps the women's lead — not «بطل النساء» by its title words ({ids[:4]})")
_r, ids, _gd, _d = run(["أبي رواية بطلتها امرأة قوية ونهايتها سعيدة"],
                       prefs={"genres": ["رواية"], "moods_include": ["uplifting"], "unsupported_requests": ["امرأة قوية"]})
ok(_isf(ids[:2]) and "قويه" not in str((_d.get("reference") or {}).get("topic_phrases")),
   f"fresh: «بطلتها امرأة قوية» → women's leads, «قوية» no subject ({ids[:4]})")
ok(not topics.content_words("مؤثر") and not topics.content_words("ملهمة") and topics.content_words("الصحراء"),
   "INBOX1121 (replay): «مؤثر / ملهمة» say how a book feels, never a subject")
_r, ids, _gd, _d = run(["ابي كتاب مؤثر مو طويل بطولة نسوية وسعيد", _a10, "ابي رواية"],
                       prefs={"genres": ["رواية"], "length": "short", "moods_include": ["uplifting"], "unsupported_requests": ["مؤثر"]})
ok(_isf(ids[:2]) and not (_d.get("reference") or {}).get("topic_phrases"),
   f"INBOX1121 (replay wording): «مؤثر» as the interpreter's subject → still the women's leads ({ids[:4]})")
_r, ids, _gd, _d = run(["ابي رواية قصيرة حلوة"], prefs={"genres": ["رواية"], "length": "short"})
ok(not _d.get("female_lead47") and "بطولة نسوية" not in _gd, "INBOX1121 negative: no female lead asked → nothing of it")

# ---------------------------------------------------------------- (7) 1984 → «عالم جديد شجاع»
ok(_theme_key47("الديستوبيا") == _theme_key47("ديستوبيا") and _theme_key47("الحرب العالمية") == _theme_key47("حرب عالمية")
   and _theme_key47("البقاء") != _theme_key47("الشمولية"), "1984: themes compared without «ال» («الديستوبيا» = «ديستوبيا»)")
_rb = {b["book_id"]: b for b in BOOKS47}
_pf = {p["book_id"]: dict(p) for p in PROFILES47}
_rows = relations.compute([_rb[i] for i in _pf], _pf)
_sim = lambda s: [r[1] for r in _rows if r[0] == s and r[2] == "similar"]
_bnw = {2430, 4717, 1694}
ok(_sim(2899)[:1] and _sim(2899)[0] in _bnw and len(set(_sim(2899)) & _bnw) == 1 and 3641 in _sim(2899),
   f"1984 (2899, an empty card read from 5310): «عالم جديد شجاع» first (closest in time), one edition of it, «حكاية الجارية» too ({_sim(2899)})")
ok(_sim(5310)[:1] == [4098] and set(_sim(5310)) & _bnw, f"1984 (5310): the strongest first, then «عالم جديد شجاع» ({_sim(5310)})")
ok(_sim(2430) and 5310 in _sim(2430) or 2899 in _sim(2430) or 2983 in _sim(2430),
   f"«عالم جديد شجاع» 2430 (empty card) is read with 4717's: 1984 is like it too ({_sim(2430)})")
_pf2 = dict(_pf); _pf2[3641] = dict(_pf[3641], moods="[]", themes="[]")
_rows2 = relations.compute([_rb[i] for i in _pf2], _pf2)
ok(3641 not in [r[1] for r in _rows2 if r[0] == 5310 and r[2] == "similar"],
   "1984 negative: an empty card with no other edition of its work stays out")
_rel = {T(s): [{"source_book_id": T(s), "target_book_id": T(t), "relation_type": ty, "reason_ar": why, "confidence": c, "target_title": _rb[t]["title"]}
               for (s2, t, ty, why, c) in _rows if s2 == s] for s in _pf}
A.relations.for_books = lambda ids: {i: _rel.get(i, []) for i in ids if _rel.get(i)}
REF84 = [{"title": "1984", "author": "جورج أورويل", "format": "novel", "moods": ["dark"], "themes": ["الشمولية", "ديستوبيا"],
          "subgenres": ["ديستوبيا"], "known": True, "relation": "similar"}]
_r, ids, _gd, _d = run(["ابغى رواية من نفس الشعور لرواية 1984"], prefs={"genres": ["رواية"]}, mentioned_titles=["1984"], references=REF84)
_bnwt = {T(i) for i in _bnw}
_like = [i for i in ids if i not in {T(2899), T(2983), T(5310), T(5070)}]
ok(_like[:1] and _like[0] in _bnwt and T(3641) in ids, f"1984: «عالم جديد شجاع» is the first like-book, «حكاية الجارية» after it ({_like[:4]})")

print(f"\n{P} passed, {F} failed")
sys.exit(1 if F else 0)
