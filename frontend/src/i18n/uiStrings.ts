import type { Language } from "@/i18n/translations";

/**
 * Arabic translations for UI labels that are hardcoded in components
 * (including hover-detail windows). English stays unchanged.
 */
export const UI_AR: Record<string, string> = {
  // Common / chrome / hover details
  "Smart E3mar Home": "الصفحة الرئيسية لـ Smart E3mar",
  "Toggle sidebar": "تبديل القائمة الجانبية",
  "Select building": "اختر المبنى",
  "Select scenario": "اختر السيناريو",
  "Select controller": "اختر المتحكم",
  "Full details · Interactive preview": "التفاصيل الكاملة · معاينة تفاعلية",
  "Breakdown": "التفصيل",
  "LIVE KPI": "مؤشر مباشر",
  "Hover any card to inspect full data": "مرّر المؤشر على أي بطاقة لعرض البيانات الكاملة",
  "Average": "المتوسط",
  "Minimum": "الأدنى",
  "Maximum": "الأعلى",
  "Samples": "العينات",
  "CHART PREVIEW": "معاينة الرسم",
  "Interactive chart summary · hover cards for full data": "ملخص تفاعلي للرسم · مرّر على البطاقات لعرض البيانات الكاملة",
  "DATASET": "مجموعة بيانات",
  "Specifications": "المواصفات",
  "Role in platform": "الدور في المنصة",
  "100% local · open data · no paid APIs": "محلي بالكامل · بيانات مفتوحة · بدون واجهات مدفوعة",
  "Simulator": "المحاكي",
  "Not trained": "غير مُدرَّب",
  "Not available": "غير متاح",
  "Not calibrated": "غير معايرة",
  "Run a scenario to compute": "شغّل سيناريو للحساب",
  "Checking...": "جارٍ الفحص...",
  "Yes": "نعم",
  "No": "لا",
  "Active": "نشط",
  "Activate": "تفعيل",

  // Home page
  "Smart E3mar visual overview": "نظرة عامة بصرية على Smart E3mar",
  "Smart E3mar Logo": "شعار Smart E3mar",
  "Predictive AI": "الذكاء الاصطناعي التنبؤي",
  "Prescriptive HVAC Control": "التحكم التوجيهي في HVAC",
  "Explainability & Transfer": "التفسير ونقل المعرفة",
  "Multi-horizon electricity and indoor-temperature forecasting using XGBoost, Ridge, and PatchTST evaluated on real BDG2 and SmartLivingEPC data.":
    "توقع متعدد الآفاق لاستهلاك الكهرباء ودرجات الحرارة الداخلية باستخدام XGBoost وRidge وPatchTST، مُقيَّم على بيانات مباني حقيقية من BDG2 وSmartLivingEPC.",
  "Comfort-constrained closed-loop comparison of Rule-Based Control (RBC), Model Predictive Control (MPC), and PPO inside Local RC and Dockerized BOPTEST.":
    "مقارنة حلقة مغلقة مقيدة بالراحة بين التحكم القاعدي (RBC) والتحكم التنبؤي (MPC) وPPO داخل محاكاة RC المحلية وBOPTEST عبر Docker.",
  "Zero-shot transfer to unseen buildings, conformal 95% prediction intervals, cross-site SHAP stability, and PatchTST Input×Gradient attribution.":
    "نقل النماذج دون تدريب مسبق إلى مبانٍ جديدة، وفواصل ثقة Conformal بنسبة 95%، واستقرارية SHAP عبر المواقع، وإسناد PatchTST Input×Gradient.",
  "−7.32% energy · −98.4% discomfort": "−7.32% طاقة · −98.4% عدم راحة",
  "−55.1% transfer error · SHAP = 0.958": "−55.1% خطأ نقل · SHAP = 0.958",
  "BDG2 Real Meters": "عدّادات BDG2 الحقيقية",
  "43 office meters · 11 sites · 746,429 hrs · CC BY 4.0": "43 عدّاد مكتبي · 11 موقعًا · 746,429 ساعة · ترخيص CC BY 4.0",
  "Forecasting, transfer & uncertainty": "التنبؤ ونقل المعرفة وعدم اليقين",
  "SmartLivingEPC (2025)": "SmartLivingEPC (2025)",
  "6 real buildings · Temp, CO₂, Humidity · 26,199 hrs": "6 مبانٍ حقيقية · الحرارة، CO₂، الرطوبة · 26,199 ساعة",
  "Real indoor temperature forecasting": "توقع درجات الحرارة الداخلية الحقيقية",
  "BOPTEST (Docker :5000)": "BOPTEST (Docker :5000)",
  "IBPSA Project 1 · Modelica/FMU physics · 12 testcases": "مشروع IBPSA 1 · فيزياء Modelica/FMU · 12 حالة اختبار",
  "Counterfactual closed-loop HVAC control": "تحكم HVAC مضاد للواقع في حلقة مغلقة",
  "Applied AI Research Platform": "منصة بحثية عملية للذكاء الاصطناعي",
  "An Explainable, Transferable AI Framework for Predictive Smart-Building Energy Optimization":
    "إطار ذكي قابل للتفسير ونقل المعرفة لتحسين طاقة المباني الذكية",
  "A reproducible applied-AI research platform uniting energy & indoor-temperature forecasting, cross-building transfer learning, calibrated uncertainty, explainable AI, and closed-loop HVAC optimization inside an interactive 3D Digital Twin.":
    "منصة بحثية متكاملة وقابلة لإعادة الإنتاج تجمع بين التنبؤ بالطاقة ودرجات الحرارة، ونقل النماذج بين المباني، وعدم اليقين المعاير، والذكاء الاصطناعي القابل للتفسير، وتحسين HVAC في حلقة مغلقة داخل توأم رقمي ثلاثي الأبعاد تفاعلي.",
  "Open Live Dashboard": "فتح لوحة التحكم",
  "Explore 3D Digital Twin": "استكشاف التوأم الرقمي 3D",
  "Create / Layout Building": "إنشاء / تخصيص مبنى",
  "Experiments (EXP-1–16)": "التجارب (EXP-1–16)",
  "Download Reports": "تحميل التقارير",
  "Building": "المبنى",
  "Controller": "المتحكم",
  "Avg Indoor Temp": "متوسط الحرارة الداخلية",
  "Models": "النماذج",
  "XGBoost · Ridge · PatchTST": "XGBoost · Ridge · PatchTST",
  "Datasets": "مجموعات البيانات",
  "BDG2 (43 office meters) · SmartLivingEPC (6 real buildings)": "BDG2 (43 عدّادًا) · SmartLivingEPC (6 مبانٍ حقيقية)",
  "Horizons": "الآفاق الزمنية",
  "1h and 24h ahead": "ساعة واحدة و24 ساعة مسبقًا",
  "Controllers": "المتحكمات",
  "RBC · MPC · PPO": "RBC · MPC · PPO",
  "Simulation": "المحاكاة",
  "Local RC model · Dockerized BOPTEST (Modelica/FMU)": "نموذج RC محلي · BOPTEST عبر Docker (Modelica/FMU)",
  "Constraints": "القيود",
  "Occupant comfort band and tariff/carbon optimization": "نطاق راحة السكان وتحسين التعرفة والكربون",
  "Methods": "الأساليب",
  "SHAP · Conformal 95% prediction intervals · Input×Gradient": "SHAP · فواصل ثقة Conformal 95% · Input×Gradient",
  "Transfer": "النقل",
  "Zero-shot transfer to unseen buildings": "نقل دون تدريب إلى مبانٍ غير مرئية",
  "Stability": "الاستقرارية",
  "Cross-site SHAP agreement = 0.958": "توافق SHAP بين المواقع = 0.958",
  "Verified Real Datasets & Simulation Backends": "البيانات الحقيقية وبيئات المحاكاة المعتمدة",
  "100% Local · Open Data · Zero Paid APIs": "محلي بالكامل · بيانات مفتوحة · بدون API مدفوع",

  // Overview page
  "Cost (this step)": "التكلفة (هذه الخطوة)",
  "Carbon (this step)": "الكربون (هذه الخطوة)",
  "Comfort violations": "مخالفات الراحة",
  "Occupied zones outside band": "مناطق مشغولة خارج النطاق",
  "Occupied zones outside the comfort band": "مناطق مشغولة خارج نطاق الراحة",
  "Step energy": "طاقة الخطوة",
  "Step cost": "تكلفة الخطوة",
  "Step carbon": "كربون الخطوة",
  "Factors": "المعاملات",
  "Tariff": "التعرفة",
  "Tariff $/kWh": "التعرفة $/كيلوواط·ساعة",
  "Grid factor": "معامل الشبكة",
  "Grid carbon factor": "معامل كربون الشبكة",
  "Energy cost for the current simulation step": "تكلفة الطاقة لخطوة المحاكاة الحالية",
  "Grid carbon intensity for the current simulation step": "كثافة كربون الشبكة لخطوة المحاكاة الحالية",
  "Formula": "المعادلة",
  "Energy": "الطاقة",
  "Cost": "التكلفة",
  "Carbon": "الكربون",
  "Predicted next step": "التنبؤ للخطوة التالية",
  "Current step": "الخطوة الحالية",
  "Model": "النموذج",
  "Multi-horizon regressor (XGBoost / Ridge / PatchTST), trained from the Prediction page.":
    "نموذج انحدار متعدد الآفاق (XGBoost / Ridge / PatchTST) يُدرَّب من صفحة التنبؤ.",
  "Energy savings vs rule-based baseline": "توفير الطاقة مقارنة بالتحكم القاعدي",
  "Savings": "التوفير",
  "Baseline": "الخط الأساس",
  "Baseline (RBC)": "الخط الأساس (RBC)",
  "Actual": "الفعلي",
  "Avg indoor": "متوسط الداخل",
  "Comfort band": "نطاق الراحة",
  "20.5 – 24.5 °C for occupied zones": "20.5 – 24.5 °م للمناطق المشغولة",
  "Violations": "المخالفات",
  "Status": "الحالة",
  "Within comfort band": "داخل نطاق الراحة",
  "Outside comfort band": "خارج نطاق الراحة",
  "Building occupancy and capacity": "إشغال المبنى وسعته",
  "Occupancy": "الإشغال",
  "Capacity": "السعة",
  "Utilization": "نسبة الاستغلال",
  "HVAC operational status": "حالة تشغيل HVAC",
  "Full status": "الحالة الكاملة",
  "Active controller": "المتحكم النشط",
  "Active zones": "المناطق النشطة",
  "Options": "الخيارات",
  "Rule-Based Control (RBC), Model Predictive Control (MPC), PPO Reinforcement Learning":
    "التحكم القاعدي (RBC)، التحكم التنبؤي (MPC)، التعلم المعزز PPO",
  "XGBoost, Ridge, PatchTST": "XGBoost، Ridge، PatchTST",
  "Targets": "الأهداف",
  "Electricity (kWh), indoor temperature (°C)": "الكهرباء (كيلوواط·ساعة)، الحرارة الداخلية (°م)",
  "1h / 6h / 24h ahead": "قبل 1 / 6 / 24 ساعة",
  "RBC (baseline), MPC, PPO": "RBC (الأساس)، MPC، PPO",
  "Comfort band 20.5–24.5 °C, tariff and carbon awareness": "نطاق راحة 20.5–24.5 °م مع مراعاة التعرفة والكربون",
  "Live savings": "التوفير المباشر",
  "SHAP, PatchTST Input×Gradient, Conformal 95% intervals": "SHAP، PatchTST Input×Gradient، فواصل Conformal 95%",
  "Decision log": "سجل القرارات",
  "Per-zone controller rationale, benefits, and trade-offs": "مبررات المتحكم لكل منطقة وفوائده ومقايضاته",
  "Cost & carbon (live)": "التكلفة والكربون (مباشر)",
  "Calculated from current step energy using configured tariff and grid factor":
    "محسوبة من طاقة الخطوة الحالية باستخدام التعرفة ومعامل الشبكة المضبوطين",
  "LIVE METRICS": "مؤشرات مباشرة",
  "Real-time alerts & anomaly detection": "التنبيهات المباشرة واكتشاف الشذوذ",
  "ALERTS": "تنبيهات",
  "What-if scenario builder": "منشئ سيناريوهات ماذا لو",
  "Compare energy/cost/carbon/comfort outcomes under live simulator physics":
    "مقارنة نتائج الطاقة والتكلفة والكربون والراحة وفق فيزياء المحاكي المباشر",
  "Compare energy/cost/carbon/comfort outcomes under different tariffs, occupancy, weather, and comfort bands (uses live simulator model).":
    "مقارنة نتائج الطاقة والتكلفة والكربون والراحة تحت تعرفات وإشغال وطقس ونطاقات راحة مختلفة (باستخدام نموذج المحاكي المباشر).",
  "SCENARIO": "سيناريو",
  "Total energy": "إجمالي الطاقة",
  "Total cost": "إجمالي التكلفة",
  "Total carbon": "إجمالي الكربون",
  "Scenario": "السيناريو",
  "Parameters": "المعاملات",
  "Degree-hours outside band": "درجات الساعات خارج النطاق",
  "Occupancy x": "معامل الإشغال ×",
  "Carbon kg/kWh": "الكربون كجم/كيلوواط·ساعة",
  "Comfort min C": "أدنى راحة °م",
  "Comfort max C": "أقصى راحة °م",
  "Steps": "الخطوات",
  "Comfort violation zone-steps": "خطوات مناطق مخالفة الراحة",
  "ACTUAL ENERGY": "الطاقة الفعلية",
  "INDOOR TEMP": "الحرارة الداخلية",
  "BY FLOOR": "حسب الطابق",
  "BY ZONE": "حسب المنطقة",
  "DAILY PATTERN": "النمط اليومي",
  "Data source": "مصدر البيانات",

  // Monitoring / Digital Twin
  "ZONE MATRIX": "مصفوفة المناطق",
  "Zones shown": "المناطق المعروضة",
  "Waste alerts": "تنبيهات الهدر",
  "3D TWIN": "التوأم الرقمي 3D",
  "Current temp": "الحرارة الحالية",
  "Predicted temp": "الحرارة المتوقعة",
  "Setpoint": "نقطة الضبط",
  "Energy / step": "الطاقة / الخطوة",
  "HVAC": "HVAC",
  "Waste detected": "تم رصد هدر",
  "AI recommendation": "توصية الذكاء الاصطناعي",
  "Temp °C": "الحرارة °م",

  // Optimization
  "CONTROLLERS": "المتحكمات",
  "Selected": "المحدد",
  "Rule-Based Control — fixed schedule/setpoint baseline": "التحكم القاعدي — خط أساس بجدول ونقطة ضبط ثابتة",
  "Model Predictive Control — forecast-based optimization under comfort constraints":
    "التحكم التنبؤي — تحسين قائم على التوقعات تحت قيود الراحة",
  "Proximal Policy Optimization — learned closed-loop HVAC policy":
    "تحسين السياسة القريبة (PPO) — سياسة HVAC متعلَّمة في حلقة مغلقة",
  "LIVE VERIFY": "تحقق مباشر",
  "Active energy": "الطاقة النشطة",
  "RBC baseline": "خط أساس RBC",
  "Verified savings": "التوفير المُتحقَّق",
  "Manual setpoint": "نقطة الضبط اليدوية",
  "RECOMMENDATIONS": "التوصيات",
  "Zones analyzed": "المناطق المحلَّلة",

  // Explainability
  "SHAP": "SHAP",
  "Base value": "القيمة الأساسية",
  "Predicted value": "القيمة المتوقعة",
  "Sample index": "رقم العينة",
  "Attribution note": "ملاحظة الإسناد",
  "Mean |SHAP|": "متوسط |SHAP|",
  "SHAP Impact": "أثر SHAP",
  "SHAP Contribution": "مساهمة SHAP",
  "DECISION": "قرار",

  // Experiments
  "Forecast Horizon": "أفق التنبؤ",
  "1 hour ahead (h=1)": "قبل ساعة واحدة (h=1)",
  "6 hours ahead (h=6)": "قبل 6 ساعات (h=6)",
  "24 hours ahead (h=24)": "قبل 24 ساعة (h=24)",
  "EXPERIMENT RESULT": "نتيجة التجربة",
  "Code": "الرمز",
  "Seeds": "البذور",
  "Rows": "الصفوف",
  "Summary": "الملخص",
  "Artifact": "الملف الناتج",
  "Chart metric": "مقياس الرسم",
  "PatchTST Neural Attribution": "إسناد PatchTST العصبي",
  "Input×Gradient channel importance": "أهمية قنوات Input×Gradient",
  "ATTRIBUTION": "الإسناد",
  "Statistical significance (paired)": "الدلالة الإحصائية (مقترنة)",
  "Paired t-test and Wilcoxon signed-rank vs baseline (rule_based when present)":
    "اختبار t المقترن وويلكوكسون مقابل خط الأساس (RBC عند توفره)",
  "Persisted runs (DB) with downloadable JSON/CSV artifacts":
    "التشغيلات المحفوظة في قاعدة البيانات مع ملفات JSON/CSV قابلة للتنزيل",
  "Run": "التشغيل",
  "Experiment": "التجربة",
  "Created": "تاريخ الإنشاء",
  "Artifacts": "الملفات",

  // Prediction
  "Linear Regression (Ridge)": "الانحدار الخطي (Ridge)",
  "Random Forest (with 95% CI)": "الغابة العشوائية (فاصل ثقة 95%)",
  "PyTorch LSTM (Sequence)": "PyTorch LSTM (تسلسل)",
  "Predicted": "المتوقع",
  "Target": "الهدف",
  "95% CI": "فاصل ثقة 95%",
  "Dataset source": "مصدر البيانات",
  "TEST SPLIT": "مجموعة الاختبار",
  "Test points": "نقاط الاختبار",
  "Upper 95% CI": "الحد الأعلى لفاصل 95%",
  "Actual (Test)": "الفعلي (الاختبار)",
  "Model registry: metadata (window/features/metrics/seed/artifact). Promote/rollback per building+target+horizon.":
    "سجل النماذج: البيانات الوصفية (النافذة/الخصائص/المقاييس/البذرة/الملف). الترقية أو التراجع لكل مبنى+هدف+أفق.",
  "REGISTRY": "السجل",
  "Total models": "إجمالي النماذج",
  "Promoted": "مُرقّى",
  "PROMOTED": "مُرقّى",
  " · PROMOTED": " · مُرقّى",
  "Seed": "البذرة",
  "Promote": "ترقية",
  "Rollback": "تراجع",
  "FEATURE": "خاصية",
  "FORECAST": "توقع",

  // Reports
  "Refresh": "تحديث",
  "Markdown (.md)": "Markdown (.md)",
  "Full Report (HTML)": "التقرير الكامل (HTML)",
  "Print / PDF": "طباعة / PDF",
  "One-click experiment report (HTML/PDF)": "تقرير التجربة بنقرة واحدة (HTML/PDF)",
  "Generates a self-contained HTML report with selected experiment results, metrics, and SHAP summary. Open it and use browser Print → Save as PDF.":
    "ينشئ تقرير HTML مستقلًا بنتائج التجربة المحددة ومقاييسها وملخص SHAP. افتحه ثم استخدم طباعة المتصفح → حفظ كـ PDF.",
  "Select experiment run...": "اختر تشغيل التجربة...",
  "Generate HTML report": "إنشاء تقرير HTML",
  "Download": "تنزيل",
  "REPORT": "تقرير",
  "Operational summary": "الملخص التشغيلي",
  "Cumulative energy": "الطاقة التراكمية",
  "Cumulative cost": "التكلفة التراكمية",
  "Cumulative carbon": "الكربون التراكمي",
  "Tariff / factor": "التعرفة / المعامل",
  "Energy savings": "توفير الطاقة",
  "Run ID": "رقم التشغيل",
  "Real-time anomaly / waste alerts": "تنبيهات الشذوذ والهدر المباشرة",
  "Latest detected issues from the live simulation state": "أحدث المشكلات المرصودة من حالة المحاكاة المباشرة",
  "No active anomaly alerts.": "لا توجد تنبيهات شذوذ نشطة.",
  "Recent experiments": "التجارب الأخيرة",
  "Persisted runs; download artifacts from Experiments page": "التشغيلات المحفوظة؛ تنزيل الملفات من صفحة التجارب",
  "Persisted runs; download artifacts from Experiments page.": "التشغيلات المحفوظة؛ تنزيل الملفات من صفحة التجارب.",
  "EXPERIMENTS": "التجارب",
  "Runs recorded": "التشغيلات المسجلة",
  "Name": "الاسم",
  "Trained model registry (latest)": "سجل النماذج المدربة (الأحدث)",
  "Promoted/registered models with metadata": "النماذج المُرقّاة/المسجلة مع بياناتها الوصفية",
  "Promoted/registered models with metadata.": "النماذج المُرقّاة/المسجلة مع بياناتها الوصفية.",
  "MODEL REGISTRY": "سجل النماذج",
  "Registered models": "النماذج المسجلة",
  "Horizon": "الأفق",
  "promoted": "مُرقّى",

  // Settings
  "APPEARANCE": "المظهر",
  "Theme": "المظهر",
  "Language": "اللغة",
  "Layout": "الاتجاه",
  "LTR": "من اليسار لليمين",
  "RTL": "من اليمين لليسار",
  "SIM ENGINE": "محرك المحاكاة",
  "Occupancy multiplier": "معامل الإشغال",
  "Random seed": "البذرة العشوائية",
  "Health": "حالة الخادم",
  "RUNTIME": "وقت التشغيل",
  "Active building": "المبنى النشط",
  "Registered buildings": "المبانٍ المسجلة",
  "Simulation step": "خطوة المحاكاة",
  "Endpoint:": "نقطة النهاية:",
  "Testcase:": "حالة الاختبار:",
  "3D BUILDER": "منشئ المباني 3D",
  "Parametric 3D Building Generator": "منشئ المباني ثلاثية الأبعاد البارامتري",
  "Current building configuration": "إعدادات المبنى الحالية",
  "Floors × rooms": "الطوابق × الغرف",
  "Total area": "المساحة الإجمالية",
  "Floor height": "ارتفاع الطابق",
  "Climate zone": "المنطقة المناخية",
  "Glazing U-value": "معامل الزجاج الحراري U",
  "Occupancy density": "كثافة الإشغال",
  "Generated assets": "الأصول المُنشأة",
  "3D geometry · zone sensors · RC thermal parameters": "هندسة 3D · حساسات المناطق · معاملات RC الحرارية",
  "Building Name": "اسم المبنى",
  "Climate Zone": "المنطقة المناخية",
  "1A Very Hot-Humid": "1A شديد الحرارة والرطوبة",
  "2B Hot-Dry": "2B حار جاف",
  "2B Hot-Dry (Cairo / Riyadh)": "2B حار جاف (القاهرة / الرياض)",
  "3A Warm-Humid": "3A دافئ رطب",
  "4A Mixed-Humid": "4A معتدل رطب",
  "5A Cool-Humid": "5A بارد رطب",
  "6A Cold-Humid": "6A شديد البرودة والرطوبة",
  "Total Area (m²)": "المساحة الإجمالية (م²)",
  "Floor Height (m)": "ارتفاع الطابق (م)",
  "Occupancy Density (m²/person)": "كثافة الإشغال (م²/شخص)",
  "Generate & Activate Building": "إنشاء وتفعيل المبنى",
  "Generating 3D Building...": "جارٍ إنشاء المبنى ثلاثي الأبعاد...",
  "Floors": "الطوابق",
  "Zones": "المناطق",
  "Area (m²)": "المساحة (م²)",
  "Climate": "المناخ",
  "Type": "النوع",
  "Actions": "الإجراءات",
  "Delete custom building": "حذف المبنى المخصص",

  // Error messages
  "Failed to load dashboard summary": "تعذّر تحميل ملخص لوحة التحكم",
  "Failed to load models": "تعذّر تحميل النماذج",
  "Failed to load experiments": "تعذّر تحميل التجارب",
  "Failed to load explainability data": "تعذّر تحميل بيانات التفسير",
  "Failed to generate report": "تعذّر إنشاء التقرير",
  "Report generation failed": "فشل إنشاء التقرير",
  "Training failed": "فشل التدريب",
  "Forecast failed": "فشل التوقع",
  "Experiment execution failed": "فشل تنفيذ التجربة",
  "Failed to compute optimization recommendations": "تعذّر حساب توصيات التحسين",
  "Failed to switch active controller": "تعذّر تبديل المتحكم النشط",
  "RL training failed": "فشل تدريب التعلم المعزز",
  "Failed to generate custom building": "تعذّر إنشاء المبنى المخصص",
  "Failed to delete building": "تعذّر حذف المبنى",
  "Failed to query backend health": "تعذّر الاستعلام عن حالة الخادم",
  "Failed to switch simulator": "تعذّر تبديل المحاكي",

  // Settings generator & dynamic labels
  "Create a custom multi-floor building with controllable floors, rooms, area, insulation, and climate zone — automatically generates 3D geometry, sensors, and RC thermal parameters.":
    "أنشئ مبنى مخصصًا متعدد الطوابق بالتحكم في الطوابق والغرف والمساحة والعزل والمنطقة المناخية — مع توليد هندسة 3D والحساسات ومعاملات RC الحرارية تلقائيًا.",
  "Multi-seed mode (mean ± std / 95% CI + significance)": "وضع البذور المتعددة (المتوسط ± الانحراف / فاصل ثقة 95% + الدلالة)",
  "Download JSON artifact": "تنزيل ملف JSON",
  "One-click HTML report": "تقرير HTML بنقرة واحدة",
  "Input×Gradient (channel-averaged across lookback window)":
    "Input×Gradient (متوسط القنوات عبر نافذة النظر السابقة)",
  "SHAP values quantify statistical feature contribution to the predictive model output relative to the training baseline; they indicate correlation learned by the model rather than direct physical causality.":
    "تُكمّم قيم SHAP المساهمة الإحصائية للخصائص في ناتج النموذج التنبؤي مقارنة بخط أساس التدريب؛ وتُظهر الارتباط الذي تعلّمه النموذج لا السببية الفيزيائية المباشرة.",
  "Control decision explanations show observed conditions, short-term thermal forecast, selected HVAC action, objective benefits, and comfort/energy trade-offs.":
    "تعرض تفسيرات قرارات التحكم الظروف المرصودة، والتوقع الحراري قصير المدى، وإجراء HVAC المختار، والفوائد الموضوعية، والمقايضات بين الراحة والطاقة.",

  // Feature documentation (Prediction page)
  "Outdoor dry-bulb temperature (°C)": "درجة حرارة الهواء الخارجي الجافة (°م)",
  "Outdoor relative humidity (%)": "الرطوبة النسبية الخارجية (%)",
  "Global horizontal solar irradiance (W/m²)": "الإشعاع الشمسي الأفقي الكلي (واط/م²)",
  "Total building occupant count": "إجمالي عدد سكان المبنى",
  "Building mean indoor air temperature (°C)": "متوسط درجة حرارة الهواء الداخلي (°م)",
  "Mean active HVAC zone setpoint (°C)": "متوسط نقطة ضبط مناطق HVAC النشطة (°م)",
  "Cyclical sine encoding of hour-of-day": "ترميز جيبي دوري لساعة اليوم",
  "Cyclical cosine encoding of hour-of-day": "ترميز جيبي تمام دوري لساعة اليوم",
  "Binary indicator (1 = Saturday/Sunday, 0 = weekday)": "مؤشر ثنائي (1 = السبت/الأحد، 0 = يوم عمل)",
  "Building energy consumption 15 minutes prior (kWh)": "استهلاك طاقة المبنى قبل 15 دقيقة (كيلوواط·ساعة)",
  "Building energy consumption 1 hour prior (kWh)": "استهلاك طاقة المبنى قبل ساعة واحدة (كيلوواط·ساعة)",
  "Mean indoor temperature 15 minutes prior (°C)": "متوسط الحرارة الداخلية قبل 15 دقيقة (°م)",
  "Trailing 1-hour mean energy consumption (kWh)": "متوسط استهلاك الطاقة خلال الساعة الماضية (كيلوواط·ساعة)",

  // Experiment titles (backend-provided)
  "EXP-1: Energy Prediction Model Benchmark": "EXP-1: معيارية نماذج توقع الطاقة",
  "EXP-2: Energy Consumption Reduction (RBC vs MPC vs RL)": "EXP-2: خفض استهلاك الطاقة (RBC مقابل MPC مقابل RL)",
  "EXP-3: Thermal Comfort Preservation & Violation Analysis": "EXP-3: الحفاظ على الراحة الحرارية وتحليل المخالفات",
  "EXP-4: Generalization to Unseen Building (Meridian Annex)": "EXP-4: التعميم على مبنى غير مرئي (ملحق Meridian)",
  "EXP-5: Weather Regime Stress Test": "EXP-5: اختبار الإجهاد لأنظمة الطقس",
  "EXP-6: Occupancy Variability Sensitivity": "EXP-6: حساسية تغير الإشغال",
  "EXP-7: Noisy & Missing Sensor Robustness": "EXP-7: المتانة أمام ضجيج الحساسات وفقدان البيانات",
  "EXP-8: Computational Latency & Control Stability": "EXP-8: زمن الحوسبة واستقرار التحكم",
  "EXP-9: BDG2 Real-Building Hourly Forecast Benchmark": "EXP-9: معيارية التوقع الساعي لمباني BDG2 الحقيقية",
  "EXP-10: BDG2 Zero/Few-Shot Transfer to Unseen Buildings": "EXP-10: نقل BDG2 بلا/بقليل من التدريب إلى مبانٍ جديدة",
  "EXP-11: SmartLivingEPC Indoor Temperature Benchmark": "EXP-11: معيارية الحرارة الداخلية لـ SmartLivingEPC",
  "EXP-12: BDG2 PatchTST Deep-Sequence Benchmark": "EXP-12: معيارية PatchTST للسلاسل العميقة على BDG2",
  "EXP-13: BDG2 Quantile Forecast Coverage": "EXP-13: تغطية التوقع الكمي على BDG2",
  "EXP-14: BDG2 SHAP Rank Stability": "EXP-14: استقرارية ترتيب SHAP على BDG2",
  "EXP-15: Confidence-Aware MPC Decision Gating": "EXP-15: بوابة قرارات MPC الواعية بدرجة الثقة",
  "EXP-16: BOPTEST Closed-Loop Control Validation": "EXP-16: التحقق من التحكم في الحلقة المغلقة عبر BOPTEST",
};

// Experiment catalog splits "EXP-N: Title" into separate React text nodes.
// Derive Arabic titles so either the whole label or the title segment translates.
const TITLE_AR: Record<string, string> = {};
for (const [key, value] of Object.entries(UI_AR)) {
  const m = key.match(/^EXP-\d+:\s*(.+)$/);
  if (m) TITLE_AR[m[1]] = value.replace(/^EXP-\d+:\s*/, "");
}

const PATTERN_RULES: Array<[RegExp, (m: RegExpMatchArray) => string]> = [
  [/^Step energy \(([\d.]+) kWh\) × tariff \(\$([\d.]+)\/kWh\)$/i,
    (m) => `طاقة الخطوة (${m[1]} كيلوواط·ساعة) × التعرفة ($${m[2]}/كيلوواط·ساعة)`],
  [/^Step energy \(([\d.]+) kWh\) × grid factor \(([\d.]+) kg\/kWh\)$/i,
    (m) => `طاقة الخطوة (${m[1]} كيلوواط·ساعة) × معامل الشبكة (${m[2]} كجم/كيلوواط·ساعة)`],
  [/^Tariff\s+(\$[\d.]+)\/kWh$/i, (m) => `التعرفة ${m[1]}/كيلوواط·ساعة`],
  [/^Grid\s+([\d.]+)\s+kg\/kWh$/i, (m) => `الشبكة ${m[1]} كجم/كيلوواط·ساعة`],
  [/^Run what-if/i, () => "تشغيل ماذا لو"],
  [/^Floor\s+(\d+)$/i, (m) => `الطابق ${m[1]}`],
  [/^Floors \(([\d–-]+)\):/i, (m) => `الطوابق (${m[1]}):`],
  [/^Rooms \/ Floor \(([\d–-]+)\):/i, (m) => `الغرف / الطابق (${m[1]}):`],
  [/^Glazing U-Value \((W\/m²K)\):/i, (m) => `معامل الزجاج U (${m[1]}):`],
  [/^Endpoint:\s*(.+?)\s*·\s*Testcase:\s*(.+)$/i, (m) => `نقطة النهاية: ${m[1]} · حالة الاختبار: ${m[2]}`],
  [/^Endpoint:\s*(.+)$/i, (m) => `نقطة النهاية: ${m[1]}`],
  [/^(\d+)\s+Cooling\s*\/\s*(\d+)\s+Heating\s*\/\s*(\d+)\s+Eco$/i, (m) => `${m[1]} تبريد / ${m[2]} تدفئة / ${m[3]} اقتصاد`],
  [/^(\d+)\s+Cooling$/i, (m) => `${m[1]} تبريد`],
  [/^(\d+)\s+Heating$/i, (m) => `${m[1]} تدفئة`],
  [/^Seed\(s\):\s*(.+)$/i, (m) => `البذور: ${m[1]}`],
  [/^Seed\(s\):\s*$/i, () => "البذور:"],
  [/^Data source:\s*(.+)$/i, (m) => `مصدر البيانات: ${m[1]}`],
  [/^Smart E3mar Operational & Research Report\s*-\s*(.+)$/i, (m) => `تقرير Smart E3mar التشغيلي والبحثي - ${m[1]}`],
  [/^(EXP-(\d+))\s+-\s+(.+?)\s+\((\d{1,2}\/\d{1,2}\/\d{4},[^)]*)\)$/i, (m) =>
    `EXP-${m[2]} - ${UI_AR[`EXP-${m[2]}: ${m[3]}`] ?? m[3]} (${m[4]})`],
  [/^(EXP-\d+)\s+-\s+(.+)$/i, (m) =>
    `${m[1]} - ${UI_AR[`${m[1]}: ${m[2]}`] ?? m[2]}`],
  [/^(comfortable|warning|critical|nominal|normal)$/i, (m) =>
    ({ comfortable: "مريح", warning: "تحذير", critical: "حرج", nominal: "طبيعي", normal: "طبيعي" }[m[1].toLowerCase()]!)],
  [/^(COOLING|HEATING|ECO_VENT|OFF|ECO)$/i, (m) =>
    ({ COOLING: "تبريد", HEATING: "تدفئة", ECO_VENT: "تهوية اقتصادية", OFF: "متوقف", ECO: "اقتصادي" }[m[1].toUpperCase()]!)],
  [/^(Reception|Office|Conference|Meeting|Hallway|Hvac Plant|Corridor|Lobby|Plant)$/i, (m) =>
    ({ Reception: "استقبال", Office: "مكتب", Conference: "قاعة مؤتمرات", Meeting: "غرفة اجتماعات", Hallway: "ممر", "Hvac Plant": "غرفة HVAC", Corridor: "ممر", Lobby: "ردهة", Plant: "غرفة خدمات" }[m[1]]!)],
  [/^(normal_weather|hot_weather|cold_weather|high_occupancy|low_occupancy|unexpected_temp_change|high_energy_demand)$/i, (m) =>
    ({ normal_weather: "طقس عادي", hot_weather: "طقس حار", cold_weather: "طقس بارد", high_occupancy: "إشغال مرتفع", low_occupancy: "إشغال منخفض", unexpected_temp_change: "تغير مفاجئ في الحرارة", high_energy_demand: "طلب طاقة مرتفع" }[m[1]]!)],

  // Explainability: controller decision rationale (backend-generated English)
  [/^MPC balanced ([\d.]+)-hour RC thermal drift \(projected ([\d.]+)°C\) and comfort bounds \[([^\]]+)\] via ([\d.]+)°C \(auto\)\.$/i,
    (m) => `وازن MPC بين الانجراف الحراري لنموذج RC خلال ${m[1]} ساعة (المتوقع ${m[2]}°م) ونطاق الراحة [${m[3]}] عبر ${m[4]}°م (تلقائي).`],
  [/^Zone unoccupied \((\d+)\/(\d+)\); MPC widened thermal band to ([\d.]+)°C \(auto\) to curb idle HVAC load\.$/i,
    (m) => `المنطقة غير مشغولة (${m[1]}/${m[2]})؛ وسّع MPC النطاق الحراري إلى ${m[3]}°م (تلقائي) للحد من حمل HVAC في وضع الخمول.`],
  [/^RC horizon estimate: ([\d.]+) kWh\/step vs ([\d.]+) kWh\/step static ([\d.]+)°C\.$/i,
    (m) => `تقدير أفق RC: ${m[1]} كيلوواط·ساعة/خطوة مقابل ${m[2]} كيلوواط·ساعة/خطوة عند ضبط ثابت ${m[3]}°م.`],
  [/^Allows temperature to float closer to comfort edge \(up to ([\d.]+)°C when occupied\) to reduce compressor runtime\.$/i,
    (m) => `يسمح للحرارة بالاقتراب من حد الراحة (حتى ${m[1]}°م عند الإشغال) لتقليل زمن تشغيل الضاغط.`],
  [/^(MPC|PPO|RBC)\s*·\s*([\d.]+)°C\s*\(auto\)$/i, (m) => `${m[1]} · ${m[2]}°م (تلقائي)`],
  [/^(\d+)h MPC ([\d.]+)°C$/i, (m) => `بعد ${m[1]} ساعة MPC ${m[2]}°م`],
];

let activeLang: Language = "en";
const originalText = new WeakMap<Text, string>();
const originalAttrs = new WeakMap<Element, Map<string, string>>();
const WATCHED_ATTRS = ["title", "placeholder", "aria-label", "alt"];
let observer: MutationObserver | null = null;
let scheduled = false;
let originalTitle: string | null = null;

function lookup(value: string): string | null {
  if (!value || !/[A-Za-z]/.test(value)) return null;
  const trimmed = value.trim();
  if (!trimmed) return null;
  const hit = UI_AR[trimmed] ?? UI_AR[value] ?? TITLE_AR[trimmed];
  let translated = hit;
  if (!translated) {
    for (const [re, fn] of PATTERN_RULES) {
      const m = trimmed.match(re);
      if (m) {
        translated = fn(m);
        break;
      }
    }
  }
  if (!translated || translated === value) return null;
  const lead = value.length - value.trimStart().length;
  const tail = value.length - value.trimEnd().length;
  return value.slice(0, lead) + translated + (tail ? value.slice(value.length - tail) : "");
}

function translateNode(node: Text, lang: Language) {
  const current = node.nodeValue ?? "";
  const raw = originalText.get(node) ?? current;
  if (lang === "ar") {
    const expected = lookup(raw);
    if (originalText.has(node) && current !== expected && current !== raw && current.trim()) {
      // React replaced the node's text with a fresh English string.
      const next = lookup(current);
      if (next && next !== current) {
        originalText.set(node, current);
        node.nodeValue = next;
      } else {
        originalText.delete(node);
      }
    } else if (expected && expected !== raw) {
      if (!originalText.has(node)) originalText.set(node, raw);
      if (node.nodeValue !== expected) node.nodeValue = expected;
    }
  } else if (originalText.has(node)) {
    const orig = originalText.get(node)!;
    if (node.nodeValue !== orig) node.nodeValue = orig;
    originalText.delete(node);
  }
}

function translateElement(el: Element, lang: Language) {
  for (const attr of WATCHED_ATTRS) {
    const raw = originalAttrs.get(el)?.get(attr) ?? el.getAttribute(attr);
    if (raw === null) continue;
    if (lang === "ar") {
      const next = lookup(raw);
      if (next && next !== raw) {
        if (!originalAttrs.has(el)) originalAttrs.set(el, new Map());
        originalAttrs.get(el)!.set(attr, raw);
        if (el.getAttribute(attr) !== next) el.setAttribute(attr, next);
      }
    } else {
      const entry = originalAttrs.get(el);
      if (entry?.has(attr)) {
        const orig = entry.get(attr)!;
        if (el.getAttribute(attr) !== orig) el.setAttribute(attr, orig);
        entry.delete(attr);
      }
    }
  }
}

function applyToSubtree(root: Node, lang: Language) {
  if (root.nodeType === Node.TEXT_NODE) {
    translateNode(root as Text, lang);
    return;
  }
  if (root.nodeType !== Node.ELEMENT_NODE) return;
  const el = root as Element;
  if (el.closest("[data-no-translate]") || ["SCRIPT", "STYLE", "NOSCRIPT"].includes(el.tagName)) return;
  translateElement(el, lang);
  const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
  let n: Node | null;
  while ((n = walker.nextNode())) {
    const text = n as Text;
    if (text.parentElement?.closest("[data-no-translate]")) continue;
    translateNode(text, lang);
  }
  // Nested elements with attributes (TreeWalker above only yields text nodes).
  const all = el.querySelectorAll("*");
  for (const child of all) translateElement(child, lang);
}

function runPass(lang: Language) {
  if (!document.body) return;
  observer?.disconnect();
  applyToSubtree(document.body, lang);
  if (lang === "ar") {
    if (originalTitle === null) originalTitle = document.title;
    document.title = lookup(originalTitle) ?? originalTitle;
  } else if (originalTitle !== null) {
    document.title = originalTitle;
    originalTitle = null;
  }
  observer?.observe(document.body, {
    childList: true,
    characterData: true,
    subtree: true,
    attributes: true,
    attributeFilter: WATCHED_ATTRS,
  });
}

function schedulePass() {
  if (scheduled) return;
  scheduled = true;
  queueMicrotask(() => {
    scheduled = false;
    runPass(activeLang);
  });
}

/** Enable live translation of hardcoded English labels (including portaled hover windows). */
export function setUiLanguage(lang: Language) {
  activeLang = lang;
  if (typeof document === "undefined") return;
  if (!observer) {
    observer = new MutationObserver(schedulePass);
  }
  runPass(lang);
}

/** Translate a hardcoded UI string when Arabic is active; otherwise return as-is. */
export function tr(text: string): string {
  return activeLang === "ar" ? (UI_AR[text] ?? text) : text;
}
