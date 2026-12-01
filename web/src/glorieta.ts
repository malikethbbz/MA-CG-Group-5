import { M4, V3, type Mat4 } from "./libs/3d-lib.ts";

// The glorieta: a block of buildings with a monument ("A") in the middle. Mesa drives
// a one-way ring of two lanes around it and cuts the island's corners diagonally.
// Its island and inner lane get their own floor, with a paved diamond on top.

export type GlorietaArea = {
  // Scene position of the island's center, and its half width (x) and half depth (z)
  centerX: number;
  centerZ: number;
  halfX: number;
  halfZ: number;
  monument: { x: number; z: number };
  // "row,column" of the island's building cells, which get no building
  island: Set<string>;
};
export type GlorietaBox = { world: Mat4; color: number[]; emissive: boolean };
export type RingArrow = { x: number; z: number; dx: number; dz: number };

// An island bigger than this is a city block next to the monument, not a glorieta
const MAX_ISLAND_CELLS = 25;
const DASHES_PER_SIDE = 4;
const FLOOR_TOP = -0.037; // just above the asphalt, below the car route arrows
const NEIGHBORS = [[1, 0], [-1, 0], [0, 1], [0, -1]];

const colors = {
  floor: [0.075, 0.07, 0.13, 1],
  plaza: [0.81, 0.78, 0.93, 1],
  curb: [1, 0.25, 0.71, 1],
  dash: [0.91, 0.89, 0.94, 1],
  arrow: [1, 1, 1, 1],
  stone: [0.81, 0.78, 0.93, 1],
  gold: [1, 0.76, 0.24, 1],
};

export function findGlorieta(map: string[]): GlorietaArea | null {
  const height = map.length;
  const width = map[0]?.length ?? 0;
  const row = map.findIndex(line => line.includes("A"));
  if (row < 0) return null;
  const column = map[row].indexOf("A");

  // Flood fill the buildings joined to the monument, giving up once it is too big
  const cells = [[row, column]];
  const island = new Set([`${row},${column}`]);
  for (let i = 0; i < cells.length && cells.length <= MAX_ISLAND_CELLS; i++) {
    for (const [dr, dc] of NEIGHBORS) {
      const next = [cells[i][0] + dr, cells[i][1] + dc];
      const id = `${next[0]},${next[1]}`;
      if (map[next[0]]?.[next[1]] === "#" && !island.has(id)) {
        island.add(id);
        cells.push(next);
      }
    }
  }
  if (cells.length > MAX_ISLAND_CELLS) return null;

  const rows = cells.map(cell => cell[0]);
  const columns = cells.map(cell => cell[1]);
  const minX = Math.min(...columns) - 0.5;
  const maxX = Math.max(...columns) + 0.5;
  const minZ = Math.min(...rows) - 0.5;
  const maxZ = Math.max(...rows) + 0.5;
  const offsetX = (width - 1) / 2;
  const offsetZ = (height - 1) / 2;
  return {
    centerX: (minX + maxX) / 2 - offsetX,
    centerZ: (minZ + maxZ) / 2 - offsetZ,
    halfX: (maxX - minX) / 2,
    halfZ: (maxZ - minZ) / 2,
    monument: { x: column - offsetX, z: row - offsetZ },
    island,
  };
}

// A cube of the shared ±1 vertex buffer: T(position) * Ry(yaw) * S(half sizes)
function box(position: number[], half: number[], color: number[], emissive = false, yaw = 0): GlorietaBox {
  const world = M4.multiply(M4.translation(V3.create(position[0], position[1], position[2])),
    M4.multiply(M4.rotationY(yaw), M4.scale(V3.create(half[0], half[1], half[2]))));
  return { world, color, emissive };
}

// A diamond with tips at (±a, 0) and (0, ±b) from the center: a cube turned 45 degrees
function diamond(area: GlorietaArea, a: number, b: number, top: number, height: number, color: number[], emissive = false): GlorietaBox {
  const world = M4.multiply(
    M4.translation(V3.create(area.centerX, top - height / 2, area.centerZ)),
    M4.multiply(M4.scale(V3.create(a / Math.SQRT2, height / 2, b / Math.SQRT2)), M4.rotationY(Math.PI / 4)));
  return { world, color, emissive };
}

function diamondDashes(area: GlorietaArea, a: number, b: number): GlorietaBox[] {
  const corners = [[a, 0], [0, b], [-a, 0], [0, -b]];
  const dashes: GlorietaBox[] = [];
  for (let side = 0; side < 4; side++) {
    const [x0, z0] = corners[side];
    const [x1, z1] = corners[(side + 1) % 4];
    const length = Math.hypot(x1 - x0, z1 - z0);
    const yaw = Math.atan2(x1 - x0, z1 - z0);
    for (let i = 0; i < DASHES_PER_SIDE; i++) {
      const t = (i + 0.5) / DASHES_PER_SIDE;
      dashes.push(box([area.centerX + x0 + t * (x1 - x0), FLOOR_TOP + 0.002, area.centerZ + z0 + t * (z1 - z0)],
        [0.03, 0.002, 0.25 * length / DASHES_PER_SIDE], colors.dash, true, yaw));
    }
  }
  return dashes;
}

// One arrow on the middle of each side of the inner lane, pointing the way Mesa drives
// the ring: left along the top, down the left side, right along the bottom, up the
// right side (rows grow toward +z).
export function ringArrows(area: GlorietaArea): RingArrow[] {
  const x = area.halfX + 0.5;
  const z = area.halfZ + 0.5;
  return [
    { x: area.centerX, z: area.centerZ - z, dx: -1, dz: 0 },
    { x: area.centerX - x, z: area.centerZ, dx: 0, dz: 1 },
    { x: area.centerX, z: area.centerZ + z, dx: 1, dz: 0 },
    { x: area.centerX + x, z: area.centerZ, dx: 0, dz: -1 },
  ];
}

// A shaft and two head pieces leaning in to meet at the tip, pointing along +z
function arrowBoxes({ x, z, dx, dz }: RingArrow): GlorietaBox[] {
  const parent = M4.multiply(M4.translation(V3.create(x, FLOOR_TOP + 0.003, z)), M4.rotationY(Math.atan2(dx, dz)));
  const piece = (offset: number[], turn: number, half: number[]): GlorietaBox => {
    const local = M4.multiply(M4.translation(V3.create(offset[0], 0, offset[1])),
      M4.multiply(M4.rotationY(turn), M4.scale(V3.create(half[0], 0.003, half[1]))));
    return { world: M4.multiply(parent, local), color: colors.arrow, emissive: true };
  };
  return [
    piece([0, -0.1], 0, [0.04, 0.2]),
    piece([0.07, 0.12], -Math.PI / 4, [0.03, 0.11]),
    piece([-0.07, 0.12], Math.PI / 4, [0.03, 0.11]),
  ];
}

// An Angel of Independence style column: stepped base, column, golden winged figure
function monument(area: GlorietaArea, base: number): GlorietaBox[] {
  const { x, z } = area.monument;
  const pieces: GlorietaBox[] = [];
  let y = base;
  for (const [width, height] of [[0.9, 0.08], [0.7, 0.08], [0.5, 0.1], [0.3, 0.3], [0.12, 3.2]]) {
    pieces.push(box([x, y + height / 2, z], [width / 2, height / 2, width / 2], colors.stone));
    y += height;
  }
  pieces.push(box([x, y + 0.05, z], [0.12, 0.05, 0.12], colors.gold, true));
  pieces.push(box([x, y + 0.25, z], [0.045, 0.15, 0.04], colors.gold, true));
  for (const side of [1, -1]) {
    const wing = M4.multiply(M4.translation(V3.create(x + side * 0.14, y + 0.3, z)),
      M4.multiply(M4.rotationZ(side * 0.55), M4.scale(V3.create(0.15, 0.025, 0.015))));
    pieces.push({ world: wing, color: colors.gold, emissive: true });
  }
  return pieces;
}

export function glorietaBoxes(area: GlorietaArea): GlorietaBox[] {
  const { halfX, halfZ } = area;
  const curbTop = FLOOR_TOP + 0.05;
  const plazaTop = FLOOR_TOP + 0.07;
  return [
    // The floor covers the island and the inner lane; the outer lane keeps its asphalt
    box([area.centerX, FLOOR_TOP - 0.01, area.centerZ], [halfX + 1, 0.01, halfZ + 1], colors.floor),
    // A dashed diamond whose tips touch the edge of the floor
    ...diamondDashes(area, halfX + 1, halfZ + 1),
    ...ringArrows(area).flatMap(arrowBoxes),
    diamond(area, halfX, halfZ, curbTop, 0.05, colors.curb, true),
    diamond(area, 0.85 * halfX, 0.85 * halfZ, plazaTop, 0.07, colors.plaza),
    ...monument(area, plazaTop),
  ];
}
