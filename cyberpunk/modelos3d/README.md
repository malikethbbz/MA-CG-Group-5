# Modelos 3D – Equipo 5

Modelos que hicimos para la simulación: cuatro coches, la ambulancia voladora
y un skyscraper. Hechos en Blender, con la meta de pocos polígonos para que la simulación no sea lenta. Los diseños son nuestros, inspirados en Cyberpunk 2077.

![Vehículos](previews/vehiculos.png)

## Qué es cada modelo

- **Voltaro** (`car`): el coche civil normal. Se repinta con distintos colores.
- **Metro Cab** (`car`): el taxi amarillo. También es civil.
- **Rapier** (`rogue`): el convertibleS que huye de la policía.
- **Vanguard** (`police`): la patrulla blanca y negra con torreta.
- **Lifeline AV** (`ambulance`): la ambulancia voladora. Es blanca con azul, tiene cuatro
  turbinas y no lleva ruedas.
- **Tower**: un edificio especial (landmark), no un vehículo.

Lo que va entre paréntesis es el `kind` que manda el servidor. `rogue` y `police` todavía no
existen en el backend, pero los modelos ya quedan listos para cuando los agreguemos.

![Ambulancia voladora](previews/ambulancia_voladora_frente.png)

## Qué trae la carpeta

- `modelos/vehiculos/` y `modelos/edificios/`: los `.obj` con su `.mtl`.
- `modelos/modelos.json`: el `kind` de cada modelo y dónde van sus ruedas.
- `codigo/obj_loader.ts`: el lector de OBJ del curso, ya completado (nuestro repo no tenía uno).
- `codigo/model-raw.d.ts`: para que TypeScript deje importar `.obj` y `.mtl` con `?raw`.
- `fuente/modelos_grupo5.blend`: el archivo de Blender, por si hay que cambiar algo.
- `previews/`: imágenes de los modelos.

## Cosas a tener en cuenta

- Están a la misma escala que el proyecto: 1 unidad = 1 celda. Los coches caben en su carril.
- Todos miran hacia **+Z** y su lado izquierdo es **+X**, igual que nuestros coches de cajas.
  Por eso funcionan directo con `vehicleWorldMatrix(pose)`.
- Los coches vienen **sin ruedas**. Seguimos usando nuestra malla `wheel`, y en
  `modelos.json` están el radio, el ancho y las posiciones (en el mismo formato que `wheelOffsets`).
- Cada modelo viene partido en hasta tres archivos:
  - `nombre.obj`: lo que tiene color fijo. Se dibuja con color blanco.
  - `nombre_body.obj`: la carrocería que se repinta (solo el Voltaro). Se dibuja con el color del diseño.
  - `nombre_glow.obj`: luces, torretas, turbinas y el emblema. Se dibuja con `emissive = 1`.

## Cómo meterlos al proyecto

1. Copiar `modelos/` a `Frontend/assets/models/`, `codigo/obj_loader.ts` a `Frontend/libs/`,
   y `codigo/model-raw.d.ts` a `Frontend/src/types/`.

2. En `src/render/city_scene.ts`, cargar cada archivo junto a `box` y `wheel`:

   ```ts
   import { ObjLoader } from '../../libs/obj_loader';
   import voltaroObj from '../../assets/models/vehiculos/car_voltaro.obj?raw';
   import voltaroMtl from '../../assets/models/vehiculos/car_voltaro.mtl?raw';

   function objArrays(obj: string, mtl: string) {
       const loader = new ObjLoader();
       loader.loadMtl(mtl);
       return loader.loadObj(obj);
   }

   this.addObject('voltaro', 'flat', objArrays(voltaroObj, voltaroMtl), [1, 1, 1, 1]);
   ```

   Lo mismo con `_body`, `_glow` y los demás modelos. Cada `.obj` va con el `.mtl` del mismo nombre.

3. Agregar esos nombres nuevos a `ShapeName` en `src/world/draw_item.ts`.

4. En `src/world/vehicle_items.ts`, en vez de dibujar una caja por cada parte, dibujar las
   capas del modelo con la misma matriz:

   ```ts
   const world = vehicleWorldMatrix(pose);
   drawItem('voltaro', world, [1, 1, 1, 1], 0);
   drawItem('voltaro_body', world, bodyColor, 0.35);
   drawItem('voltaro_glow', world, [1, 1, 1, 1], 1);
   ```

   Las ruedas salen igual que ahora con `vehicleMatrices`. Solo hay que pasarle el radio,
   el ancho y las posiciones de `modelos.json`.

   La ambulancia solo lleva su base y su `_glow`. Como el servidor ya manda su altura,
   sube y baja sola.

## La Tower

La torre mide una celda de ancho y unas 6 de alto. La entrada y el emblema miran hacia +Z.
Se puede agregar igual que el monumento (`A` en el mapa):

1. Poner un símbolo nuevo en `mapDictionary.json`, por ejemplo `"T": "Tower"`.
2. En `_place_fixed()` de `model.py`, tratarlo como `Obstacle` y guardar su posición.
3. En `/city`, mandarlo en `landmarks` con `kind: "tower"`.
4. En el frontend, agregar `'tower'` a `LandmarkKind` y `LANDMARK_KINDS`, y en
   `landmarks.ts` dibujar `tower` y `tower_glow` en su celda. Hay que acordarse de
   no dibujar la caja de edificio normal en esa misma celda.

Para que ocupe más de una celda, se puede escalar en X y Z (por ejemplo × 2).

![Tower](previews/saka_tower.png)

## Edificios nuevos

Tres edificios para cambiar las cajas de color de las celdas de edificio. La Saka Tower
sigue siendo el único landmark. Los tres usan la misma paleta oscura de la torre y en
`modelos.json` tienen `kind: "building"`.

![Edificios nuevos junto a la torre](previews/edificios_nuevos.png)

| Modelo | Altura | Triángulos | Archivos |
| --- | --- | --- | --- |
| **Nodo Vértice** (variante 0) | 1.6 | 238 | `nodo_vertice.obj`, `nodo_vertice_glow.obj` |
| **Bloque Colmena** (variante 1) | 2.5 | 292 | `bloque_colmena.obj`, `bloque_colmena_body.obj`, `bloque_colmena_glow.obj` |
| **Plaza Zenit** (variante 2) | 3.7 | 210 | `plaza_zenit.obj`, `plaza_zenit_glow.obj` |

- **Nodo Vértice**: un centro de datos bajo que ocupa casi toda la celda. En el techo tiene
  tres ventiladores, una unidad de enfriamiento y una chimenea con luz roja. En la fachada
  tiene una línea cian alrededor, un rack de luces de estado (dos en rojo) y su logo, un
  rombo hueco con un punto.
- **Bloque Colmena**: edificio de departamentos de 6 pisos con franjas horizontales de
  ventanas (algunas apagadas y otras con luz cian de pantalla). Los pilares de las esquinas
  y la corona usan el material `body`, así que se repinta con el color de cada edificio,
  igual que el Voltaro. En la azotea tiene un tinaco, el cuarto de escaleras y dos equipos de aire.
- **Plaza Zenit**: edificio comercial de tres niveles escalonados hacia atrás. El
  basamento tiene una banda de anuncio con neón magenta y un letrero de navaja en la esquina
  izquierda. El último nivel lleva el logo grande (un chevron que apunta hacia arriba) y una
  antena con luz roja.

Siguen las mismas reglas que la torre: 1 unidad = 1 celda, huella dentro de ±0.46, base en
Y = 0, frente hacia **+Z** e izquierda en **+X**. Cada `.obj` va con el `.mtl` del mismo
nombre: el `.obj` normal se dibuja en blanco, `_body` con el color del edificio y `_glow`
con `emissive = 1`. Ahora los OBJ también traen coordenadas UV (`vt`).

![Vista desde arriba](previews/ciudad_vista_alta.png)

### Cómo se dibujan en la simulación

En `web/src/main.ts`, cada celda `#` del mapa (menos la de la Saka Tower) dibuja uno de los
tres edificios en lugar de la caja de color. No hace falta cambiar el mapa:
`buildingVariant(fila, columna)` regresa `(fila + columna) % 3`, así que la misma celda
siempre tiene el mismo edificio.

- `meshes.buildings` guarda las capas de cada variante: 0 = Nodo Vértice,
  1 = Bloque Colmena, 2 = Plaza Zenit.
- Todas las capas usan la misma matriz, `M4.translation(x, -0.2, z)`, igual que la torre.
- El color morado o azul que antes llevaba la caja ahora pinta las partes `body` del
  Bloque Colmena. Las otras capas usan el color de su propio `.mtl`.

## Semáforo

Semáforo colgante: un poste en el borde +X de la celda y un brazo que sostiene la caja sobre
el centro del carril, a 0.86 de altura para que los coches pasen por debajo. La caja tiene
rojo arriba y verde abajo en sus cuatro lados, así se ve el color desde cualquier ángulo de
la cámara sin saber hacia dónde va el tráfico. Son 496 triángulos y están en
`modelos/semaforos/`:

- `semaforo.obj`: poste, brazo, caja y viseras, con colores fijos.
- `semaforo_glow.obj`: la franja cian de la caja y el anillo de la base (`emissive`).
- `semaforo_rojo_body.obj` y `semaforo_verde_body.obj`: las micas. Usan el material `body`,
  así que el código escoge su color en cada cuadro: brillante si esa luz está encendida y
  oscuro si está apagada.

En `web/src/main.ts`, cada semáforo se dibuja con `M4.translation(x, -0.04, z)`. Además se
pinta un cuadro rojo o verde sobre la calle, para que el estado se note desde arriba aunque
un edificio tape la caja.

No se hizo en Blender: `fuente/make_semaforo.py` arma la geometría con cajas y prismas
octagonales y escribe los `.obj` y `.mtl`. Para cambiar medidas, se editan las constantes
al inicio de la sección de geometría y se corre:
`python fuente/make_semaforo.py modelos/semaforos`

## Si hay que editarlos en Blender

El `.blend` es de Blender 5.3 y los modelos ya están en la posición y escala del proyecto.
Para exportar uno de nuevo:

1. Seleccionarlo y presionar `Alt+G` para mandarlo al origen.
2. Ir a `File > Export > Wavefront (.obj)` y marcar Selected Only, Forward −Z, Up Y, Normals,
   UV Coordinates, Triangulated Mesh y Materials.

Si Blender no abre el archivo, pueden importar los `.obj` directamente.