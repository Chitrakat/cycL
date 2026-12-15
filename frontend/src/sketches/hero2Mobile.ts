import type p5 from "p5";

export const heroMobileSketchConfig = {
  colors: ["#61b30fe3", "#ff9727e3", "#ff3b43e3", "#CF00B4e3"],
  frameRate: 20,
  referenceFrameRate: 11,
  radius: 38,
  minimumCircleCount: 14,
  initialAngle: 180,
  initialVelocity: 0.075,
  velocityDivisor: 420,
  backgroundTrail: 74,
  strokeWeight: 14,
  fill: "#000000",
} as const;

export type HeroMobileSketchConfig = typeof heroMobileSketchConfig;

export function drawHeroMobileSketch(
  p: p5,
  config: HeroMobileSketchConfig,
) {
  const animationEnabled = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let angles: number[] = [];
  let anglesV: number[] = [];

  const createPattern = () => {
    const total = Math.max(
      config.minimumCircleCount,
      Math.floor(p.width / (config.radius * 2)),
    );

    angles = Array.from({ length: total }, () => config.initialAngle);
    anglesV = Array.from(
      { length: total },
      (_, index) => config.initialVelocity + index / config.velocityDivisor,
    );
  };

  const resize = () => {
    const parent = document.querySelector("[data-hero-canvas]") as HTMLElement | null;
    if (parent) {
      p.resizeCanvas(parent.clientWidth, parent.clientHeight);
      createPattern();
    }
  };

  const visibilityChange = () => {
    if (document.hidden || !animationEnabled) p.noLoop();
    else p.loop();
  };

  p.setup = () => {
    const parent = document.querySelector("[data-hero-canvas]") as HTMLElement | null;
    const width = parent?.clientWidth ?? window.innerWidth;
    const height = parent?.clientHeight ?? window.innerHeight;
    p.createCanvas(width, height);
    p.pixelDensity(Math.min(window.devicePixelRatio || 1, 2));
    p.frameRate(config.frameRate);
    p.background(0);
    createPattern();
    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", visibilityChange);
    if (!animationEnabled) {
      p.noLoop();
      p.redraw();
    }
  };

  p.draw = () => {
    const elapsedScale = p.deltaTime / (1000 / config.referenceFrameRate);
    p.background(0, config.backgroundTrail);
    p.translate(p.width / 2, p.height / 2);
    p.strokeWeight(config.strokeWeight);
    p.fill(config.fill);

    for (let index = 0; index < angles.length; index += 1) {
      const x = p.map(
        Math.sin(angles[index]),
        -1,
        1,
        -p.width * 0.44,
        p.width * 0.44,
      );
      const y = p.map(
        index,
        0,
        angles.length - 1,
        -p.height * 0.42,
        p.height * 0.42,
      );
      p.stroke(config.colors[index % config.colors.length]);
      p.circle(x, y, config.radius);
      if (animationEnabled) angles[index] += anglesV[index] * elapsedScale;
    }
  };

  p.remove = ((originalRemove) => () => {
    window.removeEventListener("resize", resize);
    document.removeEventListener("visibilitychange", visibilityChange);
    originalRemove();
  })(p.remove.bind(p));
}
