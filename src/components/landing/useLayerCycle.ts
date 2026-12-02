"use client";

import { useEffect, useRef, useState } from "react";

// Positions in the 720×760 illustration.
export const SPINE_TOP = 40;
export const SPINE_BOTTOM = 710;
export const LAYER_CENTRES = [150, 300, 450, 600];
const STATIC_INDEX = 2; // Figma and reduced motion: layer 3 (Topics) active

// The 8s loop: travel down for 6s, hold for 1s, fade out for 1s.
const TRAVEL_MS = 6000;
const HOLD_MS = 1000;
const FADE_MS = 1000;
const LOOP_MS = TRAVEL_MS + HOLD_MS + FADE_MS;

const easeInOut = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

// Drives the glow node and lit spine directly (transform and opacity only) and exposes the active layer.
export function useLayerCycle() {
  const sectionRef = useRef<HTMLElement>(null);
  const nodeRef = useRef<SVGGElement>(null);
  const spineRef = useRef<SVGRectElement>(null);
  const [cycleIndex, setCycleIndex] = useState(STATIC_INDEX);
  const [hoverIndex, setHoverIndex] = useState<number | null>(null);

  useEffect(() => {
    const section = sectionRef.current;
    if (!section) return;
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    let frame = 0;
    let visible = false;
    let elapsed = 0;
    let last = 0;

    function place(y: number, opacity: number) {
      if (nodeRef.current) {
        nodeRef.current.style.transform = `translateY(${y - LAYER_CENTRES[STATIC_INDEX]}px)`;
        nodeRef.current.style.opacity = String(opacity);
      }
      if (spineRef.current) {
        spineRef.current.style.transform = `scaleY(${(y - SPINE_TOP) / (SPINE_BOTTOM - SPINE_TOP)})`;
        spineRef.current.style.opacity = String(opacity);
      }
    }

    function step(now: number) {
      elapsed = (elapsed + now - last) % LOOP_MS;
      last = now;
      const end = LAYER_CENTRES[LAYER_CENTRES.length - 1];
      const progress = easeInOut(Math.min(1, elapsed / TRAVEL_MS));
      const y = SPINE_TOP + (end - SPINE_TOP) * progress;
      const fading = Math.max(0, elapsed - TRAVEL_MS - HOLD_MS) / FADE_MS;
      place(y, 1 - fading);
      setCycleIndex(fading > 0 ? -1 : LAYER_CENTRES.filter((centre) => y >= centre - 0.5).length - 1);
      frame = requestAnimationFrame(step);
    }

    function sync() {
      cancelAnimationFrame(frame);
      if (reduced.matches) {
        place(LAYER_CENTRES[STATIC_INDEX], 1);
        setCycleIndex(STATIC_INDEX);
      } else if (visible) {
        last = performance.now();
        frame = requestAnimationFrame(step);
      }
    }

    const observer = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      sync();
    });
    observer.observe(section);
    reduced.addEventListener("change", sync);
    return () => {
      observer.disconnect();
      reduced.removeEventListener("change", sync);
      cancelAnimationFrame(frame);
    };
  }, []);

  return { activeIndex: hoverIndex ?? cycleIndex, setHoverIndex, sectionRef, nodeRef, spineRef };
}
