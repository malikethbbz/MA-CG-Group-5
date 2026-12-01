import assert from "node:assert/strict";
import test from "node:test";
import { fillMissingNormals } from "../src/normals.ts";

test("calcula las normales faltantes sin reemplazar las del modelo", () => {
  const positions = [0, 0, 0, 1, 0, 0, 0, 1, 0];
  const normals = [0, 0, 0, 0, 1, 0, 0, 0, 0];
  fillMissingNormals(positions, normals);
  assert.deepEqual(normals, [0, 0, 1, 0, 1, 0, 0, 0, 1]);
});

test("conserva normales finitas en triángulos degenerados y rechaza atributos inválidos", () => {
  const normals = Array(9).fill(0);
  fillMissingNormals(Array(9).fill(0), normals);
  assert.deepEqual(normals, [0, 1, 0, 0, 1, 0, 0, 1, 0]);
  assert.throws(() => fillMissingNormals(Array(9).fill(0), []), /normales válidas/);
  assert.throws(() => fillMissingNormals(Array(9).fill(0), [NaN, ...Array(8).fill(0)]), /normal inválida/);
});
