import {
  ArrowRight,
  Box,
  BrainCircuit,
  Database,
  FileText,
  FlaskConical,
  LayoutDashboard,
  LineChart,
  ShieldCheck,
  Sliders,
} from "lucide-react";
import { useApp } from "@/contexts/AppContext";
import type { NavPage, SimulationState } from "@/types/api";
import { InsightCard, StatusBadge } from "@/components/ui/Primitives";

export function HomePage({
  onNavigate,
  simState,
  connected,
}: {
  onNavigate: (page: NavPage) => void;
  simState: SimulationState | null;
  connected: boolean;
}) {
  const { isRtl } = useApp();

  const highlights = isRtl
    ? [
        {
          icon: <LineChart className="h-6 w-6 text-emerald-600 dark:text-emerald-400" />,
          title: "تنبؤ الطاقة بالذكاء الاصطناعي",
          metric: "R² = 0.9886 (1h) · 0.9519 (24h)",
          desc: "توقع استهلاك الكهرباء ودرجات الحرارة الداخلية عبر نماذج XGBoost وRidge وPatchTST على بيانات مباني حقيقية (BDG2 وSmartLivingEPC).",
        },
        {
          icon: <Sliders className="h-6 w-6 text-blue-600 dark:text-blue-400" />,
          title: "التحكم الذكي والطاقة",
          metric: "−7.32% طاقة · −98.4% عدم راحة",
          desc: "مقارنة عملية بين التحكم القاعدي (RBC) والتحكم التنبؤي (MPC) والتعلم المعزز (PPO) داخل محاكاة RC وBOPTEST المعتمد.",
        },
        {
          icon: <BrainCircuit className="h-6 w-6 text-teal-600 dark:text-teal-400" />,
          title: "التفسير ونقل المعرفة",
          metric: "−55.1% خطأ نقل · SHAP = 0.958",
          desc: "نقل النماذج لمبانٍ غير مُدرَّبة مسبقًا (Zero-Shot) مع استقرارية تفسيرات SHAP وفواصل ثقة Conformal بنسبة 95%.",
        },
      ]
    : [
        {
          icon: <LineChart className="h-6 w-6 text-emerald-600 dark:text-emerald-400" />,
          title: "Predictive AI",
          metric: "R² = 0.9886 (1h) · 0.9519 (24h)",
          desc: "Multi-horizon electricity and indoor-temperature forecasting using XGBoost, Ridge, and PatchTST evaluated on real BDG2 and SmartLivingEPC data.",
        },
        {
          icon: <Sliders className="h-6 w-6 text-blue-600 dark:text-blue-400" />,
          title: "Prescriptive HVAC Control",
          metric: "−7.32% energy · −98.4% discomfort",
          desc: "Comfort-constrained closed-loop comparison of Rule-Based Control (RBC), Model Predictive Control (MPC), and PPO inside Local RC and Dockerized BOPTEST.",
        },
        {
          icon: <BrainCircuit className="h-6 w-6 text-teal-600 dark:text-teal-400" />,
          title: "Explainability & Transfer",
          metric: "−55.1% transfer error · SHAP = 0.958",
          desc: "Zero-shot transfer to unseen buildings, conformal 95% prediction intervals, cross-site SHAP stability, and PatchTST Input×Gradient attribution.",
        },
      ];

  const dataSources = [
    {
      name: "BDG2 Real Meters",
      meta: "43 office meters · 11 sites · 746,429 hrs · CC BY 4.0",
      role: isRtl ? "التنبؤ ونقل المعرفة وعدم اليقين" : "Forecasting, transfer & uncertainty",
    },
    {
      name: "SmartLivingEPC (2025)",
      meta: "6 real buildings · Temp, CO₂, Humidity · 26,199 hrs",
      role: isRtl ? "توقع درجات الحرارة الداخلية الحقيقية" : "Real indoor temperature forecasting",
    },
    {
      name: "BOPTEST (Docker :5000)",
      meta: "IBPSA Project 1 · Modelica/FMU physics · 12 testcases",
      role: isRtl ? "التحكم التدفقي المغلق" : "Counterfactual closed-loop HVAC control",
    },
  ];

  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6">
      {/* Images shown normally — no absolute overlays, nothing on top of them */}
      <div className="overflow-hidden rounded-2xl border border-borderSubtle bg-panel shadow-sm">
        <img
          src="/bg.png"
          alt="Smart E3mar visual overview"
          className="block h-auto w-full object-contain"
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-borderSubtle bg-panel px-6 py-4 shadow-sm">
        <img
          src="/logo.png"
          alt="Smart E3mar Logo"
          className="h-14 w-auto object-contain"
        />
        <StatusBadge tone={connected ? "green" : "amber"}>
          <span className={`h-2.5 w-2.5 rounded-full ${connected ? "bg-emerald-500" : "bg-amber-400"}`} />
          {connected
            ? isRtl
              ? "المنصة متصلة · المحاكاة والبيانات جاهزة"
              : "Platform Connected · Live WS & Real-Data Engine Ready"
            : isRtl
            ? "جاري الاتصال بالخادم (port 8000)"
            : "Connecting to FastAPI backend (port 8000)"}
        </StatusBadge>
      </div>

      {/* Intro + actions (below the images) */}
      <div className="rounded-2xl border border-borderSubtle bg-panel p-6 shadow-sm">
        <div className="max-w-4xl space-y-4">
          <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700 dark:text-emerald-400">
            {isRtl ? "منصة بحثية عملية للذكاء الاصطناعي" : "Applied AI Research Platform"}
          </p>
          <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white sm:text-4xl">
            {isRtl
              ? "إطار ذكي قابل للتفسير ونقل المعرفة لتحسين طاقة المباني الذكية"
              : "An Explainable, Transferable AI Framework for Predictive Smart-Building Energy Optimization"}
          </h1>
          <p className="text-base leading-relaxed text-slate-700 dark:text-slate-300">
            {isRtl
              ? "منصة بحثية متكاملة تجمع بين التنبؤ بالطاقة ودرجات الحرارة، ونقل النماذج لمبانٍ جديدة، وتفسير القرارات (SHAP)، والتحكم الذكي في HVAC داخل توأم رقمي ثلاثي الأبعاد تفاعلي."
              : "A reproducible applied-AI research platform uniting energy & indoor-temperature forecasting, cross-building transfer learning, calibrated uncertainty, explainable AI, and closed-loop HVAC optimization inside an interactive 3D Digital Twin."}
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <button
              type="button"
              onClick={() => onNavigate("overview")}
              className="inline-flex items-center gap-2 rounded-lg bg-[#0f2b4c] px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#173e6c] dark:bg-emerald-600 dark:hover:bg-emerald-500"
            >
              <LayoutDashboard className="h-5 w-5" />
              {isRtl ? "فتح لوحة التحكم" : "Open Live Dashboard"}
              <ArrowRight className={`h-4 w-4 ${isRtl ? "rotate-180" : ""}`} />
            </button>
            <button
              type="button"
              onClick={() => onNavigate("twin")}
              className="inline-flex items-center gap-2 rounded-lg border border-emerald-600/30 bg-white px-5 py-3 text-sm font-semibold text-emerald-800 shadow-sm transition hover:bg-emerald-50 dark:bg-slate-800 dark:text-emerald-300 dark:hover:bg-slate-700"
            >
              <Box className="h-5 w-5" />
              {isRtl ? "استكشاف التوأم الرقمي 3D" : "Explore 3D Digital Twin"}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("settings")}
              className="inline-flex items-center gap-2 rounded-lg border border-blue-600/30 bg-blue-50 px-5 py-3 text-sm font-semibold text-blue-800 shadow-sm transition hover:bg-blue-100 dark:bg-blue-950/30 dark:text-blue-300 dark:hover:bg-blue-950/50"
            >
              <Sliders className="h-5 w-5" />
              {isRtl ? "إنشاء / تخصيص مبنى (Layout)" : "Create / Layout Building"}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("experiments")}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm font-medium text-slate-800 shadow-sm transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              <FlaskConical className="h-5 w-5" />
              {isRtl ? "التجارب (EXP-1..16)" : "Experiments (EXP-1–16)"}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("reports")}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-4 py-3 text-sm font-medium text-slate-800 shadow-sm transition hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
            >
              <FileText className="h-5 w-5" />
              {isRtl ? "تحميل التقارير" : "Download Reports"}
            </button>
          </div>

          {simState && (
            <div className="mt-2 grid grid-cols-1 gap-3 rounded-xl border border-borderSubtle bg-subpanel p-4 text-sm text-slate-700 dark:text-slate-300 sm:grid-cols-3">
              <div>
                <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Building</div>
                <div className="mt-1 font-semibold text-slate-900 dark:text-white">{simState.building_code}</div>
              </div>
              <div>
                <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Controller</div>
                <div className="mt-1 font-semibold uppercase text-slate-900 dark:text-white">{simState.controller_type}</div>
              </div>
              <div>
                <div className="text-xs font-medium uppercase tracking-wide text-slate-500">Avg Indoor Temp</div>
                <div className="mt-1 font-semibold text-slate-900 dark:text-white">{simState.avg_indoor_temp_c.toFixed(1)} °C</div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* 3 AI Pillars (below images & intro) */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {highlights.map((h, i) => (
          <InsightCard
            key={i}
            icon={h.icon}
            metric={h.metric}
            title={h.title}
            desc={h.desc}
            tone={(["blue", "green", "amber"] as const)[i]}
            detail={{
              title: h.title,
              badge: h.metric,
              notes: [h.desc],
              details:
                i === 0
                  ? [
                      { label: "Models", value: "XGBoost · Ridge · PatchTST" },
                      { label: "Datasets", value: "BDG2 (43 office meters) · SmartLivingEPC (6 real buildings)" },
                      { label: "Horizons", value: "1h and 24h ahead" },
                    ]
                  : i === 1
                  ? [
                      { label: "Controllers", value: "RBC · MPC · PPO" },
                      { label: "Simulation", value: "Local RC model · Dockerized BOPTEST (Modelica/FMU)" },
                      { label: "Constraints", value: "Occupant comfort band and tariff/carbon optimization" },
                    ]
                  : [
                      { label: "Methods", value: "SHAP · Conformal 95% prediction intervals · Input×Gradient" },
                      { label: "Transfer", value: "Zero-shot transfer to unseen buildings" },
                      { label: "Stability", value: "Cross-site SHAP agreement = 0.958" },
                    ],
            }}
          />
        ))}
      </div>

      {/* Real Datasets & Validation Strip */}
      <div className="rounded-2xl border border-borderSubtle bg-panel p-5 shadow-sm">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
            <Database className="h-5 w-5 text-blue-600 dark:text-blue-400" />
            {isRtl ? "البيانات الحقيقية وبيئات المحاكاة المعتمدة" : "Verified Real Datasets & Simulation Backends"}
          </div>
          <div className="inline-flex items-center gap-2 text-sm text-emerald-700 dark:text-emerald-300">
            <ShieldCheck className="h-4 w-4" />
            {isRtl ? "تشغيل محلي بالكامل · بيانات مفتوحة · بدون API مدفوع" : "100% Local · Open Data · Zero Paid APIs"}
          </div>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          {dataSources.map((ds) => (
            <div
              key={ds.name}
              className="rounded-xl border border-slate-200/80 bg-slate-50/80 p-4 dark:border-slate-700/60 dark:bg-slate-800/50"
            >
              <div className="text-base font-semibold text-slate-900 dark:text-white">{ds.name}</div>
              <div className="mt-1 font-mono text-xs text-slate-500 dark:text-slate-400">{ds.meta}</div>
              <div className="mt-2 text-sm text-slate-700 dark:text-slate-300">{ds.role}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
