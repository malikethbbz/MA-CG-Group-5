# Cyberpunk City

Vista preliminar WebGL conectada al modelo de tráfico de Mesa.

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
alejar.

La vista usa los modelos Voltaro, Metro Cab y Saka Tower de `modelos3d`, con
ruedas que giran durante el movimiento. La torre se muestra sobre una celda
de obstáculo existente; no modifica el mapa ni el tráfico. Los demás edificios,
calles, destinos y semáforos son geometría sencilla de WebGL. La patrulla, el
Rapier y la ambulancia aún no tienen agentes correspondientes.

La biblioteca de matrices procede de TC2008B y su licencia está incluida en
`web/LICENSE-TC2008B`. El proyecto no necesita una copia separada de TC2008B
para ejecutar la vista.

## Grafo de calles

`CityModel.road_graph` es un grafo dirigido de las calles reconocidas por el
modelo. Una conexión solo existe cuando ambas celdas permiten avanzar en ese
sentido. Una celda con varias direcciones permite cambiar de calle; los destinos
permiten el paso, excepto cuando son el destino asignado al carro.

Como el mapa de texto solo permite un carácter por celda, las direcciones
verticales que también atraviesan los cruces centrales se indican en
`city_files/intersections.json`. Las coordenadas usan el sistema `(x, y)` de
Mesa. El modelo añade esas direcciones a las calles correspondientes antes de
construir el grafo, sin modificar los símbolos del mapa.

`model.find_route(inicio, destino)` devuelve una ruta más corta en coordenadas
Mesa `(x, y)`. Si no existe, NetworkX reporta `NetworkXNoPath`. Por ahora el
grafo no considera semáforos ni tráfico al calcular la ruta. Al aparecer, cada
carro recibe un destino alcanzable y sigue una ruta más corta; espera si la
siguiente celda está ocupada o tiene un semáforo en rojo. Desaparece solo al
llegar a su destino. Todavía no recalcula su ruta.
El mapa no permite llegar a todos los destinos desde ambos puntos de inicio.
Desde `(0, 14)` son alcanzables `(1, 11)`, `(6, 14)` y `(8, 7)`; desde
`(15, 1)`, solo `(12, 1)`. El destino `(8, 5)` no es alcanzable desde estos
inicios con las conexiones actuales.

Para comprobar las rutas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
