# WarGraph

Juego de estrategia y defensa sobre grafos, hecho en Python con Pygame. Un convoy enemigo de tanques, camiones y soldados robot entra a un laberinto de corredores e intenta llegar a la salida. El jugador defiende desde torres en un terreno elevado: compra soldados, los lleva a las torres a pie, en moto o en helicóptero, y trata de destruir el convoy o resistir 300 segundos.

Toda la lógica corre sobre estructuras y algoritmos implementados por el equipo: grafos no dirigidos con peso, una cola FIFO, una cola de prioridad con montículo binario propio, BFS, Prim y Dijkstra. El proyecto no usa NetworkX ni otras bibliotecas de grafos.

> Proyecto del curso **Estructura de Datos** (2026-2), módulo de grafos.

---

## Contenido

1. [Descripción del proyecto](#descripción-del-proyecto)
2. [Características](#características)
3. [Requisitos](#requisitos)
4. [Instalación y ejecución](#instalación-y-ejecución)
5. [Cómo se juega](#cómo-se-juega)
6. [Unidades del juego](#unidades-del-juego)
7. [Parámetros de configuración](#parámetros-de-configuración)
8. [Formato del escenario JSON](#formato-del-escenario-json)
9. [Algoritmos y modelos matemáticos](#algoritmos-y-modelos-matemáticos)
10. [Simulación por eventos discretos](#simulación-por-eventos-discretos)
11. [Estructuras de datos](#estructuras-de-datos)
12. [Arquitectura](#arquitectura)
13. [Estructura del repositorio](#estructura-del-repositorio)
14. [Integración con IA (Groq)](#integración-con-ia-groq)
15. [Convenciones de código](#convenciones-de-código)
16. [Equipo](#equipo)

---

## Descripción del proyecto

Cada escenario tiene dos grafos no dirigidos con peso, dibujados sobre el mismo mapa (las coordenadas están en metros):

| Grafo | Nombre | Qué representa | Vértices | Aristas |
|---|---|---|---|---|
| **Gm** | Laberinto (`MAZE`) | Los corredores por donde avanza el convoy | Una entrada `IN`, una salida `OUT` y el resto `NORMAL` | **Corredores** con longitud `l(e)` y velocidad `v(e)`; se cruzan en `t(e) = l(e) / v(e)` |
| **Ge** | Grafo elevado (`ELEVATED`) | El terreno alto donde están la base y las torres | Una `BASE` y posiciones `NORMAL`, `CANDIDATE`, `TRANSIT` o `HELIPORT`, cada una con altura `z` y radio de vigilancia `RV` | **Caminos** y **puentes**. Un puente tiene resistencia y se desgasta con las motos |

Una partida tiene cinco fases:

1. **Construcción del escenario.** El mapa se genera con IA, se carga desde un archivo JSON o se dibuja en el editor.
2. **Planificación de torres.** El juego elige de forma automática hasta `K` posiciones de Ge para las torres. Usa un árbol de expansión mínima desde la base y una puntuación por rondas.
3. **Despliegue.** El jugador compra soldados con su presupuesto y los envía a las torres. Hay 3 puestos por torre.
4. **Partida.** El convoy recorre Gm con navegación reactiva: en cada intersección recalcula el peligro de cada corredor y busca la mejor ruta a la salida con Dijkstra. Los soldados disparan cuando el convoy entra en su alcance.
5. **Resultado.** Hay **derrota** si una máquina viva llega a `OUT`. Hay **victoria** si se destruye todo el convoy (por eliminación) o si se resisten 300 segundos (por resistencia).

---

## Características

- **Tres formas de crear el escenario:** generación con IA (Groq), carga desde un archivo JSON y editor manual con el mouse y el teclado.
- **Una sola validación para todos los escenarios.** `Persistence` aplica las mismas reglas a la IA, al JSON y al mapa final del editor. Revisa el formato, los rangos, que los grafos sean conexos y que no haya una arista directa entre IN y OUT.
- **Planificación automática de torres** con Prim, tiempos sobre el árbol y la puntuación `S(p)`.
- **Tienda e inventario:** se compran tres tipos de soldado. Los soldados que siguen en la base se pueden vender por su precio completo.
- **Tres medios de transporte:** a pie, en moto y en helicóptero. Las motos desgastan los puentes, los puentes caen y se reconstruyen después de un tiempo `tp`.
- **Traslados entre torres** durante el despliegue y la partida. Además, cada vez que el convoy elige su ruta, cada torre cuyos soldados ya no alcanzan esa ruta envía en moto, como máximo, un viaje con uno o dos soldados hacia la torre donde atacarían más tiempo al convoy, siempre que lleguen antes de que pase.
- **Convoy con navegación reactiva.** El peligro de cada corredor se recalcula en cada intersección y el panel explica por qué el convoy eligió su ruta.
- **Combate visual:** trazadoras, disparos de francotirador, proyectiles en parábola con explosión, daño flotante, recompensas y barra de resistencia del convoy.
- **Simulación determinista** con reloj lógico de paso fijo y eventos ordenados por `(tiempo, prioridad, secuencia)`.
- **Menús con fondo animado.** La pantalla de inicio, la de nueva partida y la de configuración muestran un mapa táctico al anochecer con las mismas piezas pixel-art del juego: un laberinto, torres con su alcance, un convoy que lo cruza mientras las torres le disparan y un helicóptero de paso.
- **Ventana redimensionable.** El diseño base es de 1280 × 720 y se escala a la ventana.

---

## Requisitos

- **Python 3.10 o superior** (el entorno de desarrollo usa Python 3.14).
- Bibliotecas:
  - [`pygame-ce`](https://pyga.me/): ventana, dibujo y entrada. Es la versión comunitaria de Pygame; se importa como `pygame` y es la que usa el entorno de desarrollo (2.5).
  - [`groq`](https://pypi.org/project/groq/): cliente asíncrono para generar escenarios con IA.
  - [`python-dotenv`](https://pypi.org/project/python-dotenv/): lectura del archivo `.env`.
- **Tkinter**, que viene con Python en Windows. Se usa solo para el explorador de archivos de "Cargar desde JSON".
- Opcional: una clave de API de [Groq](https://console.groq.com/) para el botón "Generar con IA".

---

## Instalación y ejecución

```bash
# 1. Clonar el repositorio y entrar a la carpeta
git clone <url-del-repositorio>
cd WarGraph

# 2. (Opcional) crear y activar un entorno virtual
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS

# 3. Instalar las dependencias
pip install pygame-ce groq python-dotenv
```

### Configurar la IA (opcional)

Cree un archivo `.env` en la raíz del proyecto:

```env
GROQ_API_KEY=su_clave_de_groq
GROQ_MODEL=nombre_del_modelo
```

El archivo `.env` está en `.gitignore` y no se debe subir al repositorio. Si falta la clave o el modelo, el juego arranca igual: el editor manual y la carga desde JSON funcionan, y el botón "Generar con IA" muestra un mensaje que pide configurar el `.env`.

### Ejecutar

Desde la raíz del proyecto (los imports son absolutos desde la raíz):

```bash
python main.py
```

---

## Cómo se juega

### Flujo de pantallas

```
Inicio ──► Nueva Partida ──┬─► Generar con IA ──► (cargando) ──┐
                           ├─► Cargar desde JSON ──────────────┤
                           └─► Crear Manualmente ─► Configuración ─┤
                                                                   ▼
                       Editor del mapa ─► Despliegue ─► (cargando convoy) ─► Partida ─► Resultado
```

### 1. Crear el escenario

| Opción | Qué hace |
|---|---|
| **Generar con IA** | Pide a Groq un escenario completo en JSON y lo valida con las reglas del esquema. Mientras espera muestra una pantalla de carga. Si la respuesta no es válida, el error se muestra en pantalla. |
| **Cargar desde JSON** | Abre el explorador de archivos, lee el `.json` elegido y lo valida. Vea [Formato del escenario JSON](#formato-del-escenario-json). |
| **Crear Manualmente** | Abre la pantalla **Configuración** con los 11 parámetros y las 3 cantidades del convoy. "Guardar" los valida y abre el editor con el mapa vacío. "Volver" descarta los cambios. |

### 2. Editor del mapa

El editor sirve para todos los escenarios: los que vienen del JSON o de la IA también se pueden modificar antes de finalizar. Use los botones **Editar laberinto** y **Editar grafo elevado** para elegir la capa.

| Acción | Efecto |
|---|---|
| Clic en una zona vacía | Crea un nodo. El primer nodo del grafo elevado es la `BASE`. |
| Arrastrar de un nodo a otro | **Laberinto:** crea un corredor con la velocidad por defecto (10 m/s). **Elevado:** abre un cuadro para elegir **Puente** (con resistencia entera) o **Camino**. Sobre una arista existente, la edita. |
| Doble clic sobre un nodo y arrastrar | Mueve el nodo. Las longitudes y los tiempos de sus aristas se recalculan. |
| `R` con el cursor sobre un nodo | Elimina el nodo y sus aristas. |
| `Esc` | Cancela el gesto en curso. |
| `I` / `O` sobre un nodo (laberinto) | Lo marca como entrada `IN` o salida `OUT`. |
| `B` / `C` / `T` / `H` sobre un nodo (elevado) | Lo marca como `BASE`, `CANDIDATE`, `TRANSIT` o `HELIPORT`. |
| **Finalizar creación** | Valida el mapa, planea las torres y pasa al despliegue. |
| **Volver al menú** | Descarta el mapa sin terminar. |

La longitud de cada arista es la distancia euclidiana entre sus nodos (1 metro por unidad del mapa). Los tiempos a pie y en moto de Ge salen de esa longitud y de las velocidades globales `config_feet_speed` y `config_motorcycle_speed`.

**Finalizar creación** exige lo siguiente:

- un `IN` y un `OUT` en el laberinto, sin una arista directa entre ellos;
- exactamente una `BASE` en el grafo elevado;
- que los dos grafos sean **conexos** y cumplan las demás reglas del esquema;
- que el planificador elija **al menos una torre**. Si ningún nodo elevado vigila un corredor, el mapa sigue en el editor con un mensaje.

En el mapa, el árbol TE se dibuja en **rojo**, los corredores vigilados en **violeta**, el radio `RV` de cada nodo elevado como un círculo y el punto medio de cada corredor como un punto blanco.

### 3. Despliegue

El panel lateral muestra el presupuesto, la tienda, el inventario y los botones de transporte.

1. **Comprar** soldados en la tienda. Aparecen en el inventario de la base. No se puede comprar más soldados que puestos libres: 3 por torre, contando los ocupados, los reservados y los que ya están en el inventario.
2. **Seleccionar** uno o más soldados del inventario con un clic y luego la **torre destino** en el mapa.
3. Elegir el **transporte**: **A pie**, **Moto** o **Helicóptero**. Los puestos de la torre quedan reservados desde que se da la orden.
4. **Vender selección** devuelve el precio completo de los soldados del inventario que estén seleccionados.
5. **Mover soldados entre torres:** haga clic sobre los soldados de una torre, luego en la torre destino y en **A pie** o **Moto**.
6. **Iniciar partida** cuando haya al menos un soldado dentro de una torre.

### 4. Partida

- El convoy aparece en `IN` en formación compacta: todas las máquinas comparten la posición y la ruta.
- En cada intersección el convoy recalcula el peligro de los corredores y elige el siguiente. No vuelve al vértice anterior salvo que no tenga otra salida. Su ruta se dibuja en naranja y el panel explica la decisión, por ejemplo: *"En M4 elige M4 > M7 > M9 (costo 41.2 s). Evita regresar a M3."*
- Cada soldado dentro de una torre dispara cuando el convoy está dentro de su alcance efectivo `Ref`, al ritmo de su frecuencia.
- Durante la partida se puede seguir comprando, vendiendo y trasladando soldados.
- Cada segundo, si el corredor donde está el convoy lo vigila una torre con cupo y mejor puntuación, el juego mueve allí un soldado de una torre que no vigila ese corredor.

### 5. Fin de la partida

| Resultado | Condición |
|---|---|
| **DERROTA** | Una máquina viva llega a la salida `OUT`. |
| **VICTORIA por eliminación** | Todas las máquinas del convoy son destruidas. |
| **VICTORIA por resistencia** | Pasan 300 segundos de partida sin que ninguna máquina llegue a la salida. |

Al terminar, el mapa sigue a la vista 1,5 s para que acaben las animaciones. Después aparece la pantalla de resultado con el tiempo de partida y las máquinas que quedaron vivas. El conteo de 300 s empieza cuando el convoy está listo, no al pulsar "Iniciar partida".

---

## Unidades del juego

### Soldados

| Tipo | Costo | Daño por ataque | Frecuencia (ataques/s) | Alcance base `Rbase` | Objetivo |
|---|---:|---:|---:|---:|---|
| Infantería | 100 | 10 | 1 | 8 m | La máquina viva con menos resistencia (empate por id) |
| Francotirador | 300 | 50 | 0,5 | 32 m | La máquina viva con menos resistencia (empate por id) |
| Artillero | 500 | 100 | 0,2 | 24 m | **Todas** las máquinas vivas (daño en área) |

- **Alcance efectivo:** `Ref = Rbase · (1 + β · z)`, con `z` la altura de la torre. Con los valores por defecto (`β = 0,1`, `z = 10 m`) el alcance se duplica: 16 m, 64 m y 48 m. En el caso extremo (`β = 0,1`, `z = 15 m`) llega a 2,5 veces el base, y el francotirador alcanza 80 m.
- Los alcances base son los del enunciado (5, 20 y 15 m) multiplicados por 1,6, el mismo factor para los tres tipos, para que queden proporcionados al tamaño del mapa (unos 230 × 160 m).
- Un soldado queda listo en la primera actualización de combate después de llegar a su torre. Si el convoy está fuera de alcance, no gasta su ataque.

### Máquinas del convoy

| Tipo | Resistencia (HP) | Recompensa al destruirla |
|---|---:|---:|
| Tanque | 200 | 150 |
| Camión | 100 | 100 |
| Soldado robot | 50 | 50 |

Las máquinas se numeran en orden: tanques, camiones y robots. La recompensa se paga una sola vez, en el golpe que destruye la máquina, y se suma al dinero disponible.

### Transportes

| Transporte | Capacidad | Velocidad | Ruta | Detalles |
|---|---:|---|---|---|
| A pie | 1 soldado | `config_feet_speed` | Dijkstra sobre Ge, recalculado en cada vértice | Cruza puentes sin desgastarlos. |
| Moto | 2 soldados | `config_motorcycle_speed` | Dijkstra sobre Ge, recalculado en cada vértice | Cada moto que cruza un puente le resta 1 de resistencia. En 0 el puente cae y se reconstruye tras `tp` segundos con su resistencia original. Los viajes sin ruta esperan y se reintentan cuando se reconstruye un puente. |
| Helicóptero | 4 soldados | `config_helicopter_speed` | Línea recta desde la base | Tiene `hn` vuelos y cuesta `config_helicopter_cost` por vuelo: el costo se reserva al dar la orden y se cobra al volver a la base. Deja en la torre destino a los que caben y lleva al resto a la torre con cupo más cercana (empate por label). No se puede dar otra orden mientras vuela. Solo sale desde la base. |

### Torres

- Capacidad: **3 soldados**, contando los que van en camino (reservas).
- Solo los vértices `NORMAL` y `CANDIDATE` conectados con la base pueden ser torres. `TRANSIT` y `HELIPORT` son posiciones de paso.

---

## Parámetros de configuración

Los mismos 11 parámetros se usan en la pantalla de configuración, en el JSON y en la IA, con los mismos rangos.

| Clave JSON | Símbolo | Significado | Rango válido | Por defecto |
|---|---|---|---|---:|
| `config_towers` | `K` | Número máximo de torres | entero de 1 a 10 | 5 |
| `config_score_time` | `D0` | Tiempo de referencia de `S(p)` (s) | > 0 y ≤ 300 | 30 |
| `config_helicopter_uses` | `hn` | Vuelos disponibles del helicóptero | entero de 0 a 10 | 3 |
| `config_evading_damage_time` | `α` | Segundos que el convoy acepta perder por cada HP de daño estimado | 0 a 6 | 0,04 |
| `config_bridges_reconstruction_time` | `tp` | Tiempo de reconstrucción de un puente (s) | > 0 y ≤ 300 | 30 |
| `config_budget` | — | Presupuesto inicial (monedas) | 0 a 10000 | 3000 |
| `config_beta` | `β` | Factor de altura del alcance | 0 a 0,1 | 0,1 |
| `config_helicopter_cost` | — | Costo de cada vuelo (monedas) | 0 a 1000 | 200 |
| `config_helicopter_speed` | — | Velocidad del helicóptero (m/s) | > 0 y ≤ 16 | 12 |
| `config_feet_speed` | — | Velocidad a pie en Ge (m/s) | > 0 y ≤ 4 | 2,78 (10 km/h) |
| `config_motorcycle_speed` | — | Velocidad en moto en Ge (m/s) | > 0 y ≤ 16 | 8,33 |

**Convoy por defecto:** 20 tanques, 20 camiones y 20 robots. Debe tener entre 1 y 300 máquinas.

**Valores del editor manual:** los corredores nuevos van a 10 m/s. Los nodos elevados nuevos tienen `z = 10 m` y `RV = 10 m`. El editor muestra cerca de 238 × 168 m a 4 píxeles por metro.

**Cómo elegir α:** un valor equilibrado es `300 / HP total del convoy`. Así, perder todo el convoy pesa lo mismo que gastar los 300 s de la partida. Para 20 tanques, 20 camiones y 20 robots (7000 HP) da unos 0,04.

---

## Formato del escenario JSON

La especificación completa está en [`data/scenario_schema.txt`](data/scenario_schema.txt). Ese mismo texto se envía a la IA en el prompt. Las reglas principales son estas:

- La raíz contiene **exactamente** `params`, `convoy`, `graphs` y `edges`.
- `params` es una lista con los 11 objetos `{clave: valor}`, **en el orden** de la tabla anterior.
- `convoy` tiene `tanks`, `trucks` y `robots` (enteros ≥ 0, total de 1 a 300).
- `graphs` tiene exactamente un grafo `MAZE` y uno `ELEVATED`. Los `id` y `label` son únicos en cada grafo y las coordenadas son números positivos.
- `MAZE` tiene un `IN` y un `OUT` distintos, sin arista directa entre ellos.
- `ELEVATED` tiene una `BASE`, y cada vértice incluye `height` (0 a 15) y `watch_radius` (> 0 y ≤ 50).
- Los corredores de `MAZE` llevan `length` y `velocity` (de 6 a 12 m/s). No pueden tener `resistance` ni `times`.
- Las conexiones de `ELEVATED` llevan `length`. Si además tienen `resistance` (entero > 0) son **puentes**; si no, son **caminos**. Sus tiempos salen de las velocidades globales.
- Los dos grafos deben ser **conexos**. Los grafos son no dirigidos, así que el orden de `node1` y `node2` no importa.
- `length` debe ser positiva, pero el juego la **recalcula** con las coordenadas de los nodos.
- Se recomiendan coordenadas de hasta unos 230 × 160 m: los alcances efectivos (máximo 80 m) y los radios de vigilancia (máximo 50 m) quedan proporcionados al mapa.

### Ejemplo mínimo

Este escenario pasa la validación y el planificador elige las torres `E2` y `E3`:

```json
{
  "params": [
    { "config_towers": 3 },
    { "config_score_time": 30 },
    { "config_helicopter_uses": 3 },
    { "config_evading_damage_time": 0.1 },
    { "config_bridges_reconstruction_time": 30 },
    { "config_budget": 3000 },
    { "config_beta": 0.1 },
    { "config_helicopter_cost": 200 },
    { "config_helicopter_speed": 12 },
    { "config_feet_speed": 2.78 },
    { "config_motorcycle_speed": 8.33 }
  ],
  "convoy": { "tanks": 5, "trucks": 10, "robots": 10 },
  "graphs": [
    {
      "type": "MAZE",
      "vertexes": [
        { "id": 1, "label": "M1", "coordinates": [20, 80], "type": "IN" },
        { "id": 2, "label": "M2", "coordinates": [70, 40], "type": "NORMAL" },
        { "id": 3, "label": "M3", "coordinates": [70, 120], "type": "NORMAL" },
        { "id": 4, "label": "M4", "coordinates": [130, 80], "type": "NORMAL" },
        { "id": 5, "label": "M5", "coordinates": [200, 80], "type": "OUT" }
      ]
    },
    {
      "type": "ELEVATED",
      "vertexes": [
        { "id": 1, "label": "E1", "coordinates": [20, 150], "type": "BASE", "height": 0, "watch_radius": 10 },
        { "id": 2, "label": "E2", "coordinates": [70, 80], "type": "CANDIDATE", "height": 10, "watch_radius": 35 },
        { "id": 3, "label": "E3", "coordinates": [165, 110], "type": "CANDIDATE", "height": 8, "watch_radius": 35 }
      ]
    }
  ],
  "edges": [
    {
      "graph_type": "MAZE",
      "edges_list": [
        { "node1": "M1", "node2": "M2", "length": 64, "velocity": 10 },
        { "node1": "M1", "node2": "M3", "length": 64, "velocity": 10 },
        { "node1": "M2", "node2": "M4", "length": 72, "velocity": 8 },
        { "node1": "M3", "node2": "M4", "length": 72, "velocity": 6 },
        { "node1": "M4", "node2": "M5", "length": 70, "velocity": 10 }
      ]
    },
    {
      "graph_type": "ELEVATED",
      "edges_list": [
        { "node1": "E1", "node2": "E2", "length": 86 },
        { "node1": "E2", "node2": "E3", "length": 99, "resistance": 3 }
      ]
    }
  ]
}
```

---

## Algoritmos y modelos matemáticos

### Planificación de torres (`TowerPlanner`)

1. **Árbol de abastecimiento TE.** Prim desde la `BASE` sobre Ge, con peso igual al tiempo a pie de cada arista. Si dos aristas pesan lo mismo, gana la que agrega el vértice de label menor.
2. **Tiempo sobre el árbol `DT(B, p)`.** Es el tiempo a pie desde la base hasta cada vértice `p`, siguiendo TE.
3. **Corredores vigilados.** Un vértice elevado `p` vigila un corredor si el punto medio del corredor está a una distancia ≤ `RV(p)`.
4. **Selección por rondas.** En cada ronda se calcula, para cada candidato que queda,

   ```
   S(p) = C(p) / (1 + DT(B, p) / D0)
   ```

   donde `C(p)` es la longitud de los corredores que vigila `p` y que ninguna torre elegida cubre todavía. El mejor candidato se vuelve torre y sus corredores quedan cubiertos. Las rondas terminan al llegar a `K` torres o cuando ningún candidato aporta cobertura nueva.
   **Desempates:** mayor `S(p)`, luego menor `DT(B, p)` y luego el label menor.

### Navegación reactiva del convoy (`ConvoyManager`)

En cada intersección, con los soldados que están dentro de las torres en ese momento:

```
D(q) = Σ daño · frecuencia     de los soldados cuyo Ref alcanza el punto q
P(e) = promedio(D(inicio), D(medio), D(fin)) · t(e)
w(e) = t(e) + α · P(e)
```

1. Se actualiza `w(e)` en todos los corredores de Gm.
2. Dijkstra desde el vértice actual hasta `OUT` con peso `w(e)`.
3. Si la mejor ruta vuelve al vértice anterior, se busca la mejor ruta que empiece por otro corredor. Solo se regresa si no hay otra opción.
4. El convoy entra al primer corredor de la ruta y no cambia de dirección hasta salir de él. Si hay corredores paralelos, toma el de menor `w(e)`.

### Combate

En cada tick de la partida, cada soldado cuyo `Ref` alcanza la posición del convoy ataca si ya pasaron `1 / frecuencia` segundos desde su último ataque. La infantería y el francotirador golpean a la máquina viva con menos resistencia (empate por id). El artillero golpea a todas las máquinas vivas.

### Traslados (`DeploymentManager`)

- **Por tierra:** Dijkstra sobre todo Ge, con el tiempo del transporte (`feet` o `motorcycle`) como peso. Se recalcula en cada vértice, así que el viaje esquiva los puentes caídos. Un puente que cae mientras alguien lo cruza no interrumpe ese cruce.
- **En helicóptero:** vuelo en línea recta con paradas. Cada parada siguiente es la torre con cupo más cercana a la anterior. Al final vuelve a la base.
- **Reasignación automática:** elige el transporte terrestre con el menor tiempo de Dijkstra.

---

## Simulación por eventos discretos

- **Reloj lógico** (`Clock`) de paso fijo `fixedStep = 0,1 s`. El tiempo real de cada frame se acumula y se convierte en ticks enteros, así el resultado no depende de los FPS.
- **`EventManager`** guarda los eventos en una cola de prioridad ordenada por `(tiempo, prioridad, secuencia)`. `popNextDue` saca **un evento a la vez**: si un manejador programa otro evento para el mismo tick, ese evento se procesa en el orden que le corresponde.
- Los manejadores reciben la **hora programada** del evento, no la hora del tick.

| Evento | Prioridad | Lo maneja | Qué hace |
|---|---:|---|---|
| `bridgeRebuilt` | 0 | `DeploymentManager` | Repara el puente y reintenta los viajes en espera |
| `tripEdgeEnd` | 1 | `DeploymentManager` | Un viaje por tierra termina una arista |
| `flightLegEnd` | 1 | `DeploymentManager` | El helicóptero termina un tramo |
| `combatUpdate` | 2 | `GameController` → `ConvoyManager` | Resuelve los ataques (en cada tick de la partida) |
| `convoyEdgeEnd` | 3 | `ConvoyManager` | El convoy llega a una intersección y decide la siguiente ruta |
| `convoyRouteChosen` | 3 | `DeploymentManager` | Con la ruta prevista del convoy, adelanta en moto a los soldados que ya no la alcanzan |
| `matchTimeLimit` | 4 | `GameController` | Victoria por resistencia a los 300 s |

Las prioridades fijan el orden dentro del mismo instante: primero llegan las tropas, después se resuelven los ataques y al final se mueve el convoy.

---

## Estructuras de datos

| Estructura | Archivo | Implementación | Uso |
|---|---|---|---|
| `Graph` | `structures/graph.py` | Diccionario `label → Vertex`. Cada vértice guarda la lista de aristas que comparte con el otro extremo. Admite aristas paralelas y aristas no disponibles (`available = False`). | Gm y Ge |
| `Vertex` | `structures/vertex.py` | id, label, coordenadas, tipo, altura `z` y radio `RV` | Nodos de ambos grafos |
| `Edge` | `structures/edge.py` | Extremos, tipo (`corridor`, `path` o `bridge`), longitud, velocidad, resistencia, tiempos por transporte, `P(e)` y `w(e)` | Corredores, caminos y puentes |
| `Queue` (FIFO) | `structures/queue.py` | Lista con índice de frente. `dequeue` en O(1) amortizado | BFS y reservas de las torres |
| `Queue` (prioridad) | `structures/queue.py` | **Montículo binario mínimo propio** (`siftUp`/`siftDown`) con secuencia para desempatar | Eventos, Prim y Dijkstra |

### Algoritmos sobre grafos (todos propios)

| Algoritmo | Método | Complejidad | Uso |
|---|---|---|---|
| BFS | `Graph.isConnected()` | O(V + E) | Validar que Gm y Ge sean conexos |
| Prim | `Graph.prim(start, weightKey)` | O(E log E) | Árbol TE desde la base |
| Dijkstra | `Graph.dijkstra(start, end, weightKey)` | O(E log E) | Rutas del convoy y de las tropas. Con `end=None` calcula todas las distancias |

Los algoritmos ignoran las aristas no disponibles. `weightKey` elige el peso: `"length"`, `"resistance"`, `"danger"`, `"convoyWeight"`, `"feet"` o `"motorcycle"`.

---

## Arquitectura

```
           ┌──────────────────────────────────────────────┐
  ui/      │ Game · Map/Panel/MenuRenderer · Button       │  Pygame y Tkinter solo aquí
           └──────────────────────┬───────────────────────┘
                                  │ comandos con datos simples + update(realDelta) + getters
           ┌──────────────────────▼───────────────────────┐
  logic/   │ GameController (orquestador)                 │
           │  ├─ Persistence (validación de escenarios)   │
           │  ├─ AIOrchestrator (Groq, cliente inyectado) │
           │  ├─ TowerPlanner · DeploymentManager         │
           │  ├─ ConvoyManager · ResourceManager          │
           │  └─ Clock · EventManager · Settings          │
           └──────────────────────┬───────────────────────┘
                                  │
  models/  Soldier · Machine · Convoy · Tower · Transport
  structures/  Graph · Vertex · Edge · Queue
```

- **Dependencias en un solo sentido:** `ui/` conoce a `logic/`, nunca al revés. `logic/`, `models/` y `structures/` no importan `pygame`, así que la lógica se puede probar sin abrir una ventana.
- **`GameController`** maneja las fases (`edit` → `deploy` → `loading` → `playing` → `finished`). La UI le pasa `realDelta` en cada frame y lee el estado con getters para dibujar.
- **Inversión de dependencias:** `main.py` crea el cliente de Groq y se lo entrega a `AIOrchestrator`, que no importa el SDK ni lee el `.env`.
- **Una sola fuente de validación:** `Persistence` valida los escenarios de la IA, del JSON y del editor manual.
- **Ciclo asíncrono:** `Game.run()` usa `asyncio`. Las llamadas a Groq corren en segundo plano y no bloquean la ventana.

---

## Estructura del repositorio

```
WarGraph/
├── main.py                        # Punto de entrada: crea el cliente de Groq, el reloj, el controlador y la ventana
├── data/
│   └── scenario_schema.txt        # Esquema y reglas del escenario (también es parte del prompt de la IA)
├── logic/
│   ├── game_controller.py         # Orquestador: fases, comandos de la UI y despacho de eventos
│   ├── persistence.py             # Lectura de JSON y validación de escenarios y configuración
│   ├── ai_orchestrator.py         # Prompt, llamada a Groq y verificación de la respuesta
│   ├── tower_planner.py           # Prim, DT(B,p) y selección de torres por rondas con S(p)
│   ├── deployment_manager.py      # Viajes a pie, en moto y en helicóptero; desgaste de puentes
│   ├── convoy_manager.py          # Navegación reactiva del convoy y resolución del combate
│   ├── resource_manager.py        # Dinero disponible y reservado, inventario, compras, ventas y recompensas
│   ├── settings.py                # Parámetros configurables de la partida
│   ├── clock.py                   # Reloj lógico de paso fijo
│   ├── event.py                   # Evento (tiempo, prioridad, secuencia, tipo, datos)
│   ├── event_manager.py           # Cola de eventos de la simulación
│   └── trip.py                    # Estado de un traslado en curso
├── models/
│   ├── soldier/                   # Soldier, Infantry, Sniper, Artillery
│   ├── convoy/                    # Machine, Tank, Truck, RobotSoldier, Convoy
│   ├── tower/                     # Tower (3 puestos y cola de reservas)
│   └── transport/                 # Transport, ByFoot, Motorcycle, Helicopter
├── structures/
│   ├── graph.py                   # Grafo no dirigido con peso: BFS, Prim y Dijkstra
│   ├── vertex.py
│   ├── edge.py
│   └── queue.py                   # Cola FIFO y cola de prioridad (montículo binario)
└── ui/
    ├── game.py                    # Ciclo principal, pantallas, botones y entrada del usuario
    ├── file_selector.py           # Explorador de archivos (Tkinter)
    └── render/
        ├── map_renderer.py        # Terreno, grafos, torres, convoy, viajeros y disparos
        ├── panel_renderer.py      # Panel lateral, tienda, sprites pixel-art y mensajes
        ├── menu_renderer.py       # Fondo animado de los menús, tarjeta y título de cada pantalla
        ├── pixel_traductor.py     # Escala del diseño de 1280 × 720 a la ventana real
        ├── layout_font.py         # Fuentes medidas en unidades de diseño
        ├── rendered_text.py       # Texto ya dibujado con su tamaño en unidades de diseño
        ├── button.py
        └── number_input.py        # Campo numérico de la configuración y del diálogo de puentes
```

---

## Integración con IA (Groq)

El botón **Generar con IA** sigue este flujo dentro de `AIOrchestrator`:

1. **`loadSchema`** lee `data/scenario_schema.txt`.
2. **`buildPrompt`** arma el prompt con el esquema y pautas de diseño: de 25 a 40 vértices en el laberinto, IN y OUT en extremos opuestos, al menos 3 rutas con ciclos, de 3 a 6 puentes, coordenadas dentro de 230 × 160 m y un convoy de 30 a 120 máquinas.
3. **`callModel`** llama a Groq con `response_format = json_object` y el timeout del cliente (120 s).
4. **`verifySchema`** valida la respuesta con `Persistence.validateSchema`. Si no es válida, muestra la regla que no se cumple.

Los errores de la API (clave inválida, modelo inexistente, límite de uso, timeout, falta de conexión, respuesta cortada) se traducen a mensajes en español para el jugador.

---

## Convenciones de código

El equipo sigue estas reglas en todo el código Python:

- Archivos en `snake_case`. Atributos, parámetros y métodos en `camelCase`.
- Todos los atributos se crean en `__init__` con prefijo `_` y se leen o cambian solo con `getX()` / `setX()`.
- No se usan `dataclass`, `@property`, `enum`, expresiones ternarias ni comprensiones que oculten el recorrido. Los estados son strings.
- Las subclases pasan sus valores al padre con `super().__init__(...)`, usando los números del enunciado.
- Comentarios en inglés con `#`. Los mensajes que ve el jugador van en español.
- No se usan bibliotecas que resuelvan caminos mínimos, MST u otros algoritmos de grafos.

---

## Equipo

- Jerónimo Taborda
- Juan Felipe Sanabria Posada
- Manuel Betancur
