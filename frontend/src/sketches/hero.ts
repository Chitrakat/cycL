import type p5 from "p5";

export const heroSketchConfig = {
  colors: ["#61b30fbf", "#ff9727bf", "#ff3b43bf"],
  seed: 2001,
  frameRate: 30,
  radius: 150,
  minimumVelocity: 0.04,
  maximumVelocity: 0.06,
  velocityDivisor: 4000,
  backgroundTrail: 90,
  // bm: "DIFFERENCE"
} as const;

export type HeroSketchConfig = typeof heroSketchConfig;

export function drawHeroSketch(
  p: p5,
  config: HeroSketchConfig,
) {
  const animationEnabled = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let angles: number[] = [];
  let anglesV: number[] = [];
  let colors: number[] = [];

  const createPattern = () => {
    p.randomSeed(config.seed);
    // p.blendMode("");
    const rnum = p.random(config.minimumVelocity, config.maximumVelocity);
    const rnum2 = p.random(config.velocityDivisor);
    const total = Math.floor(p.width / (config.radius * 2)) * 10;

    angles = [];
    anglesV = [];
    colors = [];
    for (let index = 0; index < total; index += 1) {
      angles[index] = p.map(index, 0, total, 0, p.TWO_PI);
      anglesV[index] = rnum + index / rnum2;
      colors[index] = Math.floor(p.random(config.colors.length));
    }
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
    p.background(0, config.backgroundTrail);
    p.translate(p.width / 2, p.height / 2);
    p.noStroke();
    for (let index = 0; index < angles.length; index += 1) {
      const x = p.map(index, 0, angles.length - 1, -p.width, p.width);
      const y = p.map(
        Math.sin(angles[index]),
        -1,
        1,
        -p.height,
        p.height,
      );
      p.fill(config.colors[colors[index]]);
      // p.stroke(0)
      p.circle(x, y, config.radius * 2);
      if (animationEnabled) angles[index] += anglesV[index];
    }
  };

  p.remove = ((originalRemove) => () => {
    window.removeEventListener("resize", resize);
    document.removeEventListener("visibilitychange", visibilityChange);
    originalRemove();
  })(p.remove.bind(p));
}
