import assert from "node:assert/strict";
import test from "node:test";
import { drawHeatmap, drawHeatmapExport } from "../src/heatmap.ts";

test("muestra el mapa y colorea las celdas según sus visitas", () => {
  const cells = [];
  const context = {
    canvas: {},
    fillStyle: "",
    fillRect(x, y) { cells.push({ x, y, color: this.fillStyle }); },
  };
  const maximum = drawHeatmap(context, [">#D", ">>>"], [[0, 0, 0], [1, 2, 4]]);
  assert.equal(maximum, 4);
  assert.deepEqual(context.canvas, { width: 3, height: 2 });
  assert.equal(cells[0].color, "#171d2d");
  assert.equal(cells[1].color, "#45465c");
  assert.equal(cells[2].color, "#d1a950");
  assert.equal(cells[3].color, "hsl(165, 90%, 50%)");
  assert.equal(cells[4].color, "hsl(110, 90%, 50%)");
  assert.equal(cells[5].color, "hsl(0, 90%, 50%)");
});

test("la torre de la glorieta se muestra como edificio en el mapa de calor", () => {
  const context = { canvas: {}, fillStyle: "", fillRect() {} };
  drawHeatmap(context, ["A"], [[0]]);
  assert.equal(context.fillStyle, "#45465c");
});

test("rechaza matrices de visitas incompatibles con el mapa", () => {
  const context = { canvas: {}, fillRect() {} };
  assert.throws(() => drawHeatmap(context, [">>"], [[0]]), /no coinciden/);
  assert.throws(() => drawHeatmap(context, [">>"], [[0, -1]]), /no coinciden/);
});

test("prepara una imagen ampliada con el paso y la escala de visitas", () => {
  const labels = [];
  const stops = [];
  const context = {
    canvas: {},
    fillRect() {},
    fillText(text) { labels.push(text); },
    drawImage(...args) { this.image = args; },
    createLinearGradient() { return { addColorStop: (...args) => stops.push(args) }; },
  };
  const source = { width: 36, height: 35 };
  drawHeatmapExport(context, source, 42, 7);
  assert.deepEqual(context.canvas, { width: 720, height: 850 });
  assert.deepEqual(context.image, [source, 0, 62, 720, 700]);
  assert.equal(context.imageSmoothingEnabled, false);
  assert.ok(labels.includes("Paso 42 · Máximo: 7 visitas"));
  assert.ok(labels.includes("Menos visitas"));
  assert.ok(labels.includes("Más visitas"));
  assert.equal(stops.length, 3);
});
