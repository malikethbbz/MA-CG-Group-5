import assert from "node:assert/strict";
import test from "node:test";
import { trafficLightLayout } from "../src/traffic-light-mesh.ts";
import { signalColors } from "../src/signal-colors.ts";

test("cada cabezal queda sobre su carril y mira hacia el acceso correcto", () => {
  const map = ["###", ">>>", "<<<", "###"];
  const right = trafficLightLayout(map, 1, 1, "Right");
  const left = trafficLightLayout(map, 2, 1, "Left");
  assert.equal(right.dx, 1);
  assert.equal(right.headX, -0.35);
  assert.equal(right.poleZ, -0.48);
  assert.equal(left.dx, -1);
  assert.equal(left.headX, 0.35);
  assert.equal(left.poleZ, 0.48);
});

test("también orienta semáforos en carriles verticales", () => {
  const map = ["#v^", "#v^", "#v^"];
  const down = trafficLightLayout(map, 1, 1, "Down");
  const up = trafficLightLayout(map, 1, 2, "Up");
  assert.equal(down.dz, 1);
  assert.equal(down.headZ, -0.35);
  assert.equal(down.poleX, -0.48);
  assert.equal(up.dz, -1);
  assert.equal(up.headZ, 0.35);
  assert.equal(up.poleX, 0.48);
  assert.equal(up.rotation, Math.PI / 2);
});

test("el estado de Mesa enciende solo la lente correspondiente", () => {
  const red = signalColors(false);
  const green = signalColors(true);
  assert.ok(red.red[0] > green.red[0]);
  assert.ok(green.green[1] > red.green[1]);
});
