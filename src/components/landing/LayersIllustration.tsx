"use client";

import type { RefObject } from "react";
import { LAYER_CENTRES, SPINE_BOTTOM, SPINE_TOP } from "./useLayerCycle";

const LAYERS = [
  { id: "layer-1-raw-files", label: "Raw files", fill: 0.05, stroke: 0.95 },
  { id: "layer-2-ocr", label: "OCR", fill: 0.09, stroke: 0.65 },
  { id: "layer-3-topics", label: "Topics", fill: 0.12, stroke: 0.4 },
  { id: "layer-4-predictions", label: "Predictions", fill: 0.12, stroke: 0.4 },
];
const ACTIVE_FILL = 0.3;
const ACTIVE_STROKE = 0.85;

const rhombus = (cy: number, halfWidth: number, halfHeight: number) =>
  `M360 ${cy - halfHeight}L${360 - halfWidth} ${cy}L360 ${cy + halfHeight}L${360 + halfWidth} ${cy}Z`;

// Decorative: the step list beside it carries the same content as text.
export function LayersIllustration({
  activeIndex,
  onHover,
  nodeRef,
  spineRef,
}: {
  activeIndex: number;
  onHover: (index: number | null) => void;
  nodeRef: RefObject<SVGGElement | null>;
  spineRef: RefObject<SVGRectElement | null>;
}) {
  const staticY = LAYER_CENTRES[2];

  return (
    <svg viewBox="0 0 720 760" aria-hidden className="h-auto w-full fill-none stroke-surface">
      {["guide-left", "guide-right"].map((id, i) => (
        <path
          key={id}
          id={id}
          d={`M${i === 0 ? 140 : 580} ${LAYER_CENTRES[0]}V${LAYER_CENTRES[3]}`}
          strokeDasharray="2 5"
          strokeOpacity={0.35}
        />
      ))}

      {/* Painted bottom up, so the upper planes overlap the lower ones. */}
      {LAYERS.map((layer, i) => ({ layer, i }))
        .reverse()
        .map(({ layer, i }) => {
          const active = i === activeIndex;
          const cy = LAYER_CENTRES[i];
          const fade = active
            ? "transition-[fill-opacity,stroke-opacity] duration-300 ease-out"
            : "transition-[fill-opacity,stroke-opacity] duration-[400ms] ease-out";
          return (
            <g
              key={layer.id}
              id={layer.id}
              onPointerEnter={() => onHover(i)}
              onPointerLeave={() => onHover(null)}
              className="motion-safe:transition-transform motion-safe:duration-200 motion-safe:ease-out motion-safe:hover:-translate-y-2"
            >
              <path
                d={rhombus(cy, 220, 110)}
                className={`fill-brand ${fade}`}
                strokeWidth={1.25}
                fillOpacity={active ? ACTIVE_FILL : layer.fill}
                strokeOpacity={active ? ACTIVE_STROKE : layer.stroke}
              />
              <path d={rhombus(cy, 70, 35)} className={fade} strokeOpacity={active ? 1 : layer.stroke} />
              {[140, 580].map((cx) => (
                <circle key={cx} cx={cx} cy={cy} r={7} className={`fill-surface stroke-none ${fade}`} fillOpacity={active ? 1 : 0.5} />
              ))}
              {/* Labels are hidden when the drawing is scaled down on small screens. */}
              <text x={596} y={cy + 4} className="fill-surface stroke-none text-[11px] max-lg:hidden" fillOpacity={0.6}>
                {layer.label}
              </text>
            </g>
          );
        })}

      <g className="pointer-events-none stroke-none">
        <rect id="spine-dim" x={359.5} y={SPINE_TOP} width={1} height={SPINE_BOTTOM - SPINE_TOP} className="fill-surface" fillOpacity={0.25} />
        <rect
          id="spine-lit"
          ref={spineRef}
          x={359.25}
          y={SPINE_TOP}
          width={1.5}
          height={SPINE_BOTTOM - SPINE_TOP}
          className="fill-accent"
          fillOpacity={0.95}
          style={{
            transformOrigin: `360px ${SPINE_TOP}px`,
            transform: `scaleY(${(staticY - SPINE_TOP) / (SPINE_BOTTOM - SPINE_TOP)})`,
          }}
        />
        <g id="glow-node" ref={nodeRef} className="fill-accent">
          <circle cx={360} cy={staticY} r={48} fillOpacity={0.1} />
          <circle cx={360} cy={staticY} r={28} fillOpacity={0.22} />
          <circle cx={360} cy={staticY} r={8} />
        </g>
      </g>
    </svg>
  );
}
