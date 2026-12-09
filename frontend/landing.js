let angles = [];
let anglesV = [];
let radius;

function setup() {
  createCanvas(windowWidth, windowHeight);
  background(0);
  frameRate(20);
  radius = 30;

  const minimumVelocity = random(0.01, 2);
  const velocitySpread = random(1000);
  const total = floor(width / radius) * 0.5;

  for (let i = 0; i < total; i++) {
    angles[i] = map(i, 0, total, 0, TWO_PI);
    anglesV[i] = minimumVelocity + i / velocitySpread;
  }
}

function draw() {
  background(0, 40);
  translate(width / 2, height / 2);

  noStroke();
  fill(255, 0, 0);

  for (let i = 0; i < angles.length; i++) {
    const x = map(i, 0, angles.length - 1, -windowWidth, windowWidth);
    const y = map(sin(angles[i]), -1, 1, -windowHeight, windowHeight);

    circle(x, y, radius);
    angles[i] += anglesV[i];
  }
}
