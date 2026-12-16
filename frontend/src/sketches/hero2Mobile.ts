import type p5 from "p5";

export const heroMobileSketchConfig = {
  colors: ["#61b30fe3", "#ff9727e3", "#ff3b43e3", "#CF00B4e3"],
  frameRate: 30,
  referenceFrameRate: 10,
  radius: 10,
  minimumCircleCount: 18,
  initialAngle: 180,
  initialVelocity: 0.18,
  velocityDivisor: 200,
  backgroundTrail: 30,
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
    p.noStroke();

    for (let index = 0; index < angles.length; index += 1) {
      const wrappedTangent = Math.atan(Math.tan(angles[index])) / (Math.PI / 2);
      const x = p.map(
        wrappedTangent,
        -1,
        1,
        -p.width / 2,
        p.width / 2,
      );
      const y = p.map(
        index,
        0,
        angles.length - 1,
        -p.height * 0.42,
        p.height * 0.42,
      );
      p.fill(config.colors[index % config.colors.length]);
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
