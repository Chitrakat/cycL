//let angle = 0;
let angleV = 1; // Give it an initial value and avoid increasing it continuously
let angles = [];
let anglesV = [];
let r = 20;

function setup() {
  createCanvas(800, 800);
  frameRate(60);
  // blendMode(HARD_LIGHT);
  
  background(0);
  // let div = random(700, 10000)
  let div = 10;
  let total = floor(width / (r * 2));

  // Initialize the angles array with values
  for (let i = 0; i < total; i++) {
    angles[i] = 0;
    // anglesV[i] = random(-0.1, 0.1);
    anglesV[i] = 0.1 + i / div; // 0.01, 100 is pretty cool too 
  }
}

function draw() {
  background(0,9);
  translate(width / 2, height / 2);
  fill(0)

  for (let i = 0; i < angles.length; i++) {
    let y = map(i, 0, angles.length - 1, -height/2, height/2);
    // Funky stuff, comment prev let out 
    // let y = map(sin(angles[i]), -1, 1, -400, 400);
    // translate(mouseX, mouseY);

    // Map x using the correct index
    let x = map(tan(angles[i]), -1, 1, -width/2, width/2);

    strokeWeight(1);
    stroke(255, 238, 33, 200);
    // square(x, y, r );
    circle(x, y, r);

    angles[i] += anglesV[i]; 
  }
}
