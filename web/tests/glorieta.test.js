import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { findGlorieta, glorietaBoxes, ringArrows } from "../src/glorieta.ts";

const map = readFileSync(new URL("../../city_files/2026_cyberpunk.txt", import.meta.url), "utf8")
  .split(/\r?\n/).filter(Boolean);
const width = map[0].length;
const height = map.length;
// Way each road symbol drives in the scene, where rows grow toward +z
const flow = { ">": [1, 0], "<": [-1, 0], "^": [0, -1], "v": [0, 1] };

test("encuentra la isla de la glorieta alrededor del monumento del mapa", () => {
  const area = findGlorieta(map);
  assert.ok(area);
  assert.deepEqual(area.monument, { x: 15 - (width - 1) / 2, z: 14 - (height - 1) / 2 });
  assert.equal(area.island.size, 11);
  assert.ok([...area.island].every(id => {
    const [row, column] = id.split(",").map(Number);
    return "#A".includes(map[row][column]);
  }));
  assert.equal(area.halfX, 2.5);
  assert.equal(area.halfZ, 1.5);
  assert.equal(area.centerX, area.monument.x);
  assert.equal(area.centerZ, area.monument.z);
});

test("cada flecha del anillo apunta como circulan los carros en su carril", () => {
  const area = findGlorieta(map);
  const arrows = ringArrows(area);
  assert.equal(arrows.length, 4);
  for (const arrow of arrows) {
    const row = arrow.z + (height - 1) / 2;
    const column = arrow.x + (width - 1) / 2;
    assert.deepEqual([arrow.dx, arrow.dz], flow[map[row][column]], `${row},${column}`);
  }
});

test("no hay glorieta sin monumento ni cuando el monumento está en una manzana grande", () => {
  assert.equal(findGlorieta(["<<<<", "v##^", ">>>>"]), null);
  const bigBlock = ["#".repeat(8), ...Array(5).fill("#".repeat(8))];
  bigBlock[2] = "###A####";
  assert.equal(findGlorieta(bigBlock), null);
});

test("dibuja piso, diamante, flechas y monumento con matrices válidas", () => {
  const boxes = glorietaBoxes(findGlorieta(map));
  assert.ok(boxes.length > 20);
  for (const piece of boxes) {
    assert.equal(piece.world.length, 16);
    assert.ok([...piece.world].every(Number.isFinite));
    assert.equal(piece.color.length, 4);
  }
});
