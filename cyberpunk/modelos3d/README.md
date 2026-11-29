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

![Tower](previews/tower.png)

## Si hay que editarlos en Blender

El `.blend` es de Blender 5.3 y los modelos ya están en la posición y escala del proyecto.
Para exportar uno de nuevo:

1. Seleccionarlo y presionar `Alt+G` para mandarlo al origen.
2. Ir a `File > Export > Wavefront (.obj)` y marcar Selected Only, Forward −Z, Up Y, Normals,
   Triangulated Mesh y Materials.

Si Blender no abre el archivo, pueden importar los `.obj` directamente.