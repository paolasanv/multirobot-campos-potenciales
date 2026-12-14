# Multi-robot con campos potenciales: atacante, protegido y defensor
 
Implementación física de un sistema multi-robot reactivo basado en **campos potenciales artificiales**. Tres agentes comparten un mismo espacio de trabajo y cada uno calcula su movimiento a partir de fuerzas de atracción hacia su meta y de repulsión respecto a sus obstáculos.
 
## El problema
 
Un **atacante** persigue a un **protegido**, y un **defensor** debe interponerse entre ambos para evitar que el atacante lo alcance.
 
| ArUco | Rol | Meta (atracción) | Obstáculos (repulsión) |
|:-----:|-----------|-------------------------------------------|------------------------|
| 1 | Protegido | Movimiento libre (robot físico o solo el marcador) | n/a |
| 2 | Atacante | Posición del protegido | Defensor |
| 3 | Defensor | Punto medio del vector atacante → protegido | Atacante y protegido |
 
La posición de cada agente se obtiene con una cámara que detecta marcadores **ArUco** y estima su pose.

<p align="center">
  <img src="videos/ejemplo.png" width="500">
</p>
 
<!--
## Cómo funciona
 
1. `vision.py` detecta los marcadores, estima su posición en el plano y dibuja la escena: flecha atacante → protegido y flecha del defensor al punto medio.
2. Para cada robot se calcula una fuerza resultante:
  - **Atracción** hacia la meta del rol.
  - **Repulsión** respecto a los obstáculos, solo dentro de un radio de influencia. Para el defensor, el radio es dinámico.
3. La fuerza resultante se convierte en velocidades para las ruedas y se envía al robot por red (UDP).
4. `main.py` integra la solución del comportamiento de cada robot.
-->


## Archivos

### Módulos (carpeta src/)

| Archivo | Descripción |
|:--------|:------------|
| `vision.py` | Detección de ArUco, estimación de pose y dibujo de la escena (flechas y radios de repulsión) |
| `robot_movil.py` | Modelo del robot y cálculo del control por campos potenciales |
| `registro.py` | Clase `RegistroCSV` para guardar los datos de cada experimento en CSV |

### Scripts de ejecución

| Archivo | Descripción | Video | CSV |
|:--------|:------------|:-----:|:---:|
| `main.py` | Lazo principal: visión, cálculo de campos y envío de comandos a los robots | ✗ | ✗ |
| `main_registro.py` | Igual que `main.py`, y además guarda los datos del experimento | ✗ | ✓ |
| `main_grabar.py` | Igual que `main.py`, y además graba el video del experimento | ✓ | ✗ |
| `main_grabar_registro.py` | Igual que `main.py`, y además graba el video y guarda los datos | ✓ | ✓ |


 
## Requisitos
 
- Python 3
- `opencv-contrib-python`
- `numpy`
- Cámara calibrada y marcadores ArUco impresos
- Robots con conexión a la misma red (ESP32 con control de motores)

<!--
## Comandos adicionales

v4l2-ctl --list-devices

source venv/bin/activate


-->
 
