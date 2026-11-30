import { M4, V3, type Mat4 } from "./libs/3d-lib.ts";
import { ObjLoader } from "../../modelos3d/codigo/obj_loader.ts";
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
import towerObj from "../../modelos3d/modelos/edificios/saka_tower.obj?raw";
import towerMtl from "../../modelos3d/modelos/edificios/saka_tower.mtl?raw";
import towerGlowObj from "../../modelos3d/modelos/edificios/saka_tower_glow.obj?raw";
import nodoObj from "../../modelos3d/modelos/edificios/nodo_vertice.obj?raw";
import nodoMtl from "../../modelos3d/modelos/edificios/nodo_vertice.mtl?raw";
import nodoGlowObj from "../../modelos3d/modelos/edificios/nodo_vertice_glow.obj?raw";
import nodoGlowMtl from "../../modelos3d/modelos/edificios/nodo_vertice_glow.mtl?raw";
import colmenaObj from "../../modelos3d/modelos/edificios/bloque_colmena.obj?raw";
import colmenaMtl from "../../modelos3d/modelos/edificios/bloque_colmena.mtl?raw";
import colmenaBodyObj from "../../modelos3d/modelos/edificios/bloque_colmena_body.obj?raw";
import colmenaBodyMtl from "../../modelos3d/modelos/edificios/bloque_colmena_body.mtl?raw";
import colmenaGlowObj from "../../modelos3d/modelos/edificios/bloque_colmena_glow.obj?raw";
import colmenaGlowMtl from "../../modelos3d/modelos/edificios/bloque_colmena_glow.mtl?raw";
import zenitObj from "../../modelos3d/modelos/edificios/plaza_zenit.obj?raw";
import zenitMtl from "../../modelos3d/modelos/edificios/plaza_zenit.mtl?raw";
import zenitGlowObj from "../../modelos3d/modelos/edificios/plaza_zenit_glow.obj?raw";
import zenitGlowMtl from "../../modelos3d/modelos/edificios/plaza_zenit_glow.mtl?raw";
import semaforoObj from "../../modelos3d/modelos/semaforos/semaforo.obj?raw";
import semaforoMtl from "../../modelos3d/modelos/semaforos/semaforo.mtl?raw";
import semaforoGlowObj from "../../modelos3d/modelos/semaforos/semaforo_glow.obj?raw";
import semaforoGlowMtl from "../../modelos3d/modelos/semaforos/semaforo_glow.mtl?raw";
import semaforoRojoObj from "../../modelos3d/modelos/semaforos/semaforo_rojo_body.obj?raw";
import semaforoRojoMtl from "../../modelos3d/modelos/semaforos/semaforo_rojo_body.mtl?raw";
import semaforoVerdeObj from "../../modelos3d/modelos/semaforos/semaforo_verde_body.obj?raw";
import semaforoVerdeMtl from "../../modelos3d/modelos/semaforos/semaforo_verde_body.mtl?raw";

type Position = { x: number; y: number };
type Car = Position & { id: string; direction: string };
type TrafficLight = Position & { green: boolean };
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
  carLimit: number;
  running: boolean;
  stopReason: string | null;
};

const api = "http://127.0.0.1:8586";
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
const playButton = getElement<HTMLButtonElement>("#play-button");
const stepButton = getElement<HTMLButtonElement>("#step-button");
const resetButton = getElement<HTMLButtonElement>("#reset-button");
const carCount = getElement<HTMLInputElement>("#car-count");
const gl = getWebGL2Context(canvas);

const vertexShaderSource = `#version 300 es
in vec3 a_position;
in vec4 a_color;
uniform mat4 u_worldViewProjection;
uniform mat4 u_world;
uniform vec4 u_color;
out vec4 v_color;
out vec3 v_worldPosition;
out float v_glow;
void main() {
  vec4 worldPosition = u_world * vec4(a_position, 1.0);
  gl_Position = u_worldViewProjection * vec4(a_position, 1.0);
  v_worldPosition = worldPosition.xyz;
  v_color = a_color.a < 0.5 ? u_color : vec4(a_color.rgb, 1.0);
  v_glow = a_color.a > 1.5 ? 1.0 : 0.0;
}`;

const MAX_POINT_LIGHTS = 64;
const fragmentShaderSource = `#version 300 es
precision highp float;
const int MAX_POINT_LIGHTS = ${MAX_POINT_LIGHTS};
in vec4 v_color;
in vec3 v_worldPosition;
in float v_glow;
uniform vec3 u_viewWorldPosition;
uniform vec4 u_ambientLight;
uniform vec3 u_lightWorldPosition;
uniform vec4 u_diffuseLight;
uniform vec4 u_specularLight;
uniform float u_shininess;
uniform int u_pointLightCount;
uniform vec3 u_pointLightPositions[MAX_POINT_LIGHTS];
uniform vec3 u_pointLightColors[MAX_POINT_LIGHTS];
uniform float u_glow;
out vec4 outColor;

vec3 phong(vec3 normal, vec3 toView, vec3 toLight, vec3 diffuseLight, vec3 specularLight) {
  float diffuse = max(dot(normal, toLight), 0.0);
  float specular = 0.0;
  if (diffuse > 0.0) {
    specular = pow(max(dot(reflect(-toLight, normal), toView), 0.0), u_shininess);
  }
  return v_color.rgb * diffuseLight * diffuse + specularLight * specular * 0.35;
}

void main() {
  vec3 normal = normalize(cross(dFdx(v_worldPosition), dFdy(v_worldPosition)));
  vec3 toView = normalize(u_viewWorldPosition - v_worldPosition);
  if (dot(normal, toView) < 0.0) normal = -normal;

  vec3 color = v_color.rgb * u_ambientLight.rgb;
  color += phong(normal, toView, normalize(u_lightWorldPosition - v_worldPosition),
                 u_diffuseLight.rgb, u_specularLight.rgb);

  for (int i = 0; i < MAX_POINT_LIGHTS; i++) {
    if (i >= u_pointLightCount) break;
    vec3 offset = u_pointLightPositions[i] - v_worldPosition;
    float attenuation = 1.0 / (1.0 + 2.5 * dot(offset, offset));
    vec3 light = u_pointLightColors[i] * attenuation;
    color += phong(normal, toView, normalize(offset), light, light);
  }

  vec3 lit = mix(color, v_color.rgb, v_glow);
  outColor = vec4(lit + v_color.rgb * u_glow, v_color.a);
}`;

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

// Unit cube from -1 to 1: 6 faces x 2 triangles x 3 vertices = 36 vertices.
const vertices = new Float32Array([
  -1, -1, 1, 1, -1, 1, 1, 1, 1, -1, -1, 1, 1, 1, 1, -1, 1, 1, // front (+z)
  1, -1, -1, -1, -1, -1, -1, 1, -1, 1, -1, -1, -1, 1, -1, 1, 1, -1, // back (-z)
  -1, 1, 1, 1, 1, 1, 1, 1, -1, -1, 1, 1, 1, 1, -1, -1, 1, -1, // top (+y)
  -1, -1, -1, 1, -1, -1, 1, -1, 1, -1, -1, -1, 1, -1, 1, -1, -1, 1, // bottom (-y)
  1, -1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1, 1, 1, -1, 1, 1, 1, // right (+x)
  -1, -1, -1, -1, -1, 1, -1, 1, 1, -1, -1, -1, -1, 1, 1, -1, 1, -1, // left (-x)
]);

const vertexBuffer = gl.createBuffer();
if (!vertexBuffer) throw new Error("No se pudo crear el buffer de geometría.");
gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);

const positionAttribute = gl.getAttribLocation(program, "a_position");
const colorAttribute = gl.getAttribLocation(program, "a_color");
const matrixUniform = gl.getUniformLocation(program, "u_worldViewProjection");
const worldUniform = gl.getUniformLocation(program, "u_world");
const colorUniform = gl.getUniformLocation(program, "u_color");
const glowUniform = gl.getUniformLocation(program, "u_glow");
const lightUniforms = {
  viewWorldPosition: gl.getUniformLocation(program, "u_viewWorldPosition"),
  ambientLight: gl.getUniformLocation(program, "u_ambientLight"),
  lightWorldPosition: gl.getUniformLocation(program, "u_lightWorldPosition"),
  diffuseLight: gl.getUniformLocation(program, "u_diffuseLight"),
  specularLight: gl.getUniformLocation(program, "u_specularLight"),
  shininess: gl.getUniformLocation(program, "u_shininess"),
  pointLightCount: gl.getUniformLocation(program, "u_pointLightCount"),
  pointLightPositions: gl.getUniformLocation(program, "u_pointLightPositions"),
  pointLightColors: gl.getUniformLocation(program, "u_pointLightColors"),
};
if (positionAttribute < 0 || colorAttribute < 0 || matrixUniform === null ||
    worldUniform === null || colorUniform === null || glowUniform === null ||
    Object.values(lightUniforms).some(location => location === null)) {
  throw new Error("No se encontraron atributos o uniformes requeridos en WebGL.");
}

type Mesh = { positions: WebGLBuffer; colors: WebGLBuffer; count: number };

function loadMesh(obj: string, mtl: string): Mesh {
  const loader = new ObjLoader();
  loader.loadMtl(mtl);
  const arrays = loader.loadObj(obj);
  if (!arrays.a_position.data.length || arrays.a_position.data.length % 9 !== 0 ||
      arrays.a_color.data.length !== arrays.a_position.data.length / 3 * 4) {
    throw new Error("El modelo OBJ no contiene triángulos y colores válidos.");
  }
  const positions = gl.createBuffer();
  const meshColors = gl.createBuffer();
  if (!positions || !meshColors) throw new Error("No se pudieron crear los buffers del modelo.");
  gl.bindBuffer(gl.ARRAY_BUFFER, positions);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arrays.a_position.data), gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER, meshColors);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(arrays.a_color.data), gl.STATIC_DRAW);
  return { positions, colors: meshColors, count: arrays.a_position.data.length / 3 };
}

const meshes = {
  voltaro: [loadMesh(voltaroObj, voltaroMtl), loadMesh(voltaroBodyObj, voltaroMtl), loadMesh(voltaroGlowObj, voltaroMtl)],
  taxi: [loadMesh(taxiObj, taxiMtl), loadMesh(taxiGlowObj, taxiMtl)],
  wheel: loadMesh(wheelObj, wheelMtl),
  tower: [loadMesh(towerObj, towerMtl), loadMesh(towerGlowObj, towerMtl)],
  // Building variants: 0 = Nodo Vértice, 1 = Bloque Colmena, 2 = Plaza Zenit.
  buildings: [
    [loadMesh(nodoObj, nodoMtl), loadMesh(nodoGlowObj, nodoGlowMtl)],
    [loadMesh(colmenaObj, colmenaMtl), loadMesh(colmenaBodyObj, colmenaBodyMtl), loadMesh(colmenaGlowObj, colmenaGlowMtl)],
    [loadMesh(zenitObj, zenitMtl), loadMesh(zenitGlowObj, zenitGlowMtl)],
  ],
  // Traffic light: fixed parts, plus one lens layer per color so each one can be turned on or off.
  trafficLight: [loadMesh(semaforoObj, semaforoMtl), loadMesh(semaforoGlowObj, semaforoGlowMtl)],
  redLens: loadMesh(semaforoRojoObj, semaforoRojoMtl),
  greenLens: loadMesh(semaforoVerdeObj, semaforoVerdeMtl),
};

gl.enable(gl.DEPTH_TEST);
gl.disable(gl.CULL_FACE);

let state: CityState | null = null;
let playing = false;
let busy = false;
let lastTick = 0;
let angle = 0.58;
let zoom = 40; // the course map is 36 x 35 cells, so the camera starts further away
let dragging = false;
let previousX = 0;
const animations = new Map<string, { from: Position; started: number; wheelAngle: number; distance: number }>();
const animationDuration = 450;

const colors = {
  ground: [0.035, 0.045, 0.075, 1],
  road: [0.12, 0.14, 0.19, 1],
  sidewalk: [0.075, 0.085, 0.115, 1],
  curb: [0.16, 0.62, 0.72, 1],
  buildingA: [0.38, 0.11, 0.48, 1],
  buildingB: [0.12, 0.27, 0.42, 1],
  destination: [1, 0.66, 0.18, 1],
  car: [0.12, 0.83, 0.94, 1],
  red: [1, 0.08, 0.22, 1],
  green: [0.12, 1, 0.52, 1],
  redOff: [0.22, 0.03, 0.06, 1],
  greenOff: [0.03, 0.2, 0.1, 1],
  lane: [0.13, 0.5, 0.58, 1],
};

const mainLight = {
  position: [17.5, 35, 12.25],
  ambient: [0.36, 0.38, 0.46, 1],
  diffuse: [0.6, 0.63, 0.75, 1],
  specular: [0.6, 0.63, 0.75, 1],
};
const TRAFFIC_LIGHT_HEIGHT = 1.0;
const TRAFFIC_LIGHT_INTENSITY = 3.4;
const redLight = [1, 0.08, 0.15].map(c => c * TRAFFIC_LIGHT_INTENSITY);
const greenLight = [0.1, 1, 0.45].map(c => c * TRAFFIC_LIGHT_INTENSITY);

function cellPosition(x: number, y: number): [number, number] {
  if (!state) return [0, 0];
  return [x - (state.width - 1) / 2, (state.height - 1) / 2 - y];
}

// The Saka Tower stands on this building cell of the course map, near the middle.
const TOWER_CELL = { row: 14, column: 22 };

// Same building for the same cell every time, without changing the map.
function buildingVariant(row: number, column: number): number {
  return (row + column) % 3;
}

function drawCube(viewProjection: Mat4, x: number, y: number, z: number, sx: number, sy: number, sz: number, color: number[]) {
  const scale = M4.scale(V3.create(sx, sy, sz));
  const translation = M4.translation(V3.create(x, y, z));
  const world = M4.multiply(translation, scale);
  const worldViewProjection = M4.multiply(viewProjection, world);
  gl.uniformMatrix4fv(matrixUniform, false, worldViewProjection);
  gl.uniformMatrix4fv(worldUniform, false, world);
  gl.uniform4fv(colorUniform, color);
  gl.uniform1f(glowUniform, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, vertexBuffer);
  gl.enableVertexAttribArray(positionAttribute);
  gl.vertexAttribPointer(positionAttribute, 3, gl.FLOAT, false, 0, 0);
  gl.disableVertexAttribArray(colorAttribute);
  gl.vertexAttrib4f(colorAttribute, 0, 0, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, 36);
}

function drawMesh(mesh: Mesh, viewProjection: Mat4, world: Mat4, color: number[], glow = 0): void {
  gl.uniformMatrix4fv(matrixUniform, false, M4.multiply(viewProjection, world));
  gl.uniformMatrix4fv(worldUniform, false, world);
  gl.uniform4fv(colorUniform, color);
  gl.uniform1f(glowUniform, glow);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.positions);
  gl.enableVertexAttribArray(positionAttribute);
  gl.vertexAttribPointer(positionAttribute, 3, gl.FLOAT, false, 0, 0);
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh.colors);
  gl.enableVertexAttribArray(colorAttribute);
  gl.vertexAttribPointer(colorAttribute, 4, gl.FLOAT, false, 0, 0);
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
    const center = V3.create(0, 0, 0);
    const eye = V3.create(Math.sin(angle) * zoom, zoom * 0.82, Math.cos(angle) * zoom);
    const camera = M4.lookAt(eye, center, V3.create(0, 1, 0));
    const view = M4.inverse(camera);
    const projection = M4.perspective(Math.PI / 4, canvas.width / canvas.height, 0.1, 250);
    const viewProjection = M4.multiply(projection, view);
    gl.useProgram(program);
    gl.uniform3fv(lightUniforms.viewWorldPosition, eye);
    gl.uniform4fv(lightUniforms.ambientLight, mainLight.ambient);
    gl.uniform3fv(lightUniforms.lightWorldPosition, mainLight.position);
    gl.uniform4fv(lightUniforms.diffuseLight, mainLight.diffuse);
    gl.uniform4fv(lightUniforms.specularLight, mainLight.specular);
    gl.uniform1f(lightUniforms.shininess, 24);
    const pointLights = state.trafficLights.slice(0, MAX_POINT_LIGHTS);
    const pointPositions: number[] = [];
    const pointColors: number[] = [];
    for (const light of pointLights) {
      const [x, z] = cellPosition(light.x, light.y);
      pointPositions.push(x, TRAFFIC_LIGHT_HEIGHT, z);
      pointColors.push(...(light.green ? greenLight : redLight));
    }
    gl.uniform1i(lightUniforms.pointLightCount, pointLights.length);
    if (pointLights.length > 0) {
      gl.uniform3fv(lightUniforms.pointLightPositions, pointPositions);
      gl.uniform3fv(lightUniforms.pointLightColors, pointColors);
    }
    drawCube(viewProjection, 0, -0.28, 0, state.width / 2, 0.08, state.height / 2, colors.ground);

    for (let row = 0; row < state.height; row++) {
      for (let column = 0; column < state.width; column++) {
        const symbol = state.map[row][column];
        const [x, z] = cellPosition(column, state.height - row - 1);
        if (symbol === "#") {
          // Sidewalk under the building, level with the top of the road.
          drawCube(viewProjection, x, -0.11, z, 0.5, 0.09, 0.5, colors.sidewalk);
          // Thin neon curb on every side that touches a street.
          for (const [dRow, dColumn] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) {
            const neighbor = state.map[row + dRow]?.[column + dColumn];
            if (neighbor === undefined || neighbor === "#") continue;
            const sx = dColumn !== 0 ? 0.012 : 0.5;
            const sz = dRow !== 0 ? 0.012 : 0.5;
            drawCube(viewProjection, x + dColumn * 0.488, -0.015, z + dRow * 0.488, sx, 0.006, sz, colors.curb);
          }
          if (row === TOWER_CELL.row && column === TOWER_CELL.column) {
            const world = M4.translation(V3.create(x, -0.02, z));
            for (const mesh of meshes.tower) drawMesh(mesh, viewProjection, world, [1, 1, 1, 1]);
          } else {
            // Bloque Colmena repaints its "body" parts with this color.
            const shade = (row + column) % 2 === 0 ? colors.buildingA : colors.buildingB;
            const world = M4.translation(V3.create(x, -0.02, z));
            for (const mesh of meshes.buildings[buildingVariant(row, column)]) {
              drawMesh(mesh, viewProjection, world, shade);
            }
          }
        } else {
          drawCube(viewProjection, x, -0.12, z, 0.5, 0.08, 0.5, colors.road);
          if (symbol === "D") {
            drawCube(viewProjection, x, -0.025, z, 0.17, 0.035, 0.17, colors.destination);
          } else if (symbol === ">" || symbol === "<") {
            drawCube(viewProjection, x, -0.03, z, 0.22, 0.006, 0.022, colors.lane);
          } else if (symbol === "^" || symbol === "v") {
            drawCube(viewProjection, x, -0.03, z, 0.022, 0.006, 0.22, colors.lane);
          }
        }
      }
    }

    for (const light of state.trafficLights) {
      const [x, z] = cellPosition(light.x, light.y);
      const world = M4.translation(V3.create(x, -0.04, z));
      for (const mesh of meshes.trafficLight) drawMesh(mesh, viewProjection, world, [1, 1, 1, 1]);
      drawMesh(meshes.redLens, viewProjection, world, light.green ? colors.redOff : colors.red, light.green ? 0.08 : 0.75);
      drawMesh(meshes.greenLens, viewProjection, world, light.green ? colors.green : colors.greenOff, light.green ? 0.75 : 0.08);
    }

    for (const car of state.cars) {
      const animation = animations.get(car.id);
      const progress = animation ? Math.min((performance.now() - animation.started) / animationDuration, 1) : 1;
      const from = animation?.from ?? car;
      const [x, z] = cellPosition(from.x + (car.x - from.x) * progress, from.y + (car.y - from.y) * progress);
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
  document.querySelector("#step-count")!.textContent = String(state.step);
  document.querySelector("#active-cars")!.textContent = String(state.cars.length);
  document.querySelector("#created-cars")!.textContent =
    state.carLimit > 0 ? `${state.carsCreated} / ${state.carLimit}` : String(state.carsCreated);
  document.querySelector("#arrived-cars")!.textContent = String(state.carsArrived);
  if (state.running) {
    statusText.textContent = "Conectado a Mesa";
  } else {
    playing = false;
    playButton.textContent = "Iniciar";
    statusText.textContent = `Simulación terminada: ${state.stopReason ?? ""}`;
  }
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
    stepButton.disabled = false;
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
  dragging = true;
  previousX = event.clientX;
  canvas.setPointerCapture(event.pointerId);
});
canvas.addEventListener("pointermove", (event) => {
  if (!dragging) return;
  angle += (event.clientX - previousX) * 0.008;
  previousX = event.clientX;
});
canvas.addEventListener("pointerup", () => { dragging = false; });
canvas.addEventListener("wheel", (event) => {
  zoom = Math.max(14, Math.min(90, zoom + 2 * Math.sign(event.deltaY)));
  event.preventDefault();
}, { passive: false });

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
render();