import type { ObjArrays } from "../../modelos3d/codigo/obj_loader.ts";

type Axis = "horizontal" | "vertical";

export function createCyberStreets(
  map: string[],
  crossings: Map<string, Axis>,
  intersections: Set<string>,
): ObjArrays {
  const arrays: ObjArrays = {
    a_position: { numComponents: 3, data: [] },
    a_color: { numComponents: 4, data: [] },
    a_normal: { numComponents: 3, data: [] },
    a_texCoord: { numComponents: 2, data: [] },
  };
  const width = map[0]?.length ?? 0;
  const height = map.length;
  const asphalt = [0.065, 0.079, 0.115, 1];
  const divider = [0.35, 0.48, 0.51, 1];
  const edge = [0.12, 0.32, 0.36, 1];
  const crossing = [0.65, 0.8, 0.82, 1];

  function rectangle(x: number, z: number, halfX: number, halfZ: number, y: number, color: number[]) {
    arrays.a_position.data.push(
      x - halfX, y, z - halfZ, x + halfX, y, z - halfZ, x + halfX, y, z + halfZ,
      x - halfX, y, z - halfZ, x + halfX, y, z + halfZ, x - halfX, y, z + halfZ,
    );
    for (let i = 0; i < 6; i++) {
      arrays.a_color.data.push(...color);
      arrays.a_normal.data.push(0, 1, 0);
      arrays.a_texCoord.data.push(0, 0);
    }
  }

  for (let row = 0; row < height; row++) {
    for (let column = 0; column < width; column++) {
      const symbol = map[row][column];
      if (symbol === "#" || symbol === "A") continue;
      const x = column - (width - 1) / 2;
      const z = row - (height - 1) / 2;
      const key = `${row},${column}`;
      rectangle(x, z, 0.5, 0.5, -0.0413, asphalt);

      if (map[row - 1]?.[column] === "#") rectangle(x, z - 0.48, 0.48, 0.012, -0.040, edge);
      if (map[row + 1]?.[column] === "#") rectangle(x, z + 0.48, 0.48, 0.012, -0.040, edge);
      if (map[row]?.[column - 1] === "#") rectangle(x - 0.48, z, 0.012, 0.48, -0.040, edge);
      if (map[row]?.[column + 1] === "#") rectangle(x + 0.48, z, 0.012, 0.48, -0.040, edge);

      const axis = crossings.get(key);
      if (axis) {
        for (const offset of [-0.27, -0.09, 0.09, 0.27]) {
          if (axis === "horizontal") rectangle(x + offset, z, 0.045, 0.41, -0.039, crossing);
          else rectangle(x, z + offset, 0.41, 0.045, -0.039, crossing);
        }
      } else if (!intersections.has(key)) {
        if (symbol === ">" && map[row + 1]?.[column] === "<") {
          for (const offset of [-0.25, 0.25]) rectangle(x + offset, z + 0.49, 0.14, 0.012, -0.039, divider);
        } else if (symbol === "v" && map[row]?.[column + 1] === "^") {
          for (const offset of [-0.25, 0.25]) rectangle(x + 0.49, z + offset, 0.012, 0.14, -0.039, divider);
        }
      }
    }
  }
  return arrays;
}
