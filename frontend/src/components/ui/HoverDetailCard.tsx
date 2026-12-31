import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { clsx } from "clsx";
import { Info, MousePointerClick } from "lucide-react";
import { useApp } from "@/contexts/AppContext";

export type DetailTone = "blue" | "green" | "amber" | "red" | "slate";

export type HoverMetric = {
  label: string;
  value: React.ReactNode;
  tone?: DetailTone;
};

export type HoverDetailData = {
  title: string;
  subtitle?: string;
  badge?: string;
  metrics?: HoverMetric[];
  details?: Array<{ label: string; value: React.ReactNode }>;
  notes?: string[];
  bars?: Array<{ label: string; value: number; display?: string }>;
  footer?: string;
};

const TONE_TEXT: Record<DetailTone, string> = {
  blue: "text-blue-700 dark:text-blue-300",
  green: "text-emerald-700 dark:text-emerald-300",
  amber: "text-amber-700 dark:text-amber-300",
  red: "text-red-700 dark:text-red-300",
  slate: "text-slate-800 dark:text-slate-100",
};

const TONE_BAR: Record<DetailTone, string> = {
  blue: "bg-blue-500",
  green: "bg-emerald-500",
  amber: "bg-amber-500",
  red: "bg-red-500",
  slate: "bg-slate-500",
};

type Position = { x: number; y: number };

/**
 * Wraps any card/panel and shows a Power-BI style floating detail window on hover.
 * The window is portal-rendered above the app, clamped to the viewport, and never
 * intercepts pointer events so it cannot block clicks or cause hover flicker.
 */
export function HoverDetailCard({
  detail,
  children,
  className,
}: {
  detail: HoverDetailData;
  children: React.ReactNode;
  className?: string;
}) {
  const { isRtl } = useApp();
  const wrapRef = useRef<HTMLDivElement>(null);
  const popupRef = useRef<HTMLDivElement>(null);
  const timerRef = useRef<number | null>(null);
  const lastMoveRef = useRef<number>(0);
  const [anchor, setAnchor] = useState<Position | null>(null);
  const [pos, setPos] = useState<Position>({ x: 0, y: 0 });

  const clearTimer = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
      timerRef.current = null;
    }
  }, []);

  const hide = useCallback(() => {
    clearTimer();
    setAnchor(null);
  }, [clearTimer]);

  useEffect(() => {
    window.addEventListener("scroll", hide, true);
    window.addEventListener("resize", hide);
    window.addEventListener("blur", hide);
    return () => {
      clearTimer();
      window.removeEventListener("scroll", hide, true);
      window.removeEventListener("resize", hide);
      window.removeEventListener("blur", hide);
    };
  }, [hide, clearTimer]);

  const show = useCallback(
    (point: Position, delay = 110) => {
      clearTimer();
      timerRef.current = window.setTimeout(() => {
        setAnchor(point);
        setPos(point);
      }, delay);
    },
    [clearTimer]
  );

  const handleEnter = (e: React.MouseEvent<HTMLDivElement>) => {
    show({ x: e.clientX, y: e.clientY });
  };

  const handleMove = (e: React.MouseEvent<HTMLDivElement>) => {
    if (!anchor && timerRef.current === null) {
      // Recover if a scroll hid the window while the pointer stayed on the card.
      show({ x: e.clientX, y: e.clientY }, 80);
      return;
    }
    const now = Date.now();
    if (now - lastMoveRef.current < 28) return;
    lastMoveRef.current = now;
    if (anchor) setPos({ x: e.clientX, y: e.clientY });
  };

  const handleFocus = () => {
    const rect = wrapRef.current?.getBoundingClientRect();
    if (rect) show({ x: rect.left + Math.min(rect.width / 2, 260), y: rect.top + 40 }, 0);
  };

  // Clamp the floating window inside the visible viewport once its size is known.
  useLayoutEffect(() => {
    if (!anchor || !popupRef.current) return;
    const el = popupRef.current;
    const rect = el.getBoundingClientRect();
    const margin = 12;
    const gap = 18;
    let x = pos.x + gap;
    if (isRtl) x = pos.x - rect.width - gap;
    if (x + rect.width > window.innerWidth - margin) x = pos.x - rect.width - gap;
    if (x < margin) x = Math.min(pos.x + gap, window.innerWidth - rect.width - margin);
    x = Math.max(margin, Math.min(x, window.innerWidth - rect.width - margin));

    let y = pos.y + gap;
    if (y + rect.height > window.innerHeight - margin) y = pos.y - rect.height - gap;
    y = Math.max(margin, Math.min(y, window.innerHeight - rect.height - margin));

    el.style.left = `${Math.round(x)}px`;
    el.style.top = `${Math.round(y)}px`;
  }, [anchor, pos, isRtl]);

  const maxBar = detail.bars?.length
    ? Math.max(...detail.bars.map((b) => Math.abs(b.value) || 0), 1)
    : 1;

  const popup = anchor
    ? createPortal(
        <div
          ref={popupRef}
          role="tooltip"
          dir={isRtl ? "rtl" : "ltr"}
          className="pointer-events-none fixed z-[9999] w-[min(370px,calc(100vw-24px))] overflow-hidden rounded-xl border border-slate-300/90 bg-white/98 text-start shadow-2xl ring-1 ring-black/10 backdrop-blur dark:border-slate-600/80 dark:bg-[#0e1728]/98 dark:ring-white/10"
          style={{ left: -9999, top: -9999 }}
        >
          <div className="flex items-start gap-2.5 border-b border-slate-200 bg-slate-50 px-3.5 py-2.5 dark:border-slate-700/70 dark:bg-slate-800/60">
            <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-blue-500/15 text-blue-600 dark:text-blue-300">
              <Info className="h-3.5 w-3.5" />
            </span>
            <div className="min-w-0 flex-1">
              <div className="text-sm font-semibold leading-snug text-slate-900 dark:text-white">
                {detail.title}
              </div>
              {detail.subtitle && (
                <div className="mt-0.5 text-xs leading-snug text-slate-500 dark:text-slate-400">
                  {detail.subtitle}
                </div>
              )}
            </div>
            {detail.badge && (
              <span className="shrink-0 rounded-full border border-blue-500/30 bg-blue-500/10 px-2 py-0.5 text-[11px] font-semibold text-blue-700 dark:text-blue-300">
                {detail.badge}
              </span>
            )}
          </div>

          <div className="max-h-[62vh] space-y-3 overflow-hidden px-3.5 py-3 text-xs">
            {detail.metrics && detail.metrics.length > 0 && (
              <div className="grid grid-cols-2 gap-2">
                {detail.metrics.map((m, i) => (
                  <div
                    key={i}
                    className="rounded-lg border border-slate-200/80 bg-slate-50/80 px-2.5 py-2 dark:border-slate-700/60 dark:bg-slate-800/50"
                  >
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">{m.label}</div>
                    <div
                      className={clsx(
                        "mt-0.5 break-words text-sm font-bold leading-snug",
                        TONE_TEXT[m.tone || "slate"]
                      )}
                    >
                      {m.value}
                    </div>
                  </div>
                ))}
              </div>
            )}

            {detail.details && detail.details.length > 0 && (
              <div className="divide-y divide-slate-100 dark:divide-slate-700/50">
                {detail.details.map((d, i) => (
                  <div key={i} className="flex flex-col gap-0.5 py-1.5 first:pt-0 last:pb-0">
                    <span className="text-[11px] font-medium uppercase tracking-wide text-slate-400 dark:text-slate-500">
                      {d.label}
                    </span>
                    <span className="break-words leading-relaxed text-slate-800 dark:text-slate-100">
                      {d.value}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {detail.notes && detail.notes.length > 0 && (
              <div className="space-y-1.5">
                {detail.notes.map((n, i) => (
                  <p key={i} className="break-words leading-relaxed text-slate-600 dark:text-slate-300">
                    {n}
                  </p>
                ))}
              </div>
            )}

            {detail.bars && detail.bars.length > 0 && (
              <div className="space-y-2 rounded-lg border border-slate-200/80 bg-slate-50/60 p-2.5 dark:border-slate-700/60 dark:bg-slate-800/40">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Breakdown
                </div>
                {detail.bars.map((b, i) => (
                  <div key={i} className="space-y-0.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate text-slate-700 dark:text-slate-200">{b.label}</span>
                      <span className="shrink-0 font-mono font-semibold text-slate-800 dark:text-slate-100">
                        {b.display ?? b.value}
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                      <div
                        className={clsx("h-full rounded-full", TONE_BAR[(["blue", "green", "amber", "red"] as DetailTone[])[i % 4]])}
                        style={{ width: `${Math.max(3, (Math.abs(b.value) / maxBar) * 100)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-1.5 border-t border-slate-200 bg-slate-50 px-3.5 py-1.5 text-[11px] text-slate-500 dark:border-slate-700/70 dark:bg-slate-800/60 dark:text-slate-400">
            <MousePointerClick className="h-3 w-3" />
            {detail.footer || "Full details · Interactive preview"}
          </div>
        </div>,
        document.body
      )
    : null;

  return (
    <div
      ref={wrapRef}
      tabIndex={0}
      onMouseEnter={handleEnter}
      onMouseMove={handleMove}
      onMouseLeave={hide}
      onFocus={handleFocus}
      onBlur={hide}
      className={clsx("focus:outline-none", className)}
    >
      {children}
      {popup}
    </div>
  );
}
