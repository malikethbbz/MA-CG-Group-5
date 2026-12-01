import type { ObjArrays } from "../../modelos3d/codigo/obj_loader.ts";

type Position = { x: number; y: number };
export type RouteCar = { id: string; route: Position[] };

export function routeStyle(id: string): { color: number[]; offsetX: number; offsetZ: number } {
  const number = Number(id);
  if (!Number.isSafeInteger(number) || number < 0) throw new Error(`Identificador de carro inválido: ${id}`);
  const hue = ((number * 137.508) % 360) / 60;
  const x = 1 - Math.abs(hue % 2 - 1);
  const channels = hue < 1 ? [1, x, 0] : hue < 2 ? [x, 1, 0]
    : hue < 3 ? [0, 1, x] : hue < 4 ? [0, x, 1]
      : hue < 5 ? [x, 0, 1] : [1, 0, x];
  const slot = number % 64;
  return {
    color: [...channels.map(value => 0.25 + value * 0.7), 1],
    offsetX: (slot % 8 - 3.5) * 0.06,
    offsetZ: (Math.floor(slot / 8) - 3.5) * 0.06,
  };
}

export function createCarRoutes(cars: RouteCar[], width: number, height: number): ObjArrays {
  const arrays: ObjArrays = {
    a_position: { numComponents: 3, data: [] },
    a_color: { numComponents: 4, data: [] },
    a_normal: { numComponents: 3, data: [] },
    a_texCoord: { numComponents: 2, data: [] },
  };
  function vertex(x: number, z: number, y: number, color: number[]): void {
    arrays.a_position.data.push(x, y, z);
    arrays.a_color.data.push(color[0], color[1], color[2], 2);
    arrays.a_normal.data.push(0, 1, 0);
    arrays.a_texCoord.data.push(0, 0);
  }
  for (const car of cars) {
    const { color, offsetX, offsetZ } = routeStyle(car.id);
    for (let i = 0; i + 1 < car.route.length; i++) {
      const start = car.route[i];
      const end = car.route[i + 1];
      const dx = end.x - start.x;
      const dz = start.y - end.y;
      // Diagonal steps only happen on the corners of the glorieta
      if (Math.max(Math.abs(dx), Math.abs(dz)) !== 1) {
        throw new Error(`La ruta del carro ${car.id} contiene celdas no consecutivas.`);
      }
      const x = start.x - (width - 1) / 2 + offsetX;
      const z = (height - 1) / 2 - start.y + offsetZ;
      const length = Math.hypot(dx, dz);
      const px = -dz * 0.025 / length;
      const pz = dx * 0.025 / length;
      for (const [along, side] of [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]]) {
        vertex(x + dx * along + px * side, z + dz * along + pz * side, -0.025, color);
      }
      for (const [along, side] of [[0.76, 0], [0.56, -2.6], [0.56, 2.6]]) {
        vertex(x + dx * along + px * side, z + dz * along + pz * side, -0.024, color);
      }
    }
  }
  return arrays;
}
