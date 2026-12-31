import { useMemo, useState } from "react";
import { useApp } from "@/contexts/AppContext";
import type { SimulationState } from "@/types/api";
import { Panel, PanelHeader, StatusBadge } from "@/components/ui/Primitives";

export function MonitoringPage({ simState }: { simState: SimulationState | null }) {
  const { t } = useApp();
  const [floorFilter, setFloorFilter] = useState<number | "all">("all");
  const [onlyWaste, setOnlyWaste] = useState(false);

  const zones = useMemo(() => {
    let list = simState?.zones || [];
    if (floorFilter !== "all") list = list.filter((z) => z.floor === floorFilter);
    if (onlyWaste) list = list.filter((z) => z.waste_detected);
    return list;
  }, [simState?.zones, floorFilter, onlyWaste]);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-lg font-semibold text-slate-900 dark:text-white">{t.monitoring.title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">{t.monitoring.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {(["all", 1, 2, 3] as const).map((fl) => (
            <button
              key={String(fl)}
              type="button"
              onClick={() => setFloorFilter(fl)}
              className={`rounded-md border px-2.5 py-1 text-sm font-medium ${
                floorFilter === fl
                  ? "border-blue-500 bg-blue-600/15 text-blue-700 dark:bg-blue-600/20 dark:text-blue-300"
                  : "border-borderControl bg-panelElevated text-slate-600 dark:text-slate-400"
              }`}
            >
              {fl === "all" ? t.monitoring.allFloors : `${t.monitoring.floor} ${fl}`}
            </button>
          ))}
          <label className="ms-2 inline-flex cursor-pointer items-center gap-1.5 text-sm text-amber-700 dark:text-amber-300">
            <input
              type="checkbox"
              checked={onlyWaste}
              onChange={(e) => setOnlyWaste(e.target.checked)}
              className="accent-amber-500"
            />
            {t.monitoring.wasteOnly}
          </label>
        </div>
      </div>

      <Panel
        detail={{
          title: t.monitoring.matrixTitle,
          subtitle: `${zones.length} ${t.monitoring.zonesCount} · ${t.monitoring.violationsText}: ${simState?.comfort_violations_count ?? 0}`,
          badge: "ZONE MATRIX",
          metrics: [
            { label: "Zones shown", value: String(zones.length), tone: "blue" },
            { label: "Comfort violations", value: String(simState?.comfort_violations_count ?? 0), tone: "amber" },
            { label: "Waste alerts", value: String(zones.filter((z) => z.waste_detected).length), tone: "red" },
            { label: "Total energy", value: `${zones.reduce((s, z) => s + (z.energy_kwh || 0), 0).toFixed(3)} kWh`, tone: "green" },
          ],
          bars: [...zones]
            .sort((a, b) => (b.energy_kwh || 0) - (a.energy_kwh || 0))
            .slice(0, 6)
            .map((z) => ({
              label: `${z.zone_code} · ${z.name}`,
              value: z.energy_kwh || 0,
              display: `${(z.energy_kwh || 0).toFixed(3)} kWh`,
            })),
        }}
      >
        <PanelHeader
          title={`${t.monitoring.matrixTitle} (${zones.length} ${t.monitoring.zonesCount})`}
          subtitle={`${t.monitoring.violationsText}: ${simState?.comfort_violations_count ?? 0}`}
        />
        <div className="overflow-x-auto">
          <table className="w-full text-start text-sm">
            <thead>
              <tr className="border-b border-borderSubtle text-slate-500 dark:text-slate-400">
                <th className="py-2 pe-3">{t.monitoring.colZone}</th>
                <th className="py-2 pe-3">{t.monitoring.colFloor}</th>
                <th className="py-2 pe-3">{t.monitoring.colType}</th>
                <th className="py-2 pe-3">{t.monitoring.colTemp}</th>
                <th className="py-2 pe-3">{t.monitoring.colPredTemp}</th>
                <th className="py-2 pe-3">{t.monitoring.colHumidity}</th>
                <th className="py-2 pe-3">{t.monitoring.colOcc}</th>
                <th className="py-2 pe-3">{t.monitoring.colMode}</th>
                <th className="py-2 pe-3">{t.monitoring.colSetpoint}</th>
                <th className="py-2 pe-3">{t.monitoring.colEnergy}</th>
                <th className="py-2 pe-3">{t.monitoring.colComfort}</th>
                <th className="py-2">{t.monitoring.colWaste}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle">
              {zones.map((z) => (
                <tr key={z.zone_code} className="hover:bg-subpanel">
                  <td className="py-2 pe-3">
                    <div className="font-medium text-slate-900 dark:text-white">{z.name}</div>
                    <div className="font-mono text-sm text-slate-500">{z.zone_code}</div>
                  </td>
                  <td className="py-2 pe-3 text-slate-700 dark:text-slate-300">F{z.floor}</td>
                  <td className="py-2 pe-3 capitalize text-slate-500 dark:text-slate-400">{z.zone_type.replace("_", " ")}</td>
                  <td className="py-2 pe-3 font-mono text-slate-900 dark:text-white">{z.current_temp_c.toFixed(1)}°C</td>
                  <td className="py-2 pe-3 font-mono text-blue-600 dark:text-blue-300">
                    {z.predicted_temp_c !== null ? `${z.predicted_temp_c.toFixed(1)}°C` : "—"}
                  </td>
                  <td className="py-2 pe-3 font-mono text-slate-700 dark:text-slate-300">{z.humidity_pct.toFixed(0)}%</td>
                  <td className="py-2 pe-3 font-mono text-slate-700 dark:text-slate-300">
                    {z.occupancy}/{z.max_occupancy}
                  </td>
                  <td className="py-2 pe-3 uppercase text-slate-700 dark:text-slate-300">{z.hvac_mode}</td>
                  <td className="py-2 pe-3 font-mono text-amber-600 dark:text-amber-300">{z.setpoint_c.toFixed(1)}°C</td>
                  <td className="py-2 pe-3 font-mono text-emerald-600 dark:text-emerald-300">{z.energy_kwh.toFixed(3)} kWh</td>
                  <td className="py-2 pe-3">
                    <StatusBadge
                      tone={
                        z.comfort_status === "comfortable"
                          ? "green"
                          : z.comfort_status === "cool"
                          ? "blue"
                          : z.comfort_status === "warning"
                          ? "amber"
                          : "red"
                      }
                    >
                      {z.comfort_status}
                    </StatusBadge>
                  </td>
                  <td className="py-2">
                    {z.waste_detected ? (
                      <StatusBadge tone="red">{t.monitoring.wasteAlert}</StatusBadge>
                    ) : (
                      <span className="text-slate-500">{t.monitoring.nominal}</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}
