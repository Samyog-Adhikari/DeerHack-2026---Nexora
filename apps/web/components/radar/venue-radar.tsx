"use client";

import * as React from "react";
import { Move, RotateCcw, ZoomIn, ZoomOut } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BorderBeam } from "@/components/magicui/border-beam";
import { DotPattern } from "@/components/magicui/dot-pattern";
import type { Particle, QueueInfo, SimulatorInfo, ZoneState } from "@/lib/api/types";
import { cn } from "@/lib/utils";

interface NodePos {
  x: number;
  y: number;
  w: number;
  h: number;
}

const DEFAULT_LAYOUT: Record<string, NodePos> = {
  OUT: { x: 28, y: 150, w: 108, h: 90 },
  ENT: { x: 168, y: 142, w: 152, h: 106 },
  HALL: { x: 374, y: 100, w: 170, h: 192 },
  EXIT_A: { x: 598, y: 66, w: 98, h: 66 },
  EXIT_B: { x: 598, y: 266, w: 98, h: 66 },
};

const SVG_W = 720;
const SVG_H = 390;

interface VenueRadarProps {
  zones: ZoneState[];
  setA: string[];
  queue: QueueInfo | null;
  particles: Particle[];
  sim: SimulatorInfo | null;
}

function buildCurve(from: NodePos, to: NodePos, fromYOffset = 0, toYOffset = 0): string {
  const x1 = from.x + from.w;
  const y1 = from.y + from.h / 2 + fromYOffset;
  const x2 = to.x;
  const y2 = to.y + to.h / 2 + toYOffset;
  const dx = Math.max(30, Math.abs(x2 - x1) * 0.5);
  return `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
}

export function VenueRadar({ zones, setA, queue, particles, sim }: VenueRadarProps) {
  const svgRef = React.useRef<SVGSVGElement | null>(null);
  const [positions, setPositions] = React.useState<Record<string, NodePos>>(DEFAULT_LAYOUT);
  const [zoom, setZoom] = React.useState(1);
  const [pan, setPan] = React.useState({ x: 0, y: 0 });
  const [selectedZoneId, setSelectedZoneId] = React.useState<string | null>(null);

  const dragRef = React.useRef<{
    kind: "node" | "pan";
    zoneId?: string;
    startClientX: number;
    startClientY: number;
    origX: number;
    origY: number;
    moved: boolean;
  } | null>(null);

  const running = sim?.status === "running";
  const isReplay = sim?.mode === "REPLAY" && Boolean(sim.replay);

  const zonesById = React.useMemo(
    () => Object.fromEntries(zones.map((z) => [z.zone_id, z])),
    [zones]
  );

  const toSvgDelta = React.useCallback(
    (dxPx: number, dyPx: number) => {
      const el = svgRef.current;
      if (!el) return { dx: dxPx, dy: dyPx };
      const rect = el.getBoundingClientRect();
      const scaleX = SVG_W / zoom / Math.max(1, rect.width);
      const scaleY = SVG_H / zoom / Math.max(1, rect.height);
      return { dx: dxPx * scaleX, dy: dyPx * scaleY };
    },
    [zoom]
  );

  const handleNodePointerDown = (zoneId: string, e: React.PointerEvent<SVGGElement>) => {
    e.stopPropagation();
    (e.currentTarget as Element).setPointerCapture(e.pointerId);
    const pos = positions[zoneId];
    dragRef.current = {
      kind: "node",
      zoneId,
      startClientX: e.clientX,
      startClientY: e.clientY,
      origX: pos.x,
      origY: pos.y,
      moved: false,
    };
  };

  const handleCanvasPointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    dragRef.current = {
      kind: "pan",
      startClientX: e.clientX,
      startClientY: e.clientY,
      origX: pan.x,
      origY: pan.y,
      moved: false,
    };
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const drag = dragRef.current;
    if (!drag) return;
    const dxPx = e.clientX - drag.startClientX;
    const dyPx = e.clientY - drag.startClientY;
    if (Math.hypot(dxPx, dyPx) > 3) {
      drag.moved = true;
    }
    const { dx, dy } = toSvgDelta(dxPx, dyPx);

    if (drag.kind === "node" && drag.zoneId) {
      const zId = drag.zoneId;
      setPositions((prev) => {
        const cur = prev[zId];
        return {
          ...prev,
          [zId]: {
            ...cur,
            x: Math.max(-120, Math.min(SVG_W + 40, drag.origX + dx)),
            y: Math.max(-80, Math.min(SVG_H + 40, drag.origY + dy)),
          },
        };
      });
    } else if (drag.kind === "pan") {
      setPan({
        x: Math.max(-220, Math.min(220, drag.origX - dx)),
        y: Math.max(-140, Math.min(140, drag.origY - dy)),
      });
    }
  };

  const handlePointerUp = () => {
    const drag = dragRef.current;
    if (drag && drag.kind === "node" && !drag.moved && drag.zoneId) {
      setSelectedZoneId((cur) => (cur === drag.zoneId ? null : drag.zoneId ?? null));
    } else if (drag && drag.kind === "pan" && !drag.moved) {
      setSelectedZoneId(null);
    }
    dragRef.current = null;
  };

  const handleWheel = (e: React.WheelEvent<SVGSVGElement>) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.1 : 0.9;
    setZoom((z) => Math.max(0.7, Math.min(2.2, Number((z * factor).toFixed(2)))));
  };

  const resetLayout = () => {
    setPositions(DEFAULT_LAYOUT);
    setZoom(1);
    setPan({ x: 0, y: 0 });
  };

  const vbW = SVG_W / zoom;
  const vbH = SVG_H / zoom;
  const vbX = (SVG_W - vbW) / 2 + pan.x;
  const vbY = (SVG_H - vbH) / 2 + pan.y;

  const outPos = positions.OUT;
  const entPos = positions.ENT;
  const hallPos = positions.HALL;
  const exitAPos = positions.EXIT_A;
  const exitBPos = positions.EXIT_B;

  const routes = [
    { id: "r1", d: buildCurve(outPos, entPos) },
    { id: "r2", d: buildCurve(entPos, hallPos, -12, -24) },
    { id: "r3", d: buildCurve(entPos, hallPos, 12, 24) },
    { id: "r4", d: buildCurve(hallPos, exitAPos, -36, 0) },
    { id: "r5", d: buildCurve(hallPos, exitBPos, 36, 0) },
  ];

  const entAttention = setA.includes("ENT");
  const hallAttention = setA.includes("HALL");
  const queuePeople = Math.round(queue?.queue ?? 0);
  const selectedZone = selectedZoneId ? zonesById[selectedZoneId] : null;

  const entInPm = entPos
    ? Math.round((Number(zonesById.ENT?.arrivals_30s || 0) / 30) * 60)
    : 0;
  const entOutPm = entPos
    ? Math.round((Number(zonesById.ENT?.departures_30s || 0) / 30) * 60)
    : 0;
  const exitAPm = Math.round((Number(zonesById.EXIT_A?.arrivals_30s || 0) / 30) * 60);
  const exitBPm = Math.round((Number(zonesById.EXIT_B?.arrivals_30s || 0) / 30) * 60);

  return (
    <Card className="overflow-hidden border-border/80 bg-card/95">
      {running && <BorderBeam size={220} duration={7} colorFrom="#38bdf8" colorTo="#34d399" />}
      <CardHeader className="flex-row flex-wrap items-center justify-between gap-3 border-b border-border/60 pb-3">
        <div>
          <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
            Live Situational View
          </p>
          <CardTitle className="mt-0.5 flex items-center gap-2 text-base">
            Venue Radar
            <span className="inline-flex items-center gap-1 rounded bg-secondary/80 px-1.5 py-0.5 text-[10px] font-normal text-muted-foreground">
              <Move className="h-3 w-3 text-sky-400" /> Drag zones or pan
            </span>
          </CardTitle>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="default">SIMULATED</Badge>
          <Badge variant={running ? "emerald" : "secondary"}>
            <span
              className={cn(
                "h-1.5 w-1.5 rounded-full",
                running ? "bg-emerald-400 shadow-[0_0_8px_#34d399]" : "bg-slate-400"
              )}
            />
            {isReplay
              ? `REPLAY${sim?.replay?.playing ? " · PLAYING" : " · PAUSED"}`
              : running
                ? "LIVE · RUNNING"
                : "PAUSED"}
          </Badge>
          <div className="flex items-center gap-1 rounded-md border border-border bg-background/70 p-0.5">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6"
              title="Zoom out"
              onClick={() => setZoom((z) => Math.max(0.7, Number((z - 0.15).toFixed(2))))}
            >
              <ZoomOut className="h-3.5 w-3.5" />
            </Button>
            <span className="min-w-[38px] text-center text-[10px] font-medium tabular-nums text-muted-foreground">
              {Math.round(zoom * 100)}%
            </span>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6"
              title="Zoom in"
              onClick={() => setZoom((z) => Math.min(2.2, Number((z + 0.15).toFixed(2))))}
            >
              <ZoomIn className="h-3.5 w-3.5" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="h-6 px-2 text-[10px]"
              title="Reset zone positions & zoom"
              onClick={resetLayout}
            >
              <RotateCcw className="h-3 w-3" />
              Reset
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="p-3">
        <div className="relative overflow-hidden rounded-lg border border-border/80 bg-[#0a1018]">
          <DotPattern width={22} height={22} cr={1} className="fill-sky-400/15" />

          <svg
            ref={svgRef}
            viewBox={`${vbX} ${vbY} ${vbW} ${vbH}`}
            role="img"
            aria-label="Interactive schematic venue radar"
            onPointerDown={handleCanvasPointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerCancel={handlePointerUp}
            onWheel={handleWheel}
            className="relative z-10 block h-auto min-h-[270px] w-full touch-none select-none cursor-grab active:cursor-grabbing"
          >
            <defs>
              <marker
                id="radar-arrow"
                markerWidth="8"
                markerHeight="8"
                refX="6"
                refY="3"
                orient="auto"
              >
                <path d="M0,0 L0,6 L6,3 z" fill="#64748b" />
              </marker>
            </defs>

            {/* Curved dynamic routes */}
            {routes.map((route, idx) => (
              <g key={route.id}>
                <path
                  d={route.d}
                  fill="none"
                  stroke="#3b5066"
                  strokeWidth="2"
                  strokeDasharray="5 5"
                  markerEnd="url(#radar-arrow)"
                />
                {running && (
                  <circle r="2.6" fill="#38bdf8" opacity="0.85">
                    <animateMotion
                      dur={`${1.8 + idx * 0.25}s`}
                      repeatCount="indefinite"
                      path={route.d}
                    />
                  </circle>
                )}
              </g>
            ))}

            {/* Outside */}
            <g
              transform={`translate(${outPos.x}, ${outPos.y})`}
              onPointerDown={(e) => handleNodePointerDown("OUT", e)}
              className="cursor-move"
            >
              <rect
                width={outPos.w}
                height={outPos.h}
                rx="12"
                fill="#121e2b"
                stroke={selectedZoneId === "OUT" ? "#60a5fa" : "#32495f"}
                strokeWidth={selectedZoneId === "OUT" ? 2 : 1.4}
              />
              <text x={outPos.w / 2} y="34" textAnchor="middle" fill="#e2e8f0" fontSize="13" fontWeight="600">
                Outside
              </text>
              <text x={outPos.w / 2} y="56" textAnchor="middle" fill="#94a3b8" fontSize="11" fontWeight="500">
                {zonesById.OUT?.occupancy ?? 0} people
              </text>
            </g>

            {/* Registration */}
            <g
              transform={`translate(${entPos.x}, ${entPos.y})`}
              onPointerDown={(e) => handleNodePointerDown("ENT", e)}
              className="cursor-move"
            >
              <rect
                width={entPos.w}
                height={entPos.h}
                rx="12"
                fill={entAttention ? "#2c2315" : "#16212c"}
                stroke={
                  entAttention
                    ? "#f59e0b"
                    : selectedZoneId === "ENT"
                      ? "#60a5fa"
                      : "#4b5d70"
                }
                strokeWidth={entAttention || selectedZoneId === "ENT" ? 2 : 1.4}
              />
              <text x={entPos.w / 2} y="32" textAnchor="middle" fill="#e2e8f0" fontSize="13" fontWeight="600">
                Registration
              </text>
              <text x={entPos.w / 2} y="54" textAnchor="middle" fill="#cbd5e1" fontSize="11" fontWeight="600">
                {queuePeople} in queue
              </text>
              <text x={entPos.w / 2} y="76" textAnchor="middle" fill="#7c90a5" fontSize="8.5" letterSpacing="0.06em">
                IN {entInPm}/M · OUT {entOutPm}/M
              </text>
              {entAttention && (
                <>
                  <circle
                    cx={entPos.w / 2}
                    cy={entPos.h / 2}
                    r="66"
                    fill="none"
                    stroke="#f59e0b"
                    strokeWidth="2"
                    strokeDasharray="4 4"
                    className="animate-pulse-ring"
                  />
                  <text x={entPos.w - 16} y="20" fill="#fbbf24" fontSize="16" fontWeight="800">
                    !
                  </text>
                </>
              )}
            </g>

            {/* Main Hall */}
            <g
              transform={`translate(${hallPos.x}, ${hallPos.y})`}
              onPointerDown={(e) => handleNodePointerDown("HALL", e)}
              className="cursor-move"
            >
              <rect
                width={hallPos.w}
                height={hallPos.h}
                rx="14"
                fill={hallAttention ? "#2b2214" : "#121e2b"}
                stroke={
                  hallAttention
                    ? "#f59e0b"
                    : selectedZoneId === "HALL"
                      ? "#60a5fa"
                      : "#32495f"
                }
                strokeWidth={hallAttention || selectedZoneId === "HALL" ? 2 : 1.4}
              />
              <text x={hallPos.w / 2} y="34" textAnchor="middle" fill="#e2e8f0" fontSize="13" fontWeight="600">
                Main Hall
              </text>
              <text x={hallPos.w / 2} y="58" textAnchor="middle" fill="#94a3b8" fontSize="11" fontWeight="600">
                {zonesById.HALL?.occupancy ?? 0} people
              </text>
              <text x={hallPos.w / 2} y="78" textAnchor="middle" fill="#7c90a5" fontSize="8.5" letterSpacing="0.06em">
                DENSITY {Number(zonesById.HALL?.density ?? 0).toFixed(2)} / M²
              </text>
              <rect
                x="18"
                y="96"
                width={hallPos.w - 36}
                height="72"
                rx="10"
                fill="#112826"
                stroke="#37625c"
                strokeWidth="1.2"
              />
              <text x={hallPos.w / 2} y="122" textAnchor="middle" fill="#81a8a2" fontSize="8.5" letterSpacing="0.06em">
                WAITING AREA
              </text>
              <text x={hallPos.w / 2} y="144" textAnchor="middle" fill="#cbd5e1" fontSize="10.5" fontWeight="600">
                {zonesById.ENT?.occupancy ?? queuePeople} people
              </text>
            </g>

            {/* Exit A */}
            <g
              transform={`translate(${exitAPos.x}, ${exitAPos.y})`}
              onPointerDown={(e) => handleNodePointerDown("EXIT_A", e)}
              className="cursor-move"
            >
              <rect
                width={exitAPos.w}
                height={exitAPos.h}
                rx="11"
                fill="#121e2b"
                stroke={selectedZoneId === "EXIT_A" ? "#60a5fa" : "#32495f"}
                strokeWidth={selectedZoneId === "EXIT_A" ? 2 : 1.4}
              />
              <text x={exitAPos.w / 2} y="29" textAnchor="middle" fill="#e2e8f0" fontSize="11.5" fontWeight="600">
                Exit A
              </text>
              <text x={exitAPos.w / 2} y="47" textAnchor="middle" fill="#7c90a5" fontSize="8.5" letterSpacing="0.06em">
                IN {exitAPm} / MIN
              </text>
            </g>

            {/* Exit B */}
            <g
              transform={`translate(${exitBPos.x}, ${exitBPos.y})`}
              onPointerDown={(e) => handleNodePointerDown("EXIT_B", e)}
              className="cursor-move"
            >
              <rect
                width={exitBPos.w}
                height={exitBPos.h}
                rx="11"
                fill="#121e2b"
                stroke={selectedZoneId === "EXIT_B" ? "#60a5fa" : "#32495f"}
                strokeWidth={selectedZoneId === "EXIT_B" ? 2 : 1.4}
              />
              <text x={exitBPos.w / 2} y="29" textAnchor="middle" fill="#e2e8f0" fontSize="11.5" fontWeight="600">
                Exit B
              </text>
              <text x={exitBPos.w / 2} y="47" textAnchor="middle" fill="#7c90a5" fontSize="8.5" letterSpacing="0.06em">
                IN {exitBPm} / MIN
              </text>
            </g>

            {/* Live simulated participants */}
            <g aria-hidden="true">
              {particles.map((p, i) => {
                const rawX = (Number(p.x) || 0) * 15;
                const rawY = (Number(p.y) || 0) * 15;
                const zId = p.zone_id;
                const offset =
                  zId && positions[zId] && DEFAULT_LAYOUT[zId]
                    ? {
                        dx: positions[zId].x - DEFAULT_LAYOUT[zId].x,
                        dy: positions[zId].y - DEFAULT_LAYOUT[zId].y,
                      }
                    : { dx: 0, dy: 0 };
                return (
                  <circle
                    key={p.id ?? i}
                    cx={rawX + offset.dx}
                    cy={rawY + offset.dy}
                    r="2.6"
                    fill="#7dd3fc"
                    opacity="0.88"
                  />
                );
              })}
            </g>
          </svg>
        </div>

        {/* Selected zone quick inspector */}
        {selectedZone && (
          <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-sky-500/30 bg-sky-500/5 px-3 py-2 text-xs">
            <div className="flex items-center gap-2">
              <span className="font-semibold text-foreground">{selectedZone.name}</span>
              <Badge variant={selectedZone.in_attention ? "amber" : "secondary"}>
                {selectedZone.in_attention ? "Attention" : "Normal"}
              </Badge>
            </div>
            <div className="flex flex-wrap gap-4 text-[11px] text-muted-foreground tabular-nums">
              <span>Occupancy: <strong className="text-foreground">{selectedZone.occupancy}</strong></span>
              <span>Density: <strong className="text-foreground">{selectedZone.density.toFixed(2)} / m²</strong></span>
              <span>In (30s): <strong className="text-foreground">{selectedZone.arrivals_30s}</strong></span>
              <span>Out (30s): <strong className="text-foreground">{selectedZone.departures_30s}</strong></span>
            </div>
          </div>
        )}

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted-foreground">
          <div className="flex flex-wrap items-center gap-4">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-sky-300" /> Participant (simulated)
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full border border-amber-400" /> Attention region
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-3 border border-emerald-700 bg-emerald-950" /> Waiting area
            </span>
          </div>
          <span className="text-[10px]">Schematic layout · drag nodes to rearrange · scroll to zoom</span>
        </div>
      </CardContent>
    </Card>
  );
}
