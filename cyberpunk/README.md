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
**Un paso** para avanzar una vez y **Reiniciar** para empezar de nuevo con el
límite de carros escrito (0 = sin límite). Arrastra la escena para girar y usa la rueda del ratón para acercar o
alejar.

La vista usa los modelos Voltaro, Metro Cab y Saka Tower de `modelos3d`, con
ruedas que giran durante el movimiento. La torre se muestra sobre una celda
de obstáculo existente; no modifica el mapa ni el tráfico. Los demás edificios,
calles, destinos y semáforos son geometría sencilla de WebGL. La patrulla, el
Rapier y la ambulancia aún no tienen agentes correspondientes.

La biblioteca de matrices procede de TC2008B y su licencia está incluida en
`web/LICENSE-TC2008B`. El proyecto no necesita una copia separada de TC2008B
para ejecutar la vista.

## Mapa y reglas

El modelo usa el mapa del curso, `city_files/2025_base.txt` (36 × 35 celdas), con
los símbolos de `city_files/mapDictionary.json`.

- **Calles:** `CityModel.road_graph` es un grafo dirigido. Un carro puede avanzar,
  cambiarse de carril o cruzar una calle, pero nunca ir en contra del sentido de la
  celda donde está ni de la celda a la que entra, ni meterse al carril contrario.
  Moverse de lado cuesta 1.5 y avanzar cuesta 1, así que las rutas solo cambian de
  carril cuando lo necesitan.
- **Semáforos:** están en la calle, justo antes de cada cruce. Cada uno apunta en
  el mismo sentido que la calle que lo alimenta. Los dos grupos comparten un ciclo
  de 22 pasos: los `s` están en verde los primeros 7 y los `S` los siguientes 15,
  así que dos calles que se cruzan nunca tienen verde al mismo tiempo.
- **Destinos:** están dentro de las manzanas, junto a una calle. Se entra desde
  cualquier calle de al lado y no tienen salida, así que ninguna ruta pasa por un
  destino que no sea el suyo.
- **Carros:** cada 10 pasos aparece un carro en cada esquina libre del mapa, con un
  destino al azar. Siguen la ruta más barata y esperan si la siguiente celda tiene
  otro carro o un semáforo en rojo. Al llegar a su destino desaparecen.
- **Fin:** la simulación se detiene cuando en un paso de aparición no se puede agregar
  ningún carro porque las cuatro esquinas están ocupadas. Si se pone un límite de
  carros, también se detiene cuando todos llegaron.

Para correr las pruebas:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
```
