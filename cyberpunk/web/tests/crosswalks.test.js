import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { findCrosswalks } from "../src/crosswalks.ts";

const intersection = [
  { x: 2, y: 4, direction: "Down" },
  { x: 3, y: 4, direction: "Up" },
  { x: 2, y: 3, direction: "Down" },
  { x: 3, y: 3, direction: "Up" },
];

test("alinea pasos en ambos carriles y los orienta por calle", () => {
  const map = ["#######", "##v^###", "#>>>>>#", "#<<<<<#", "##v^###", "##v^###", "#######"];
  const { crossings, intersections } = findCrosswalks(map, intersection);
  assert.deepEqual([...crossings.entries()].sort(), [
    ["2,4", "horizontal"], ["3,4", "horizontal"],
    ["4,2", "vertical"], ["4,3", "vertical"],
  ]);
  assert.equal(intersections.size, 4);
  assert.ok([...intersections].every(cell => !crossings.has(cell)));
});

test("omite el paso completo si un carril está bloqueado o fuera del mapa", () => {
  const map = ["##v^###", "#>>>>>#", "#<<<<<#", "##v####", "#######"];
  const shifted = intersection.map(item => ({ ...item, y: item.y - 1 }));
  const { crossings } = findCrosswalks(map, shifted);
  assert.equal(crossings.has("3,2"), false);
  assert.equal(crossings.has("3,3"), false);
  assert.equal(crossings.get("0,2"), "vertical");
  assert.equal(crossings.get("0,3"), "vertical");
});

test("en el mapa de la ciudad todos los pasos tienen su pareja y evitan edificios", () => {
  const map = readFileSync(new URL("../../city_files/2026_cyberpunk.txt", import.meta.url), "utf8").trim().split(/\r?\n/);
  const directions = JSON.parse(readFileSync(new URL("../../city_files/intersections.json", import.meta.url), "utf8"));
  const { crossings, intersections } = findCrosswalks(map, directions);
  assert.ok(crossings.size > 0);
  for (const [cell, axis] of crossings) {
    const [row, column] = cell.split(",").map(Number);
    assert.notEqual(map[row][column], "#");
    assert.equal(intersections.has(cell), false);
    const neighbors = axis === "horizontal"
      ? [`${row - 1},${column}`, `${row + 1},${column}`]
      : [`${row},${column - 1}`, `${row},${column + 1}`];
    assert.ok(neighbors.some(neighbor => crossings.get(neighbor) === axis), `Falta pareja para ${cell}`);
  }
});
