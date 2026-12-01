import { M4, V3, type Mat4 } from "./libs/3d-lib.ts";
import { ObjLoader, type ObjArrays } from "../../modelos3d/codigo/obj_loader.ts";
import { signalColors } from "./signal-colors.ts";
import { findCrosswalks } from "./crosswalks.ts";
import { createCyberStreets } from "./cyber-streets.ts";
import { trafficLightLayout, type TrafficDirection } from "./traffic-light-mesh.ts";
import { fillMissingNormals } from "./normals.ts";
import { vertexShaderSource, fragmentShaderSource } from "./phong-shaders.ts";
import { createCarRoutes, routeStyle } from "./car-routes.ts";
import intersectionDirections from "../../city_files/intersections.json";
import models from "../../modelos3d/modelos/modelos.json";
import voltaroObj from "../../modelos3d/modelos/vehiculos/car_voltaro.obj?raw";
import voltaroMtl from "../../modelos3d/modelos/vehiculos/car_voltaro.mtl?raw";
import voltaroBodyObj from "../../modelos3d/modelos/vehiculos/car_voltaro_body.obj?raw";
import voltaroGlowObj from "../../modelos3d/modelos/vehiculos/car_voltaro_glow.obj?raw";
import taxiObj from "../../modelos3d/modelos/vehiculos/car_metro_cab.obj?raw";
import taxiMtl from "../../modelos3d/modelos/vehiculos/car_metro_cab.mtl?raw";
import taxiGlowObj from "../../modelos3d/modelos/vehiculos/car_metro_cab_glow.obj?raw";
import wheelObj from "../../modelos3d/modelos/vehiculos/wheel_standard.obj?raw";
import wheelMtl from "../../modelos3d/modelos/vehiculos/wheel_standard.mtl?raw";
import nodoVerticeObj from "../../modelos3d/modelos/edificios/nodo_vertice.obj?raw";
import nodoVerticeMtl from "../../modelos3d/modelos/edificios/nodo_vertice.mtl?raw";
import nodoVerticeGlowObj from "../../modelos3d/modelos/edificios/nodo_vertice_glow.obj?raw";
import nodoVerticeGlowMtl from "../../modelos3d/modelos/edificios/nodo_vertice_glow.mtl?raw";
import bloqueColmenaObj from "../../modelos3d/modelos/edificios/bloque_colmena.obj?raw";
import bloqueColmenaMtl from "../../modelos3d/modelos/edificios/bloque_colmena.mtl?raw";
import bloqueColmenaBodyObj from "../../modelos3d/modelos/edificios/bloque_colmena_body.obj?raw";
import bloqueColmenaBodyMtl from "../../modelos3d/modelos/edificios/bloque_colmena_body.mtl?raw";
import bloqueColmenaGlowObj from "../../modelos3d/modelos/edificios/bloque_colmena_glow.obj?raw";
import bloqueColmenaGlowMtl from "../../modelos3d/modelos/edificios/bloque_colmena_glow.mtl?raw";
import plazaZenitObj from "../../modelos3d/modelos/edificios/plaza_zenit.obj?raw";
import plazaZenitMtl from "../../modelos3d/modelos/edificios/plaza_zenit.mtl?raw";
import plazaZenitGlowObj from "../../modelos3d/modelos/edificios/plaza_zenit_glow.obj?raw";
import plazaZenitGlowMtl from "../../modelos3d/modelos/edificios/plaza_zenit_glow.mtl?raw";
import towerObj from "../../modelos3d/modelos/edificios/saka_tower.obj?raw";
import towerMtl from "../../modelos3d/modelos/edificios/saka_tower.mtl?raw";
import towerGlowObj from "../../modelos3d/modelos/edificios/saka_tower_glow.obj?raw";

type Position = { x: number; y: number };
type Car = Position & { id: string; direction: string; destination: Position; route: Position[] };
type TrafficLight = Position & { green: boolean; approaches: TrafficDirection[] };
type CityState = {
  width: number;
  height: number;
  map: string[];
  step: number;
  cars: Car[];
  trafficLights: TrafficLight[];
  obstacles: Position[];
  destinations: Position[];
  carsCreated: number;
  carsArrived: number;
  trafficWaitSteps: number;
  signalWaitSteps: number;
  intersectionWaitSteps: number;
  averageTripSteps: number | null;
  carLimit: number;
  running: boolean;
  acceptingCars: boolean;
  stopReason: "limit" | "spawn_blocked" | null;
};

const api = "http://127.0.0.1:8586";
const towerSite = { row: 18, column: 17 };

function getElement<T extends HTMLElement>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) throw new Error(`No se encontró el elemento ${selector}.`);
  return element;
}

function getWebGL2Context(target: HTMLCanvasElement): WebGL2RenderingContext {
  const context = target.getContext("webgl2");
  if (!context) throw new Error("Este navegador no tiene WebGL 2 habilitado.");
  return context;
}

const canvas = getElement<HTMLCanvasElement>("#city-canvas");
const statusText = getElement<HTMLElement>("#status");
const errorText = getElement<HTMLElement>("#error-message");
const assetText = getElement<HTMLElement>("#asset-message");
const routeList = getElement<HTMLUListElement>("#route-list");
const playButton = getElement<HTMLButtonElement>("#play-button");
const stepButton = getElement<HTMLButtonElement>("#step-button");
const resetButton = getElement<HTMLButtonElement>("#reset-button");
const cameraResetButton = getElement<HTMLButtonElement>("#camera-reset");
const carCount = getElement<HTMLInputElement>("#car-count");
const gl = getWebGL2Context(canvas);

function compileShader(type: number, source: string): WebGLShader {
  const shader = gl.createShader(type);
  if (!shader) throw new Error("No se pudo crear un shader WebGL.");
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    const message = gl.getShaderInfoLog(shader) ?? "Error desconocido compilando shader.";
    gl.deleteShader(shader);
    throw new Error(message);
  }
  return shader;
}

const program = gl.createProgram();
if (!program) throw new Error("No se pudo crear el programa WebGL.");
gl.attachShader(program, compileShader(gl.VERTEX_SHADER, vertexShaderSource));
gl.attachShader(program, compileShader(gl.FRAGMENT_SHADER, fragmentShaderSource));
gl.linkProgram(program);
if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
  throw new Error(gl.getProgramInfoLog(program) ?? "No se pudo enlazar el programa WebGL.");
}

const vertices = new Float32Array([
  -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, -1, 1, 1, 1, 1, -1, 1, 1,
  1, -1, -1, -1, -1, -1, -1, 1, -1, 1, -1, -1, -1, 1, -1, 1, 1, -1,
  -1, 1, -1, -1, 1, 1, 1, 1, 1, -1, 1, -1, -1, 1, -1, 1, 1, 1, 1, 1, -1,
  -1, -1, 1, -1, -1, -1, 1, -1, -1, -1, -1, 1, 1, -1, -1, 1, -1, 1,
  1, -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, -1, 1, 1, 1, 1, -1, 1,
  -1, -1, -1, -1, -1, 1, -1, 1, 1, -1, -1, -1, -1, 1, 1, -1, 1, -1,
]);

const vertexBuffer = gl.createBuffer();
if (!vertexBuffer) throw new Error("No se pudo crear el buffer de geometría.");
gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);

const cubeNormalBuffer = gl.createBuffer();
if (!cubeNormalBuffer) throw new Error("No se pudo crear el buffer de normales.");
const cubeNormals = [
  [0, 0, 1], [0, 0, -1], [0, 1, 0],
  [0, -1, 0], [1, 0, 0], [-1, 0, 0],
].flatMap(normal => Array(6).fill(normal).flat());
gl.bindBuffer(gl.ARRAY_BUFFER, cubeNormalBuffer);
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(cubeNormals), gl.STATIC_DRAW);

const positionAttribute = gl.getAttribLocation(program, "a_position");
const normalAttribute = gl.getAttribLocation(program, "a_normal");
const colorAttribute = gl.getAttribLocation(program, "a_color");
const texCoordAttribute = gl.getAttribLocation(program, "a_texCoord");
const matrixUniform = gl.getUniformLocation(program, "u_worldViewProjection");
const worldUniform = gl.getUniformLocation(program, "u_world");
const normalMatrixUniform = gl.getUniformLocation(program, "u_normalMat");
const viewPositionUniform = gl.getUniformLocation(program, "u_viewWorldPosition");
const emissiveUniform = gl.getUniformLocation(program, "u_emissive");
const colorUniform = gl.getUniformLocation(program, "u_color");
if (positionAttribute < 0 || normalAttribute < 0 || colorAttribute < 0 || texCoordAttribute < 0 ||
    matrixUniform === null || worldUniform === null || normalMatrixUniform === null ||
    viewPositionUniform === null || emissiveUniform === null || colorUniform === null) {
  throw new Error("No se encontraron atributos o uniformes requeridos en WebGL.");
}

type Mesh = { positions: WebGLBuffer; normals: WebGLBuffer; colors: WebGLBuffer; texCoords: WebGLBuffer; count: number; texture: WebGLTexture | null };

function createMesh(arrays: ObjArrays, texture: WebGLTexture | null = null): Mesh {
  if (!arrays.a_position.data.length || arrays.a_position.data.length % 9 !== 0 ||
      arrays.a_color.data.length !== arrays.a_position.data.length / 3 * 4 ||
      arrays.a_texCoord.data.length !== arrays.a_position.data.length / 3 * 2) {
    throw new Error("El modelo OBJ no contiene triángulos y colores válidos.");
  }
  fillMissingNormals(arrays.a_position.data, arrays.a_normal.data);
  const positions = gl.createBuffer();
  const normals = gl.createBuffer();
  const meshColors = gl.createBuffer();
  const texCoords = gl.createBuffer();
  if (!positions || !normals || !meshColors || !texCoords) throw new Error("No se pudieron crear los buffers del modelo.");
  gl.bindBuffer(gl.ARRAY_BUFFER, positions);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arrays.a_position.data), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, normals);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arrays.a_normal.data), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, meshColors);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arrays.a_color.data), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, texCoords);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arrays.a_texCoord.data), gl.STATIC_DRAW);
  return { positions, normals, colors: meshColors, texCoords, count: arrays.a_position.data.length / 3, texture };
}

function loadMesh(obj: string, mtl: string): Mesh {
  const loader = new ObjLoader();
  loader.loadMtl(mtl);
  return createMesh(loader.loadObj(obj));
}

const signalArrow = createMesh({
  a_position: { numComponents: 3, data: [
    -0.25, 0, -0.055, -0.06, 0, -0.055, -0.06, 0, 0.055,
    -0.25, 0, -0.055, -0.06, 0, 0.055, -0.25, 0, 0.055,
    0.20, 0, 0, -0.06, 0, -0.15, -0.06, 0, 0.15,
  ] },
  a_color: { numComponents: 4, data: Array(9).fill([0, 0, 0, 0]).flat() },
  a_normal: { numComponents: 3, data: Array(9).fill([0, 1, 0]).flat() },
  a_texCoord: { numComponents: 2, data: Array(9).fill([0, 0]).flat() },
});

const meshes = {
  voltaro: [loadMesh(voltaroObj, voltaroMtl), loadMesh(voltaroBodyObj, voltaroMtl), loadMesh(voltaroGlowObj, voltaroMtl)],
  taxi: [loadMesh(taxiObj, taxiMtl), loadMesh(taxiGlowObj, taxiMtl)],
  wheel: loadMesh(wheelObj, wheelMtl),
  buildings: [
    [loadMesh(nodoVerticeObj, nodoVerticeMtl), loadMesh(nodoVerticeGlowObj, nodoVerticeGlowMtl)],
    [loadMesh(bloqueColmenaObj, bloqueColmenaMtl), loadMesh(bloqueColmenaBodyObj, bloqueColmenaBodyMtl),
      loadMesh(bloqueColmenaGlowObj, bloqueColmenaGlowMtl)],
    [loadMesh(plazaZenitObj, plazaZenitMtl), loadMesh(plazaZenitGlowObj, plazaZenitGlowMtl)],
  ],
  tower: [loadMesh(towerObj, towerMtl), loadMesh(towerGlowObj, towerMtl)],
};

type Building = { mesh: Mesh; scale: number; centerX: number; bottom: number; centerZ: number };
let buildings: Building[] = [];
let sidewalk: Mesh | null = null;
let streets: Mesh | null = null;
let carRoutes: Mesh | null = null;
let roadLayout = findCrosswalks([], []);

async function fetchAsset(name: string): Promise<Response> {
  const response = await fetch(`${api}/city-assets/${name}`);
  if (!response.ok) throw new Error(`No se pudo cargar ${name} (HTTP ${response.status}).`);
  return response;
}

async function loadTexture(name: string, repeat = false): Promise<WebGLTexture> {
  const image = await createImageBitmap(await (await fetchAsset(name)).blob(), { imageOrientation: "flipY" });
  const texture = gl.createTexture();
  if (!texture) throw new Error(`No se pudo crear la textura ${name}.`);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, texture);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
  if (repeat) gl.generateMipmap(gl.TEXTURE_2D);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, repeat ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE);
  image.close();
  return texture;
}

async function loadCityBuildings(): Promise<void> {
  const [obj, mtl, texture] = await Promise.all([
    fetchAsset("buildings.obj").then(response => response.text()),
    fetchAsset("buildings.mtl").then(response => response.text()),
    loadTexture("gradient.png"),
  ]);

  const loader = new ObjLoader();
  loader.loadMtl(mtl);
  const groups = loader.loadObjGroups(obj);
  const loaded: Building[] = [];
  for (const [name, arrays] of Object.entries(groups).sort(([a], [b]) => a.localeCompare(b))) {
    if (!/^Building_\d+$/.test(name)) continue;
    const min = [Infinity, Infinity, Infinity];
    const max = [-Infinity, -Infinity, -Infinity];
    const positions = arrays.a_position.data;
    for (let i = 0; i < positions.length; i += 3) {
      for (let axis = 0; axis < 3; axis++) {
        min[axis] = Math.min(min[axis], positions[i + axis]);
        max[axis] = Math.max(max[axis], positions[i + axis]);
      }
    }
    const scale = Math.min(0.82 / Math.max(max[0] - min[0], max[2] - min[2]), 4 / (max[1] - min[1]));
    if (!Number.isFinite(scale) || scale <= 0) throw new Error(`El edificio ${name} no tiene dimensiones válidas.`);
    loaded.push({ mesh: createMesh(arrays, texture), scale, centerX: (min[0] + max[0]) / 2,
      bottom: min[1], centerZ: (min[2] + max[2]) / 2 });
  }
  if (!loaded.length) throw new Error("El paquete no contiene edificios reconocibles.");
  buildings = loaded;
}

async function loadSidewalk(): Promise<void> {
  const sidewalkTexture = await loadTexture("psx-sidewalk_tile.png", true);
  sidewalk = createMesh({
    a_position: { numComponents: 3, data: [-0.5, 0, -0.5, 0.5, 0, -0.5, 0.5, 0, 0.5,
      -0.5, 0, -0.5, 0.5, 0, 0.5, -0.5, 0, 0.5] },
    a_texCoord: { numComponents: 2, data: [0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1] },
    a_color: { numComponents: 4, data: Array(6).fill([1, 1, 1, 3]).flat() },
    a_normal: { numComponents: 3, data: Array(6).fill([0, 1, 0]).flat() },
  }, sidewalkTexture);
}

gl.enable(gl.DEPTH_TEST);
gl.disable(gl.CULL_FACE);

let state: CityState | null = null;
let playing = false;
let busy = false;
let lastTick = 0;
let angle = 0.58;
let elevation = Math.atan(0.82);
let zoom = 29 * Math.hypot(1, 0.82);
let targetX = 0;
let targetZ = 0;
let dragging: "orbit" | "pan" | null = null;
let previousX = 0;
let previousY = 0;
const animations = new Map<string, { from: Position; started: number; wheelAngle: number; distance: number }>();
const animationDuration = 450;

const colors = {
  ground: [0.035, 0.045, 0.075, 1],
  buildingA: [0.38, 0.11, 0.48, 1],
  buildingB: [0.12, 0.27, 0.42, 1],
  sidewalk: [0.18, 0.19, 0.22, 1],
  destination: [0.58, 0.42, 0.16, 1],
  car: [0.12, 0.83, 0.94, 1],
  pole: [0.16, 0.2, 0.25, 1],
  signalBody: [0.055, 0.075, 0.105, 1],
  lane: [0.2, 0.82, 0.91, 1],
};

function cellPosition(x: number, y: number): [number, number] {
  if (!state) return [0, 0];
  return [x - (state.width - 1) / 2, (state.height - 1) / 2 - y];
}

function resetCamera(width: number, height: number): void {
  angle = 0.58;
  elevation = Math.atan(0.82);
  zoom = 29 * Math.max(width, height) / 16 * Math.hypot(1, 0.82);
  targetX = 0;
  targetZ = 0;
}

function drawCube(viewProjection: Mat4, x: number, y: number, z: number, sx: number, sy: number, sz: number, color: number[], emissive = false) {
  const scale = M4.scale(V3.create(sx, sy, sz));
  const translation = M4.translation(V3.create(x, y, z));
  const world = M4.multiply(translation, scale);
  const worldViewProjection = M4.multiply(viewProjection, world);
  gl.uniformMatrix4fv(matrixUniform, false, worldViewProjection);
  gl.uniformMatrix4fv(worldUniform, false, world);
  gl.uniformMatrix4fv(normalMatrixUniform, false, M4.scale(V3.create(1 / sx, 1 / sy, 1 / sz)));
  gl.uniform1i(emissiveUniform, emissive ? 1 : 0);
  gl.uniform4fv(colorUniform, color);
  gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
  gl.enableVertexAttribArray(positionAttribute);
  gl.vertexAttribPointer(positionAttribute, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, cubeNormalBuffer);
  gl.enableVertexAttribArray(normalAttribute);
  gl.vertexAttribPointer(normalAttribute, 3, gl.FLOAT, false, 0, 0);
  gl.disableVertexAttribArray(colorAttribute);
  gl.vertexAttrib4f(colorAttribute, 0, 0, 0, 0);
  gl.disableVertexAttribArray(texCoordAttribute);
  gl.vertexAttrib2f(texCoordAttribute, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, 36);
}

function drawMesh(mesh: Mesh, viewProjection: Mat4, world: Mat4, color: number[], emissive = false): void {
  gl.uniformMatrix4fv(matrixUniform, false, M4.multiply(viewProjection, world));
  gl.uniformMatrix4fv(worldUniform, false, world);
  gl.uniformMatrix4fv(normalMatrixUniform, false, M4.transpose(M4.inverse(world)));
  gl.uniform1i(emissiveUniform, emissive ? 1 : 0);
  gl.uniform4fv(colorUniform, color);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, mesh.texture);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.positions);
  gl.enableVertexAttribArray(positionAttribute);
  gl.vertexAttribPointer(positionAttribute, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.normals);
  gl.enableVertexAttribArray(normalAttribute);
  gl.vertexAttribPointer(normalAttribute, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.colors);
  gl.enableVertexAttribArray(colorAttribute);
  gl.vertexAttribPointer(colorAttribute, 4, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.texCoords);
  gl.enableVertexAttribArray(texCoordAttribute);
  gl.vertexAttribPointer(texCoordAttribute, 2, gl.FLOAT, false, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
}

function render(): void {
  const displayWidth = Math.floor(canvas.clientWidth * window.devicePixelRatio);
  const displayHeight = Math.floor(canvas.clientHeight * window.devicePixelRatio);
  if (canvas.width !== displayWidth || canvas.height !== displayHeight) {
    canvas.width = displayWidth;
    canvas.height = displayHeight;
  }
  gl.viewport(0, 0, canvas.width, canvas.height);
  gl.clearColor(0.035, 0.045, 0.075, 1);
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

  if (state) {
    const center = V3.create(targetX, 0, targetZ);
    const horizontal = Math.cos(elevation) * zoom;
    const eye = V3.create(targetX + Math.sin(angle) * horizontal,
      Math.sin(elevation) * zoom, targetZ + Math.cos(angle) * horizontal);
    const camera = M4.lookAt(eye, center, V3.create(0, 1, 0));
    const view = M4.inverse(camera);
    const projection = M4.perspective(Math.PI / 4, canvas.width / canvas.height, 0.1, 200);
    const viewProjection = M4.multiply(projection, view);
    gl.useProgram(program);
    gl.uniform3fv(viewPositionUniform, eye);
    drawCube(viewProjection, 0, -0.28, 0, state.width / 2, 0.08, state.height / 2, colors.ground);
    if (streets) drawMesh(streets, viewProjection, M4.identity(), [1, 1, 1, 1]);
    if (carRoutes) drawMesh(carRoutes, viewProjection, M4.identity(), [1, 1, 1, 1]);
    for (let row = 0; row < state.height; row++) {
      for (let column = 0; column < state.width; column++) {
        const symbol = state.map[row][column];
        const [x, z] = cellPosition(column, state.height - row - 1);
        if (symbol === "#") {
          const buildingBase = -0.0038;
          drawCube(viewProjection, x, -0.104, z, 0.5, 0.096, 0.5, colors.sidewalk);
          if (sidewalk) {
            drawMesh(sidewalk, viewProjection, M4.translation(V3.create(x, buildingBase, z)), [1, 1, 1, 1]);
          }
          if ((row === towerSite.row || row === towerSite.row + 1) &&
              (column === towerSite.column || column === towerSite.column + 1)) {
            continue;
          }
          const buildingVariant = (row + column) % 5;
          if (buildingVariant < 3) {
            const buildingWorld = M4.translation(V3.create(x, buildingBase, z));
            const shade = (row + column) % 2 === 0 ? colors.buildingA : colors.buildingB;
            for (const mesh of meshes.buildings[buildingVariant]) {
              drawMesh(mesh, viewProjection, buildingWorld, shade);
            }
          } else if (buildings.length) {
            const building = buildings[(row * 17 + column * 7) % buildings.length];
            const translate = M4.translation(V3.create(x, buildingBase, z));
            const scale = M4.scale(V3.create(building.scale, building.scale, building.scale));
            const center = M4.translation(V3.create(-building.centerX, -building.bottom, -building.centerZ));
            const world = M4.multiply(translate, M4.multiply(scale, center));
            drawMesh(building.mesh, viewProjection, world, [1, 1, 1, 1]);
          } else {
            const shade = (row + column) % 2 === 0 ? colors.buildingA : colors.buildingB;
            drawCube(viewProjection, x, buildingBase + 0.92, z, 0.43, 0.92, 0.43, shade);
            drawCube(viewProjection, x, buildingBase + 1.88, z, 0.13, 0.035, 0.13, colors.lane);
          }
        } else {
          if (symbol === "D") {
            drawCube(viewProjection, x, -0.035, z, 0.12, 0.006, 0.12, colors.destination);
          }
        }
      }
    }

    const [towerX, towerZ] = cellPosition(
      towerSite.column + 0.5,
      state.height - towerSite.row - 1.5,
    );
    const towerWorld = M4.translation(V3.create(towerX, -0.0038, towerZ));
    for (const mesh of meshes.tower) drawMesh(mesh, viewProjection, towerWorld, [1, 1, 1, 1]);

    for (const light of state.trafficLights) {
      const [x, z] = cellPosition(light.x, light.y);
      const row = state.height - light.y - 1;
      const lenses = signalColors(light.green);
      const activeColor = light.green ? lenses.green : lenses.red;
      for (const direction of light.approaches) {
        const layout = trafficLightLayout(state.map, row, light.x, direction);
        const { dx, dz } = layout;
        const horizontal = dx !== 0;
        const headX = x + layout.headX;
        const headZ = z + layout.headZ;
        const poleX = x + layout.poleX;
        const poleZ = z + layout.poleZ;
        drawCube(viewProjection, x - dx * 0.46, -0.018, z - dz * 0.46,
          horizontal ? 0.025 : 0.40, 0.004, horizontal ? 0.40 : 0.025, activeColor, true);
        const arrowWorld = M4.multiply(
          M4.translation(V3.create(x - dx * 0.16, -0.012, z - dz * 0.16)),
          M4.rotationY(layout.rotation),
        );
        drawMesh(signalArrow, viewProjection, arrowWorld, activeColor, true);
        drawCube(viewProjection, poleX, 0.02, poleZ, 0.075, 0.06, 0.075, colors.signalBody);
        drawCube(viewProjection, poleX, 0.87, poleZ, 0.045, 0.85, 0.045, colors.pole);
        drawCube(viewProjection, (poleX + headX) / 2, 1.72, (poleZ + headZ) / 2,
          horizontal ? 0.04 : Math.abs(poleX - headX) / 2 + 0.04, 0.04,
          horizontal ? Math.abs(poleZ - headZ) / 2 + 0.04 : 0.04, colors.pole);
        drawCube(viewProjection, headX, 1.84, headZ,
          horizontal ? 0.08 : 0.18, 0.29, horizontal ? 0.18 : 0.08, colors.signalBody);
        drawCube(viewProjection, headX, 2.15, headZ,
          horizontal ? 0.10 : 0.20, 0.035, horizontal ? 0.20 : 0.10, activeColor, true);
        for (const face of [-1, 1]) {
          const faceX = headX + face * dx * 0.084;
          const faceZ = headZ + face * dz * 0.084;
          drawCube(viewProjection, faceX, 1.98, faceZ,
            horizontal ? 0.006 : 0.13, 0.08, horizontal ? 0.13 : 0.006, lenses.red, true);
          drawCube(viewProjection, faceX, 1.70, faceZ,
            horizontal ? 0.006 : 0.13, 0.08, horizontal ? 0.13 : 0.006, lenses.green, true);
        }
      }
    }

    for (const car of state.cars) {
      const animation = animations.get(car.id);
      const progress = animation ? Math.min((performance.now() - animation.started) / animationDuration, 1) : 1;
      const from = animation?.from ?? car;
      const [x, z] = cellPosition(from.x + (car.x - from.x) * progress, from.y + (car.y - from.y) * progress);
      const style = routeStyle(car.id);
      const [destinationX, destinationZ] = cellPosition(car.destination.x, car.destination.y);
      const markerX = destinationX + style.offsetX;
      const markerZ = destinationZ + style.offsetZ;
      drawCube(viewProjection, markerX, 0.48, markerZ, 0.02, 0.52, 0.02, style.color, true);
      drawCube(viewProjection, markerX, 1.06, markerZ, 0.09, 0.09, 0.09, style.color, true);
      drawCube(viewProjection, x, 0.36, z, 0.065, 0.045, 0.065, style.color, true);
      const angles: Record<string, number> = { Right: Math.PI / 2, Left: -Math.PI / 2, Up: Math.PI, Down: 0 };
      const rotation = angles[car.direction];
      if (rotation === undefined) throw new Error(`Dirección de carro desconocida: ${car.direction}`);
      const world = M4.multiply(M4.translation(V3.create(x, -0.035, z)), M4.rotationY(rotation));
      const isTaxi = Number(car.id) % 2 === 0;
      const carMeshes = isTaxi ? meshes.taxi : meshes.voltaro;
      for (const mesh of carMeshes) drawMesh(mesh, viewProjection, world, colors.car);
      const wheelSpec = isTaxi ? models.car_metro_cab.ruedas : models.car_voltaro.ruedas;
      const wheelAngle = animation ? animation.wheelAngle + animation.distance * progress / wheelSpec.radio : 0;
      for (const offset of wheelSpec.posiciones) {
        const wheelTransform = M4.multiply(
          M4.translation(V3.create(offset[0], offset[1], offset[2])),
          M4.rotationX(wheelAngle),
        );
        drawMesh(meshes.wheel, viewProjection, M4.multiply(world, wheelTransform), [1, 1, 1, 1]);
      }
    }
  }
  requestAnimationFrame(render);
}

function showState(nextState: CityState): void {
  if (!state || state.map.join("\n") !== nextState.map.join("\n")) {
    if (![0, 1].every(row => [0, 1].every(column =>
      nextState.map[towerSite.row + row]?.[towerSite.column + column] === "#"))) {
      throw new Error("La torre necesita cuatro celdas de edificio en su sitio.");
    }
    roadLayout = findCrosswalks(nextState.map, intersectionDirections);
    const geometry = createCyberStreets(nextState.map, roadLayout.crossings, roadLayout.intersections);
    if (streets) {
      gl.deleteBuffer(streets.positions);
      gl.deleteBuffer(streets.normals);
      gl.deleteBuffer(streets.colors);
      gl.deleteBuffer(streets.texCoords);
    }
    streets = geometry.a_position.data.length ? createMesh(geometry) : null;
  }
  if (!state || state.width !== nextState.width || state.height !== nextState.height) {
    resetCamera(nextState.width, nextState.height);
  }
  const routeGeometry = createCarRoutes(nextState.cars, nextState.width, nextState.height);
  if (carRoutes) {
    gl.deleteBuffer(carRoutes.positions);
    gl.deleteBuffer(carRoutes.normals);
    gl.deleteBuffer(carRoutes.colors);
    gl.deleteBuffer(carRoutes.texCoords);
  }
  carRoutes = routeGeometry.a_position.data.length ? createMesh(routeGeometry) : null;
  const previousCars = new Map(state?.cars.map(car => [car.id, car]) ?? []);
  const present = new Set(nextState.cars.map(car => car.id));
  for (const id of animations.keys()) {
    if (!present.has(id)) animations.delete(id);
  }
  for (const car of nextState.cars) {
    const previous = previousCars.get(car.id);
    if (!previous || previous.x !== car.x || previous.y !== car.y) {
      const priorAnimation = animations.get(car.id);
      const radius = Number(car.id) % 2 === 0 ? models.car_metro_cab.ruedas.radio : models.car_voltaro.ruedas.radio;
      const wheelAngle = priorAnimation ? priorAnimation.wheelAngle + priorAnimation.distance / radius : 0;
      animations.set(car.id, {
        from: previous ?? car,
        started: performance.now(),
        wheelAngle,
        distance: previous ? Math.hypot(car.x - previous.x, car.y - previous.y) : 0,
      });
    }
  }
  state = nextState;
  const entries = state.cars.map(car => {
    const item = document.createElement("li");
    const swatch = document.createElement("i");
    const label = document.createElement("span");
    swatch.className = "swatch";
    swatch.style.backgroundColor = `rgb(${routeStyle(car.id).color.slice(0, 3).map(value => Math.round(value * 255)).join(", ")})`;
    label.textContent = `Carro ${car.id} → (${car.destination.x}, ${car.destination.y})`;
    item.append(swatch, label);
    return item;
  });
  if (!entries.length) {
    const item = document.createElement("li");
    item.textContent = "Sin carros activos.";
    entries.push(item);
  }
  routeList.replaceChildren(...entries);
  document.querySelector("#step-count")!.textContent = String(state.step);
  document.querySelector("#active-cars")!.textContent = String(state.cars.length);
  document.querySelector("#created-cars")!.textContent =
    `${state.carsCreated} / ${state.carLimit || "sin límite"}`;
  document.querySelector("#arrived-cars")!.textContent = String(state.carsArrived);
  document.querySelector("#traffic-wait")!.textContent = String(state.trafficWaitSteps);
  document.querySelector("#signal-wait")!.textContent = String(state.signalWaitSteps);
  document.querySelector("#intersection-wait")!.textContent = String(state.intersectionWaitSteps);
  document.querySelector("#average-trip")!.textContent = state.averageTripSteps === null
    ? "—" : state.averageTripSteps.toFixed(1);
  if (!state.running) {
    playing = false;
    playButton.textContent = "Iniciar";
  }
  playButton.disabled = !state.running;
  stepButton.disabled = busy || !state.running;
  statusText.textContent = !state.running ? "Simulación terminada"
    : state.acceptingCars ? "Conectado a Mesa"
    : state.stopReason === "spawn_blocked" ? "Sin espacio · terminando carros" : "Terminando carros";
  errorText.textContent = "";
}

async function requestState(path: string, method = "GET", body?: object): Promise<void> {
  const response = await fetch(`${api}${path}`, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.message ?? `Error HTTP ${response.status}`);
  showState(result as CityState);
}

async function runRequest(path: string, method = "POST", body?: object): Promise<void> {
  if (busy) return;
  busy = true;
  stepButton.disabled = true;
  resetButton.disabled = true;
  try {
    await requestState(path, method, body);
  } catch (error) {
    errorText.textContent = error instanceof Error ? error.message : "No se pudo contactar al servidor Mesa.";
    statusText.textContent = "Error de conexión";
  } finally {
    busy = false;
    stepButton.disabled = state !== null && !state.running;
    resetButton.disabled = false;
  }
}

playButton.addEventListener("click", () => {
  playing = !playing;
  playButton.textContent = playing ? "Pausar" : "Iniciar";
});
stepButton.addEventListener("click", () => void runRequest("/step"));
resetButton.addEventListener("click", () => {
  playing = false;
  playButton.textContent = "Iniciar";
  void runRequest("/reset", "POST", { cars: Number(carCount.value) });
});

canvas.addEventListener("pointerdown", (event) => {
  if (event.button !== 0 && event.button !== 2) return;
  dragging = event.button === 2 || event.shiftKey ? "pan" : "orbit";
  previousX = event.clientX;
  previousY = event.clientY;
  canvas.setPointerCapture(event.pointerId);
  event.preventDefault();
});
canvas.addEventListener("pointermove", (event) => {
  if (!dragging) return;
  const dx = event.clientX - previousX;
  const dy = event.clientY - previousY;
  if (dragging === "orbit") {
    angle += dx * 0.008;
    elevation = Math.max(0.18, Math.min(1.35, elevation + dy * 0.008));
  } else {
    const scale = zoom / Math.max(canvas.clientHeight, 1);
    const maxX = state ? state.width / 2 : 12;
    const maxZ = state ? state.height / 2 : 12;
    targetX = Math.max(-maxX, Math.min(maxX, targetX - (dx * Math.cos(angle) + dy * Math.sin(angle)) * scale));
    targetZ = Math.max(-maxZ, Math.min(maxZ, targetZ + (dx * Math.sin(angle) - dy * Math.cos(angle)) * scale));
  }
  previousX = event.clientX;
  previousY = event.clientY;
});
canvas.addEventListener("pointerup", () => { dragging = null; });
canvas.addEventListener("pointercancel", () => { dragging = null; });
canvas.addEventListener("lostpointercapture", () => { dragging = null; });
canvas.addEventListener("contextmenu", (event) => event.preventDefault());
canvas.addEventListener("wheel", (event) => {
  const maxZoom = state ? Math.max(state.width, state.height) * 3.5 : 84;
  const delta = event.deltaMode === 1 ? event.deltaY * 16
    : event.deltaMode === 2 ? event.deltaY * canvas.clientHeight : event.deltaY;
  zoom = Math.max(7, Math.min(maxZoom, zoom * Math.exp(delta * 0.001)));
  event.preventDefault();
}, { passive: false });
cameraResetButton.addEventListener("click", () => resetCamera(state?.width ?? 16, state?.height ?? 16));

window.setInterval(() => {
  if (!playing || busy) return;
  const now = performance.now();
  if (now - lastTick >= 450) {
    lastTick = now;
    void runRequest("/step");
  }
}, 60);

void requestState("/state", "GET").catch((error: unknown) => {
  errorText.textContent = error instanceof Error ? error.message : "No se pudo contactar al servidor Mesa.";
  statusText.textContent = "Inicia city_server.py para conectar";
});
assetText.textContent = "Cargando modelos de la ciudad…";
void Promise.allSettled([loadCityBuildings(), loadSidewalk()]).then(results => {
  const errors = results.filter(result => result.status === "rejected")
    .map(result => result.reason instanceof Error ? result.reason.message : "No se pudieron cargar los modelos.");
  assetText.textContent = errors.join(" ");
});
render();
