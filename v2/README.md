# Anemómetro con veleta – v2

Muestra la velocidad del viento en tres dígitos y su dirección en letras. Funciona con una batería
de 9 V y no usa microcontrolador. La placa mide 86 × 66 mm; los cinco sensores van en el cabezal,
conectados con cables dupont.

![Placa del anemómetro v2](PCB/docs/render_3d.png)

| Carpeta | Contenido |
| --- | --- |
| [`validacion/`](validacion/README.md) | Simulación en ngspice: 4082 de 4082 comprobaciones cumplen |
| [`PCB/`](PCB/README.md) | Proyecto KiCad, gerbers, esquemático en PDF, modelo STEP y lista de compra de LCSC |
| [`3D/`](3D/README.md) | Caja y cabezal en Fusion, STL para imprimir y guía de armado |
| [`paper/`](paper/Anemometro_v2.pdf) | Artículo en formato IEEE. `compilar.sh` genera el PDF y `datos/generar.py`, los datos de las figuras |

## Cambios respecto a la v1

| | v1 | v2 |
| --- | --- | --- |
| Velocidad | LM2907, ADC0801 y 2 EPROM; no funcionó en el montaje | contador de pulsos con ventana de tiempo |
| Sensor de las copas | óptico, con potenciómetro | Hall, sin ajuste ni contacto |
| Lectura | 4 dígitos, con pasos reales de 0,08 m/s | 3 dígitos, con pasos de 0,1 m/s |
| Rango simulado | 1 a 20 m/s | 0 a 40 m/s |
| Dirección | 8 sensores ópticos y 4 EPROM | 4 sensores Hall y tres integrados lógicos |
| Entre dos rumbos | la letra puede apagarse | siempre hay una letra |
| Letras | 2 displays de 16 segmentos | 1 display doble de 16 segmentos |
| Memorias que programar | 6 | ninguna |
| Alimentación | 12 V y 5 V | batería de 9 V por conector de barril, unas 8 h |
| Ajustes | uno por sensor | uno solo, RV1, con pines para calibrarlo |
| Estado | protoboard | una sola placa lista para fabricar |

Los datos de la v1 salen de su [artículo](../v1/paper/Anemometro_v1.pdf).

**La v2 aún no se ha armado.** Sus cifras son de simulación. Lo que falta probar está en
[Pendiente de comprobar en físico](PCB/README.md#pendiente-de-comprobar-en-físico).

## Para el diseño 3D

Las medidas de las ruedas de imanes, la posición de los sensores, las cotas de la placa y la tabla
de radios de las copas están en [Mecánica](PCB/README.md#mecánica) y
[Calibración](PCB/README.md#calibración). Como los sensores van por cable,
el cabezal y la caja de la placa pueden separarse. Un radio de copas de 30 mm deja RV1 cerca del
centro de su recorrido y permite un conjunto pequeño.

Autores: Maickol A. Fernández Obando y Yerbis Vargas Morales. Escuela de Ingeniería Electrónica,
Tecnológico de Costa Rica.
