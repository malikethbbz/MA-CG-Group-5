# Cyberpunk City

Vista WebGL conectada al modelo de tráfico de Mesa, basada en el mapa de
36 por 35 celdas de TC2008B, adaptado para incluir la glorieta.

## Ejecutar

Desde esta carpeta, crea el entorno de Python e instala las dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Instala las dependencias de la vista una sola vez:

```powershell
cd web
npm install
```

Inicia el servidor Mesa desde esta carpeta en una terminal:

```powershell
.\.venv\Scripts\python.exe city_server.py
```

En otra terminal, inicia la vista:

```powershell
cd web
npm run dev
```

Abre <http://127.0.0.1:5174/>. Usa **Iniciar** para avanzar automáticamente,
**Un paso** para avanzar una vez y **Reiniciar** para aplicar la duración y el
intervalo de generación. Arrastra la escena para girar y usa la rueda del ratón para acercar o
alejar. Usa clic derecho o **Shift + arrastrar** para desplazar la vista.

Cada carro activo tiene un color que aparece sobre el vehículo, en su ruta y
en el marcador de su destino. La lista **Rutas activas** muestra ese color y
las coordenadas del destino en Mesa. Las flechas muestran el recorrido
restante y se actualizan cuando el carro avanza o cambia de ruta.

El panel cuenta los carros que llegaron y acumula los pasos de espera por
tráfico de todos los carros, incluidos los que siguen activos. También cuenta
cuántas de esas esperas ocurrieron dentro de un cruce.
El viaje promedio cuenta las activaciones desde que aparece el carro hasta que
llega, incluyendo esperas; solo considera los carros que ya llegaron. Las
métricas se reinician al reiniciar la simulación.

Por defecto, cada 10 pasos el modelo intenta agregar un carro desde cada una
de las cuatro esquinas del mapa. El intervalo se configura en **Pasos entre
generaciones** y se aplica al reiniciar; con `1`, se intenta generar en cada
paso. Una esquina ocupada se omite; las demás pueden recibir un carro en ese
mismo paso. Si las cuatro esquinas están ocupadas temporalmente, se vuelve a
intentar en el siguiente intervalo. La **Duración de generación** indica
cuántos pasos se permiten nuevas entradas (100 por defecto). Se intenta
generar también en el último paso si coincide con el intervalo. Si la duración
es menor que el intervalo, no se generan carros. Tras ese periodo dejan de
aparecer carros, pero los activos continúan hasta llegar; por ello el paso final
puede superar la duración configurada. Si los carros quedan bloqueados
indefinidamente, no se puede garantizar que termine sola; puedes usar
**Reiniciar**.

Debajo de la vista 3D aparece el **mapa de calor 2D**. Cada vez que un carro
aparece o entra en una celda, se suma una visita; esperar sin moverse no suma
visitas. El color va de azul a rojo en relación con la celda más visitada, y
al pasar el cursor se muestran las coordenadas Mesa y el contador exacto. Los
conteos se conservan hasta reiniciar la simulación, incluso después de que
los carros lleguen. El mapa representa tránsito acumulado, no tiempo de espera.
Usa **Descargar mapa (PNG)** para guardar la imagen del paso actual, con su
escala de colores y el máximo de visitas.

La vista usa los modelos Voltaro, Metro Cab y Saka Tower de `modelos3d`, con
ruedas que giran durante el movimiento. También incluye los edificios Nodo
Vértice, Bloque Colmena y Plaza Zenit, con sus capas de cuerpo y brillo. Se
alternan con los edificios del paquete local cuando está disponible; si falta,
se conservan los modelos nuevos y el fallback sencillo. La torre Arasaka está
en el centro de la glorieta, sobre su isla y sin bloquear calles. Los
destinos usan geometría sencilla de WebGL. La patrulla y el Rapier
aún no tienen agentes correspondientes.

La ambulancia Lifeline despega de una azotea y reserva una celda libre junto al
edificio de la emergencia. La marca roja indica dónde va a aterrizar. Tras
atender la emergencia, libera la calle y vuelve a la azotea. El panel cuenta
las emergencias atendidas.

Para mostrar los edificios adicionales, descomprime el paquete OBJ adquirido
de Cyberpunk City en `modelos3d/cyberpunk_city_obj`, conservando los archivos
`Cyberpunk_City.obj`, `Cyberpunk_City.mtl` y la carpeta `Textures`. Flask los
sirve localmente y la vista los coloca en las celdas de edificio, excepto las
ocupadas por la torre Saka. Si no están disponibles, se muestra un aviso y
permanecen los edificios sencillos.
La carpeta del paquete está excluida de Git: revisa la licencia antes de
compartir sus archivos. Las texturas se iluminan en la escena; no hay efecto de halo o bloom.

Los cruces peatonales se colocan en pares junto a siete intersecciones
señaladas en `city_files/intersections.json`. Cada semáforo alterna 10 pasos
verdes para el eje norte-sur, un paso de todo-rojo, 10 pasos para el eje
este-oeste y otro paso de todo-rojo cuando ambos ejes tienen entradas legales.
Los cruces con un solo eje de entrada mantienen ese eje en verde. Las fases de
los cruces con ambos ejes se desfasan para evitar que todos cambien al mismo
tiempo. Los carros esperan la luz verde antes de entrar, pero pueden despejar
el cruce si la fase cambia mientras están dentro. La vista muestra luces 3D
emisivas y registra sus pasos de espera por separado del tráfico. Las marcas
`S` y `s` del mapa oficial se conservan como celdas de calle direccionales; no
crean agentes ni reglas de tráfico.

La vista usa iluminación Phong con luz ambiental, una luz direccional y
reflejo especular, basada en los ejemplos de iluminación de TC2008B. Además,
cada foco activo del semáforo ilumina las superficies cercanas con su color
mediante una luz puntual con atenuación por distancia. Los materiales emisivos
conservan su color y no hay efecto de halo o bloom.

La textura del piso bajo los edificios proviene del paquete OBJ PSX Cyberpunk
Neon City en `modelos3d/psx_cyberpunk_neon_city_obj`, dentro de `Textures`.
Si falta, se muestra un aviso y se conserva un piso de color sencillo. La
carpeta del paquete está excluida de Git: revisa su licencia antes de compartirla.

La biblioteca de matrices procede de TC2008B y su licencia está incluida en
`web/LICENSE-TC2008B`. El proyecto no necesita una copia separada de TC2008B
para ejecutar la vista.

## Glorieta

La glorieta del equipo ocupa una manzana cerca del centro. La celda `A` marca
la isla donde se coloca la torre Arasaka; las celdas `1`, `7`, `3` y `9`
representan las calles diagonales en sus esquinas. Los carros rodean la isla
siguiendo el sentido de los carriles. La vista dibuja la plaza, las marcas y
la torre con matrices de transformación. Los cruces con semáforo se mantienen
separados de las calles diagonales.

## Grafo de calles

`city_files/2026_cyberpunk.txt` parte de
`TC2008B/BaseProject/TrafficBackend/city_files/2025_base.txt` y conserva sus
36 columnas por 35 filas. Se modificaron tres filas alrededor de la glorieta
para ampliar la isla y agregar sus calles diagonales.

`CityModel.road_graph` es un grafo dirigido. Una conexión debe respetar el
sentido de la calle de origen y el de destino; se permiten los cambios laterales
que no cruzan contra el flujo ni entran al carril opuesto. Seguir recto cuesta
1, entrar en diagonal a una esquina cuesta √2 y cambiar lateralmente 1.5, por lo que las rutas de menor costo aprovechan
distintas calles interiores sin dar preferencia a rodear todo el perímetro.

Como el mapa de texto solo permite un carácter por celda, las direcciones de
las celdas `S/s` se infieren de las flechas vecinas y se usan únicamente para
conservar las calles. Las coordenadas de `city_files/intersections.json` usan el
sistema `(x, y)` de Mesa; señalan siete cruces para reservar el paso y dibujar
cruces peatonales, sin cambiar el sentido indicado en el mapa.

`model.find_route(inicio, destino)` devuelve una ruta de menor costo en
coordenadas Mesa `(x, y)`. Si no existe, NetworkX reporta `NetworkXNoPath`. Al
aparecer, cada carro recibe un destino alcanzable y sigue una ruta de menor
costo; espera si la siguiente celda está ocupada. Antes de entrar a un
cruce de cuatro celdas señalado, comprueba que esté libre y que su ruta hasta la
salida esté despejada; mientras lo atraviesa, reserva esa salida para poder
dejarlo libre. Si otro carro lo bloquea durante tres pasos consecutivos,
busca una ruta alternativa que evite las celdas ocupadas. Si no existe, sigue
esperando y vuelve a intentar. Desaparece solo al llegar a su
destino. Cada carro nuevo recibe al azar un destino diferente al del carro
anterior. Los carros salen de las cuatro esquinas `(0, 0)`, `(0, 34)`,
`(35, 0)` y `(35, 34)`. Los cambios de carril legales conectan destinos
interiores y perimetrales; más de un tercio de las rutas de menor costo desde
las cuatro entradas atraviesa el centro del mapa. Para respetar el mapa,
cada `D` representa el destino fuera de la calle: el carro llega a una celda de
calle adyacente y se retira. Este mecanismo no garantiza eliminar toda
congestión.

Para comprobar las rutas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Para comparar la regla de cruces con una versión que solo revisa la siguiente
celda:

```powershell
.\.venv\Scripts\python.exe -m traffic_base.compare_traffic
```

La comparación usa 10 semillas y 50 pasos de generación con intervalo 10
(hasta 20 carros). Solo incluye pares de 20 carros que terminan con los mismos
inicios y destinos; muestra esperas dentro de
cruces, esperas por tráfico, duración media de los viajes y pasos totales.
Ambos casos conservan el mismo mapa y recálculo de rutas.
Es una prueba de este escenario, no una garantía de mejora en todos los casos.

Para comprobar la lectura de modelos:

```powershell
node --test web\tests\obj-loader.test.js web\tests\crosswalks.test.js web\tests\cyber-streets.test.js web\tests\normals.test.js web\tests\car-routes.test.js web\tests\heatmap.test.js
```
