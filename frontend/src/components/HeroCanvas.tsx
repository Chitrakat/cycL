import { useEffect, useRef } from "react";
import type p5 from "p5";
import { drawHeroSketch, heroSketchConfig } from "../sketches/hero2";

export function HeroCanvas() {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    let sketch: p5 | null = null;
    let disposed = false;
    const mount = containerRef.current;

    void import("p5").then(({ default: P5 }) => {
      if (disposed) return;
      sketch = new P5((instance) => {
        drawHeroSketch(instance, heroSketchConfig);
      }, mount);
    });

    return () => {
      disposed = true;
      sketch?.remove();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      data-hero-canvas
      className="pointer-events-none absolute inset-0 overflow-hidden"
      aria-hidden="true"
    />
  );
}
