type IntersectionDirection = { x: number; y: number; direction: string };
type Axis = "horizontal" | "vertical";

export function findCrosswalks(map: string[], intersections: IntersectionDirection[]): {
  crossings: Map<string, Axis>;
  intersections: Set<string>;
} {
  const height = map.length;
  const width = map[0]?.length ?? 0;
  const key = (row: number, column: number) => `${row},${column}`;
  const isRoad = (row: number, column: number) =>
    row >= 0 && row < height && column >= 0 && column < width &&
    map[row][column] !== undefined && map[row][column] !== "#" && map[row][column] !== "A";
  const intersectionCells = new Set(
    intersections
      .filter(({ x, y }) => isRoad(height - 1 - y, x))
      .map(({ x, y }) => key(height - 1 - y, x)),
  );
  const crossings = new Map<string, Axis>();

  function addPair(cells: [number, number][], axis: Axis): boolean {
    if (cells.every(([row, column]) => isRoad(row, column) && !intersectionCells.has(key(row, column)))) {
      for (const [row, column] of cells) crossings.set(key(row, column), axis);
      return true;
    }
    return false;
  }

  for (let row = 0; row < height - 1; row++) {
    for (let column = 0; column < width - 1; column++) {
      if (![[row, column], [row, column + 1], [row + 1, column], [row + 1, column + 1]]
        .every(([r, c]) => intersectionCells.has(key(r, c)))) continue;
      if (!addPair([[row, column + 2], [row + 1, column + 2]], "horizontal")) {
        addPair([[row, column - 1], [row + 1, column - 1]], "horizontal");
      }
      if (!addPair([[row + 2, column], [row + 2, column + 1]], "vertical")) {
        addPair([[row - 1, column], [row - 1, column + 1]], "vertical");
      }
    }
  }
  return { crossings, intersections: intersectionCells };
}
