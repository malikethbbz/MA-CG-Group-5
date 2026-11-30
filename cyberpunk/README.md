# Cyberpunk City

Vista WebGL conectada al modelo de tráfico de Mesa, con el mapa oficial de
36 por 35 celdas de TC2008B.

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

El modelo intenta agregar un carro cada 10 pasos desde el mismo punto de inicio.
Al alcanzar el límite de carros, o si ese punto está ocupado al intentar añadir
uno, la simulación deja de agregar vehículos. Los carros que
siguen activos continúan hasta llegar a sus destinos y entonces la simulación
se detiene. Si se configura el límite en cero, comienza detenida. Si los carros
quedan bloqueados indefinidamente, no se puede garantizar que termine sola;
puedes usar **Reiniciar**.

Esta decisión deja terminar los viajes tras cerrar la generación; si la materia
exige detener todo inmediatamente cuando no se puede añadir un carro, hay que
confirmar esa interpretación antes de entregar.

La vista usa los modelos Voltaro, Metro Cab y Saka Tower de `modelos3d`, con
ruedas que giran durante el movimiento. La torre está cerca del centro, sobre
cuatro celdas de edificio del mapa, sin bloquear calles. Los destinos usan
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
indicador por entrada, todos con el mismo estado de Mesa. El mapa oficial
contiene 48 semáforos; cada uno conserva el ciclo indicado por su símbolo en
`mapDictionary.json`. Los cruces peatonales se colocan en pares junto a siete
intersecciones señaladas en `city_files/intersections.json`.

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

`city_files/2026_cyberpunk.txt` conserva la distribución oficial de
`TC2008B/BaseProject/TrafficBackend/city_files/2025_base.txt`: 36 columnas por
35 filas, sin alterar sus símbolos.

`CityModel.road_graph` es un grafo dirigido. La flecha de cada celda determina
la dirección en que el carro sale de ella; al entrar a una celda con otra flecha,
puede seguir por esa nueva dirección. Así se conservan los sentidos de las
calles y se permiten los giros del mapa.

Como el mapa de texto solo permite un carácter por celda, las direcciones de
los semáforos se infieren de las flechas vecinas. Las coordenadas
de `city_files/intersections.json` usan el sistema `(x, y)` de Mesa; señalan
siete cruces para reservar el paso y dibujar cruces peatonales, sin cambiar el
sentido indicado en el mapa.

Los semáforos originales conservan sus ciclos independientes. Por eso
`city_files/traffic_light_groups.json` está vacío: no se agregaron fases que no
estén indicadas por el mapa del profesor.

`model.find_route(inicio, destino)` devuelve una ruta más corta en coordenadas
Mesa `(x, y)`. Si no existe, NetworkX reporta `NetworkXNoPath`. Al aparecer, cada
carro recibe un destino alcanzable y sigue una ruta más corta; espera si la
siguiente celda está ocupada o tiene un semáforo en rojo. Antes de entrar a un
cruce de cuatro celdas señalado, comprueba que esté libre y que su ruta hasta la
salida esté despejada; mientras lo atraviesa, reserva esa salida para poder
dejarlo libre. Si otro carro lo bloquea durante tres pasos consecutivos,
busca una ruta alternativa que evite las celdas ocupadas. Si no existe, sigue
esperando y vuelve a intentar. Los semáforos se respetan también en la ruta
nueva. Desaparece solo al llegar a su
destino. Cada carro nuevo recibe al azar un destino diferente al del carro
anterior. Todos los carros salen del mismo punto, `(3, 30)`. Para respetar el
mapa, cada `D` representa el destino fuera de la calle: el carro llega a una
celda de calle adyacente y se retira. Desde la entrada son alcanzables cuatro
destinos; solo esos se asignan. Este mecanismo no garantiza eliminar toda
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

La comparación usa 10 semillas y 20 carros por simulación. Solo incluye pares
que terminan con los mismos inicios y destinos; muestra esperas dentro de
cruces, esperas por tráfico y semáforos, duración media de los viajes y pasos
totales. Ambos casos conservan los mismos semáforos y recálculo de rutas.
Es una prueba de este escenario, no una garantía de mejora en todos los casos.

Para comprobar la lectura de modelos:

```powershell
node --test web\tests\obj-loader.test.js web\tests\crosswalks.test.js web\tests\traffic-light-mesh.test.js web\tests\cyber-streets.test.js web\tests\normals.test.js web\tests\car-routes.test.js
```
