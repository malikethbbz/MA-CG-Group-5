export type TrafficDirection = "Right" | "Left" | "Up" | "Down";

export function trafficLightLayout(map: string[], row: number, column: number, direction: TrafficDirection): {
  dx: number; dz: number; headX: number; headZ: number; poleX: number; poleZ: number; rotation: number;
} {
  const directions: Record<TrafficDirection, [number, number, number]> = {
    Right: [1, 0, 0], Left: [-1, 0, Math.PI],
    Up: [0, -1, Math.PI / 2], Down: [0, 1, -Math.PI / 2],
  };
  const [dx, dz, rotation] = directions[direction];
  const horizontal = dx !== 0;
  const side = horizontal
    ? (map[row - 1]?.[column] === "#" ? -1 : 1)
    : (map[row]?.[column - 1] === "#" ? -1 : 1);
  const headX = -dx * 0.35;
  const headZ = -dz * 0.35;
  return {
    dx, dz, headX, headZ, rotation,
    poleX: horizontal ? headX : side * 0.48,
    poleZ: horizontal ? side * 0.48 : headZ,
  };
}
