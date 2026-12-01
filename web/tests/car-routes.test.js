import assert from "node:assert/strict";
import test from "node:test";
import { createCarRoutes, routeStyle } from "../src/car-routes.ts";

test("dibuja cada tramo restante con el color correspondiente y flechas", () => {
  const cars = [{ id: "1", route: [{ x: 0, y: 1 }, { x: 1, y: 1 }, { x: 1, y: 2 }] }];
  const mesh = createCarRoutes(cars, 4, 4);
  assert.equal(mesh.a_position.data.length, 2 * 9 * 3);
  assert.equal(mesh.a_color.data.length, 2 * 9 * 4);
  assert.deepEqual(mesh.a_color.data.slice(0, 3), routeStyle("1").color.slice(0, 3));
  assert.ok(mesh.a_color.data.filter((_, index) => index % 4 === 3).every(flag => flag === 2));
  const remaining = createCarRoutes([{ ...cars[0], route: cars[0].route.slice(1) }], 4, 4);
  assert.equal(remaining.a_position.data.length, 9 * 3);
});

test("distingue carros y rechaza rutas con saltos", () => {
  assert.notDeepEqual(routeStyle("1").color, routeStyle("2").color);
  assert.notDeepEqual(
    [routeStyle("1").offsetX, routeStyle("1").offsetZ],
    [routeStyle("2").offsetX, routeStyle("2").offsetZ],
  );
  assert.throws(() => createCarRoutes([{ id: "1", route: [{ x: 0, y: 0 }, { x: 2, y: 0 }] }], 4, 4), /no consecutivas/);
  assert.equal(createCarRoutes([], 4, 4).a_position.data.length, 0);
});

test("dibuja los tramos diagonales de las esquinas de la glorieta con el mismo ancho", () => {
  const straight = createCarRoutes([{ id: "1", route: [{ x: 1, y: 1 }, { x: 2, y: 1 }] }], 4, 4);
  const diagonal = createCarRoutes([{ id: "1", route: [{ x: 1, y: 1 }, { x: 2, y: 2 }] }], 4, 4);
  assert.equal(diagonal.a_position.data.length, straight.a_position.data.length);
  const shaftWidth = mesh => Math.hypot(mesh[0] - mesh[15], mesh[2] - mesh[17]);
  assert.ok(Math.abs(shaftWidth(diagonal.a_position.data) - shaftWidth(straight.a_position.data)) < 1e-9);
});
