import assert from "node:assert/strict";
import test from "node:test";
import { createCyberStreets } from "../src/cyber-streets.ts";

function rectangles(mesh, height) {
  const result = [];
  for (let i = 0; i < mesh.a_position.data.length; i += 18) {
    const points = mesh.a_position.data.slice(i, i + 18);
    if (points[1] !== height) continue;
    const xs = points.filter((_, index) => index % 3 === 0);
    const zs = points.filter((_, index) => index % 3 === 2);
    result.push({ width: Math.max(...xs) - Math.min(...xs), depth: Math.max(...zs) - Math.min(...zs) });
  }
  return result;
}

test("las calles cubren solo celdas transitables y conservan sus atributos", () => {
  const mesh = createCyberStreets(["#>#", "#<A"], new Map(), new Set());
  assert.equal(rectangles(mesh, -0.0413).length, 2);
  const vertices = mesh.a_position.data.length / 3;
  assert.equal(mesh.a_color.data.length, vertices * 4);
  assert.equal(mesh.a_normal.data.length, vertices * 3);
  assert.equal(mesh.a_texCoord.data.length, vertices * 2);
});

test("los pasos se orientan según la calle y no agregan divisores en cruces", () => {
  const horizontal = createCyberStreets([">"], new Map([["0,0", "horizontal"]]), new Set());
  const vertical = createCyberStreets(["v"], new Map([["0,0", "vertical"]]), new Set());
  assert.equal(rectangles(horizontal, -0.039).length, 4);
  assert.ok(rectangles(horizontal, -0.039).every(rect => rect.depth > rect.width));
  assert.ok(rectangles(vertical, -0.039).every(rect => rect.width > rect.depth));
  const intersection = createCyberStreets([">", "<"], new Map(), new Set(["0,0"]));
  assert.equal(rectangles(intersection, -0.039).length, 0);
});
