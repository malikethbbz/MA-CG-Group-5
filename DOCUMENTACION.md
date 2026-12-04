# Cyberpunk City: cómo funciona todo

Simulación de movilidad urbana con un sistema multiagente. **Mesa (Python)** simula los carros y **WebGL (TypeScript)** los dibuja en 3D. **Flask** los conecta.

```
Mesa (traffic_base/)  ->  Flask (city_server.py)  ->  WebGL (web/src/main.ts)
 simula carros            API JSON /state /step ...    dibuja, luces, heat map
```

Ver también [EXPLICACION_MAPA_CALOR.md](./EXPLICACION_MAPA_CALOR.md) para el detalle del mapa de calor.

## 1. Cómo se ejecuta

**Local**
1. Backend: `.\.venv\Scripts\python.exe city_server.py` (puerto 8586).
2. Frontend: dentro de `web`, `npm run dev` (puerto 5174).
3. Abrir `http://127.0.0.1:5174`.

**Docker** (`docker compose up --build`)
- Backend en el puerto 8585 y frontend en el 5173, definidos en `docker-compose.yml`.
- El frontend sabe dónde está el backend por la variable `VITE_API_URL`.
- Variables del backend: `FLASK_HOST` y `FLASK_PORT`.

**Pruebas**
- Python: `.\.venv\Scripts\python.exe -m unittest discover -s tests`
- Frontend: `node --test web\tests\*.test.js`
- Compilar: `npm run build` dentro de `web`

## 2. El mapa

Archivos en `city_files/`:

| Archivo | Para qué sirve |
|---|---|
| `2026_cyberpunk.txt` | Mapa de 36 columnas × 37 filas, un carácter por celda |
| `mapDictionary.json` | Qué significa cada carácter |
| `intersections.json` | Celdas de los 7 cruces con semáforo (grupos de 4 celdas) |

Símbolos: `> < ^ v` calles con sentido, `S`/`s` calles bajo un semáforo, `#` obstáculo (edificio), `D` destino, `A` torre Arasaka en el centro de la glorieta, y `7 9 1 3` calles diagonales de las esquinas de la glorieta.

Los vehículos solo pueden ir en el sentido de la flecha. Las celdas `S`/`s` no dicen su dirección: Mesa la deduce de las flechas vecinas (`_infer_special_roads`).

## 3. Mesa: el modelo (`traffic_base/model.py`)

`CityModel` hace esto al crearse:
1. Lee el mapa y crea un agente por celda (`Road`, `Obstacle`, `Destination`, `Monument`).
2. Agrupa `intersections.json` en cruces de 4 celdas con semáforo.
3. Construye un **grafo dirigido** de calles con NetworkX (`_build_road_graph`). Cada arista es un movimiento legal con un costo:
   - recto: 1
   - cambio de carril: 1.5
   - diagonal de la glorieta: √2
4. Define las 4 esquinas como puntos de generación y calcula los destinos alcanzables desde cada una.

Cada paso (`step`):
1. Si toca por el intervalo (`spawn_interval`), genera un carro en cada esquina libre, con un destino alcanzable al azar.
2. Cuando se cumple la duración, deja de generar; los carros activos terminan su viaje.
3. Si no hay carros y ya no se generan, la simulación termina.
4. También termina si no cabe ningún carro en las esquinas y el mapa está vacío.

## 4. Mesa: el agente carro (`traffic_base/agent.py`)

**Diseño del agente**

| Elemento | Qué es |
|---|---|
| Objetivo | Llegar a su destino |
| Percepción | Su celda siguiente, el semáforo, si el cruce está ocupado y las celdas reservadas |
| Efectores | Avanzar una celda, esperar, cambiar de ruta |
| Proactividad | Planea su ruta completa con costo mínimo y la recalcula si se bloquea |
| Métricas | Pasos de viaje, esperas por tráfico, por cruce y por semáforo |

**Capas de decisión** (de mayor a menor prioridad, estilo subsunción):
1. **Semáforo:** si el siguiente movimiento entra a un cruce y la luz no lo permite, espera.
2. **Cruce y salida:** solo entra a un cruce si está vacío y hay espacio libre para salir.
3. **Evitar colisión:** si la celda siguiente tiene otro carro, espera.
4. **Replanear:** tras 3 pasos bloqueado, calcula otra ruta evitando las celdas ocupadas (`_reroute`).
5. **Seguir la ruta:** si no hay bloqueo, avanza.

Al llegar a su destino, el carro se elimina del modelo y se suma a los llegados.

**Semáforos** (`traffic_light_phase`): ciclo de eje norte-sur verde (10 pasos), todo rojo (1), eje este-oeste verde (10), todo rojo (1). Si un cruce solo tiene un eje de entrada, ese eje queda en verde. Los semáforos los definimos nosotros en `intersections.json`.

**Glorieta:** diagonales solo en las esquinas de la isla (`7 9 1 3`). El modelo rechaza cruces con semáforo pegados a una diagonal.

## 4.1 Límites de capacidad (prueba de estrés)

Sin interfaz, 500 pasos por intervalo de generación:

| Intervalo | Generados | Llegaron | Máximo simultáneo |
|---|---|---|---|
| 10 | 160 | 160 | 25 |
| 5 | 320 | 320 | 46 |
| 2 | 705 | 661 | 133 |
| 1 | 651 | 472 | 186 (saturado) |

El mapa aguanta unos 130 a 180 carros simultáneos. Con intervalo 1 hay congestión y la simulación se vuelve lenta, porque cada carro bloqueado recalcula su ruta.

## 5. Flask: la API (`city_server.py`)

| Endpoint | Qué hace |
|---|---|
| `GET /state` | Estado completo: carros, semáforos, contadores, heat map, mapa |
| `POST /step` | Avanza un paso y devuelve el estado |
| `POST /reset` | Reinicia con `durationSteps` y `spawnInterval` |
| `POST /stop` | Detiene la generación; los carros activos terminan |
| `GET /metrics` | `{totalGenerated, arrived, inMap}`, abierto a cualquier origen |
| `POST /contest/validate` | Envía los 3 contadores al API del concurso |
| `GET /city-assets/<nombre>` | Modelos y texturas 3D |

**API del concurso** (`/contest/validate`): hace un POST a `CONTEST_API_URL` + `validate_attempt` con este JSON:

```json
{"year": 2026, "classroom": 5502, "name": "Equipo 5",
 "current_cars": 50, "total_arrived": 10, "total_spawned": 100}
```

Se configura con las variables de entorno `CONTEST_API_URL` (por defecto `http://localhost:5000/api/`), `CONTEST_YEAR`, `CONTEST_CLASSROOM` y `CONTEST_TEAM_NAME`. Confirma `year`, `classroom` y `name` antes del concurso. En Docker la URL apunta a `host.docker.internal`.

## 6. WebGL: la vista (`web/src/`)

| Archivo | Responsabilidad |
|---|---|
| `main.ts` | Bucle de dibujo, carros, semáforos, torre, panel y comunicación con Flask |
| `libs/` | Matemática 3D del profesor (`M4`, `V3`), cargador OBJ |
| `phong-shaders.ts` | Shaders con iluminación Phong y luces |
| `cyber-streets.ts`, `crosswalks.ts` | Calles, aceras y pasos peatonales |
| `glorieta.ts` | Piso, rombo, líneas y flechas de la glorieta |
| `car-routes.ts` | Líneas de ruta de cada carro |
| `heatmap.ts` | Mapa de calor 2D y descarga PNG |

**Movimiento con matrices:** cada carro y sus ruedas se colocan con matrices de transformación (traslación, rotación y escala). Mesa solo dice en qué celda está; el navegador interpola entre celdas durante la animación (450 ms por paso a 1x) y gira las ruedas según la distancia. En las esquinas de la glorieta el carro se orienta en diagonal.

**Luces:** los semáforos son fuentes de luz, de modo que su color se ve siempre. La escena también usa luces propias del estilo cyberpunk.

**Controles del panel:**
- **Iniciar/Pausar:** el navegador pide un paso a Mesa cada 450 ms ÷ velocidad.
- **Un paso, Detener y Reiniciar:** `/step`, `/stop` y `/reset`.
- **Velocidad:** de 1x a 20x.
- **Duración e intervalo:** se aplican al reiniciar.
- **Cámara:** arrastrar gira, clic derecho o Shift mueve, la rueda hace zoom.

## 7. Mapa de calor

Resumen: Mesa cuenta cada vez que un carro entra a una celda (`record_visit`, matriz `heatmap`), Flask la manda en `/state` y `heatmap.ts` la dibuja en un canvas 2D. Más rojo es más tránsito. Se puede descargar como PNG y se reinicia con la simulación. Mide tránsito, no congestión. Detalle completo en [EXPLICACION_MAPA_CALOR.md](./EXPLICACION_MAPA_CALOR.md).

## 8. Dónde cambiar cosas

| Quiero… | Archivo |
|---|---|
| Cambiar el mapa | `city_files/2026_cyberpunk.txt` y `intersections.json` (las coordenadas de los cruces deben coincidir con las `S`/`s`) |
| Tiempos del semáforo | `TRAFFIC_LIGHT_*` en `traffic_base/model.py` |
| Costos de ruta | `STRAIGHT_COST`, `SIDEWAYS_COST`, `DIAGONAL_COST` en `traffic_base/agent.py` |
| Cuándo replanean | `Car.REROUTE_AFTER` |
| Colores de la glorieta | `colors` en `web/src/glorieta.ts` |
| Estilo de la página | `web/css/style.css` |
