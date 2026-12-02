# Cómo funciona el mapa de calor

## Dónde encontrarlo en el código

En VS Code, usa **Ctrl + Shift + F** y busca `mapa de calor`. Los comentarios
con esa frase señalan las partes principales:

- [`traffic_base/model.py`](traffic_base/model.py): crear la matriz y sumar
  visitas.
- [`traffic_base/agent.py`](traffic_base/agent.py): registrar la celda donde
  aparece el carro y las celdas que recorre.
- [`city_server.py`](city_server.py): enviar los datos a la página, actualizar
  el modelo por paso y reiniciar los conteos.
- [`web/index.html`](web/index.html): mostrar el canvas y el botón de descarga.
- [`web/src/main.ts`](web/src/main.ts): recibir los datos, actualizar la vista,
  mostrar el conteo bajo el cursor y descargar el PNG.
- [`web/src/heatmap.ts`](web/src/heatmap.ts): dibujar los colores y preparar la
  imagen descargable.

## 1. ¿Qué representa?

El mapa de calor muestra cuántas veces los carros han **entrado en cada celda**
desde que comenzó la simulación. También se cuenta la celda donde aparece cada
carro.

Por ejemplo, si tres carros diferentes entran a la misma celda, esa celda
acumula tres visitas. Si un mismo carro vuelve a entrar a una celda, vuelve a
sumar una visita: no se cuentan únicamente carros diferentes.

El mapa representa **tránsito acumulado**, no mide directamente la congestión.
Un carro detenido por un semáforo o por tráfico no añade visitas mientras
permanezca en la misma celda. La espera se registra por separado en las
métricas de la simulación.

## 2. ¿Dónde se guarda la información?

En [`traffic_base/model.py`](traffic_base/model.py), dentro de `CityModel`, se
crea una matriz llamada `heatmap`:

```python
self.heatmap = [[0] * self.width for _ in range(self.height)]
```

Una matriz es una lista de filas, y cada fila contiene una lista de números.
Tiene el mismo ancho y alto que el mapa: actualmente son 36 columnas por 35
filas. Al principio, todos los valores son cero.

Un ejemplo pequeño sería:

```text
Mapa de calles:              Visitas:
calle calle edificio          0  2  0
calle calle calle             1  5  3
```

Cada número corresponde a la celda que está en la misma posición del mapa. Por
ejemplo, el `5` indica cinco entradas a esa celda.

La matriz vive **en la memoria del servidor Python**, dentro del modelo Mesa
actual. No se guarda automáticamente en una base de datos ni en un archivo.
Cuando se reinicia la simulación, el servidor crea otro modelo y la matriz
vuelve a cero. Si se detiene o reinicia el servidor, también se pierden los
contadores que estaban en memoria.

## 3. ¿Cómo sabe qué celdas pertenecen a las rutas?

Primero, el modelo lee el mapa de texto
[`city_files/2026_cyberpunk.txt`](city_files/2026_cyberpunk.txt) y el
[`city_files/mapDictionary.json`](city_files/mapDictionary.json). Con ellos
construye las calles y sus sentidos, los obstáculos y los destinos. El mapa
parte del mapa oficial y modifica tres filas para la glorieta. También utiliza
[`city_files/intersections.json`](city_files/intersections.json) para identificar
los cruces que definimos.

Después, `_build_road_graph` construye un **grafo dirigido** con NetworkX:

- Cada nodo es una celda de calle.
- Las conexiones unen celdas vecinas cuando el movimiento está permitido por
  los sentidos de las calles. En las esquinas de la glorieta también se
  permiten movimientos diagonales.
- Avanzar recto cuesta `1`; entrar en diagonal a una esquina cuesta √2 y un
  movimiento lateral cuesta `1.5`.

El modelo identifica como posibles puntos de llegada las celdas de calle
adyacentes a una `D` del mapa. Al crear un carro, elige un punto alcanzable
desde su esquina de salida y `find_route` usa `nx.shortest_path` para buscar
una ruta de menor costo. La ruta es una lista de coordenadas, por ejemplo:

```text
[(0, 0), (1, 0), (2, 0), (2, 1)]
```

**Importante:** el mapa de calor no toma esa lista y pinta por adelantado toda
la ruta planeada. Cuenta las celdas que el carro **realmente visita** al
aparecer y al moverse. Esto importa porque un carro puede esperar o cambiar de
ruta si encuentra tráfico.

En [`traffic_base/agent.py`](traffic_base/agent.py), el carro revisa semáforos
y ocupación antes de avanzar. Si se bloquea por tráfico durante tres pasos,
puede intentar buscar otra ruta evitando celdas ocupadas. Los nuevos
movimientos también se suman al mapa de calor.

## 4. ¿Cuándo aumenta un contador?

Hay dos momentos en [`traffic_base/agent.py`](traffic_base/agent.py):

1. **Al aparecer:** el constructor del carro llama a
   `self.model.record_visit(cell.coordinate)`. Esto cuenta la celda inicial.
2. **Al avanzar:** después de mover el carro a la siguiente celda, se llama a
   `self.model.record_visit(next_position)`. Esto cuenta la celda a la que
   entró, incluida la celda de llegada.

Si un carro espera, no llega a ejecutar la parte que cambia de celda y registra
la visita; por eso el contador no aumenta mientras está detenido. Cuando llega
a su destino, se elimina el carro, pero sus visitas acumuladas permanecen en
la matriz.

## 5. ¿Por qué se invierte la coordenada vertical?

Mesa usa coordenadas `(x, y)` con el origen en la parte inferior izquierda. En
la matriz del mapa de texto, la primera fila está arriba. Para que la visita
quede en la fila visual correcta, `record_visit` convierte la coordenada:

```python
x, y = position
self.heatmap[self.height - y - 1][x] += 1
```

Por ejemplo, en un mapa de 35 filas, la posición Mesa `(10, 20)` corresponde a
la fila `35 - 20 - 1 = 14`, columna `10` de la matriz. El `+= 1` suma una
visita a ese lugar.

## 6. ¿Cómo llega la información a la página?

El servidor Flask está en [`city_server.py`](city_server.py). Su función
`get_state()` prepara un diccionario con el estado del modelo, incluyendo:

```python
"map": city_model.map_rows,
"heatmap": city_model.heatmap,
"step": city_model.steps,
```

Flask convierte ese estado a JSON:

- `GET /state` devuelve el estado actual **sin avanzar** la simulación.
- `POST /step` avanza un paso de Mesa y devuelve el estado actualizado.
- `POST /reset` crea un modelo nuevo y devuelve su estado inicial.

El mapa original indica qué hay en cada celda; la matriz `heatmap` aporta el
número de visitas para esas mismas posiciones.

## 7. ¿Cómo se actualiza en vivo?

En [`web/src/main.ts`](web/src/main.ts), al cargar la página se consulta
`/state`. Cuando se presiona **Un paso**, la página envía una petición a
`/step`. Cuando se presiona **Iniciar**, envía peticiones para avanzar
automáticamente, aproximadamente cada 450 milisegundos como mínimo; la
velocidad real puede variar según la respuesta del servidor.

El recorrido de cada actualización es:

```text
Página solicita un paso
        ↓
Flask avanza el modelo Mesa
        ↓
Los carros se mueven y registran visitas
        ↓
Flask devuelve el estado actualizado en JSON
        ↓
La página recibe la matriz y vuelve a dibujar el mapa
```

No se está usando una base de datos, WebSocket ni actualización independiente
en segundo plano: la página recibe el estado en la respuesta a sus peticiones.
Si hay varias pestañas abiertas, cada una se actualiza cuando ella misma hace
una petición; no se sincronizan automáticamente entre sí.

Al terminar la duración elegida se deja de generar carros, pero los que siguen
activos continúan avanzando y sumando visitas hasta llegar, siempre que la
simulación pueda seguir avanzando.

## 8. ¿Cómo se dibujan los colores?

La función `drawHeatmap` está en
[`web/src/heatmap.ts`](web/src/heatmap.ts). Recibe el mapa, la matriz de
visitas y un contexto de dibujo 2D de un elemento `canvas`.

Primero comprueba que las dimensiones coincidan y que los conteos sean enteros
no negativos. Después busca el conteo máximo y recorre todas las celdas.

- Si una celda tiene visitas, calcula su color en relación con el máximo.
- Si no tiene visitas, dibuja el fondo según el símbolo del mapa: gris para
  edificios, dorado para destinos y oscuro para las demás celdas sin visitas.
- Cada celda se dibuja como un píxel en el canvas; la página lo amplía sin
  suavizar para que las celdas sigan viéndose cuadradas.

Para una celda visitada se usa este cálculo del tono HSL:

```typescript
Math.round(220 * (1 - count / maximum))
```

`count` es el número de visitas de esa celda y `maximum` es el número más
alto de visitas del mapa. Por ejemplo, si el máximo es 10:

| Visitas | Proporción | Tono aproximado |
| --- | --- | --- |
| 1 | 1/10 | Azul |
| 5 | 5/10 | Verde |
| 10 | 10/10 | Rojo |

El máximo siempre se ve rojo, aunque todavía sea pequeño. Si el máximo es
solo una visita, una celda con una visita ya será roja. Al aumentar el
máximo, el color de otras celdas puede cambiar aunque sus conteos no cambien.
Por eso el color es **relativo a la simulación en ese momento**, no una escala
absoluta para comparar imágenes de diferentes ejecuciones.

## 9. ¿Cómo funciona el número al pasar el cursor?

En [`web/src/main.ts`](web/src/main.ts) se escucha el evento `pointermove`
sobre el canvas. La posición del cursor dentro del dibujo se convierte en una
columna y una fila. Con ellas se consulta `state.heatmap[row][column]`.

La interfaz muestra el número de visitas y transforma la fila de nuevo a la
coordenada `y` de Mesa: `height - row - 1`. Así, las coordenadas mostradas se
pueden relacionar con las que usan los carros en la simulación.

## 10. ¿Cómo se descarga?

El botón **Descargar mapa (PNG)** usa la imagen 2D que ya está dibujada. La
función `drawHeatmapExport` crea una imagen ampliada, sin suavizar, e incluye:

- El paso actual.
- El máximo de visitas.
- La escala de colores y la leyenda de edificios, destinos y calles.

Luego la página convierte ese canvas a PNG y solicita su descarga al navegador
con un nombre como `mapa-calor-paso-42.png`. Con el mapa actual, el PNG mide
720 × 850 píxeles, incluida la información alrededor del mapa.

El PNG es una **imagen**, no una copia de la matriz de datos. No permite
recuperar los conteos exactos de cada celda ni reanudar la simulación; para
consultar el número exacto se usa el cursor antes de reiniciar.

## 11. Ejemplo completo

Supongamos que en un paso un carro se encuentra en `(4, 3)` y su siguiente
celda es `(5, 3)`:

1. El agente revisa si puede avanzar: semáforo, otros carros y espacio.
2. Si no puede avanzar, espera y no suma una visita nueva.
3. Si puede avanzar, cambia su posición a `(5, 3)`.
4. Llama a `record_visit((5, 3))`, que aumenta en uno la celda correspondiente
   de la matriz.
5. Flask devuelve esa matriz cuando responde a la petición del paso.
6. La página calcula nuevamente el máximo y dibuja los colores.
7. El usuario puede colocar el cursor sobre la celda para ver el conteo o
   descargar una imagen del estado actual.

## 12. Explicación corta para presentar

> Guardamos en Mesa una matriz del mismo tamaño que el mapa, inicialmente llena
> de ceros. Cada vez que un carro aparece o entra a una celda, sumamos uno al
> contador correspondiente. El servidor envía la matriz a la página después
> de cada paso y el navegador dibuja los colores según el número de visitas
> respecto al máximo. Así vemos las zonas más transitadas. La matriz se
> conserva en memoria hasta reiniciar, y podemos descargar la visualización
> como PNG.

La distinción importante es que cuenta **visitas**, no tiempo de espera ni
congestión por sí sola.
