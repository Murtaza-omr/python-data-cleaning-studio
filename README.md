<!-- discoverability-v1 -->
<div align="center">

<img src="assets/banner.svg" alt="Python Data Cleaning Studio | استوديو تنظيف البيانات بايثون" width="100%"/>

[![Live Demo](https://img.shields.io/badge/▶_Live_Demo-Open_Now-e11d2e?style=for-the-badge)](https://murtaza-omr.github.io/python-data-cleaning-studio/)
[![GitHub Stars](https://img.shields.io/github/stars/Murtaza-omr/python-data-cleaning-studio?style=for-the-badge&color=yellow)](https://github.com/Murtaza-omr/python-data-cleaning-studio/stargazers)
[![Last Commit](https://img.shields.io/github/last-commit/Murtaza-omr/python-data-cleaning-studio?style=for-the-badge)](https://github.com/Murtaza-omr/python-data-cleaning-studio/commits)
[![Arabic / English](https://img.shields.io/badge/Arabic_%2F_English-bilingual-green?style=for-the-badge)](https://murtaza-omr.github.io/python-data-cleaning-studio/)

### ▶️ [جرّبه الآن مباشرة | Try the Live Demo](https://murtaza-omr.github.io/python-data-cleaning-studio/)

</div>

# استوديو تنظيف البيانات ببايثون | Python Data Cleaning Studio

**المبرمج مرتضى / Programmer Mortada**

🔗 رابط المعاينة / Preview: https://murtaza-omr.github.io/python-data-cleaning-studio/

## الوصف (عربي)

أداة حقيقية لتنظيف البيانات على غرار OpenRefine وTrifacta المنتشرة في أمريكا وأوروبا والنادرة بالعربية في الشرق الأوسط. ارفع أو الصق أي ملف CSV فيحلّل الاستوديو كل عمود بإحصائيات حقيقية محسوبة من بياناتك (النوع المستنتج، القيم المفقودة، القيم الفريدة، الأدنى/الأعلى/المتوسط/الوسيط/الانحراف المعياري، الأكثر تكراراً، الشواذ بقاعدة IQR)، ويعرض لوحة تحكم بارزة بنقاط جودة (0–100) ومقارنة قبل/بعد ورسوم متحركة من البيانات الفعلية. طبّق خطوات تنظيف قابلة للتكرار (قصّ المسافات، حذف الصفوف الفارغة والمكررة، إزالة رموز العملات والفواصل، توحيد التواريخ إلى ISO، توحيد حالة الأحرف، معالجة المفقود بالوسيط/الأكثر تكراراً/صفر/حذف، حذف صفوف الشواذ) مع العدد الحقيقي لتأثير كل خطوة، ثم صدّر CSV النظيف وتقرير جودة JSON وسكربت بايثون مولّداً يعيد إنتاج نفس الخطوات. كل الحسابات تتم داخل متصفحك وبياناتك لا تغادر جهازك. يتضمن مساعد «صابونة AI» يشرح المشروع ويجيب عن أسئلة محسوبة من بياناتك الحالية محلياً؛ الأسئلة العامة فقط تُرسل (نص السؤال وحده) إلى خادم صابونة، وبياناتك المحلية وإجاباتها لا تُرسل أبداً. واجهة ثنائية اللغة عربي RTL / إنجليزي LTR.

**معادلة نقاط الجودة:** الاكتمال 40×(1−نسبة المفقود) + التفرد 25×(1−نسبة المكرر) + السلامة من الشواذ 20×(1−الشواذ/الخلايا الرقمية) + اتساق الأنواع 15×متوسط (لكل عمود: نسبة خلاياه غير المفقودة المطابقة لنوعه الغالب؛ الأعداد الصحيحة تُحتسب مطابقة لعمود عشري غالب، والعمود النصي النقي اتساقه كامل). إذا لم توجد أي خلية غير مفقودة فالنقاط 0. الانحراف المعياري المعروض هو الانحراف المعياري السكاني (population).

**ملاحظات:** تُفهم رموز العملات $ و€ و£ و¥ ورموز IQD/USD/EUR/GBP ود.ع (قبل الرقم أو بعده)، والسالب المحاسبي مثل (1,234) و($1,200)، والأرقام العربية ٠-٩؛ ويُرفض تجميع الآلاف الخاطئ مثل $12,34. اتجاه تاريخ الشرطة المائلة يُستنتج لكل عمود (جزء أول >12 يعني يوم/شهر، جزء ثانٍ >12 يعني شهر/يوم، والغامض افتراضياً يوم/شهر/سنة). العناوين المكررة تُعاد تسميتها name_2 وname_3 مع تنبيه. عند تصدير CSV تُسبق الخلايا التي تبدأ بـ = أو + أو − أو @ (عدا الأرقام الصريحة مثل -5) بعلامة اقتباس مفردة لحماية جداول البيانات من حقن الصيغ. السكربت المولّد يحترم اختيار العناوين/بدون عناوين.

## طريقة الاستخدام (عربي)

### الويب
1. افتح رابط المعاينة أعلاه.
2. اسحب ملف CSV إلى منطقة الرفع أو اضغط لاختياره، أو الصق محتوى CSV في الصندوق واضغط «تحليل البيانات الملصقة»، أو اضغط «تحميل بيانات مثال» للتجربة. يُكتشف الفاصل تلقائياً باتساق عدد الحقول في كل سطر (فاصلة/فاصلة منقوطة/Tab).
3. راجع لوحة التحكم (نقاط الجودة، المفقود، المكرر، الشواذ، الرسوم) وبطاقات ملف كل عمود ومعاينة الجدول (تبديل قبل/بعد التنظيف).
4. فعّل أو عطّل خطوات التنظيف واختر طريقة معالجة المفقود وحالة الأحرف — تتحدث النتائج فوراً مع تأثير كل خطوة.
5. من قسم التصدير: نزّل CSV النظيف، أو تقرير الجودة JSON، أو سكربت بايثون المولّد (أو انسخه).
6. اضغط كرة صابونة الحمراء لأسئلة عن المشروع وبياناتك.

### سطر الأوامر (بايثون 3، مكتبة قياسية فقط)
```bash
python3 data_cleaner.py input.csv -o cleaned.csv --report report.json \
  --trim --dedupe --drop-empty-rows --fill median \
  --case title --dates-iso --strip-currency --drop-outliers
```
الخيارات: `--fill median|mode|zero|drop|none`، `--case lower|upper|title|none`، `--no-header` إن لم يكن الصف الأول عناوين. يطبع ملف كل عمود وملخص قبل/بعد وتأثير كل خطوة.

السكربت المولّد من الواجهة يعمل هكذا: `python3 clean_data.py input.csv -o cleaned.csv`

## Description (English)

A real data-cleaning tool in the spirit of OpenRefine/Trifacta — common in the US and Europe, rare in Arabic across the Middle East. Upload or paste any CSV and the studio profiles every column with real statistics computed from your data (inferred type, missing, unique, min/max/mean/median/std, top values, IQR outliers), with a prominent dashboard: quality score (0–100), before→after comparison, and animated charts from the actual data. Apply a repeatable cleaning pipeline (trim, drop empty/duplicate rows, strip currency & thousands separators, dates to ISO, case normalization, fill missing by median/mode/zero/drop, drop outlier rows) with each step's real effect count, then export the cleaned CSV, a JSON quality report, and a generated Python script that reproduces the exact steps. All computation happens in your browser; your data never leaves your device. Includes the Sabouna AI assistant, which explains the project and answers questions computed from your current data locally; only general questions are sent (the question text alone) to the Sabouna server — your local data and its answers are never sent. Fully bilingual Arabic RTL / English LTR.

**Quality score formula:** completeness 40×(1−missing ratio) + uniqueness 25×(1−duplicate ratio) + outlier safety 20×(1−outliers/numeric cells) + type consistency 15×average over columns of (share of non-missing cells matching the column dominant type; integers count as matching a float-dominant column, pure text scores full). With zero non-missing cells the score is 0. The std dev shown is the population standard deviation.

**Notes:** currency symbols $ € £ ¥ and codes IQD/USD/EUR/GBP and د.ع (prefix or suffix), accounting negatives like (1,234) and ($1,200), and Arabic-Indic digits ٠-٩ are understood; malformed thousands grouping such as $12,34 is rejected. Slash-date order is inferred per column (first part >12 proves DD/MM, second part >12 proves MM/DD, ambiguous defaults to DD/MM/YYYY). Duplicate headers are renamed name_2, name_3, … with a note. On CSV export, cells starting with =, +, -, or @ (except plain numbers such as -5) are prefixed with a single quote to protect spreadsheets from formula injection. The generated script respects the header/no-header choice.

## Usage (English)

### Web
1. Open the preview link above.
2. Drop a CSV onto the upload zone or click to choose, paste CSV content and click "Analyze pasted data", or click "Load example data" to try it. The delimiter (comma/semicolon/tab) is auto-detected by per-line field-count consistency.
3. Review the dashboard (quality score, missing, duplicates, outliers, charts), column profile cards, and the table preview (before/after toggle).
4. Toggle cleaning steps and choose fill/case options — results update instantly with each step's effect.
5. From Export: download the cleaned CSV, the JSON quality report, or the generated Python script (or copy it).
6. Tap the red Sabouna ball for questions about the project and your data.

### Command line (Python 3, standard library only)
```bash
python3 data_cleaner.py input.csv -o cleaned.csv --report report.json \
  --trim --dedupe --drop-empty-rows --fill median \
  --case title --dates-iso --strip-currency --drop-outliers
```
Options: `--fill median|mode|zero|drop|none`, `--case lower|upper|title|none`, `--no-header` if the first row is data. It prints each column's profile, a before/after summary, and every step's effect.

The script generated from the web UI runs as: `python3 clean_data.py input.csv -o cleaned.csv`

---

**المبرمج مرتضى / Programmer Mortada** — مشروع من برنامج المشاريع اليومية (برمجة بايثون) | A daily-projects program build (Python programming).

---

## 🔎 كلمات بحث | Keywords

**English:** python data cleaning, CSV cleaner, data profiling, data quality, duplicate removal, outlier detection, Arabic RTL, bilingual web app, real dashboard, Sabouna AI assistant, Programmer Mortada.

**بالعربي:** تنظيف بيانات بايثون، تنظيف CSV، جودة البيانات، إزالة المكرر، كشف الشواذ، تطبيق ويب عربي إنجليزي، لوحة تحكم حقيقية، مساعد صابونة AI، المبرمج مرتضى.

**Topics:** `python · data-cleaning · csv · data-quality · etl · pandas-alternative · arabic`

