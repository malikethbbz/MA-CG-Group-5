export function fillMissingNormals(positions: number[], normals: number[]): void {
  if (positions.length % 9 !== 0 || normals.length !== positions.length) {
    throw new Error("La geometría no contiene normales válidas para sus triángulos.");
  }
  for (let i = 0; i < positions.length; i += 9) {
    let missing = false;
    for (let j = 0; j < 9; j += 3) {
      if (!Number.isFinite(normals[i + j]) || !Number.isFinite(normals[i + j + 1]) ||
          !Number.isFinite(normals[i + j + 2])) {
        throw new Error("La geometría contiene una normal inválida.");
      }
      if (Math.hypot(normals[i + j], normals[i + j + 1], normals[i + j + 2]) < 1e-8) missing = true;
    }
    if (!missing) continue;
    const ax = positions[i + 3] - positions[i];
    const ay = positions[i + 4] - positions[i + 1];
    const az = positions[i + 5] - positions[i + 2];
    const bx = positions[i + 6] - positions[i];
    const by = positions[i + 7] - positions[i + 1];
    const bz = positions[i + 8] - positions[i + 2];
    const nx = ay * bz - az * by;
    const ny = az * bx - ax * bz;
    const nz = ax * by - ay * bx;
    const length = Math.hypot(nx, ny, nz);
    for (let j = 0; j < 9; j += 3) {
      if (Math.hypot(normals[i + j], normals[i + j + 1], normals[i + j + 2]) >= 1e-8) continue;
      // Degenerate triangles have no visible surface; keep their normals finite.
      normals[i + j] = length ? nx / length : 0;
      normals[i + j + 1] = length ? ny / length : 1;
      normals[i + j + 2] = length ? nz / length : 0;
    }
  }
}
