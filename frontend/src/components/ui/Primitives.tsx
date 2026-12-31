import React from "react";
import { clsx } from "clsx";
import { AlertTriangle } from "lucide-react";
import {
  HoverDetailCard,
  type DetailTone,
  type HoverDetailData,
} from "@/components/ui/HoverDetailCard";

export type { HoverDetailData };

const ACCENT_BORDER: Record<DetailTone, string> = {
  blue: "border-s-2 border-s-blue-500",
  green: "border-s-2 border-s-emerald-500",
  amber: "border-s-2 border-s-amber-500",
  red: "border-s-2 border-s-red-500",
  slate: "border-s-2 border-s-slate-400",
};

export function Panel({
  children,
  className,
  detail: _detail,
}: {
  children: React.ReactNode;
  className?: string;
  /** @deprecated Hover details are shown only on insight/KPI cards, not panels. */
  detail?: HoverDetailData;
}) {
  return (
    <div
      className={clsx(
        "rounded-xl border border-borderSubtle bg-panel p-5 shadow-sm ring-1 ring-black/5 dark:shadow-none dark:ring-white/5",
        className
      )}
    >
      {children}
    </div>
  );
}

export function PanelHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h3 className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100">
          {title}
        </h3>
        {subtitle && (
          <p className="mt-1 text-sm leading-relaxed text-slate-500 dark:text-slate-400">{subtitle}</p>
        )}
      </div>
      {action && <div>{action}</div>}
    </div>
  );
}

type BadgeTone = "blue" | "green" | "amber" | "red" | "slate";

const TONE_CLASSES: Record<BadgeTone, string> = {
  blue: "border-blue-500/30 bg-blue-500/10 text-blue-700 dark:text-blue-300",
  green: "border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  amber: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300",
  red: "border-red-500/30 bg-red-500/10 text-red-700 dark:text-red-300",
  slate: "border-slate-300 dark:border-slate-600/40 bg-slate-100 dark:bg-slate-800/70 text-slate-700 dark:text-slate-300",
};

export function StatusBadge({
  children,
  tone = "slate",
}: {
  children: React.ReactNode;
  tone?: BadgeTone;
}) {
  return (
    <span
      className={clsx(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-semibold",
        TONE_CLASSES[tone]
      )}
    >
      {children}
    </span>
  );
}

export function KpiCard({
  label,
  value,
  subvalue,
  icon,
  tone = "blue",
  detail,
}: {
  label: string;
  value: string;
  subvalue?: string;
  icon: React.ReactNode;
  tone?: BadgeTone;
  detail?: Partial<HoverDetailData>;
}) {
  const iconTone: Record<BadgeTone, string> = {
    blue: "text-blue-600 dark:text-blue-400 bg-blue-500/10",
    green: "text-emerald-600 dark:text-emerald-400 bg-emerald-500/10",
    amber: "text-amber-600 dark:text-amber-400 bg-amber-500/10",
    red: "text-red-600 dark:text-red-400 bg-red-500/10",
    slate: "text-slate-600 dark:text-slate-300 bg-slate-500/10 dark:bg-slate-700/30",
  };
  const hoverData: HoverDetailData = {
    title: detail?.title || label,
    subtitle: detail?.subtitle || subvalue,
    badge: detail?.badge || "LIVE KPI",
    metrics: detail?.metrics || [{ label, value, tone }],
    details: detail?.details,
    notes: detail?.notes,
    bars: detail?.bars,
    footer: detail?.footer || "Hover any card to inspect full data",
  };
  return (
    <HoverDetailCard detail={hoverData}>
      <Panel className="flex h-full items-start justify-between gap-4 p-5">
        <div className="min-w-0">
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">{label}</p>
          <p className="mt-2 break-words text-xl font-bold leading-tight tracking-tight text-slate-900 dark:text-white sm:text-2xl">
            {value}
          </p>
          {subvalue && (
            <p className="mt-1.5 break-words text-sm leading-snug text-slate-500 dark:text-slate-400">
              {subvalue}
            </p>
          )}
        </div>
        <div
          className={clsx(
            "flex h-11 w-11 shrink-0 items-center justify-center rounded-xl",
            iconTone[tone]
          )}
        >
          {icon}
        </div>
      </Panel>
    </HoverDetailCard>
  );
}

/** Insight card with full visible text + Power-BI style hover detail window. */
export function InsightCard({
  title,
  metric,
  desc,
  icon,
  tone = "blue",
  detail,
  className,
}: {
  title: string;
  metric?: string;
  desc: string;
  icon?: React.ReactNode;
  tone?: DetailTone;
  detail?: HoverDetailData;
  className?: string;
}) {
  const hoverData: HoverDetailData = detail || {
    title,
    badge: metric,
    notes: [desc],
  };
  return (
    <HoverDetailCard detail={hoverData}>
      <div
        className={clsx(
          "flex h-full flex-col rounded-xl border border-borderSubtle bg-panel p-5 shadow-sm ring-1 ring-black/5 dark:shadow-none dark:ring-white/5",
          ACCENT_BORDER[tone],
          className
        )}
      >
        {(icon || metric) && (
          <div className="flex flex-wrap items-start justify-between gap-3">
            {icon && (
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-slate-100 dark:bg-slate-800">
                {icon}
              </div>
            )}
            {metric && (
              <span className="rounded-full bg-blue-500/10 px-3 py-1 font-mono text-xs font-semibold text-blue-700 dark:text-blue-300">
                {metric}
              </span>
            )}
          </div>
        )}
        <h3 className={clsx("font-semibold text-slate-900 dark:text-white", (icon || metric) ? "mt-4 text-lg" : "text-base")}>
          {title}
        </h3>
        <p className="mt-2 break-words text-sm leading-relaxed text-slate-600 dark:text-slate-300">
          {desc}
        </p>
      </div>
    </HoverDetailCard>
  );
}

export function ActionButton({
  children,
  onClick,
  disabled,
  variant = "secondary",
  className,
}: {
  children: React.ReactNode;
  onClick?: () => void;
  disabled?: boolean;
  variant?: "primary" | "secondary" | "danger" | "success";
  className?: string;
}) {
  const styles = {
    primary: "bg-blue-600 hover:bg-blue-500 text-white border-blue-500 shadow-sm",
    secondary:
      "bg-slate-100 hover:bg-slate-200 text-slate-800 border-slate-300 dark:bg-[#162033] dark:hover:bg-[#1d2b44] dark:text-slate-200 dark:border-[#283956]",
    danger:
      "bg-red-500/10 hover:bg-red-500/20 text-red-700 dark:text-red-300 border-red-500/40",
    success:
      "bg-emerald-500/15 hover:bg-emerald-500/25 text-emerald-700 dark:text-emerald-300 border-emerald-500/40",
  };
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={clsx(
        "inline-flex items-center justify-center gap-2 rounded-lg border px-4 py-2 text-sm font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50",
        styles[variant],
        className
      )}
    >
      {children}
    </button>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3.5 text-sm text-red-700 dark:text-red-200">
      <AlertTriangle className="h-5 w-5 shrink-0 text-red-500 dark:text-red-400" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({ title, description }: { title: string; description: string }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-borderControl bg-subpanel px-6 py-12 text-center">
      <p className="text-base font-semibold text-slate-800 dark:text-slate-200">{title}</p>
      <p className="mt-2 max-w-lg text-sm leading-relaxed text-slate-500 dark:text-slate-400">{description}</p>
    </div>
  );
}
