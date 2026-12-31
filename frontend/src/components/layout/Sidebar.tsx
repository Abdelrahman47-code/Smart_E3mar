import React from "react";
import { clsx } from "clsx";
import {
  Activity,
  Box,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  FileSpreadsheet,
  FlaskConical,
  Home,
  Languages,
  LayoutDashboard,
  LineChart,
  Moon,
  Settings,
  Sliders,
  Sun,
} from "lucide-react";
import { useApp } from "@/contexts/AppContext";
import type { NavPage } from "@/types/api";

export function Sidebar({
  activePage,
  onSelect,
  collapsed,
  onToggleCollapse,
}: {
  activePage: NavPage;
  onSelect: (page: NavPage) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
}) {
  const { theme, toggleTheme, toggleLang, t, isRtl } = useApp();

  const NAV_ITEMS: Array<{ id: NavPage; label: string; icon: React.ReactNode }> = [
    { id: "home", label: t.nav.home, icon: <Home className="h-4 w-4" /> },
    { id: "overview", label: t.nav.overview, icon: <LayoutDashboard className="h-4 w-4" /> },
    { id: "twin", label: t.nav.twin, icon: <Box className="h-4 w-4" /> },
    { id: "prediction", label: t.nav.prediction, icon: <LineChart className="h-4 w-4" /> },
    { id: "optimization", label: t.nav.optimization, icon: <Sliders className="h-4 w-4" /> },
    { id: "monitoring", label: t.nav.monitoring, icon: <Activity className="h-4 w-4" /> },
    { id: "explainability", label: t.nav.explainability, icon: <BrainCircuit className="h-4 w-4" /> },
    { id: "experiments", label: t.nav.experiments, icon: <FlaskConical className="h-4 w-4" /> },
    { id: "reports", label: t.nav.reports, icon: <FileSpreadsheet className="h-4 w-4" /> },
    { id: "settings", label: t.nav.settings, icon: <Settings className="h-4 w-4" /> },
  ];

  const CollapseIcon = isRtl
    ? collapsed
      ? ChevronLeft
      : ChevronRight
    : collapsed
    ? ChevronRight
    : ChevronLeft;

  return (
    <aside
      className={clsx(
        "flex shrink-0 flex-col border-e border-borderSubtle bg-sidebar transition-all duration-200",
        collapsed ? "w-16" : "w-64"
      )}
    >
      <div className="flex h-16 items-center justify-between border-b border-borderSubtle px-3">
        <button
          type="button"
          onClick={() => onSelect("home")}
          className="flex items-center gap-2 overflow-hidden rounded-md text-start"
          title="Smart E3mar Home"
        >
          {collapsed ? (
            <img
              src="/favicon.png"
              alt="Smart E3mar"
              className="h-8 w-8 shrink-0 rounded-md bg-white object-contain p-0.5 ring-1 ring-slate-200"
            />
          ) : (
            <div className="rounded-md bg-white px-2 py-1 ring-1 ring-slate-200/80 dark:ring-slate-700/60">
              <img
                src="/logo.png"
                alt="Smart E3mar"
                className="h-8 w-auto max-w-[148px] object-contain"
              />
            </div>
          )}
        </button>
        <button
          type="button"
          onClick={onToggleCollapse}
          aria-label="Toggle sidebar"
          className="rounded p-1 text-slate-500 hover:bg-slate-100 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-[#162033] dark:hover:text-slate-200"
        >
          <CollapseIcon className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 p-2.5">
        {NAV_ITEMS.map((item) => {
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelect(item.id)}
              title={collapsed ? item.label : undefined}
              className={clsx(
                "flex w-full items-center gap-2.5 rounded-md border px-3 py-2.5 text-start text-sm font-medium transition-colors",
                active
                  ? "border-blue-500/30 bg-blue-600/10 text-blue-700 dark:bg-blue-600/15 dark:text-blue-300"
                  : "border-transparent text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-[#131d30] dark:hover:text-slate-200"
              )}
            >
              <span className="shrink-0">{item.icon}</span>
              {!collapsed && <span className="truncate">{item.label}</span>}
            </button>
          );
        })}
      </nav>

      <div className="border-t border-borderSubtle p-2.5 space-y-2">
        <div className={clsx("flex gap-1.5", collapsed ? "flex-col" : "flex-row")}>
          <button
            type="button"
            onClick={toggleTheme}
            title={theme === "dark" ? t.topbar.lightMode : t.topbar.darkMode}
            className="flex flex-1 items-center justify-center gap-1.5 rounded-md border border-borderControl bg-panelElevated px-2 py-1.5 text-sm font-medium text-slate-700 transition-colors hover:opacity-90 dark:text-slate-200"
          >
            {theme === "dark" ? (
              <>
                <Sun className="h-3.5 w-3.5 shrink-0 text-amber-400" />
                {!collapsed && <span className="truncate">{t.topbar.lightMode}</span>}
              </>
            ) : (
              <>
                <Moon className="h-3.5 w-3.5 shrink-0 text-blue-600" />
                {!collapsed && <span className="truncate">{t.topbar.darkMode}</span>}
              </>
            )}
          </button>

          <button
            type="button"
            onClick={toggleLang}
            title={t.topbar.switchLang}
            className="flex items-center justify-center gap-1.5 rounded-md border border-borderControl bg-panelElevated px-3 py-2 text-sm font-medium text-slate-700 transition-colors hover:opacity-90 dark:text-slate-200"
          >
            <Languages className="h-3.5 w-3.5 shrink-0 text-blue-500" />
            {!collapsed && <span>{t.topbar.switchLang}</span>}
          </button>
        </div>

        {!collapsed && (
          <div className="px-1 text-sm text-slate-500">
            <div className="font-medium text-slate-700 dark:text-slate-400">{t.platformVersion}</div>
            <div className="mt-0.5">{t.platformPillars}</div>
          </div>
        )}
      </div>
    </aside>
  );
}
