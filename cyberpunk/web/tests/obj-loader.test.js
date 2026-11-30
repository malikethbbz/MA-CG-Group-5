import assert from "node:assert/strict";
import test from "node:test";
import { ObjLoader } from "../../modelos3d/codigo/obj_loader.ts";

test("separa objetos, triangula caras y conserva sus coordenadas de textura", () => {
  const loader = new ObjLoader();
  loader.loadMtl("newmtl neon\nmap_Kd gradient.png\nnewmtl glass\nKd 0.1 0.2 0.3");
  const groups = loader.loadObjGroups(`
v 0 0 0
v 1 0 0
v 1 1 0
v 0 1 0
vt 0 0
vt 1 0
vt 1 1
vt 0 1
o Building_01
usemtl neon
f 1/1 2/2 3/3 4/4
o Building_02
usemtl glass
f 1/1 3/3 4/4
`);
  assert.deepEqual(Object.keys(groups), ["Building_01", "Building_02"]);
  assert.equal(groups.Building_01.a_position.data.length, 18);
  assert.deepEqual(groups.Building_01.a_texCoord.data, [0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1]);
  assert.equal(groups.Building_01.a_color.data[3], 3);
  assert.deepEqual(groups.Building_02.a_color.data.slice(0, 4), [0.1, 0.2, 0.3, 1]);
});

test("la lectura sin grupos conserva los triángulos de varios objetos", () => {
  const loader = new ObjLoader();
  const arrays = loader.loadObj("v 0 0 0\nv 1 0 0\nv 0 1 0\no first\nf 1 2 3\no second\nf 1 3 2");
  assert.equal(arrays.a_position.data.length, 18);
});

test("agrupa por material incluso cuando un material aparece varias veces", () => {
  const loader = new ObjLoader();
  loader.loadMtl("newmtl red\nmap_Kd red.png\nnewmtl green\nmap_Kd green.png");
  const groups = loader.loadObjMaterials(`
v 0 0 0
v 1 0 0
v 0 1 0
usemtl red
f 1 2 3
usemtl green
f 1 3 2
usemtl red
f 1 2 3
`);
  assert.equal(loader.getMaterial("red").mapKd, "red.png");
  assert.equal(groups.red.a_position.data.length, 18);
  assert.equal(groups.green.a_position.data.length, 9);
});

