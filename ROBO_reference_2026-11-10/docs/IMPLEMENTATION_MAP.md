# Implementation Map — 01_ARCHITECTURE.md → code

| سند معماری (بخش) | ماژول | کلاس/تابع | تست‌ها |
|---|---|---|---|
| §1 فضای ویژگی R^N، قاعده [0,1] | `src/scent_matrix/spaces.py` | `FeatureSpace`, `minmax_normalize` | `test_spaces.py` |
| §2 ماتریس A + قید تزریقی (§2.4) | `src/scent_matrix/feature_matrix.py` | `FeatureMatrix.check_injectivity` | `test_feature_matrix.py` |
| §3.2 S = A V^T | `src/scent_matrix/scoring.py` | `score`, `rank` | `test_scoring_projection.py` |
| §3.3 شباهت کسینوسی (جهت > شدت) | `src/scent_matrix/scoring.py` | `cosine_similarity`, `euclidean_distance` | `test_scoring_projection.py` |
| §3.4 تصویر عمودی P = A(AᵀA)⁻¹Aᵀ | `src/scent_matrix/projection.py` | `orthogonal_projection_matrix`, `nearest_achievable` (+ sympy paper-check) | `test_scoring_projection.py` |
| §4.1–4.2 SVD و Eigen-perfumes | `src/scent_matrix/spectral.py` | `SpectralEngine` | `test_spectral.py` |
| §4.3 تقریب رتبه-k / PCA / حذف نویز | `src/scent_matrix/spectral.py` | `rank_k`, `optimal_k`, `denoise` | `test_spectral.py` |
| §4.4 اجتناب از برخورد عطرها | `src/scent_matrix/spectral.py` | `detect_collisions` (+ هشدار پایپ‌لاین) | `test_spectral.py`, `test_pipeline.py` |
| §4.5 تکمیل ماتریس (Netflix) | `src/scent_matrix/spectral.py` | `matrix_completion` | `test_spectral.py` |
| §5.1 نگاشت بین‌حسی y = Lx | `src/scent_matrix/cross_modal.py` | `CrossModalMap` | `test_cross_modal.py` |
| §5.2 نقد خطی بودن / Kernel Trick (RY-1) | `src/scent_matrix/cross_modal.py` | `CrossModalMap.kernelized`, `kernel_cross_modal_map` | `test_cross_modal.py` |
| §5.3 M_S (N×2) تعبیه حسی | `src/scent_matrix/cross_modal.py` | `SensoryEmbedding` | `test_cross_modal.py` |
| §5.4 M_B + احتمال پیشین W | `src/scent_matrix/cross_modal.py` | `MetabolicEmbedding`, `PriorWeight` | `test_cross_modal.py` |
| §5.5 پوشا/غیرتزریقی، هسته = ناحیه ابهام | `src/scent_matrix/cross_modal.py` | `diagnose`, `kernel_space` | `test_cross_modal.py` |
| §6.1 مجموع مستقیم زیرفضاها | `src/scent_matrix/integration.py` | `DirectSumSpace` | `test_integration.py` |
| §6.2 مسیر الف: جمع برداری وزن‌دار | `src/scent_matrix/integration.py` | `vector_summation` | `test_integration.py` |
| §6.3 مسیر ب: الحاق ویژگی‌ها | `src/scent_matrix/integration.py` | `feature_concatenation` | `test_integration.py` |
| §7.2 اپراتور دما A·diag(c) | `src/scent_matrix/temperature.py` | `TemperatureOperator` | `test_temperature.py` |
| §7.3 کارمثال مرجع عددی | `src/scent_matrix/temperature.py` | `worked_example` (اعداد دقیق 0.72/0.92/0.504/0.944) | `test_temperature.py` |
| §7.4 A(T) پیوسته (توابع تبخیر نمایی) | `src/scent_matrix/temperature.py` | `ExponentialEvaporation` (تکه‌ای-نمایی بین لنگرها) | `test_temperature.py` |
| §7.5 توابع جریمه (درایه منفی) | `src/scent_matrix/temperature.py` | `penalty_report` + تست جریمه | `test_temperature.py` |
| §8.1 بردار زمینه C | `src/scent_matrix/context.py` | `ContextVector` (+ نسخه نرمال) | `test_context.py` |
| §8.2 W_phys = f(T,B) قطری با هم‌افزایی غیرخطی | `src/scent_matrix/context.py` | `PhysicalOperator` (RY-5) | `test_context.py` |
| §8.3 ماسک هادامارد M_Ψ | `src/scent_matrix/context.py` | `PsychologicalMask` | `test_context.py` |
| §8.4 معادله سنتز S=(A⊙M_Ψ)(W_phys u) | `src/scent_matrix/context.py` | `synthesis_equation` + مثال صابونی | `test_context.py` |
| §8.5 پروژکتور فضای پوچ P_Ψ | `src/scent_matrix/context.py` | `NullSpaceProjector` | `test_context.py` |
| §8.6 ترومای شرطی / کرونکر (RY-3) | `src/scent_matrix/context.py` | `conditional_mask_kronecker` | `test_context.py` |
| §8.7 قید ژنتیکی قطری | `src/scent_matrix/genetics.py` | `GeneticConstraint` | `test_robustness_genetics.py` |
| §9.2 تزویج W_int / B_Phys (مثال α=0.5→[40,57]) | `src/scent_matrix/coupling.py` | `CouplingMap.reference_example` | `test_coupling.py` |
| §9.3 F_total بلوکی-قطری + قاعده طلایی | `src/scent_matrix/coupling.py` | `FTotal`, `PhysicalBlock`, `PsychologicalBlock`, `GeneticBlock` | `test_coupling.py` |
| §9.4 طرح کلان S = A(F_total x) | `src/scent_matrix/coupling.py` | `grand_scheme` | `test_coupling.py` |
| §9.5 افزونگی بلوک‌ها (ژنتیک فقط بلوک جدید) | `src/scent_matrix/coupling.py` | تست `test_adding_genetics_only_appends_a_block` | `test_coupling.py` |
| §10.4 سیاست تنسور/عملگر + CP/Tucker | `src/scent_matrix/tensor_layer.py` | `tensor_policy`, `ContextTensor.cp/.tucker` | `test_tensor.py` |
| §11.1 بردار فرمولاسیون f_j | `src/scent_matrix/chembio.py` | `Formulation` | `test_chembio.py` |
| §11.2 وضعیت بیولوژیک h | `src/scent_matrix/chembio.py` | `BiologicalState` | `test_chembio.py` |
| §11.3 فرم دوخطی E = fᵀMh + Affinity/QSPR | `src/scent_matrix/chembio.py` | `AffinityMatrix.score` | `test_chembio.py` |
| §11.4 پل تروما→هورمون Δh = TΨ | `src/scent_matrix/chembio.py` | `HormoneBridge` | `test_chembio.py` |
| §11.5 گروه‌های عاملی (کاهش رتبه) | `src/scent_matrix/chembio.py` | `aggregate_to_functional_groups`, `MOLECULE_GROUP_MAP` | `test_chembio.py` |
| §11.7 اپراتور سه‌لایه + فضای پنهان | `src/scent_matrix/pipeline.py` | `OperatorChain` (سه لایه) + تست flow | `test_chembio.py`, `test_pipeline.py` |
| §12.1 Regularization / پرت‌ها | `src/scent_matrix/robustness.py` | `ridge_regularize`, `clip_outliers`, `huber_loss` | `test_robustness_genetics.py` |
| §12.2 نرمال‌سازی min-max | `src/scent_matrix/spaces.py` + `robustness.Normalizer` | — | `test_spaces.py`, `test_robustness_genetics.py` |
| §13 جدول جامع موجودات | پوشش کامل در ماژول‌ها | هر نماد کلاس/تابع متناظر دارد | — |
| §14 زنجیره ۱۳ مرحله‌ای | `src/scent_matrix/pipeline.py` | `OperatorChain.run` (step_trace شامل همه گام‌ها) | `test_pipeline.py` |
| §14 گام 13 / بخش دوم §10: کالیبراسیون ML | `src/scent_matrix/calibration.py` + `pipeline.OperatorChain.calibrate` (اجرای واقعی GD روی α,β داخل زنجیره) | `GradientDescentCalibrator` (بازیابی α*=0.9 و w*) | `test_cost_calibration.py`, `test_pipeline.py` |
| §9.4 فرم بلوکی در زنجیره: S = A(L·F_total·x) | `pipeline.py` | فیلد `L_final` + `step10_S_block_form` (ادغام دو فرم جعبه‌ای سند) | `test_pipeline.py` |
| بخش دوم §3 گردش‌کار کاربر (۴ مرحله) | تست سفر کاربر | بدون سوال مستقیم سلیقه | `test_journey.py` |
| بخش دوم §5 معماری سه‌لایه | `src/scent_matrix/pipeline.py` | لایه‌ها در step_trace (step4/step7/step10) | `test_pipeline.py` |
| بخش دوم §12 رسته‌ها و CQL | `src/scent_matrix/cql_export.py` | `CQLSchemaExporter` (رسته‌ها/فانکتورها/تحول طبیعی) | `test_interpret_cql.py` |
| بخش دوم §13.1 ماژول ژنتیک (قید سخت) | `src/scent_matrix/genetics.py` | حذف مطلق نه کم‌امتیازی | `test_robustness_genetics.py` |
| بخش دوم §17 تابع هزینه (اقلیدسی وزن‌دار) | `src/scent_matrix/cost.py` | `WeightedEuclideanCost` | `test_cost_calibration.py` |
| §12.5 الزام تفسیرپذیری | `src/scent_matrix/interpret.py` | `explain_score`, `explain_ranking` | `test_interpret_cql.py` |
| مسائل باز RY-2 (جریمه) | `temperature.py` | درایه‌های منفی + هشدار | `test_temperature.py` |
| مسائل باز ML-1/ML-2 | `cost.py` + `calibration.py` | تعریف عملی تابع هدف و متر | `test_cost_calibration.py` |
| §11.7 / بخش دوم §10 وظیفه ۴: Manifold Learning (مترجم شیمی-روان) | `src/scent_matrix/manifold.py` | `paired_manifold_embedding`, `ChemPsychTranslator` | `test_manifold_psychometrics.py` |
| §12.3 منبع ۲: مقیاس لیکرت/تفاضل معنایی | `src/scent_matrix/psychometrics.py` | `likert_mean`, `semantic_differential` | `test_manifold_psychometrics.py` |
| §12.4 جدول نگاشت کیفی→عددی | `src/scent_matrix/psychometrics.py` | `QUALITATIVE_MAPPING`, `qualitative_matrix` (جدول سند عیناً) | `test_manifold_psychometrics.py` |

## اجرا

```bash
/e/ROBO/tools/venv/Scripts/python -m pytest tests -q        # 134 tests
/e/ROBO/tools/venv/Scripts/python scripts/demo.py           # دموی سرتاسری
```

## تصمیم‌های پیاده‌سازی مستندشده (موارد مبهم سند)

1. **`adjust_need` معنای جبرانی دارد** (§8.4): W_phys روی نیاز = تقسیم بر ضریب محیطی — در گرما جستجوی ماندگاری «ذاتی بالاتر» تا بعد از تبخیر به سطح خواسته برسد (مثال خود سند).
2. **`ExponentialEvaporation` تکه‌ای-نمایی** است: لنگرهای سند (0.4@5°C، 1.0@25°C، 1.5@40°C) با یک نمایی واحد سازگار نیستند؛ درون‌یابی خطی در فضای لگاریتمی بین لنگرها = تابع نمایی در هر قطعه و دقیق روی لنگرها.
3. **P_Ψ در فضای ویژگی** اعمال می‌شود و فرم S = P_Ψ(A·y_phys) از طریق شرکت‌پذیری (A·P_Ψ)·y_phys محقق شده — از نظر جبری هم‌ارز وقتی ناحیه ممنوعه زیرفضای ویژگی است.
4. **W_phys = f(T,B)** (RY-5): یک شکل پارامتری مشخص (لولا + نمایی) پیاده شده؛ پارامترها (k، synergy) عمداً آزادند تا حلقه ML (گام 13) کالیبره‌شان کند.
5. **مثال عددی سرمای سند**: متن مرجع 0.36 گزارش کرده ولی خودش تصحیح کرده (0.504) — پیاده‌سازی عدد دقیق را تست می‌کند (Vérification §7.3).
6. **دو فرم نهایی سند در زنجیره هر دو فعال‌اند**: فرم معادله سنتز (§8.4) همیشه؛ فرم بلوکی S=A(L·F_total·x) (§9.4) با فیلد اختیاری `L_final` که خروجی پردازش‌شده‌ی زمینه را به فضای ویژگی می‌آورد و با نیاز تعدیل‌شده ترکیب می‌شود — این همان چیزی است که گام ۱۳ (کالیبراسیون α) را در زنجیره معنادار می‌کند.

## ردیف‌های بازنگری ۲۰۲۶-۱۱-۰۹ (پیوست ARCHITECTURE ب-۱ تا ب-۴)

| تصمیم بازنگری | ماژول | کلاس/تابع | تست‌ها |
|---|---|---|---|
| ب-۱: فقط یک مسیر دما (perceived پیش‌فرض / compensated / both ممنوع) | `context.py` + `pipeline.py` | `synthesis_equation(mode=…)`, `OperatorChain.temperature_mode` (رفت هر دو مسیر ⇒ ValueError) | `test_design_review.py` |
| ب-۱: کران مونوتونی 1+s(B−1)>0 با هشدار | `context.py` | `PhysicalOperator.check_monotonicity/monotonicity_factor` | `test_design_review.py` |
| ب-۲: کرونکر ⟺ رتبه ≤۱ + آزمون تعامل تفاضل دوگانه + توصیف گیتینگ + حداقل m≥۳ | `src/scent_matrix/conditional.py` | `ConditionalTraumaTable` | `test_design_review.py` |
| ب-۲: انتخاب مدل سه‌کلاسه با فرمول سربه‌سر (مقایسه هزینه؛ آستانه‌ها π₁>(m−1)/L و π₂>(m−1)(q−1)/L از آن استخراج می‌شوند) | `conditional.py` | `choose_conditional_model` | `test_design_review.py` |
| ب-۳: حداقل داده‌ی یکتایی M (p مشاهده‌ی h مستقل / kp اسکالر / rank G=k) | `chembio.py` | `identifiability_requirements`, `is_M_identified`, `single_state_ambiguity_dimension` | `test_design_review.py` |
| ب-۳: هشدار کسینوسی (فقط k₁−k₂ شناسا) | `calibration.py` (docstring) + تست نمایشی | — | `test_design_review.py::test_cosine_identifies_only_slope_difference` |
| ب-۴: آزمون D₂ (صفر درون شاخه / k·c·h در شکست / آرنیوسی −(E/R)·2h²/(T(T²−h²)) / پله) | `temperature.py` | `second_difference`, `arrhenius_second_difference`, `select_temperature_model` | `test_design_review.py` |

## ردیف‌های اتصال داده‌ی واقعی (۲۰۲۶-۱۱-۰۹)

| داده | ماژول/تابع | تست‌ها |
|---|---|---|
| DS-A2 → FeatureSpace (۲۴ ویژگی فعال + ref ranges) | `data_io.load_feature_space` | `test_data_io.py` |
| DS-A3+A1 → FeatureMatrix (۳۹٬۹۸۷×۲۴، رتبه ۲۴/۲۴) | `data_io.load_matrix_a` | `test_data_io.py` |
| DS-A5/B2 → اپراتور دما با فیزیک واقعی (کلازیوس–کلاپیرون از PubChem؛ c(T) و k واقعی) | `data_io.load_evaporation_physics` | `test_data_io.py` |
| DS-E2 → ماسک تروما (alias-mapped؛ unmapped گزارش می‌شود) | `data_io.load_trauma_mask` | `test_data_io.py` |
| DS-G1 → دمای زمینه‌ی تهران | `data_io.load_weather` | `test_data_io.py` |
| DS-H1 → واژگان آلرژن EU | `data_io.load_allergens` | `test_data_io.py` |
| DS-D3 → مراجع بیولوژیک (pH پوست) | `data_io.load_bio_references` | `test_data_io.py` |
| DS-C4 → seed ماتریس M_S | `data_io.load_crossmodal_seeds` | `test_data_io.py` |
| مونتاژ کامل موتور داده‌محور | `data_io.build_real_engine` (حالت perceived + فیزیک واقعی) | `test_data_io.py` |
| بهینه‌سازی مقیاس: تشخیص برخورد/تزریقی‌بودن برداری‌شده (BLAS قطعه‌ای) — ۶۱۵s → 0.3s روی ۴۰k عطر | `spectral.detect_collisions`, `feature_matrix.check_injectivity`, `pipeline` گام ۱۱ + گارد حافظه‌ی projection (n>5000) | کل سوئیت |

## ردیف افزوده‌ی مدت پوشیدن (۲۰۲۶-۱۱-۰۹، تعمیر §۷.۴/§۱۰.۲)

| قابلیت | ماژول | تست‌ها |
|---|---|---|
| مدت پوشیدن: I_j(τ)=e^{−τ/τ_j}، τ_j(T)=anchor_j/c_j(T) (همان فیزیک کلازیوس–کلاپیرون؛ لنگر هرم کلاسیک top=2h/heart=6h/base=12h) + میانگین پنجره‌ای m=τ(1−e^{−H/τ})/H | `src/scent_matrix/wear_time.py` (`DurationAwareEvaporation` — جایگزین drop-in برای evaporation زنجیره) | `test_wear_time.py` |
| گزارش شیراز (هوای زنده + ساعات روز + خروج ۲ ساعته) | `scripts/shiraz_report.py` | — |

## ردیف‌های نشست ۴/۵ — فرمالیزم یکپارچگی، مبنای ادراکی و شبکه‌ی خطی‌بودن (۲۰۲۶-۱۱-۱۰)

| قابلیت | ماژول | تست‌ها |
|---|---|---|
| مانع درجه + حل‌پذیری h=h₀ + بعد ابهای k(p−1) (قضیه ۲ مقاله) | `src/scent_matrix/unification.py` (`BilinearUnification`, `readout_solvability`, `ambiguity_dimension`) | `test_unification_perceptual.py` |
| مبنای ادراکی P: OLS با چک رتبه، بستار سادسی (نرمال‌سازی سطرها ⇒ closure خطی)، کران اعتبارسنجی، حداقل مولکول n≥σ²G/η²، R جزئی (قضیه ۵ مقاله) | `src/scent_matrix/perceptual_basis.py` (`PerceptualBasis`, `required_molecules`, `partial_R_identifiability`) | `test_unification_perceptual.py` |
| پیشنهاد شیمی-اول: بهینه‌سازی ترکیب روی سادسی + قید چندوجهی آلرژن + کاتالوگ فقط به‌عنوان لنگرهای شباهت | `perceptual_basis.py` (`VirtualCatalog.recommend_composition`, `conservative_group_caps`, `nearest_catalog_anchors`) | `test_unification_perceptual.py` |
| شبکه‌ی فرضیه‌ها H_grp⊂H_mol⊂H_proj⊂H_ker + نقشه‌ی ردّ + مخروط masking/emergent + کران misfit انانتیومر (قضیه ۶ مقاله) | `src/scent_matrix/linearity.py` (`REFUTATION_MAP`, `cone_classification`, `enantiomer_misfit_bound`) | `test_linearity.py` |
| آزمون‌های آماری: توان ۲×۲ (r≥4σ²(1−ρ)(z+z)²/δ²)، کنتراست تعاملی، باقی‌مانده‌ی پروجکتیو χ²₂₇₆ | `linearity.py` (`factorial_power`, `factorial_additivity_test`, `projective_residual_test`) | `test_linearity.py` |
| شناسایی‌پذیری کالیبراسیون دما (داده‌ی تک‌شاخه/ B ثابت / هشدار کسینوسی) | `calibration.py` (`temperature_identifiability_report`) | `test_linearity.py` |
| مقاله‌ی ریاضی خالص یافته‌ها (۶ بخش قضیه + اثبات + محاسبات عددی) | `results/paper/SCENT_MATRIX_THEOREMS.md` | — |

## ردیف‌های نشست ۶ (۲۰۲۶-۱۱-۱۰) — داده‌ی واقعی ادراک بویایی + پروفایل کاربر

| قابلیت | ماژول/اسکریپت | تست‌ها |
|---|---|---|
| Pyrfume: Leffingwell ۳٬۵۲۳ مولکول + DREAM ۴۸۰×۲۲ + GoodScents 27k (با provenance) | `data/external/pyrfume/` | — |
| گروه‌های عاملی SMARTS (۱۵ گروه تفکیک‌پذیر + هرس خودکار وابسته‌ها با گزارش) | `olfaction.py` (`FUNCTIONAL_GROUPS_SMARTS`, `_prune_dependent_columns`) | `test_olfaction_profile.py` |
| لغت‌نامه‌ی کیوریت توصیفگر→اکورد (۱۵۰+ مدخل، unmapped گزارش می‌شود) | `olfaction.py` (`DESCRIPTOR_TO_ACCORD`, `build_R_from_lexicon`) | `test_olfaction_profile.py` |
| برازش P واقعی با NNLS + بستار سادسی (قضیه ۵.۱/۵.۲ روی داده‌ی واقعی) | `olfaction.py` (`fit_perceptual_basis_from_pyrfume`) + `perceptual_basis.from_molecule_data(method="nnls")` | `test_olfaction_profile.py` |
| اعتبارسنجی بین-دیتاستی DREAM (برازش Leffingwell ← آزمون رأی جمعیت) | `olfaction.py` (`validate_on_dream`) — نتیجه: ۱۴/۱۶ مثبت، میانگین r=+0.157 | `test_olfaction_profile.py` |
| پروفایل کاربر: M_S جهت-محور + شیفت مفهومی §12.4 + prior بیولوژیک → u | `profile.py` (`UserProfile`, `build_need_vector`) | `test_olfaction_profile.py` |
| گیت‌های پایایی ابزار (Cronbach α، ICC test-retest) | `psychometrics.py` + `profile.apply_reliability_gates` | `test_olfaction_profile.py` |
| دموی شیمی-اول سرتاسری روی داده‌ی واقعی (فرمولاسیون + لنگرهای کاتالوگ + هوای زنده شیراز) | `scripts/run_chemistry_first.py` | — |
| پلن کامل ML | `docs/05_ML_PLAN.md` | — |

## ردیف‌های ماتریس‌های تعریف (۲۰۲۶-۱۱-۱۰، نشست تعاریف)
| ماتریس | محتوا | تست |
|---|---|---|
| ds_c6_response_scales | پاسخ پرسشنامه→عدد (۶ سوال، پرچم PENDING) | test_definitions.py |
| ds_c4_ms_matrix_aliased | M_S روی اکوردها از طریق alias | test_definitions.py |
| ds_e5_checkbox_binding | چک‌باکس تروما→سطرهای ماسک (پوشش کامل واژگان + ۷ شکاف پرچم‌شده) | test_definitions.py |
| ds_d7_mb_seed | پریور M_B رژیم/فعالیت (جهت از Fialová 2016) | test_definitions.py |
| ds_b7_weartime_anchors | هرم پوشیدن به‌عنوان داده | test_definitions.py |

## ردیف جمع‌بندی (۲۰۲۶-۱۱-۱۰)
| مستند | محتوا |
|---|---|
| `docs/06_REMAINING_WORK.md` | فهرست کامل انگلیسی کارهای باقی‌مانده (۷ دسته، ~۳۰ آیتم، معیار پذیرش) |
| `docs/01..05` | همه با پیوست وضعیت به‌روز شدند |
| `results/paper/SCENT_MATRIX_THEOREMS.md` | مقاله‌ی ریاضی با corrigendum |
