# Cyberpunk City

Vista preliminar WebGL conectada al modelo de tráfico de Mesa, con un mapa de
24 por 24 celdas.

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
**Un paso** para avanzar una vez y **Reiniciar** para cambiar la cantidad de
carros. Arrastra la escena para girar y usa la rueda del ratón para acercar o
alejar. Usa clic derecho o **Shift + arrastrar** para desplazar la vista;
**Restablecer cámara** vuelve a la posición inicial.

Cada carro activo tiene un color que aparece sobre el vehículo, en su ruta y
en el marcador de su destino. La lista **Rutas activas** muestra ese color y
las coordenadas del destino en Mesa. Las flechas muestran el recorrido
restante y se actualizan cuando el carro avanza o cambia de ruta.

El panel cuenta los carros que llegaron y acumula los pasos de espera por
tráfico o por semáforos de todos los carros, incluidos los que siguen activos.
También cuenta cuántas de esas esperas ocurrieron dentro de un cruce.
El viaje promedio cuenta las activaciones desde que aparece el carro hasta que
llega, incluyendo esperas; solo considera los carros que ya llegaron. Las
métricas se reinician al reiniciar la simulación.

Al alcanzar el límite de carros, o si ambos puntos de inicio están ocupados al
intentar añadir uno, la simulación deja de agregar vehículos. Los carros que
siguen activos continúan hasta llegar a sus destinos y entonces la simulación
se detiene. Si se configura el límite en cero, comienza detenida. Si los carros
quedan bloqueados indefinidamente, no se puede garantizar que termine sola;
puedes usar **Reiniciar**.

Esta decisión deja terminar los viajes tras cerrar la generación; si la materia
exige detener todo inmediatamente cuando no se puede añadir un carro, hay que
confirmar esa interpretación antes de entregar.

La vista usa los modelos Voltaro, Metro Cab y Saka Tower de `modelos3d`, con
ruedas que giran durante el movimiento. La torre está en el centro, sobre cuatro
celdas de obstáculo, rodeada por calles transitables. Los destinos usan
geometría sencilla de WebGL. La patrulla, el
Rapier y la ambulancia aún no tienen agentes correspondientes.

Para mostrar los edificios adicionales, descomprime el paquete OBJ adquirido
de Cyberpunk City en `modelos3d/cyberpunk_city_obj`, conservando los archivos
`Cyberpunk_City.obj`, `Cyberpunk_City.mtl` y la carpeta `Textures`. Flask los
sirve localmente y la vista los coloca en las celdas de edificio, excepto las
ocupadas por la torre Saka. Si no están disponibles, se muestra un aviso y
permanecen los edificios sencillos.
La carpeta del paquete está excluida de Git: revisa la licencia antes de
compartir sus archivos. Las texturas se iluminan en la escena; no hay efecto de halo o bloom.

Las calles y los semáforos son geometría propia creada en WebGL: asfalto liso,
marcas discretas y un cabezal compacto por semáforo. Las lentes muestran rojo o
verde según el estado de Mesa. Cada cabezal está sobre el carril controlado;
una línea y una flecha de su mismo color marcan la entrada y el sentido que
controla. Si una celda recibe carros desde varios sentidos, se muestra un
indicador por entrada, todos con el mismo estado de Mesa. Hay semáforos en
accesos horizontales y verticales. Los cuatro cruces centrales alternan ocho
pasos en verde por sentido, con dos pasos en rojo para ambos entre fases;
los semáforos originales fuera de esos grupos conservan su propio ciclo.
Sus colores no
iluminan todavía la escena. Los
pasos peatonales se colocan en parejas junto a los cruces, sin alterar el tráfico.

La vista usa iluminación Phong con luz ambiental, una luz direccional y
reflejo especular, basada en los ejemplos de iluminación de TC2008B. Las
lentes de los semáforos y los materiales emisivos conservan su color para
que sigan visibles; no proyectan luz sobre otros objetos.

La textura del piso bajo los edificios proviene del paquete OBJ PSX Cyberpunk
Neon City en `modelos3d/psx_cyberpunk_neon_city_obj`, dentro de `Textures`.
Si falta, se muestra un aviso y se conserva un piso de color sencillo. La
carpeta del paquete está excluida de Git: revisa su licencia antes de compartirla.

La biblioteca de matrices procede de TC2008B y su licencia está incluida en
`web/LICENSE-TC2008B`. El proyecto no necesita una copia separada de TC2008B
para ejecutar la vista.

## Grafo de calles

El mapa cyberpunk es de 24 × 24. Usa los mismos símbolos y diccionario que
`2025_base.txt` de TC2008B, pero no conserva su distribución de 36 × 35.
La consigna pide usar el mapa proporcionado: falta confirmar cuál corresponde
a esta entrega y si se permite modificar su distribución.

`CityModel.road_graph` es un grafo dirigido de las calles reconocidas por el
modelo. Una conexión solo existe cuando ambas celdas permiten avanzar en ese
sentido. Una celda con varias direcciones permite cambiar de calle; los destinos
permiten el paso, excepto cuando son el destino asignado al carro.

Como el mapa de texto solo permite un carácter por celda, las direcciones
verticales que también atraviesan los cruces centrales se indican en
`city_files/intersections.json`. Las coordenadas usan el sistema `(x, y)` de
Mesa. El modelo añade esas direcciones a las calles correspondientes antes de
construir el grafo, sin modificar los símbolos del mapa.

`city_files/traffic_light_groups.json` indica los accesos de los cuatro cruces
coordinados. Sus semáforos se actualizan antes de mover los carros, sin modificar
las direcciones del grafo. El intervalo en rojo ayuda a despejar el cruce.

Alrededor de la torre central hay un circuito de sentido único conectado al
grafo de calles, con un destino junto a la torre para que los carros puedan
usarlo. Sus cruces y giros también se indican en `intersections.json`.

`model.find_route(inicio, destino)` devuelve una ruta más corta en coordenadas
Mesa `(x, y)`. Si no existe, NetworkX reporta `NetworkXNoPath`. Al aparecer, cada
carro recibe un destino alcanzable y sigue una ruta más corta; espera si la
siguiente celda está ocupada o tiene un semáforo en rojo. Antes de entrar a un
cruce de cuatro celdas, comprueba que esté libre y que su ruta hasta la salida
esté despejada; mientras lo atraviesa, reserva esa salida para poder dejarlo
libre. También espera si un semáforo independiente en la salida está en rojo o
está por cambiar. Si otro carro lo bloquea durante tres pasos consecutivos,
busca una ruta alternativa que evite las celdas ocupadas. Si no existe, sigue
esperando y vuelve a intentar. Los semáforos se respetan también en la ruta
nueva. Desaparece solo al llegar a su
destino. Cada carro nuevo recibe al azar un destino diferente al del carro
anterior.
Los puntos de inicio están en `(0, 22)` y `(23, 1)`. Cada uno puede alcanzar
los ocho destinos del mapa. Este mecanismo no garantiza eliminar toda congestión.

Para comprobar las rutas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Para comparar la regla de cruces con una versión que solo revisa la siguiente
celda:

```powershell
.\.venv\Scripts\python.exe -m traffic_base.compare_traffic
```

La comparación usa 10 semillas y 20 carros por simulación. Solo incluye pares
que terminan con los mismos inicios y destinos; muestra esperas dentro de
cruces, esperas por tráfico y semáforos, duración media de los viajes y pasos
totales. Ambos casos conservan los mismos semáforos y recálculo de rutas.
Es una prueba de este escenario, no una garantía de mejora en todos los casos.

Para comprobar la lectura de modelos:

```powershell
node --test web\tests\obj-loader.test.js web\tests\crosswalks.test.js web\tests\traffic-light-mesh.test.js web\tests\cyber-streets.test.js web\tests\normals.test.js web\tests\car-routes.test.js
```
