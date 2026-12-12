# سند ۰۴ — طرح جامع زیرسیستم پروفایل کاربر و روان‌سنجی (User-Profile & Psychology Subsystem Plan)

| مشخصه سند | مقدار |
|---|---|
| پروژه | Scent-Matrix Synthesis (سنتز ماتریسی رایحه) |
| نسخه / تاریخ | v1.0 — ۲۰۲۶/۱۱/۰۹ |
| دامنه | **فقط برنامه‌ریزی** — هیچ پیاده‌سازی/تغییر کدی در این سند انجام نمی‌شود |
| جایگاه | آخرین بخش ساخته‌نشده محصول: تبدیل «کاربر خام» به «بردار پروفایل» قابل‌تزریق به موتور ماتریسی |
| مراجع ساختاری | `docs/01_ARCHITECTURE.md` (بخش ۱: §۳، §۵، §۶، §۸، §۱۲.۳–۱۲.۴، پیوست‌های بازنگری ب-۱..ب-۴؛ بخش ۲: §۳ گردش‌کار ۴ مرحله‌ای، §۱۰ نقش ML، §۱۷ ارزیابی)، `docs/03_DATA_REQUIREMENTS.md` (شناسه‌های DS)، `docs/02_OPEN_ISSUES.md` (DA-3، DA-10، ML-1، ML-2، ML-6)، `results/sophia/SESSION4_REPORT.md`، `results/data/DATA_REPORT.md` |
| وضعیت کد موجود | موتور ریاضی کامل است (`src/scent_matrix/`، ۲۵ ماژول با تست)؛ `psychometrics.py` فقط کمی‌سازی پایه (likert_mean، semantic_differential، qualitative_matrix) دارد؛ **حلقه‌ی کاربر (جمع‌آوری ← پروفایل ← بازخورد) غایب است** |

---

## ۰. جمع‌بندی اجرایی

زیرسیستم پروفایل کاربر، پل میان «انسان» و «موتور ماتریسی» است و دقیقاً همان تز مرکزی محصول را اجرا می‌کند: **هیچ‌گاه سلیقه عطری مستقیماً پرسیده نمی‌شود** (بخش دوم §۳.۲ سند معماری)؛ ترجیحات از سه کانال غیرمستقیم استنتاج می‌شود:

1. **کانال حسی (Stage 1):** تست روان‌فیزیک بین‌حسی (محرک صدا/رنگ/شکل) → ماتریس $M_S$ (N×2 در فاز ۱: ستون فرکانس $f$ و ستون رنگ $c$) → سهم حسی بردار نیاز $u$.
2. **کانال زیستی (Stage 2):** پروفایلینگ سبک زندگی (DS-D1: رژیم، فعالیت، اقلیم؛ DS-D4: تیپ بدنی) → ماتریس $M_B$ → سهم متابولیک $u$ + احتمال پیشین $W$.
3. **کانال روانی (Stage 3):** مفاهیم کیفی (DS-C5) و پروفایل تروما opt-in (DS-E1) → جدول مفهوم↔ویژگی و ماسک $M_\Psi$ (هادامارد) + ورودی پل تروما→هورمون $\Delta h = T\Psi$ (فاز ۳).

خروجی این سند: (۱) معماری بردار پروفایل و گردش‌کار ۴ مرحله‌ای؛ (۲) جدول کامل داده با ارجاع به شناسه‌های DS + ۴ شناسه جدید (DS-P1، DS-C6، DS-C7، DS-E5)؛ (۳) فهرست ۱۸+ مرجع علمی با دلیل؛ (۴) شش مسئله‌ی ready-to-inject برای Sophia (INJ-9..INJ-14)؛ (۵) طرح کالیبراسیون ML روی ماژول‌های موجود؛ (۶) فازبندی ۲۸ هفته‌ای با ریسک و اخلاق (پاسخ به DA-3 و DA-10)؛ (۷) چک‌لیست پیاده‌سازی.

**قاعده‌ی سازگاری با نتایج راستی‌آزمایی‌شده (نشست ۴ Sophia + پیوست‌های ب-۱..ب-۴) که کل این طرح تابع آن است:**
- **ب-۱:** دقیقاً یک مسیر دما (perceived پیش‌فرض یا compensated)؛ حالت both ممنوع.
- **ب-۲:** انتخاب مدل ماسک شرطی با فرمول سربه‌سر سه‌کلاسه از روی شیوع $\pi_1,\pi_2$ اندازه‌گیری‌شده، نه سلیقه؛ حداقل $m\ge3$ سطح دما.
- **ب-۳:** کالیبراسیون ضرایب (از جمله وزن‌های ترکیب) روی **امتیاز خام**، هرگز روی شباهت کسینوسی (تزriff کسینوسی فقط $k_1-k_2$ شناسایی‌پذیر است).
- **نشست ۴:** کسینوسی = $H_{proj}$؛ خطر واقعی از «کیفیت وابسته به دوز» (نمای استیونز $n<1$) و «جهت‌های نوظهور» است نه masking معمولی؛ حداقل داده برای شناسایی مبنای ادراکی $n \ge \sigma^2 G/\eta^2$؛ توان آزمون تعاملی $r \ge 4\sigma^2(1-\rho)(z_{1-\alpha/2}+z_{1-\beta})^2/\delta^2$.
- **کاتالوگ واقعی:** DS-A3 آماده است (۳۹٬۹۸۷ عطر × ۲۴ ویژگی فعال، رتبه کامل ۲۴/۲۴، عدد شرط ۶٫۷۸) — پروفایل از روز اول به یک کاتالوگ واقعی وصل می‌شود، نه داده ساختگی.

---

## ۱. معماری پروفایل کاربر

### ۱.۱. اصل بنیادین: پروفایل = بردار، نه فرم

مطابق اصل حاکم سند معماری («همه‌چیز به موجودات جبر خطی ترجمه می‌شود»)، خروجی این زیرسیستم برای هر کاربر یک **رکورد پروفایل نسخه‌بندی‌شده (DS-P1، جدید)** است که سه شیء ریاضی تحویل موتور می‌دهد:

$$\mathbf{X}_{user} = [\,\underbrace{x_1,\dots}_{\text{Sensory}} \mid \underbrace{x_3,\dots}_{\text{Bio}} \mid \underbrace{x_5,\dots}_{\text{Psych}}\,]^T \qquad (\S6.3,\ \text{الحاق — روش ترجیحی ML})$$

$$\mathbf{C} = [T_{env},\ B_{type},\ \Psi_{trauma}]^T \qquad (\S8.1\ \text{بردار زمینه})$$

$$\mathbf{u} = M_S\mathbf{x}_{sens} + M_B\mathbf{x}_{bio} + \text{(سهم مفاهیم از جدول DS-C5)} \in [0,1]^m \qquad (\text{بردار نیاز})$$

تفکیک مهم: **پروفایل ماندگار است (ذخیره می‌شود، نسخه‌بندی می‌شود)، $u$ لحظه‌ای است (هر پیشنهاد با زمینه $T_{env}$ بازمحاسبه می‌شود)**. سه زیرفضا مطابق §۶.۱ مجموع مستقیم‌اند: $V = V_{\text{cross-modal}} \oplus V_{\text{metabolic}} \oplus V_{\text{psychological}}$ — استقلال‌شان با بلوک‌های صفر $F_{total}$ تضمین می‌شود و این زیرسیستم **هرگز** مؤلفه‌ای از یک زیرفضا را با دیگری مخلوط نمی‌کند (الزام ML-سپارس سند ۰۳).

### ۱.۲. ساختار بردار پروفایل — سه بلوک

#### بلوک ۱ — سنسوری ($V_{\text{cross-modal}}$، ورودی مرحله ۱)

| فیلد | منبع | بازه/نرمال‌سازی | مقصد نهایی |
|---|---|---|---|
| `f_norm` (ترجیح فرکانسی) | DS-C2 محرک‌های صوتی ۱۲۵–۱۶٬۰۰۰ Hz (۸ سطح موجود) | لگاریتمی سپس min-max (قاعده پیوست ۱ سند ۰۳؛ در `ds_c2_psychophysics_testdef.csv` از قبل اعمال شده) | ستون ۱ ماتریس $M_S$ |
| `c_norm` (توزیع ترجیح رنگ hue) | DS-C2 محرک‌های رنگی hue 0–330 با S=70, L=50 (۱۲ سطح موجود) | hue/360 سپس min-max | ستون ۲ ماتریس $M_S$ |
| `s_shape` (زاویه‌داری شکل — فاز ۲) | توسعه DS-C2 مطابق Hanson-Vaux 2013 (فلفل↔زاویه‌دار، وانیل↔گرد) | لیکرت 0–10 → [0,1] | ستون ۳ $M_S$ در فاز ۲ |
| `x2afc_raw` (پاسخ‌های 2AFC خام) | DS-C2 (response schema) | نگه‌داری خام برای بازکالیبراسیون | re-fit $M_S$ |

نکته: مقادیر `f_norm`/`c_norm` کاربر خروجی «کدام محرک را انتخاب کرد» نیستند؛ **آمار انتخاب‌های او در گرید دوبعدی محرک** هستند (مثلاً میانگین وزنی فرکانس‌های برگزیده + اطمینان). طراحی دقیق این استخراج جزء INJ-9 است.

#### بلوک ۲ — زیستی/سبک زندگی ($V_{\text{metabolic}}$، ورودی مرحله ۲)

| فیلد | منبع (اسکیما آماده) | مقصد |
|---|---|---|
| `diet_pattern` + `diet_intensity_items` (ادویه/سیر/پیاز/گوشت قرمز/الکل/قهوه) | DS-D1 (stub موجود) | ورودی $M_B$؛ پشتوانه Fialová 2016 (Appetite) |
| `activity_level`, `activity_sweat_rate` | DS-D1 | ورودی $M_B$ |
| `climate_zone` (کاپن از شهر) | DS-D1 + DS-G1 (نمونه تهران موجود) | ورودی $M_B$ + میان‌بر به $T_{env}$ پیش‌فرض |
| `smoking_status`, `caffeine`, `alcohol` | DS-D1 | ورودی $M_B$ |
| `B_type` (گرمایی/سرمایی + شدت + دمای دست + ضربان استراحت) | DS-D4 | ضریب بایاس در $W_{phys}=f(T,B)$ (§۸.۲) |
| `h_user` = [کورتیزول بزاق، pH پوست، سبوم، ...] | DS-D3 — **فقط فاز ۲/۳، پایلوت ۳۰ نفری، رضایت جداگانه** | فرم دوخطی $E=\mathbf{f}^TM\mathbf{h}$ |

#### بلوک ۳ — روانی ($V_{\text{psychological}}$، ورودی مرحله ۳)

| فیلد | منبع | مقصد |
|---|---|---|
| `concepts` (آرامش، انرژی، اعتمادبه‌نفس، ...) به تفاضل معنایی Osgood | DS-E4 + DS-C3 | سطرهای جدول مفهوم↔ویژگی DS-C5 → شیفت خواسته روی $u$ |
| `Psi_trauma[]` (نوع + شدت 0–10 + زمینه شکل‌گیری + پرچم شرطی) | DS-E1 (واژه‌نامه ۱۰ نوعه موجود؛ opt-in) | ماسک $M_\Psi$ از طریق `PsychologicalMask.from_trauma_profile`؛ و در فاز ۳ پل $\Delta h = T\Psi$ (`HormoneBridge`) |
| `allergen_selfreport[]` | DS-H1 (فهرست EU-26 موجود) | قید قطری `GeneticConstraint` (پیش‌فرض ۱٫۰، محافظه‌کارانه) |

### ۱.۳. گردش‌کار ۴ مرحله‌ای و تزریق هر مرحله به کدام ماتریس

عیناً جدول §۳.۱ بخش دوم سند معماری، با ستون «مقصد کد» اضافه شده (نام‌ها = کلاس/متد واقعی موجود در `src/scent_matrix/`):

| # | مرحله | ورودی از کاربر | فرآیند سیستمی | ماتریس/عملگر پرشونده | مقصد کد موجود |
|---|---|---|---|---|---|
| ۱ | تست روان‌فیزیک | انتخاب‌های بصری (پالت رنگ) و شنیداری (فرکانس) — ۲۰ محرک، ~۱۵ دقیقه | استخراج آمار انتخاب → $[f,c]^T$ | $M_S \in \mathbb{R}^{N\times2}$ (رجیستری DS-C4؛ seed علامت‌دار موجود، درایه‌ها PENDING_CALIBRATION) | `SensoryEmbedding.__call__(f,c)` → `v_sensory`؛ تزریق با `OperatorChain.run(sensory_input=(f,c))` |
| ۲ | پروفایلینگ سبک زندگی | پرسشنامه DS-D1 (رژیم/فعالیت/اقلیم) + DS-D4 | نگاشت زیستی | $M_B$ (+ احتمال پیشین $W$ = `PriorWeight`) | `MetabolicEmbedding.__call__(bio)` → `v_metabolic`؛ `run(bio_input=...)` |
| ۳ | نگاشت ماتریسی | — (ترکیب ۱+۲ + زمینه و تروما) | $X_{user}$ = `feature_concatenation(sensory, bio, psych)`؛ پردازش زمینه $\mathbf{t}=F_{total}\mathbf{x}$ | $F_{total}=\mathrm{diag}(B_{Phys},B_{Psych},B_{Gen})$؛ $L_{final}$؛ $M_\Psi$؛ $W_{phys}=f(T,B)$ | `FTotal`, `PsychologicalMask`, `PhysicalOperator.adjust_need`, فیلد `L_final` زنجیره |
| ۴ | خروجی | — | امتیازدهی و رتبه‌بندی | $S=(A(T)\odot M_\Psi)\,\mathbf{u}$ (perceived) یا $S=(A\odot M_\Psi)(W_{phys}\mathbf{u})$ (compensated) | `OperatorChain.run` → `PipelineResult.ranking` / `.custom_formulation` |

قواعد حاکم بر مرحله ۳ (هیچ‌کدام قابل نقض نیست):
- **ممنوعیت پرسش مستقیم:** هیچ آیتمی با صورت «چه رایحه‌ای دوست داری؟» در بنک نیست؛ تمام ۲۱ آیتم DS-C3 جفتی بین‌حسی‌اند (رنگ↔بو، صدا↔بو، شکل↔بو، بساوایی↔بو).
- **یک مسیر دما (ب-۱):** پیش‌فرض محصول `temperature_mode="perceived"`؛ حالت compensated فقط برای تحلیل داخلی/حالت‌های خاص زمینه. زنجیره ورودی نامعتبر را رد می‌کند (پیاده‌سازی شده).
- **تروما فیلتر است نه امتیازدهنده (ADR #6):** $\Psi$ فقط از مسیر $M_\Psi$ وارد می‌شود و هرگز به‌صورت جمع روی $u$ اثر نمی‌کند.
- **نرمال‌سازی مقدم بر همه‌چیز:** همه فیلدهای سه بلوک پیش از هر ضربی با $z=(x-\min)/(\max-\min)$ و مرجع‌های DS-A2/پیوست ۱ به [0,1] می‌روند (`Normalizer` + `clip_outliers` موجودند).

### ۱.۴. حالت خروجی B — فرمولاسیون اختصاصی چگونه از پروفایل تغذیه می‌شود

حالت B (تمایز «پلتفرم Scent-Tech» از فروشگاه آنلاین — بخش دوم §۳.۳) در کد موجود به‌صورت `PipelineResult.custom_formulation = u_adjusted.copy()` پیاده شده؛ طرح زیر معنای محصولی آن را کامل می‌کند:

1. **مشخصات فنی:** $u_{eff}$ (نیاز پس از اعمال $W_{phys}$ در حالت compensated، یا $u$ در حالت perceived به‌علاوه سهم زمینه $L_{final}\,F_{total}\mathbf{x}$) یک بردار [0,1] در فضای ۲۴ ویژگی فعال DS-A2 است — یعنی «رایحه هدف»: مثلاً خنکی ۰٫۸، مرکباتی ۰٫۶، ماندگاری ۰٫۷.
2. **اعمال ماسک بر هدف:** برخلاف کاتالوگ که ماسک روی $A$ اعمال می‌شود، در حالت B نت‌های ممنوعه ($M_\Psi<1$) از **هدف فرمولاسیون حذف وزن** می‌شوند تا عطرسازِ بالادستی هرگز نت ترومایی را در فرمول پیشنهاد نگیرد (تدوین دقیق این قاعده در چک‌لیست §۷).
3. **ترجمه به فضای شیمی (فاز ۳):** با تکمیل مبنای ادراکی $P$ (نشست ۴ Sophia: $P$ مولکول‌سطح با سطرهای نرمال به simplex) بردار هدف به $\mathbf{f}_{target}$ در فضای گروه‌های عاملی ترجمه می‌شود و قیدهای آلرژن به‌صورت چندوجهی $Cx\le\ell$ روی ترکیب اعمال می‌شوند — رابط پروفایل با شیمی همین‌جاست؛ پروفایل در فضای ویژگی می‌ماند و $P$ صرفاً تغییر مبناست (این سند فقط رابط را قفل می‌کند).
4. **خروجی حداقلی فاز ۱:** چون $P$ هنوز ساخته نشده، حالت B در فاز ۱ فقط «بردار هدف + ۵ نزدیک‌ترین عطر کاتالوگ با فاصله اقلیدسی» است (خروجی `nearest_achievable` موجود).

### ۱.۵. سازگاری با یافته‌های نشست ۴ — دو قاعده طراحی جدید برای پروفایل

- **قاعده دوز-کیفیت:** چون متریک موتور (کسینوسی = $H_{proj}$) با «کیفیت وابسته به دوز» (نمونه indole؛ رژیم استیونز $n<1$) رد می‌شود، آیتم‌های DS-C3/DS-C2 همیشه در **یک دوز ادراکی مرجع** (توصیف کلامی استانداردشده «نت خنک، شدت متوسط») ارائه می‌شوند؛ مقایسه بین‌دوزی در فاز ۲ و فقط برای ۵ آیتم بار-bearing وارد می‌شود (پیوند با مرجع استیونز، §۳).
- **قاعده خوانش خام:** هر برآورد/کالیبراسیونی که این زیرسیستم تغذیه می‌کند (درایه‌های $M_S$، $w_1..w_3$، ماسک‌ها) روی **نمره خام لیکرت/امتیاز** انجام می‌شود؛ کسینوسی فقط برای رتبه‌بندی خروجی به کار می‌رود (ب-۳).

---

## ۲. داده‌های مورد نیاز

### ۲.۱. جدول جامع دیتاست‌های زیرسیستم پروفایل

ستون «وضعیت» از `results/data/DATA_REPORT.md` (۲۰۲۶-۱۱-۰۸، 46/46 PASS). شناسه‌های DS-P1/C6/C7/E5 **جدید** این سندند و باید به سند ۰۳ افزوده شوند.

| شناسه | نام | پر می‌کند | حجم هدف (فاز ۱ → ۲) | وضعیت فعلی | ابزار/پروتکل |
|---|---|---|---|---|---|
| DS-C1 | تناظرهای بین‌حسی ادبیات | priors درایه‌های $M_S$ | ۱۹ ردیف موجود → ۱۰۰–۳۰۰ جفت (فاز ۲ مرور سیستماتیک) | gathered (۱۹ ردیف، ۱۲ PMID) | PubMed + مرور ۲۰۱۱ به بعد |
| DS-C2 | تست روان‌فیزیک پلتفرم | ورودی $x_{sens}$؛ کالیبراسیون $M_S$ | گرید ۲۰ محرک موجود؛ پاسخ: **n≥300** فاز ۱ → ۵۰۰–۲٬۰۰۰ کاربر × ۴۰–۸۰ محرک فاز ۲ | instrument آماده، پاسخ ۰ | وب-اپ 2AFC + نرخ‌دهی؛ ~۱۵ دقیقه |
| DS-C3 | بنک لیکرت ۲۱ آیتمی | درایه‌های ماتریس‌های کیفی (میانگین±SD = درایه، §۱۲.۳) | همان n≥300 (تودرتو با DS-C2) → ۳۰۰–۱٬۰۰۰ پاسخ‌دهنده × ۶۰–۱۵۰ آیتم | instrument آماده (۲۱ آیتم، شامل آیتم مرجع آبی↔خنکی)، پاسخ ۰ | همان نشست آنلاین + آیتم معکوس |
| DS-C4 | رجیستری $M_S$ و $L$ | خود $M_S$ (N×2) | ۹ ردیف seed علامت‌دار → ۲۴×۲ = ۴۸ درایه CI-دار پس از مطالعه | partial (مقادیر NULL) | ترکیب DS-C1 (prior) + DS-C2/C3 (کالیبراسیون) + GD |
| **DS-C6 (جدید)** | test-retest | پایایی بازآزمایی M_S | n≥60 از همان نمونه، بازآزمایی ۲ هفته بعد | — | همان ابزار، شناسه جفت‌شده |
| **DS-C7 (جدید)** | همگرایی 2AFC×لیکرت | روایی همگرا؛ تصمیم ادغام دو سنجه | ۶ محرک مشترک، همان n≥300 | — | طراحی متقاطع درون-فرد |
| DS-C5 | مفهوم↔ویژگی (آرامش/انرژی/تروما) | سهم مفاهیم روی $u$؛ سطرهای تروما | ۸ ردیف seed → ۱۰–۳۰ مفهوم × ۲۰–۶۰ ویژگی | seed (lesson_example، conf≤0.3) | نظرسنجی DS-C3 + تحلیل عاملی |
| DS-D1 | سبک زندگی | ورودی $M_B$ | ۳۰۰+ کاربر فاز ۱ → ۲–۱۰ هزار؛ ۴ snapshot فصلی | stub | پرسشنامه ثبت‌نام + FFQ کوتاه |
| DS-D3 | بردار h هورمونی | $E=f^TMh$ (فاز ۲/۳) | پایلوت ۳۰ → ۱۰۰–۳۰۰ داوطلب × ۱–۳ نمونه‌گیری | lit (۴ مقدار مرجع) | آزمایشگاه همکار؛ رضایت جداگانه |
| DS-D4 | تیپ بدنی B_type | $W_{phys}=f(T,B)$ | همه کاربران؛ زیرمجموعه ۵۰–۲۰۰ برای نرمال‌سازی | stub | پرسشنامه + دمای دست + ضربان |
| DS-E1 | پروفایل تروما Ψ | ماسک $M_\Psi$؛ پل $\Delta h$ | ۳۰۰–۱٬۰۰۰ پروفایل opt-in؛ واژه‌نامه ۱۰ نوعه موجود → ۱۰–۲۰ | vocab آماده، پروفایل ۰ | پرسشنامه opt-in با مشاور روانشناس |
| DS-E2 | وزن‌های ماسک | درایه‌های $M_\Psi$ | ۴ ردیف seed → ۱۰–۲۰ تروما × ۴۰–۶۰ ویژگی ≈ ۴۰۰–۱٬۲۰۰ درایه | seed (0.0/0.1/0.5/0.7، conf=0.3) | رتبه‌بندی غیرمستقیم تنفر از نمونه توصیف‌شده |
| DS-E3 | ترومای شرطی (جدول D) | $M_\Psi(T)$ / کرونکر / گیتینگ | ۳–۸ تروما × **≥۳ سطح دما (الزام ب-۲)** × ۱۰–۲۰ ویژیه | stub | آزمون درون‌پلتفرمی سناریوبندی‌شده |
| **DS-E5 (جدید)** | سنجش شیوع π₁/π₂ | ورودی `choose_conditional_model` (فرمول ب-۲) | ≥۱۵۰ کاربر دارای تروما، ≥۳ سطح دما | — | همان ابزار DS-E3 + طبقه‌بندی رتبه هر کاربر |
| DS-F1 | امتیاز کاربر×عطر | ماتریس R؛ CF/تکمیل ماتریس | ۱۰۰+ کاربر بتا روز اول → ۵–۵۰ هزار | stub | لاگ + ژورنال عطر |
| DS-F2 | رضایت واقعی (هدف Cost) | برچسب y برای همه کالیبراسیون‌ها | **≥۱۰٬۰۰۰ رویداد** برای $w_1..w_3$ | stub | بازخورد درون‌اپ بعد از هر پیشنهاد |
| DS-F4 | A/B | اعتبارسنجی علّی بلوک‌ها | هر آزمون ۲ سلول × ۵۰۰+ کاربر | stub | زیرساخت A/B |
| **DS-P1 (جدید)** | مخزن پروفایل کاربر | نسخه‌بندی $X_{user}$، C، u، reliability | هر کاربر فعال × تاریخچه نسخه‌ها | — | خروجی مستقیم گردش‌کار ۴ مرحله‌ای (§۱) |
| DS-I1 | مراجع هسته | validity همه درایه‌ها | ۱۵ موجود → ۲۰–۵۰ | gathered | ردیابی ref_id هر عدد |

### ۲.۲. پروتکل مطالعه ایرانی روان‌فیزیک (DA-3) — سند مرجع اجرا

پروتکل زیر تفصیل پیشنهادی §۶ DATA_REPORT است و **پیش‌نیاز مطلق** کالیبراسیون $M_S$ است:

1. **طرح:** مطالعه مقطعی آنلاین + زیرمجموعه حضوری؛ تک‌نشست ~۱۵ دقیقه‌ای شامل: (الف) باتری 2AFC روی ۲۰ محرک دوبعدی موجود (۸ فرکانس ۱۲۵–۱۶٬۰۰۰ Hz نرمال لگاریتمی + ۱۲ hue با S=70/L=50) با پاسخ «کدام‌یک از ۱۰ رایحه مرجع این صدا/رنگ را تداعی می‌کند + شدت تداعی ۰–۱۰»؛ (ب) بنک لیکرت ۲۱ آیتمی DS-C3 (جفت‌های رنگ/صدا/شکل/بساوایی↔رایحه)؛ (ج) بلوک DS-D1 + DS-D4؛ (د) demographic_bucket اجباری (سن/جنسیت/اقلیم/تحصیلات — قاعده عدالت پیوست ۳ سند ۰۳).
2. **حجم نمونه:** **n≥۳۰۰ فارسی‌زبان** (حداقل فاز ۱ سند ۰۳)؛ هدف طراحی ۵۰۰ (با ۳۰٪ ریزش پیش‌بینی‌شده، دعوت از ≥۷۰۰)؛ فاز ۲: ۱٬۰۰۰. نمونه‌گیری سهمیه‌ای بر حسب (جنسیت × گروه سنی × اقلیم کاپن) تا تعمیم‌پذیری زیرگروهی ممکن شود.
3. **پایلوت:** n=۳۰ برای پاکیابی صورت سؤالات فارسی، زمان‌سنجی، و آستانه‌ی درک محرک صوتی در محیط خانگی (هدفت: ≥۹۵٪ پخش صحیح).
4. **کنترل کیفیت درون-داده:** حذف RT<300ms (قاعده DS-C2 سند ۰۳)؛ ۲ چک توجه تعبیه‌شده؛ آیتم‌های معکوس (۲ آیتم از ۲۱ در بازنگری بنک باید معکوس‌صورت شوند)؛ حذف پاسخ‌دهی الگویی (واریانس صفر در بلوک).
5. **زیرمطالعات متصل:** DS-C6 test-retest (n≥60، فاصله ۱۴±۲ روز، همبستگی جفت‌نشست‌ها)؛ DS-C7 همگرایی (۶ محرک مشترک بین 2AFC و لیکرت، تحلیل درون-فردی).
6. **خروجی آماری هر آیتم/جفت:** mean ± SD + n + histogram (درایه ماتریس = میانگین نرمال‌شده به [0,1]؛ SD بالا = وزن کمتر در $M_S$ — قاعده DS-C3 سند ۰۳) + آلفای کرونباخ بلوک + ICC بازآزمایی + انحراف فرهنگی نسبت به DS-C1 غربی (خروجی INJ-11).
7. **پروتکل تروما (جدا):** DS-E1 فقط opt-in، لایه رضایت جداگانه، زبان محافظه‌کارانه بدون مواجهه با محرک بویایی واقعی در پرسش‌گری (پیوست ۳ سند ۰۳)؛ اجرای آن **پس از تصویب پروتکل اخلاق** (§۶.۵).

### ۲.۳. روایی و پایایی — دروازه‌های عددی پذیرش

| شاخص | فرمول/روش | آستانه پذیرش | نقض ⇒ اقدام |
|---|---|---|---|
| همسانی درونی | $\alpha = \frac{k}{k-1}\left(1-\frac{\sum_i \sigma_i^2}{\sigma_t^2}\right)$ به‌ازای هر بلوک حسی (رنگ/صدا/شکل) | $\alpha \ge 0.70$ هر بلوک؛ $\ge0.80$ مطلوب | حذف آیتم با ضریب همبستگی آیتم-کل تصحیح‌شده <0.3 و بازمحاسبه |
| پایایی بازآزمایی | ICC(2,1) / همبستایی پیرسون جفتی روی DS-C6 | $\text{ICC}\ge0.70$ | آیتم بازطراحی؛ SD فاصله دو مرحله به‌عنوان نویز اندازه‌گیری $M_S$ ثبت شود |
| روایی همگرا | همبستگی سنجه 2AFC و لیکرت همان تناظر (DS-C7) | $r\ge0.40$ | دو سنجه هم‌وزن به latent مشترک؛ وزن‌دهی بر اساس $1/SE^2$ |
| روایی محتوایی | پانل ۳ متخصص + نرخ CVR (Lawshe) | CVR حداقل برابر جدول Lawshe برای n=3 | بازنویسی آیتم |
| ساختار عاملی | EFA (محور اصلی، چرخش oblimin) روی ۲۱ آیتم | بلوک‌های عاملی = زیرفضاهای §۶ | تعریف بلوک‌های $V_{\text{cross-modal}}$ بر اساس عامل‌ها نه شهود |
| روایی ملاکی/بین‌فرهنگی | مقایسه mean ایرانی با DS-C1 غربی (INJ-11) | انحراف > 1SD ادبیات ⇒ پرچم `needs_local_data` | جایگزینی prior غربی با مقدار بومی |
| یکتایی $u$ | پایش $\mathrm{rank}\,Z=m$ روی طرح نهایی آیتم‌ها (INJ-9) | رتبه کامل روی ۲۴ ویژگی فعال | افزودن آیتم به ستون‌های ضعیف |

### ۲.۴. طراحی اعتبارسنجی متقاطع (Cross-Validation)

- **سطح ماتریسی ($M_S$):** ۵-fold CV سهمیه‌ای بر حسب demographic_bucket؛ برآورد درایه با رگرسیون وزن‌دار واریانس معکوس (WLS: وزن $=1/SD^2$)؛ bootstrap ۱۰٬۰۰۰ تکراری برای CI هر درایه؛ گزارش RMSE نگه‌داشته vs برآوردی.
- **سطح پیش‌بینی (رضایت):** تقسیم **زمانی** (نه تصادفی) ۸۰/۲۰ روی DS-F2 — قاعده DS-F1 سند ۰۳ برای جلوگیری از نشت؛ متریک: MAE رضایت پیش‌بینی‌شده vs واقعی با `WeightedEuclideanCost` (وزن ویژگی‌ها از DS-A2).
- **سطح تروما:** leave-one-trauma-type-out برای تعمیم $M_\Psi$ به انواع ترومای دیده‌نشده.
- **سطح علّی (DS-F4):** A/B بین‌سوژه با سلول‌های {control: baseline محبوبیت} و {treatment: زنجیره کامل} و سپس ablation بلوکی (با/بدون $M_\Psi$؛ با/بدون عملگر دما — دقیقاً طرح DS-F4 سند ۰۳)؛ هر سلول ≥۵۰۰ کاربر؛ معیارها: satisfaction_likert، CTR، repurchase، NDCG@10؛ آزمون t ویلچک + تصحیح Holm.
- **Baselineها (پاسخ ML-2):** (۱) محبوب‌ترین عطرهای کاتالوگ (popularity)؛ (۲) content-based ساده ($S=A\bar{V}$ با بردار میانگین جمعیت)؛ (۳) زنجیره بدون بلوک بین‌حسی (سنجش ارزش-added مرحله ۱ = آزمون ادعای Cold Start/ML-6).

---

## ۳. مقالات و مراجع علمی مورد نیاز

هسته DS-I1 موجود (۱۵ مرجع، ۱۲ PMID تأییدشده) است؛ جدول زیر موارد لازم برای زیرسیستم پروفایل را با **دلیل کاربرد دقیق** مشخص می‌کند (اولین ۷ مورد تجویز صریح همین سند است):

| # | مرجع | استفاده در این طرح |
|---|---|---|
| ۱ | **Spence, C. (2011).** Crossmodal correspondences: A tutorial review. *Atten. Percept. Psychophys.* 73, 971–995 | چارچوب کل ستون حسی؛ منبع priors دامنه/جهت همه تناظرهای DS-C1؛ مبنای طراحی آیتم‌های 2AFC |
| ۲ | **Crisinel, A.-S., & Spence, C. (2012).** A fruity note: Crossmodal associations between odors and musical notes. *Atten. Percept. Psychophys.* 74, 1542–1554 | ستون فرکانس $M_S$: نگاشت odor↔pitch (رایحه‌های تند/مرکباتی↔فرکانس بالا)؛ در DS-C1 موجود |
| ۳ | **Gilbert, A. N., Martin, R., & Kemp, S. E. (1996).** Cross-modal correspondence between vision and olfaction: The color of odors. | ستون رنگ $M_S$: جدول رنگ↔رایحه؛ مبنای آیتم‌های رنگی بنک ۲۱تایی (آبی↔خنکی، قرمز↔گرمی، ...) |
| ۴ | **Fialová, J., et al. (2016).** Consumption of garlic positively affects hedonic perception of axillary body odour. *Appetite* (PMID 26551789؛ 42 دونور/82 داور) | ستون $M_B$: پشتوانه اثر رژیم بر بوی پایه. **توجه:** ارجاع سند ۰۳ به «Living together, Chemical Senses» روی PubMed پیدا نشد (§۵ DATA_REPORT) — سند ۰۳ باید اصلاح شود |
| ۵ | **Stevens, S. S. (1957/1961).** On the psychophysical law / To honor Fechner and repeal his law | تابع توان $\psi=k\phi^n$: مبنای قاعده دوز-کیفیت (§۱.۵)؛ رژیم $n<1$ جایی که تقریب affine خطی می‌شکند (تحلیل نشست ۴) — توجیه ثابت‌نگه‌داشتن دوز مرجع در آیتم‌ها |
| ۶ | **Vermetten, E., & Bremner, J. D. (2003).** Olfaction as a traumatic reminder in PTSD (review and case report). *J. Trauma. Stress*؛ به‌علاوه **Herz, R. S., & Schooler, J. W. (2002).** A naturalistic study of autobiographical memories evoked by olfactory and visual cues | پشتوانه علمی ماسک $M_\Psi$ و ترومای شرطی RY-3: چرا بو محرک ترومای پایدار است و چرا ماسک باید زمینه-وابسته ($M_\Psi(T)$) شود؛ ورودی INJ-12 و DS-E5 |
| ۷ | **Buck, L., & Axel, R. (1991).** A novel multigene family may encode odorant receptors. *Cell* 66, 175–187 (نوبل ۲۰۰۴) | پشتوانه لایه مکانیستی $E=f^TMh$ و آینده مبنای ادراکی P؛ کدگذاری مولکول↔گیرنده برای فاز ۳ |
| ۸ | **Levitt, H. (1971).** Transformed up-down methods in psychoacoustics؛ **Watson, A. B., & Pelli, D. G. (1983).** QUEST: A Bayesian adaptive psychometric method | متدولوژی نردبان‌های تطبیقی برای فاز ۲ (کوتاه‌سازی باتری ۲۰ محرکی به ~۱۲ محرک تطبیقی per کاربر بدون افت دقت $M_S$) |
| ۹ | **Green, D. M., & Swets, J. A. (1966).** Signal Detection Theory and Psychophysics؛ **Macmillan, N. A., & Creelman, C. D. (2005).** Detection Theory: A User's Guide | طراحی/تحلیل 2AFC: آستانه بدون سوگیری پاسخ؛ محاسبه bias از الگوی انتخاب‌های DS-C2 |
| ۱۰ | **Osgood, C. E., Suci, G. J., & Tannenbaum, P. H. (1957).** The Measurement of Meaning | تفاضل معنایی DS-E4/DS-C3: جفت‌صفات دوقطبی برای مفاهیم روانی (آرام↔برانگیخته) |
| ۱۱ | **Likert, R. (1932).** A technique for the measurement of attitudes | مبنای مقیاس ۰–۱۰ بنک ۲۱ آیتمی و قاعده تبدیل به [0,1] (تقسیم بر ۱۰ — `likert_mean` موجود) |
| ۱۲ | **Cronbach, L. J. (1951).** Coefficient alpha and the internal structure of tests | فرمول دروازه پایایی §۲.۳ |
| ۱۳ | **Nunnally, J. C., & Bernstein, I. H. (1994).** Psychometric Theory | آستانه‌های استاندارد (α≥0.7، ICC≥0.7) و روش‌های روایی |
| ۱۴ | **Bremner, A. J., et al. (2013).** «Bouba» and «Kiki» in Namibia? ... *Psychol. Sci.* | شاهد منتشرشده تفاوت بین‌فرهنگی تناظرها — توجیه ضرورت مطالعه بومی و طراحی آزمون انتقال INJ-11 |
| ۱۵ | **Hanson-Vaux, G., Ventre-Dominey, J., & Bensafi, M. (2013).** Smells like shapes: ... (به‌علاوه Velasco و Seo در DS-C1) | ستون شکل فاز ۲ و آیتم‌های شکل↔رایحه بنک |
| ۱۶ | **Yehuda, R. (2002).** Post-traumatic stress disorder. *NEJM* 346, 108–114 (+ ادبیات محور HPA) | ضرایب $\Delta h = T\Psi$ (DS-D6، فاز ۳): تروما↔کورتیزول پایه با CI |
| ۱۷ | **Ricci, F., Rokach, L., & Shapira, B. (2015).** Recommender Systems Handbook | متریک‌های ارزیابی (Precision@K/NDCG)، طرح A/B و baselineها (پاسخ ML-2) |
| ۱۸ | **Strang (2019) / Axler — فصل ۵** (در DS-I1 موجود) | WLS/رگرسیون برای برازش $M_S$؛ چارچوب مجموع مستقیم پروفایل |
| ۱۹ | **Hsieh, F. Y., et al. (1998).** A simple method of sample size estimation for logistic regression (یا معادل) | محاسبه توان زیرگروهی (کافی بودن n=300 برای تحلیل سهمیه‌ای سن×جنسیت×اقلیم) |

---

## ۴. مسائل تحقیقاتی برای Sophia — تزریق‌های آماده (INJ-9..INJ-14)

قالب: ادامه شماره‌گذاری `DIRECT_INJECTIONS.md` (INJ-7/INJ-8 مصرف شده‌اند). متن هر مسئله انگلیسی ≤۱۲۰۰ کاراکتر است و عیناً قابل‌تزریق؛ «تعریف پیشرفت» مبنای پذیرش خروجی است.

---

### INJ-9 — USER-NEED IDENTIFIABILITY FROM QUESTIONNAIRE (مسئله ۲-الف)

**متن تزریقی:**

> USER-NEED IDENTIFIABILITY. The engine scores perfumes via S = A u, u in [0,1]^m (m=24 active features), where u is assembled from questionnaire stages: sensory v = M_S[f,c]^T, metabolic v' = M_B x_bio, concept shifts from the DS-C5 table. Analogue of the P-basis result (session 4: Q unique iff rank Z = G; balanced minimum n >= sigma^2 G / eta^2): let Z be the items-x-features design matrix mapping subject responses to u. Derive: (a) u unique iff rank Z = m; per-feature variance Cov(u_hat) = sigma^2 (Z^T Z)^{-1}; (b) balanced-design minimum items n >= sigma^2 m / eta^2 at resolution eta per feature; (c) with correlated items (spectrum S = Z^T Z / n) give the two-sided Lowner bounds sigma_min^2 (Z^T Z)^{-1} <= Cov <= sigma_max^2 (Z^T Z)^{-1}, mirroring session-4 (e); (d) under cosine readout only the projection of u onto row(Z) is identifiable — characterize the ambiguity subspace and its dimension for the current 21-item bank + 20-stimulus grid; (e) minimum item subset achieving rank Z = 24 given the DS-C3/DS-C2 coverage map. Output: sample-size table for eta = 0.05/0.10, sigma = 1.5/2.0 (Likert SD), and a minimal-bank design.

**تعریف پیشرفت:** (۱) قضیه یکتایی + کران واریانس صورت‌بندی‌شده با_symbols سازگار با نشست ۴؛ (۲) جدول عددی حداقل آیتم برای η∈{0.05,0.1}×σ∈{1.5,2}؛ (۳) بُعد ناحیه ابهام بنک فعلی (۲۱ آیتم + ۲۰ محرک) روی ۲۴ ویژگی؛ (۴) پیشنهاد بانک حداقلی رتبه‌کامل. پذیرش وقتی جدول‌ها با شبیه‌سازی مونت‌کارلو (۱۰۰۰ ساختگی) بازتولید شوند.

---

### INJ-10 — ADDITIVITY TEST DESIGN FOR IRANIAN CROSSMODAL DATA (مسئله ۲-ب)

**متن تزریقی:**

> ADDITIVITY TEST DESIGN. Session 4 gives the within-subject 2x2 interactive-contrast variance 4*sigma^2*(1-rho)/r per accord, and per-stimulus power r >= 4*sigma^2*(1-rho)*(z_{1-alpha/2}+z_{1-beta})^2 / delta^2. Design the Iranian additivity study for the crossmodal correspondences feeding M_S: subjects rate 21 Likert items (0-10) and a 20-stimulus 2AFC battery (DS-C2/C3). Assume sigma = 1.5-2.0 scale points, within-subject correlation rho = 0.3-0.6, target interaction effect delta = 0.5-1.0 points, alpha = 0.05 Holm-corrected over 21 items, power 0.80. Deliver: (a) numeric r tables (respondents x repetitions) per stimulus across the (sigma, rho, delta) grid; (b) verdict whether n = 300 single-session respondents suffices, and which items need repeated measures; (c) the chi-square residual test for the projective (cosine-visible, H_proj) hypothesis — how many observations give the chi^2 statistic its asymptotic validity at df = #free interaction cells; (d) which items are load-bearing for the two M_S columns (frequency, color) vs droppable; (e) how dose-quality items (single reference dose, Stevens n<1 regime) should be isolated so additivity conclusions are not confounded.

**تعریف پیشرفت:** جدول r عددی؛ حکم n=300 (کافی/ناکافی به تفکیک آیتم)؛ حداقل n برای اعتبار مجانبی χ²؛ فهرست آیتم‌های بار-bearing ستون‌های $M_S$. پذیرش وقتی یک طرح کامل ( چه آیتمی، چند تکرار، چند نفر) قابل ثبت به‌عنوان پروتکل §۲.۲ باشد.

---

### INJ-11 — WEST-TO-IRAN TRANSFER OF CROSSMODAL PRIORS (مسئله ۲-ج)

**متن تزریقی:**

> WEST-TO-IRAN GENERALIZABILITY. DS-C1 stores Western effect sizes/directions (Spence 2011 lineage: Crisinel & Spence odor-pitch, Gilbert color-of-smells, Velasco/Seo). The Iranian study (n>=300) yields local mean/SD per correspondence. Formalize the transfer decision for the 9 seeded M_S rows (ds_c4 registry, magnitudes PENDING_CALIBRATION): (a) per correspondence, test Iranian mean vs literature value (two-sided if literature SE available; else equivalence TOST at +-0.5 points to certify "usable as prior"); (b) hierarchical Bayes shrinkage: posterior entry = (tau^2*local + SE_local^2*lit)/(tau^2 + SE_local^2), between-population variance tau^2 — give the posterior weight on the Western prior as a function of n_local and an empirical-Bayes estimate of tau^2 from the 21 items; (c) per-entry decision rule: ship literature-only / need local data / local-only, with a cultural-deviation score per modality (color, pitch, shape) gating doc03 appendix-3 fairness; (d) calibrate how large tau^2 can plausibly be using Bremner et al. 2013 (bouba/kiki in Namibia). Deliver: per-entry calibration checklist + shrinkage formula wired to the DS-C4 registry schema.

**تعریف پیشرفت:** فرمول انقباض بیزی + برآورد تجربی τ²؛ قاعده تصمیم سه‌حالته هر درایه؛ چک‌لیست ۹ ردیف seed. پذیرش وقتی برای داده شبیه‌سازی‌شده (τ² معلوم) خطای پسین < خطای prior و < خطای local-only باشد.

---

### INJ-12 — TRAUMA PREVALENCE MEASUREMENT FOR THE THREE-CLASS MASK DECISION (مسئله ۲-د)

**متن تزریقی:**

> TRAUMA PREVALENCE AND MASK-CLASS BREAK-EVEN. Revision Be-2 / RY-3: with m temperature levels, q trauma inputs, per-user misfit cost L and selector cost sigma_s, Kronecker-for-all beats static-for-all iff pi_1 > (m-1)/L, and full beats Kronecker iff pi_2 > (m-1)(q-1)/L (implemented: conditional.choose_conditional_model). Design the prevalence measurement: (a) an opt-in in-platform instrument (scenario-binned aversion ratings over >= 3 temperature levels — m=2 cannot distinguish gating/Kronecker) yielding per-user conditional mask tables D; (b) an estimator of pi_1 (rank-1 users) and pi_2 (full-interaction users) from noisy D, including misclassification of the per-user rank test (singular values of D vs noise floor from repeats); (c) plausible ranges of L in DS-F2 satisfaction Likert units that flip the decision at m=3, q=10 — full sensitivity table; (d) minimum subsample per trauma type for CI half-width on pi <= 0.10; (e) how opt-in selection bias bounds the validity of pi. Deliver: instrument protocol, estimator with CI, and a decision-memo template feeding choose_conditional_model directly.

**تعریف پیشرفت:** آزمون رتبه per-user با کف نویز از تکرارها؛ برآوردگر π با CI؛ جدول حساسیت L برای m=3,q=10؛ حداقل نمونه هر تروما؛ تحلیل سوگیری opt-in. پذیرش وقتی یک مِمو تصمیم نمونه با داده شبیه‌سازی‌شده، خروجی `choose_conditional_model` را بازتولید کند.

---

### INJ-13 — CALIBRATION OF SUBSYSTEM WEIGHTS w1/w2/w3 FROM SATISFACTION (مسئله ۲-هـ)

**متن تزریقی:**

> COMBINATION-WEIGHT CALIBRATION. y_final = w1*y_C + w2*y_B + w3*y_P (integration.vector_summation; w_i >= 0, preferably simplex-normalized; doc03 targets >= 10k DS-F2 events). Design identification from satisfaction feedback: (a) generative model satisfied_i ~ g(w1 S_C,i + w2 S_B,i + w3 S_P,i) + noise, per-event subsystem scores observable (interpretability requirement); (b) identifiability: exact condition on the event design under which (w, offsets) are unique — reduce to a rank condition on the stacked exposure matrix and state the minimum events of each "exposure type"; (c) estimator comparison: constrained gradient descent (calibration.GradientDescentCalibrator on raw scores, never cosine — Be-3) vs closed-form NNLS vs Bayesian with Dirichlet prior; sample size for CI half-width 0.05 per w at Likert noise sigma=2; (d) cold start: early events have S_B = S_P = 0, so hierarchical w: population w0 -> user-level shrinkage; derive the shrinkage factor; (e) causal guard: DS-F4 A/B (2 cells x 500+ users, per-block ablation) validating fitted w against real contribution. Deliver: spec of the DS-F3 registry rows (w1, w2, w3).

**تعریف پیشرفت:** شرط رتبه یکتایی + حداقل رویداد هر نوع مواجهه؛ مقایسه سه برآوردگر با داده شبیه‌سازی؛ فرمول انقباض w0→w_user؛ حداقل رویداد برای CI 0.05؛ مشخصات کامل ردیف‌های DS-F3. پذیرش وقتی برآورد‌کننده GD ضرایب w ساختگی را در نویز واقع‌گرایانه بازیابی کند.

---

### INJ-14 — INSTRUMENT RELIABILITY GATES FOR THE PERSIAN BANK (تکمیلی §۲.۳)

**متن تزریقی:**

> INSTRUMENT RELIABILITY GATES. The Persian instrument (DS-C2: 20 stimuli 2AFC; DS-C3: 21 Likert items) must pass psychometric gates before its means enter M_S / the concept matrices. Formalize: (a) Cronbach alpha = (k/(k-1))*(1 - sum sigma_i^2 / sigma_t^2) per modality block (color / pitch / shape / touch) — expected alpha for k=21 heterogeneous items vs k~5 sub-scales; does the 0.7 gate apply to the whole bank or per block? (b) test-retest on the >=60-subject 2-week subsample: ICC(2,1) target >= 0.7; derive how retest noise propagates into the SD of an M_S entry (entry = mean +/- SD) and hence into its WLS weight 1/SD^2; (c) item diagnostics: corrected item-total cutoff, reverse-item consistency, RT<300ms exclusion — joint false-exclusion rate at n=300; (d) convergent validity of the 6 shared stimuli measured by both 2AFC and Likert: what correlation certifies one latent, and how to combine estimates with inverse-variance weights; (e) EFA/CFA: do empirical factors reproduce the three direct-sum subspaces (section 6), or should blocks be re-cut? Deliver: a pass/fail gate table the pipeline enforces automatically per wave.

**تعریف پیشرفت:** جدول دروازه pass/fail قابل‌اتوماسیون؛ انتشار نویز بازآزمایی به SD درایه‌ها؛ قاعده ادغام 2AFC/لیکرت؛ حکم بازتنظیم بلوک‌ها بر اساس EFA. پذیرش وقتی جدول با یک موج داده شبیه‌سازی‌شده (آلفا/ICC معلوم) دقیق عمل کند.

---

## ۵. طرح ML کالیبراسیون پروفایل

### ۵.۱. چه چیزی با کدام ماژول کالیبره می‌شود

| پارامتر آزاد | داده برآورد | روش/ماژول موجود | نکات |
|---|---|---|---|
| درایه‌های $M_S$ (۴۸ عدد برای ۲۴×۲) | DS-C1 (prior) + DS-C2/C3 (کالیبراسیون WLS) | **برازش مرحله ۱:** WLS حل‌شده بسته per ستون (رگرسیون خطی — چون $v=M_Sx$ خطی است). **مرحله ۲:** پالایش با `calibration.GradientDescentCalibrator` روی هدف رضایت. خروجی به رجیستری DS-C4 با derivation=`own_survey_calibrated` و CI | اگر INJ-10 خطی بودن ستونی را رد کرد ⇒ همان مسیر `CrossModalMap.kernelized` (RBF/هیلبرت) برای آن ستون |
| درایه‌های $M_B$ | DS-D1 (فاز ۲) + DS-D2 پایلوت | همان الگوی $M_S$؛ prior از Fialová 2016 | فاز ۲ |
| وزن‌های ماسک $M_\Psi$ | DS-E2 نظرسنجی + DS-F2 | مقدار اولیه از نظرسنجی؛ پالایش GD روی رضایت کاربران دارای تروما (تکلیف نشست‌های بعد) | مقادیر 0.0 فقط با شاهد قوی (قاعده DS-E2) |
| $\alpha, \beta$ (تزویج $T_e/T_b$) | DS-G3 + DS-F1/F2 | **آماده:** `OperatorChain.calibrate` (GD واقعی روی زنجیره با نمونه‌های realized_S) | seed فعلی α=β=0.5 فقط نقطه شروع |
| $w_1, w_2, w_3$ | DS-F2 (≥۱۰k رویداد) | `integration.vector_summation` + `GradientDescentCalibrator` با قید $w\ge0$ و نرمال simplex؛ مشخصات INJ-13 | افزودن theta‌ی w به `calibrate` (فقط شرح در §۷) |
| انتخاب مدل ماسک شرطی | DS-E5 (π₁/π₂) | `conditional.choose_conditional_model` — تصمیمی نه بهینه‌سازی؛ ورودی‌اش از INJ-12 | m≥3 الزامی |
| شیب‌های تبخیر k | DS-B2 + DS-F1 | GD روی **امتیاز خام** (ب-۳)؛ پیش‌نیاز: آزمون $D_2$ (ب-۴) | هرگز روی کسینوسی |
| رتبه k تصفیه طیفی | DS-A3 + DS-F2 | `SpectralEngine.optimal_k` موجود؛ اعتبارسنجی با CV زمانی | تفسیرپذیری مقدم بر دقت (ADR #9) |

همه برآوردها در رجیستری DS-F3 (اسکیمای `ds_f3_parameter_registry_seed.csv` آماده) با optimizer/dataset_refs/objective_value/version ثبت می‌شوند؛ **محرمانگی IP:** مقادیر نهایی فقط Black-Box به تیم کد (پیوست ۳ سند ۰۳ + ADR #8).

### ۵.۲. چرخه بازخورد رضایت (حلقه §۱۴ گام ۱۳ / بخش دوم §۱۰ و §۱۷)

```
پیشنهاد (رتبه‌بندی S) → پوشش کاربر → بازخورد DS-F2 {عالی/خوب/بی‌تفاوت/بد + لیکرت 0-10 + علت}
  → Cost = WeightedEuclideanCost(S_served, S_realized)  (cost.py موجود)
  → تفکیک خطا به بلوک‌ها (پرسش پیگیرانه: کدام ویژگی خوب/بد بود — DS-F2 سند ۰۳)
  → بازکالیبراسیون دوره‌ای (ماهانه): M_S، M_Ψ، w1..w3، α/β
  → انتشار نسخه جدید رجیستری + rollback در صورت افت متریک
```

قواعد حلقه: (۱) وزن بازخرید > بازخورد صریح > کلیک (قاعده DS-F1)؛ (۲) تفکیک train/valid **زمانی**؛ (۳) هر بازکالیبراسیون A/B سایه (shadow) می‌گیرد پیش از انتشار؛ (۴) متریک‌های پایش: MAE رضایت، NDCG@10، نرخ بازخرید، سهم بلوک‌ها در تفسیر (خروجی `interpret.explain_score` موجود).

### ۵.۳. A/B و Baseline

مطابق §۲.۴-سطح علّی: سه baseline (popularity / content-based ساده / زنجیره بدون بلوک حسی) و دو موج آزمون: موج ۱ (پس از M5، §۶): زنجیره کامل vs popularity؛ موج ۲ (پس از M7): ablation بلوکی. هر سلول ≥۵۰۰ کاربر؛ نتایج منفی هم آرشیو (قاعده DS-F4). معیار موفقیت محصولی برای فاز ۲: ارتقای معنادار satisfaction_likert (p<0.05، d≥0.2) نسبت به baseline-1 و برتری زنجیره کامل بر «بدون بلوک حسی» — آزمون مستقیم ادعای Cold Start.

---

## ۶. فازبندی، مایلستون‌ها، ریسک‌ها و اخلاق

### ۶.۱. فازها و مایلستون‌ها (افق ۲۸ هفته)

| فاز | بازه | محتوا | مایلستون قابل‌سنجش |
|---|---|---|---|
| **P-۰ آماده‌سازی** | هفته ۰–۴ | نهایی‌سازی ابزار فارسی (DS-C2/C3 + آیتم معکوس + چک توجه)؛ پروتکل اخلاق؛ بازطراحی بنک بر اساس INJ-9 | **M1:** پروتکل مصوب + ابزار فریز‌شده (نسخه v1.0) |
| **P-۰ب پایلوت** | هفته ۴–۷ | n=۳۰؛ پاکیابی، زمان، آلفای اولیه | **M2:** α بلوکی ≥0.6 در پایلوت (آستانه ۰.۷ برای موج اصلی) |
| **P-۱ مطالعه اصلی** | هفته ۷–۱۲ | موج n≥۳۰۰ + DS-C6 (n≥60) + DS-C7؛ دروازه‌های §۲.۳ | **M3:** n=300 کامل با دروازه‌های سبز |
| **P-۱ب برازش M_S** | هفته ۱۲–۱۴ | WLS + CI؛ انقباض بیزی INJ-11؛ گزارش انحراف فرهنگی؛ تست خطی بودن ستونی (INJ-10) | **M4:** M_S_v1 در رجیستری DS-C4 با CI و derivation |
| **P-۲ پروفایل در محصول** | هفته ۱۴–۲۴ | گردش‌کار ۴ مرحله‌ای در اپ؛ DS-P1؛ DS-D1/D4 ثبت‌نام؛ DS-E1 opt-in؛ لاگ DS-F1/F2 از روز بتا؛ ابزار DS-E5 (m=3 سطح دما) | **M5:** بتا زنده با پروفایل + جمع‌آوری بازخورد |
| **P-۲ب کالیبراسیون w** | هفته ۲۰–۲۶ | پس از ≥۱۰k رویداد DS-F2: برازش w1..w3 (INJ-13) و α/β؛ موج A/B اول | **M6:** ۱۰k رویداد؛ **M7:** w برازش‌شده + A/B معنادار |
| **P-۲ج تصمیم تروما** | هفته ۲۲–۲۸ | DS-E5؛ برآورد π؛ مِموی `choose_conditional_model` (INJ-12) | **M8:** مِموی تصمیم ماسک (static/Kronecker/full) با حساسیت L |
| **P-۳ (بعد از سرمایه)** | سه‌ماهه دوم به بعد | DS-D2/D3 پایلوت هورمونی؛ ضرایب DS-D6 از ادبیات؛ ماسک شرطی منتخب؛ ستون شکل $M_S$؛ نردبان تطبیقی | طبق نقشه فاز ۳ سند ۰۳ |

وابستگی‌ها: M4 ← INJ-9/10/11؛ M7 ← INJ-13؛ M8 ← INJ-12. INJ-14 در M3 گره خورده است.

### ۶.۲. ریسک‌ها و اقدامات

| ریسک | احتمال/اثر | اقدام |
|---|---|---|
| ریزش نمونه / نرسیدن n=300 | متوسط/بالا | دعوت ≥۷۰۰؛ زمان نشست ≤۱۵ دقیقه؛ پاداش اخلاق‌مند؛ پایش هفتگی |
| انحراف فرهنگی بزرگ ⇒ priors غربی بی‌اعتبار | متوسط/متوسط | انقباض بیزی INJ-11؛ پرچم per-entry؛ عرضه فقط با مقدار بومی |
| α پایه بلوکی < ۰.7 | متوسط/بالا | بازطراحی آیتم در پایلوت (M2) — ارزان‌ترین نقطه اصلاح |
| نرسیدن به ۱۰k رویداد رضایت | متوسط/متوسط | w جمعیت اولیه با prior Dirichlet؛ به‌روزرسانی آنلاین تدریجی (پاسخ ML-6 سند ۰۲: شروع سرد با ضرایب ادبیات‌محور) |
| بازتروماتیزه‌سازی در DS-E1/E5 | کم/بسیاربالا | فقط opt-in؛ بدون محرک بویایی واقعی؛ حق انصراف لحظه‌ای؛ مسیر ارجاع به مشاور (§۶.۳) |
| خطی نبودن ستون‌های $M_S$ | متوسط/متوسط | مسیر kernelized مصوب §۵.۲ سند معماری (کد موجود) |
| نقض حریم خصوصی داده حساس | کم/بحرانی | لایه‌بندی §۶.۳؛ رمزنگاری؛ جداسازی هویت |
| افشای وزن‌های IP | کم/بالا | رجیستری DS-F3 محرمانه؛ Black-Box (ADR #8) |

### ۶.۳. اخلاق و داده حساس (پاسخ عملیاتی DA-10)

1. **لایه‌بندی رضایت آگاهانه:** لایه ۱ = روان‌فیزیک پایه (بدون داده حساس)؛ لایه ۲ = تروما (opt-in جداگانه با زبان محافظه‌کارانه و حق انصراف لحظه‌ای)؛ لایه ۳ = زیستی/هورمونی DS-D3 (فاز ۲/۳، رضایت کتبی جداگانه، حق حذف نمونه). هیچ لایه‌ای پیش‌نیاز خدمت اصلی نیست.
2. **حداقل‌سازی و شبه‌ناشناس‌سازی:** hash شناسه‌ها؛ جداسازی هویت از داده تروما/هورمون؛ retention محدود (پیشنهاد: خام تروما ۲۴ ماه، تجمیع‌ها نامحدود)؛ حق حذف و خروج داده (قابل‌ماشین).
3. **عدم مواجهه مجدد:** محرک‌های مرتبط با ترومای ثبت‌شده هرگز در آزمون‌های بعدی همان کاربر نمایش داده نمی‌شوند (قاعده DS-E1 سند ۰۳) — این قید به‌صورت فیلتر سشن در گردش‌کار پیاده می‌شود.
4. **داده کودکان:** ثبت‌نام +۱۸؛ آیتم‌های بنک برای بزرگسال نرمال‌سازی شده‌اند.
5. **پروتکل اخلاق دانشگاهی** پیش از هر جمع‌آوری تروما (M1 گره خورده)؛ مشورت حقوقی برای قانون تجارت الکترونیک ایران و GDPR در صورت بین‌المللی شدن (HQ-1).
6. **شفافیت با کاربر:** اعلام صریح اینکه کدام داده (حتی هورمون/تروما) در امتیاز مؤثر بوده — هم الزام اخلاقی هم ابزار تفسیرپذیری (ADR #9).

---

## ۷. چک‌لیست آماده‌سازی پیاده‌سازی (فقط شرح — بدون کد)

تغییرات لازم پس از تصویب این سند (به‌روزرسانی `docs/IMPLEMENTATION_MAP.md` نیز لازم می‌شود):

**`psychometrics.py` (گسترش):**
- افزودن `cronbach_alpha(scores_matrix)` (فرمول §۲.۳) و `test_retest_icc(x1, x2)` (ICC(2,1)).
- افزودن `item_total_correlation` و پشتیبانی آیتم معکوس (score = hi+lo − score) پیش از تجمیع.
- افزودن `fit_ms_wls(Z, Y, weights=1/SD²)`: برازش وزن‌دار واریانس-معکوس ستون‌های $M_S$ از داده پاسخ DS-C2/C3 (خروجی: وزن + CI + derivation).
- بارگذاری QUALITATIVE_MAPPING از `ds_c5_concept_feature.csv` به‌جای جدول هاردکد (حذف مقدار lesson_example از کد؛ single source of truth = داده).

**ماژول جدید `profile.py` (پیشنهاد نام):**
- `UserProfile` (dataclass): سه بلوک §۱.۲ + نسخه + تاریخچه + پرچم‌های reliability؛ متد `need_vector()` که $u = M_S x_{sens} + M_B x_{bio} + \text{concept-shift}$ را می‌سازد (فراخوانی `SensoryEmbedding`/`MetabolicEmbedding` موجود).
- `build_augmented(profile)` → `feature_concatenation` موجود؛ اعتبارسنجی بازه [0,1] همه فیلدها پیش از خروجی.
- نگارش/خواندن DS-P1 (CSV/JSON سطر-بر-کاربر) + `ContextVector.normalized` موجود برای C.
- فیلتر سشن «عدم مواجهه مجدد» (§۶.۳-۳): حذف محرک‌های مرتبط با تروماهای ثبت‌شده کاربر از باتری‌های بعدی.

**`pipeline.py` (گسترش):**
- گسترش `OperatorChain.calibrate` تا theta شامل زیرمجموعه‌های دلخواه (`ParameterBundle`: {α,β}، {w1,w2,w3}، {ماسک‌ها}) باشد — با قید w≥0 (clamp/بازسازی simplex).
- ثبت رویداد گام ۱۳ در خروجی (پارامترهای نسخه فعال از DS-F3) برای traceability.
- حفظ گاردهای موجود: یک‌مسیری دما (ب-۱) و مونوتونی $1+s(B-1)>0$.

**`conditional.py` (گسترش):**
- برآوردگر π از جداول D جمع‌آوری‌شده (آزمون رتبه per-user با کف نویز تکرارها — خروجی INJ-12) با CI؛ ورودی مستقیم `choose_conditional_model` موجود.

**`data_io.py` + `validate.py` (گسترش):**
- بارگذار پاسخ‌های DS-C2/C3/C6/C7 و مخزن DS-P1؛ قواعد جدید اعتبارسنج: R5 (دروازه‌های §۲.۳: α/ICC/RT/معکوس) و R6 (CI درایه‌های DS-C4 غیرخالی پس از M4).

**تست‌های جدید (پیرو الگوی موجود):**
- `test_profile.py`: سفر ۴ مرحله‌ای کاربر سرتاسری (بدون سوال مستقیم) روی کاتالوگ واقعی DS-A3؛ یکتایی $u$ با بانک حداقلی INJ-9؛ فیلتر عدم‌مواجهه؛ حالت B (فرمولاسیون) شامل حذف وزن نت ممنوعه از هدف.
- `test_psychometrics.py`: بازتولید α/ICC روی داده ساختگی با مقادیر نظری معلوم؛ آیتم معکوس.
- `test_calibration`: بازیابی w ساختگی با GD قیددار روی داده شبیه‌سازی‌شده DS-F2؛ رد حالت کسینوسی (ب-۳).

**هماهنگی اسناد:** اصلاح ارجاع Fialová در سند ۰۳ (Appetite 2016، PMID 26551789 — §۵ DATA_REPORT)؛ افزودن شناسه‌های DS-P1/C6/C7/E5 به سند ۰۳؛ ثبت INJ-9..14 در `results/sophia/DIRECT_INJECTIONS.md`.

---

*پایان سند ۰۴. این سند تنها برنامه است؛ هر تغییر کد پس از تصویب مایلستون‌های §۶.۱ و مطابق چک‌لیست §۷ اجرا می‌شود. هر ماتریس/عملگر جدید (مثل مخزن پروفایل) ⇒ یک بخش دیتاست جدید در سند ۰۳ (قاعده پایانی سند ۰۳).*

---

## پیوست — وضعیت تعاریف و زیرساخت (۲۰۲۶-۱۱-۱۰)

### ماتریس‌های تعریفِ موجود (همه seed، وضعیت PENDING)
| ماتریس | فایل | محتوا |
|---|---|---|
| نگاشت پاسخ→عدد | `data/ds_c6_response_scales.csv` | ۶ سوال × گزینه‌ها → مقدار عددی + ماتریس مصرف‌کننده |
| M_S روی اکوردها | `data/ds_c4_ms_matrix_aliased.csv` | warmth→amber, coolness→fresh (sign از رجیستری اصلی) |
| چک‌باکس تروما→ماسک | `data/ds_e5_checkbox_binding.csv` | ۱۰ تروما × binding (۷ شکاف seed پرچم‌شده) |
| M_B seed | `data/ds_d7_mb_seed.csv` | رژیم/فعالیت→اکورد (جهت از Fialová 2016) |
| هرم پوشیدن | `data/ds_b7_weartime_anchors.csv` | top/heart/base = 2/6/12 ساعت |
| شیفت مفهومی | `data/ds_c5_concept_feature.csv` | calm/energy → ۳ اورد (جدول §12.4 سند ۰۱) |
| پریور بین‌حسی | `data/ds_c4_ms_matrix_registry.csv` | warmth/coolness × pitch/hue (جهت) |

### زیرساخت کد موجود
- `profile.py`: UserProfile + build_need_vector + apply_reliability_gates
- `psychometrics.py`: likert_mean + semantic_differential + qualitative_matrix + cronbach_alpha + test_retest_icc
- `data_io.load_trauma_mask` / `load_crossmodal_seeds` / `load_bio_references` / `load_weather`
- `wear_time.DurationAwareEvaporation` (پنجره‌ی خروج N ساعته)
- تست زنده با کاربر واقعی انجام شد (شیراز ۲۰۲۶-۱۱-۱۰، هر دو خروجی A+B)

### شکاف‌های سیم‌کشی (مستند در 06_REMAINING_WORK §5 PD-2)
۱. ds_c6 توسط کد خوانده نمی‌شود ۲. alias wired نیست ۳. diet/activity مرده ۴. انتخاب تروما per-user وصل نیست ۵. bio_defaults ثابت جادویی
همگی در `docs/06_REMAINING_WORK.md` با معیار پذیرش مستند شده‌اند.
