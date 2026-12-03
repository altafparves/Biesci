"use client";

import { useEffect, useRef } from "react";

const SEED = 7;
const STAGGER_MS = 20; // delay between particle columns when the art first appears
const FADE_MS = 400;

type Tone = "--surface" | "--brand" | "--tint-300" | "--tint-200" | "--accent";
type Cell = { x: number; y: number; tone: Tone; kind: "paper" | "particle" | "bar" };

// Small seeded generator (mulberry32), so the picture is the same on every render.
function random(seed: number) {
  let a = seed;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Three zones by column: paper with text lines, dissolving particles, ordered question-bank bars.
function buildCells(cols: number, rows: number): Cell[] {
  const next = random(SEED);
  const cells = new Map<string, Cell>();
  const put = (x: number, y: number, tone: Tone, kind: Cell["kind"]) => cells.set(`${x},${y}`, { x, y, tone, kind });

  const paperStart = Math.round(cols * 0.05);
  const dissolveStart = Math.round(cols * 0.33);
  const barStart = Math.round(cols * (cols > 50 ? 0.655 : 0.63));
  const top = 3;
  const bottom = rows - 4;

  for (let y = top; y <= bottom; y++) {
    const edge = dissolveStart + Math.floor(next() * 4) - 1; // ragged right side of the sheet
    for (let x = paperStart; x < edge; x++) put(x, y, "--surface", "paper");
    if ((y - top) % 3 !== 2) continue;
    // One line of text: runs of ink with single-cell gaps.
    let x = paperStart + 2;
    while (x < dissolveStart - 2) {
      const length = Math.min(3 + Math.floor(next() * 5), dissolveStart - 2 - x);
      const tone: Tone = next() < 0.14 ? "--accent" : "--brand";
      for (let i = 0; i < length; i++) put(x + i, y, tone, "paper");
      x += length + 2;
    }
  }

  for (let x = dissolveStart; x < barStart - 2; x++) {
    const progress = (x - dissolveStart) / (barStart - dissolveStart);
    for (let y = 1; y < rows - 1; y++) {
      if (next() > 0.24 - progress * 0.16) continue;
      const pick = next();
      const tone: Tone = pick < 0.14 ? "--accent" : pick < 0.45 ? "--brand" : pick < 0.65 ? "--tint-300" : "--tint-200";
      put(x, y, tone, "particle");
    }
  }

  const widest = cols - barStart - 2;
  const tag = cols > 50 ? 3 : 2;
  [1, 0.78, 0.93, 0.63, 0.85].forEach((share, bar) => {
    const y = 4 + Math.round((bar * (rows - 9)) / 4.2);
    const width = Math.round(widest * share);
    for (let i = 0; i < width; i++) {
      const tone: Tone = i >= tag ? "--tint-200" : bar === 1 ? "--accent" : "--brand";
      put(barStart + i, y, tone, "bar");
      put(barStart + i, y + 1, tone, "bar");
    }
  });

  return [...cells.values()];
}

export function PixelArt({
  cols,
  rows,
  cell,
  className = "",
}: {
  cols: number;
  rows: number;
  cell: number;
  className?: string;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const node = canvas.current;
    const context = node?.getContext("2d");
    if (!node || !context) return;

    const cells = buildCells(cols, rows);
    const styles = getComputedStyle(document.documentElement);
    const color = (tone: Tone) => styles.getPropertyValue(tone).trim();
    const firstParticle = Math.min(...cells.filter((c) => c.kind === "particle").map((c) => c.x));
    const lastDelay = (cols - firstParticle) * STAGGER_MS;
    let frame = 0;

    function draw(elapsed: number) {
      context!.clearRect(0, 0, cols * cell, rows * cell);
      for (const c of cells) {
        let alpha = 1;
        let shift = 0;
        if (c.kind !== "paper") {
          const delay = c.kind === "particle" ? (c.x - firstParticle) * STAGGER_MS : lastDelay / 2;
          alpha = Math.min(1, Math.max(0, (elapsed - delay) / FADE_MS));
          if (c.kind === "bar") shift = -(1 - alpha) * cell * 3;
        }
        context!.globalAlpha = alpha;
        context!.fillStyle = color(c.tone);
        context!.fillRect(c.x * cell + shift, c.y * cell, cell, cell);
      }
    }

    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      draw(Infinity);
      return;
    }

    draw(0);
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (!entry.isIntersecting) return;
        observer.disconnect();
        const start = performance.now();
        const step = (now: number) => {
          draw(now - start);
          if (now - start < lastDelay + FADE_MS) frame = requestAnimationFrame(step);
        };
        frame = requestAnimationFrame(step);
      },
      { threshold: 0.3 },
    );
    observer.observe(node);
    return () => {
      observer.disconnect();
      cancelAnimationFrame(frame);
    };
  }, [cols, rows, cell]);

  return <canvas ref={canvas} aria-hidden width={cols * cell} height={rows * cell} className={`h-auto w-full ${className}`} />;
}
