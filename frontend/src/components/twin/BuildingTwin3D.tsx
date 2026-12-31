import { useMemo, useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { Environment, Grid, Html, OrbitControls, RoundedBox } from "@react-three/drei";
import * as THREE from "three";
import { useApp } from "@/contexts/AppContext";
import type { BuildingOut, VisualizationMode, ZoneLiveState, ZoneSummary } from "@/types/api";

function getZoneColor(
  zone: ZoneSummary,
  live: ZoneLiveState | undefined,
  mode: VisualizationMode
): string {
  if (!live || mode === "normal") {
    const typeColors: Record<string, string> = {
      reception: "#38bdf8",
      office: "#3b82f6",
      meeting: "#818cf8",
      conference: "#a78bfa",
      hallway: "#64748b",
      hvac_plant: "#f59e0b",
    };
    return typeColors[zone.zone_type] || "#3b82f6";
  }

  if (mode === "temperature" || mode === "predicted_temp") {
    const t = mode === "predicted_temp" ? (live.predicted_temp_c ?? live.current_temp_c) : live.current_temp_c;
    if (t < 20.5) return "#3b82f6";
    if (t <= 24.5) return "#10b981";
    if (t <= 26.0) return "#f59e0b";
    return "#ef4444";
  }

  if (mode === "energy") {
    const intensity = live.energy_kwh / Math.max(10, zone.area_m2);
    if (intensity < 0.004) return "#3b82f6";
    if (intensity < 0.008) return "#10b981";
    if (intensity < 0.013) return "#f59e0b";
    return "#ef4444";
  }

  if (mode === "occupancy") {
    const ratio = live.occupancy / Math.max(1, live.max_occupancy);
    if (ratio === 0) return "#475569";
    if (ratio < 0.45) return "#3b82f6";
    if (ratio < 0.8) return "#10b981";
    if (ratio < 0.95) return "#f59e0b";
    return "#ef4444";
  }

  if (live.hvac_mode === "cooling") return "#06b6d4";
  if (live.hvac_mode === "heating") return "#ef4444";
  if (live.hvac_mode === "eco_vent") return "#10b981";
  return "#64748b";
}

function RooftopHVACUnit({
  config,
  active,
}: {
  config: { x: number; y: number; z: number; width: number; height: number; depth: number };
  active: boolean;
}) {
  const fan1Ref = useRef<THREE.Mesh>(null);
  const fan2Ref = useRef<THREE.Mesh>(null);

  useFrame((_, delta) => {
    if (active) {
      if (fan1Ref.current) fan1Ref.current.rotation.y += delta * 6.0;
      if (fan2Ref.current) fan2Ref.current.rotation.y += delta * 6.0;
    }
  });

  return (
    <group position={[config.x, config.y + config.height / 2, config.z]}>
      <RoundedBox args={[config.width, config.height, config.depth]} radius={0.12} castShadow>
        <meshStandardMaterial color="#475569" metalness={0.55} roughness={0.35} />
      </RoundedBox>
      {[-1.3, 1.3].map((offsetX, i) => (
        <group key={i} position={[offsetX, config.height / 2 + 0.06, 0]}>
          <mesh rotation={[-Math.PI / 2, 0, 0]}>
            <ringGeometry args={[0.45, 0.72, 24]} />
            <meshStandardMaterial color="#1e293b" side={THREE.DoubleSide} />
          </mesh>
          <mesh ref={i === 0 ? fan1Ref : fan2Ref}>
            <boxGeometry args={[1.1, 0.05, 0.16]} />
            <meshStandardMaterial color={active ? "#38bdf8" : "#64748b"} />
          </mesh>
        </group>
      ))}
    </group>
  );
}

function ZoneMesh({
  zone,
  live,
  mode,
  selected,
  dimmed,
  showSensors,
  showLabels,
  showWindows,
  isDark,
  onSelect,
}: {
  zone: ZoneSummary;
  live: ZoneLiveState | undefined;
  mode: VisualizationMode;
  selected: boolean;
  dimmed: boolean;
  showSensors: boolean;
  showLabels: boolean;
  showWindows: boolean;
  isDark: boolean;
  onSelect: (code: string) => void;
}) {
  const { x, y, z, width, height, depth, windows, doors, sensors } = zone.geometry;
  const color = getZoneColor(zone, live, mode);
  const opacity = dimmed ? 0.12 : selected ? 0.85 : mode === "normal" ? 0.42 : 0.68;

  const occupantPositions = useMemo(() => {
    const count = Math.min(6, Math.ceil((live?.occupancy || 0) / 3));
    const arr: Array<[number, number, number]> = [];
    for (let i = 0; i < count; i++) {
      const col = i % 3;
      const row = Math.floor(i / 3);
      arr.push([
        (col - 1) * Math.min(2.0, width * 0.25),
        -height / 2 + 0.65,
        (row - 0.5) * Math.min(1.8, depth * 0.25),
      ]);
    }
    return arr;
  }, [live?.occupancy, width, height, depth]);

  return (
    <group position={[x, y + height / 2, z]}>
      <mesh position={[0, -height / 2 + 0.06, 0]} receiveShadow>
        <boxGeometry args={[width - 0.08, 0.12, depth - 0.08]} />
        <meshStandardMaterial
          color={isDark ? "#1e293b" : "#cbd5e1"}
          transparent
          opacity={dimmed ? 0.25 : 0.92}
        />
      </mesh>

      <mesh
        onClick={(e) => {
          e.stopPropagation();
          onSelect(zone.code);
        }}
        onPointerOver={(e) => {
          e.stopPropagation();
          document.body.style.cursor = "pointer";
        }}
        onPointerOut={() => {
          document.body.style.cursor = "auto";
        }}
      >
        <boxGeometry args={[width - 0.14, height - 0.2, depth - 0.14]} />
        <meshStandardMaterial
          color={color}
          transparent
          opacity={opacity}
          roughness={0.35}
          metalness={0.1}
        />
      </mesh>

      <lineSegments>
        <edgesGeometry args={[new THREE.BoxGeometry(width - 0.1, height - 0.15, depth - 0.1)]} />
        <lineBasicMaterial
          color={selected ? (isDark ? "#ffffff" : "#0f172a") : dimmed ? "#334155" : isDark ? "#64748b" : "#475569"}
        />
      </lineSegments>

      {showWindows &&
        !dimmed &&
        windows.map((w, idx) => {
          const isNS = w.wall === "north" || w.wall === "south";
          const posX = isNS ? w.offset : w.wall === "east" ? width / 2 - 0.03 : -width / 2 + 0.03;
          const posZ = !isNS ? w.offset : w.wall === "south" ? depth / 2 - 0.03 : -depth / 2 + 0.03;
          return (
            <mesh key={`win-${idx}`} position={[posX, 0.15, posZ]}>
              <boxGeometry args={[isNS ? w.width : 0.08, w.height, !isNS ? w.width : 0.08]} />
              <meshStandardMaterial color="#7dd3fc" transparent opacity={0.5} metalness={0.6} roughness={0.1} />
            </mesh>
          );
        })}

      {showWindows &&
        !dimmed &&
        doors.map((d, idx) => {
          const isNS = d.wall === "north" || d.wall === "south";
          const posX = isNS ? d.offset : d.wall === "east" ? width / 2 - 0.02 : -width / 2 + 0.02;
          const posZ = !isNS ? d.offset : d.wall === "south" ? depth / 2 - 0.02 : -depth / 2 + 0.02;
          return (
            <mesh key={`door-${idx}`} position={[posX, -height / 2 + 1.1, posZ]}>
              <boxGeometry args={[isNS ? d.width : 0.1, 2.1, !isNS ? d.width : 0.1]} />
              <meshStandardMaterial color="#94a3b8" />
            </mesh>
          );
        })}

      {zone.zone_type === "hvac_plant" && !dimmed && (
        <group position={[0, -height / 2 + 0.9, 0]}>
          <mesh position={[-0.7, 0, 0]}>
            <cylinderGeometry args={[0.45, 0.45, 1.5, 16]} />
            <meshStandardMaterial color="#f59e0b" metalness={0.5} roughness={0.3} />
          </mesh>
          <mesh position={[0.7, 0, 0]}>
            <boxGeometry args={[1.0, 1.4, 1.4]} />
            <meshStandardMaterial color="#475569" metalness={0.4} roughness={0.4} />
          </mesh>
        </group>
      )}

      {mode === "occupancy" &&
        !dimmed &&
        occupantPositions.map((pos, idx) => (
          <mesh key={`occ-${idx}`} position={pos}>
            <capsuleGeometry args={[0.22, 0.6, 4, 8]} />
            <meshStandardMaterial color={isDark ? "#e2e8f0" : "#1e293b"} />
          </mesh>
        ))}

      {showSensors &&
        !dimmed &&
        sensors.map((s) => (
          <mesh
            key={s.id}
            position={[s.position[0] - x, s.position[1] - (y + height / 2), s.position[2] - z]}
          >
            <sphereGeometry args={[0.18, 12, 12]} />
            <meshStandardMaterial
              color={s.kind === "temp_humidity" ? "#38bdf8" : s.kind === "occupancy" ? "#a855f7" : "#f59e0b"}
              emissive={s.kind === "temp_humidity" ? "#0284c7" : "#6b21a8"}
              emissiveIntensity={0.6}
            />
          </mesh>
        ))}

      {showLabels && !dimmed && (
        <Html position={[0, height / 2 + 0.25, 0]} center distanceFactor={28} style={{ pointerEvents: "none" }}>
          <div className="whitespace-nowrap rounded border border-slate-300 bg-white/95 px-1.5 py-0.5 text-sm font-medium text-slate-900 shadow dark:border-slate-700/80 dark:bg-slate-950/90 dark:text-slate-100">
            {zone.code} · {live ? `${live.current_temp_c.toFixed(1)}°C` : "--"}
          </div>
        </Html>
      )}
    </group>
  );
}

export function BuildingTwin3D({
  building,
  zonesLive,
  mode,
  selectedFloor,
  selectedZoneCode,
  showSensors,
  showLabels,
  showWindows,
  showRoofHVAC,
  onSelectZone,
}: {
  building: BuildingOut;
  zonesLive: Record<string, ZoneLiveState>;
  mode: VisualizationMode;
  selectedFloor: number | "all";
  selectedZoneCode: string | null;
  showSensors: boolean;
  showLabels: boolean;
  showWindows: boolean;
  showRoofHVAC: boolean;
  onSelectZone: (code: string) => void;
}) {
  const { theme, t } = useApp();
  const isDark = theme === "dark";
  const controlsRef = useRef<any>(null);
  const rooftop = building.config_json?.rooftop_hvac;
  const fpWidth = Number(building.config_json?.footprint?.width || 24);
  const fpDepth = Number(building.config_json?.footprint?.depth || 16);
  const totalH = building.floors * Number(building.config_json?.footprint?.floor_height || 3.5);
  const camSpan = Math.max(fpWidth, fpDepth, totalH * 1.4, 24);
  const gridSize = Math.max(60, Math.ceil(Math.max(fpWidth, fpDepth) * 2.2));
  const anyCoolingOrHeating = Object.values(zonesLive).some(
    (z) => z.hvac_mode === "cooling" || z.hvac_mode === "heating"
  );

  return (
    <div className="relative h-full w-full overflow-hidden rounded-lg border border-borderSubtle bg-slate-200 dark:bg-[#060a12]">
      <Canvas
        key={`${building.code}-${building.floors}`}
        shadows
        camera={{ position: [camSpan * 0.95, Math.max(16, totalH * 1.35 + 8), camSpan * 1.05], fov: 42, near: 0.1, far: 400 }}
        onPointerMissed={() => onSelectZone("")}
      >
        <color attach="background" args={[isDark ? "#060a12" : "#e2e8f0"]} />
        <ambientLight intensity={isDark ? 0.65 : 0.85} />
        <directionalLight position={[camSpan, Math.max(32, totalH * 2.2), camSpan * 0.7]} intensity={1.15} castShadow />
        <directionalLight position={[-18, 16, -15]} intensity={0.45} color="#93c5fd" />
        <Environment preset="city" />

        <Grid
          position={[0, -0.02, 0]}
          args={[gridSize, gridSize]}
          cellSize={2}
          cellThickness={0.6}
          cellColor={isDark ? "#172033" : "#cbd5e1"}
          sectionSize={10}
          sectionThickness={1}
          sectionColor={isDark ? "#24344f" : "#94a3b8"}
          fadeDistance={gridSize * 1.2}
        />

        <group>
          {building.zones.map((z) => {
            const dimmed = selectedFloor !== "all" && z.floor !== selectedFloor;
            return (
              <ZoneMesh
                key={z.code}
                zone={z}
                live={zonesLive[z.code]}
                mode={mode}
                selected={selectedZoneCode === z.code}
                dimmed={dimmed}
                showSensors={showSensors}
                showLabels={showLabels}
                showWindows={showWindows}
                isDark={isDark}
                onSelect={onSelectZone}
              />
            );
          })}

          {showRoofHVAC && rooftop && (selectedFloor === "all" || selectedFloor === building.floors) && (
            <RooftopHVACUnit config={rooftop} active={anyCoolingOrHeating} />
          )}
        </group>

        <OrbitControls
          ref={controlsRef}
          enableDamping
          dampingFactor={0.08}
          maxPolarAngle={Math.PI / 2 - 0.04}
          minDistance={8}
          maxDistance={Math.max(68, camSpan * 3.0)}
        />
      </Canvas>

      <button
        type="button"
        onClick={() => {
          if (controlsRef.current) {
            controlsRef.current.reset();
          }
        }}
        className="absolute bottom-3 start-3 rounded-md border border-borderControl bg-panel/90 px-2.5 py-1 text-sm font-medium text-slate-700 hover:bg-panelElevated dark:text-slate-300"
      >
        {t.twin.resetCamera}
      </button>
    </div>
  );
}
