import assert from "node:assert/strict";
import test from "node:test";
import { cubeNormals, cubeVertices } from "../src/cube.ts";

test("el cubo tiene seis caras de dos triángulos sobre su plano y con su normal", () => {
  assert.equal(cubeVertices.length, 36 * 3);
  assert.equal(cubeNormals.length, 36 * 3);
  for (let vertex = 0; vertex < 36; vertex++) {
    const position = cubeVertices.slice(vertex * 3, vertex * 3 + 3);
    const normal = cubeNormals.slice(vertex * 3, vertex * 3 + 3);
    const axis = normal.findIndex(value => value !== 0);
    assert.equal(position[axis], normal[axis], `vértice ${vertex}`);
  }
  // Each face covers its whole square: its two triangles use all four corners
  for (let face = 0; face < 6; face++) {
    const corners = new Set();
    for (let vertex = face * 6; vertex < face * 6 + 6; vertex++) {
      corners.add(cubeVertices.slice(vertex * 3, vertex * 3 + 3).join(","));
    }
    assert.equal(corners.size, 4, `cara ${face}`);
  }
});
