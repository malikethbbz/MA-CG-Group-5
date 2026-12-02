// Mapa de calor: dibujar el mapa y colorear cada celda según sus visitas.
export function drawHeatmap(
  context: CanvasRenderingContext2D,
  map: string[],
  visits: number[][],
): number {
  const width = map[0]?.length ?? 0;
  if (!width || map.length !== visits.length || map.some(
    (row, index) => row.length !== width || visits[index]?.length !== width ||
      visits[index].some(value => !Number.isSafeInteger(value) || value < 0),
  )) {
    throw new Error("Los datos del mapa de calor no coinciden con el mapa de la ciudad.");
  }
  // Mapa de calor: comparar las visitas de cada celda con el máximo.
  const maximum = Math.max(0, ...visits.flat());
  context.canvas.width = width;
  context.canvas.height = map.length;
  for (let row = 0; row < map.length; row++) {
    for (let column = 0; column < width; column++) {
      const count = visits[row][column];
      context.fillStyle = count > 0
        ? `hsl(${Math.round(220 * (1 - count / maximum))}, 90%, 50%)`
        : map[row][column] === "#" || map[row][column] === "A" ? "#45465c"
        : map[row][column] === "D" ? "#d1a950"
        : "#171d2d";
      context.fillRect(column, row, 1, 1);
    }
  }
  return maximum;
}

// Mapa de calor: preparar la imagen ampliada con su escala y leyenda.
export function drawHeatmapExport(
  context: CanvasRenderingContext2D,
  source: HTMLCanvasElement,
  step: number,
  maximum: number,
): void {
  const scale = 20;
  const mapWidth = source.width * scale;
  const mapHeight = source.height * scale;
  context.canvas.width = mapWidth;
  context.canvas.height = mapHeight + 150;
  context.fillStyle = "#ffffff";
  context.fillRect(0, 0, context.canvas.width, context.canvas.height);
  context.fillStyle = "#20242b";
  context.font = "bold 20px Arial";
  context.fillText("Mapa de calor - tránsito acumulado", 16, 28);
  context.font = "16px Arial";
  context.fillText(`Paso ${step} · Máximo: ${maximum} visitas`, 16, 51);
  context.imageSmoothingEnabled = false;
  context.drawImage(source, 0, 62, mapWidth, mapHeight);
  const gradient = context.createLinearGradient(16, 0, mapWidth - 16, 0);
  gradient.addColorStop(0, "hsl(220, 90%, 50%)");
  gradient.addColorStop(0.5, "hsl(110, 90%, 50%)");
  gradient.addColorStop(1, "hsl(0, 90%, 50%)");
  context.fillStyle = gradient;
  context.fillRect(16, mapHeight + 76, mapWidth - 32, 10);
  context.fillStyle = "#20242b";
  context.font = "14px Arial";
  context.fillText("Menos visitas", 16, mapHeight + 106);
  context.textAlign = "right";
  context.fillText("Más visitas", mapWidth - 16, mapHeight + 106);
  context.textAlign = "left";
  context.fillText("Gris: edificios · Dorado: destinos · Oscuro: calles sin visitas", 16, mapHeight + 130);
}
