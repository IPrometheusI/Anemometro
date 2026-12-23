<div align="center">

# Anemómetro con veleta

Muestra la velocidad del viento en m/s y su dirección en letras, sin microcontrolador.
El repositorio reúne dos versiones del proyecto.

![KiCad](https://img.shields.io/badge/KiCad-PCB%20rev.%202.2-314CB0?logo=kicad&logoColor=white)
![ngspice](https://img.shields.io/badge/ngspice-simulaci%C3%B3n-e16737)
![Autodesk Fusion](https://img.shields.io/badge/Fusion-dise%C3%B1o%203D-0696D7?logo=autodesk&logoColor=white)
![Control](https://img.shields.io/badge/control-sin%20microcontrolador-1f6feb)
![Estado](https://img.shields.io/badge/estado-v1%20montada%20%C2%B7%20v2%20simulada-yellow)

<table>
  <tr>
    <th align="center" width="50%">Versión 1</th>
    <th align="center" width="50%">Versión 2 (actual)</th>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/images/v1_montaje.jpg" alt="Montaje de la versión 1 en protoboard, con la veleta y las copas" width="420"><br>
      <sub>Montaje en protoboard con maqueta impresa en 3D</sub>
    </td>
    <td align="center" width="50%">
      <img src="v2/3D/docs/vistas.png" alt="Modelo 3D de la versión 2 visto por delante y por detrás" width="420"><br>
      <sub>Una sola placa, con caja y cabezal diseñados en 3D</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="#versión-1-prototipo-en-protoboard"><b>Ver versión 1</b></a> ·
      <a href="v1/paper/Anemometro_v1.pdf">Paper</a> ·
      <a href="v1/README.md">Proteus y SolidWorks</a>
    </td>
    <td align="center" width="50%">
      <a href="#versión-2-anemómetro-en-una-sola-placa"><b>Ver versión 2</b></a> ·
      <a href="v2/paper/Anemometro_v2.pdf">Paper</a> ·
      <a href="v2/PCB/README.md">PCB</a> ·
      <a href="v2/3D/README.md">Diseño 3D</a>
    </td>
  </tr>
</table>

</div>

## Principio de funcionamiento

Las dos versiones siguen la misma idea:

1. El viento hace girar las copas y un sensor entrega pulsos. Su frecuencia es
   proporcional a la velocidad.
2. El circuito convierte esa frecuencia en un número, en m/s, y lo muestra en displays
   de 7 segmentos.
3. La veleta se orienta con el viento. Los sensores que tiene alrededor forman un
   código distinto para cada uno de los ocho rumbos.
4. Ese código enciende las letras del rumbo (N, NE, E…) en displays de 16 segmentos.

Lo que cambia es cómo se mide la frecuencia, cómo se obtienen las letras y cómo está
construido el equipo.

## Diferencias entre versiones

| | Versión 1 | Versión 2 |
| --- | --- | --- |
| Medida de la velocidad | Conversor de frecuencia a tensión LM2907, ADC0801 y 2 EPROM | Contador de pulsos con ventana de tiempo |
| Sensor de las copas | Óptico, con potenciómetro | Hall, sin ajuste |
| Lectura | 4 dígitos, con pasos reales de 0,08 m/s | 3 dígitos, con pasos de 0,1 m/s |
| Rango simulado | 1 a 20 m/s | 0 a 40 m/s |
| Lectura con el mismo rotor, simulada | Unas 0,75 veces la esperada | Error de 0,1 m/s como máximo |
| Al bajar el viento de 15 a 5 m/s, simulado | 7,6 min | 1,4 s |
| Dirección | 8 sensores ópticos y 4 EPROM | 4 sensores Hall y 3 integrados lógicos |
| Entre dos rumbos | La letra puede apagarse | Siempre hay una letra |
| Memorias que programar | 6 | Ninguna |
| Ajustes | Uno por sensor | Uno solo, con pines para calibrarlo |
| Alimentación | 12 V y 5 V | Batería de 9 V, unas 8 h |
| Montaje del circuito | Protoboard | PCB de 86 × 66 mm |
| Mecánica | Maqueta con las copas y la veleta separadas | Copas y veleta en un solo eje, sobre la caja; 208 mm de alto |
| Simulación | Proteus y ngspice | ngspice |
| Estado | Montada; funcionó la dirección, pero no la velocidad | Diseñada y simulada; falta armarla y probarla en físico |
| Documentación | [Paper](v1/paper/Anemometro_v1.pdf) y [archivos de diseño](v1/README.md) | [Paper](v2/paper/Anemometro_v2.pdf), [PCB](v2/PCB/README.md), [3D](v2/3D/README.md) y [validación](v2/validacion/README.md) |

<p align="center">
  <img src="docs/images/lectura_v1_v2.png" alt="Lectura simulada de las versiones 1 y 2 frente a la velocidad de las copas" width="520"><br>
  <sub>Lectura simulada de las dos versiones con el rotor de la primera. La curva de la versión 1 supone que su conversor funciona y que sus memorias están alineadas.</sub>
</p>

## Versión 1: prototipo en protoboard

Es el diseño original, hecho para el curso EL-3217 Taller de Diseño Analógico, y el
que describe su [paper](v1/paper/Anemometro_v1.pdf). La velocidad y la dirección son
circuitos independientes, cada uno en su propio archivo de Proteus.

### Arquitectura

<p align="center">
  <img src="docs/images/v1_bloques.png" alt="Diagrama de bloques de la versión 1" width="520"><br>
  <sub>Camino de velocidad (arriba) y de dirección (abajo).</sub>
</p>

### Circuito

El LM2907 convierte la frecuencia de las copas en una tensión y el ADC0801 la pasa a un
código de 8 bits. Ese código es la dirección de dos EPROM 27C256, que guardan los
dígitos ya calculados. En la dirección no hay conversión: los ocho sensores de la
veleta leen directamente otras cuatro EPROM con los segmentos de cada letra.

<p align="center">
  <img src="docs/images/v1_velocidad.png" alt="Cadena de velocidad de la versión 1" width="820"><br>
  <sub>Cadena de velocidad con los valores del archivo de diseño; en naranja, el condensador que impide que la lectura baje.</sub>
</p>

### Montaje

Se montó en noviembre de 2023. **La dirección funcionó; la velocidad, no:** no se logró
poner en marcha el LM2907. La causa probable es que la versión de 8 pines necesita una
señal que cruce por cero y la del diseño va de 0 a 5 V. El paper explica este y los
demás errores encontrados, con una corrección para cada uno.

<p align="center">
  <img src="docs/images/v1_protoboard.jpg" alt="Montaje en protoboard con sus partes numeradas" width="620"><br>
  <sub>1: componentes del conversor; 2: ADC; 3: EPROM de velocidad; 4: integrado junto a los displays; 5: displays de velocidad; 6: EPROM de dirección; 7: displays de 16 segmentos; 8: integrados de entrada de los sensores; 9: espacios cableados sin integrado.</sub>
</p>

<table>
  <tr>
    <td align="center" width="50%">
      <img src="v1/paper/figuras/veleta.jpg" alt="Veleta de la versión 1 con sus ocho sensores ópticos" width="390"><br>
      <sub>Veleta con ocho sensores ópticos</sub>
    </td>
    <td align="center" width="50%">
      <img src="v1/paper/figuras/copas.jpg" alt="Copas de la versión 1 sobre su placa de montaje" width="390"><br>
      <sub>Copas, disco y placa de montaje</sub>
    </td>
  </tr>
</table>

### Archivos de diseño

| Archivo | Programa | Contenido |
| --- | --- | --- |
| [`Anemómetro_V4.pdsprj`](v1/Dise%C3%B1os%20finales/Velocidad/Anem%C3%B3metro_V4.pdsprj) | Proteus | Velocidad |
| [`Direcciones.pdsprj`](v1/Dise%C3%B1os%20finales/Direcci%C3%B3n/Direcciones.pdsprj) | Proteus | Dirección |
| [`Anemometro/`](v1/Dise%C3%B1os%20finales/3D/Anemometro) | SolidWorks y STL | Veleta y base de la maqueta |

Los `.BIN` de las EPROM deben quedarse junto a su `.pdsprj`, porque Proteus los busca
por nombre. Las copas son un modelo de terceros sin licencia para redistribuirlo, así
que no están en el repositorio.

## Versión 2: anemómetro en una sola placa

Es un rediseño completo que corrige los problemas de la versión 1 y reúne todo el
circuito en una placa. Lo describe su propio [paper](v2/paper/Anemometro_v2.pdf). Los
detalles de cada parte están en las carpetas [`PCB`](v2/PCB/README.md),
[`3D`](v2/3D/README.md) y [`validacion`](v2/validacion/README.md).

### Arquitectura

<p align="center">
  <img src="docs/images/v2_bloques.png" alt="Diagrama de bloques de la versión 2" width="520"><br>
  <sub>Camino de velocidad (arriba) y de dirección (abajo). El barrido del contador enciende por turnos los dígitos y las letras.</sub>
</p>

### Circuito y PCB

**Velocidad.** Las copas dan cuatro pulsos por vuelta. Un XD4553 los cuenta durante una
ventana de tiempo que fija un TLC555. La ventana se ajusta con RV1 para que cada pulso
valga 0,1 m/s, así que la cuenta ya es la lectura.

<p align="center">
  <img src="docs/images/v2_velocidad.png" alt="Circuito de velocidad de la versión 2 con sus formas de onda" width="820"><br>
  <sub>Medida de la velocidad y sus formas de onda.</sub>
</p>

**Dirección.** La mitad de los imanes de la veleta muestra el polo norte y la otra
mitad, el polo sur. Cuatro sensores Hall leen un código en el que solo cambia un bit
entre rumbos vecinos, y tres integrados lógicos lo convierten en letras.

<table>
  <tr>
    <td align="center" width="40%">
      <img src="docs/images/v2_ruedas.png" alt="Ruedas de imanes de las copas y de la veleta con la posición de los sensores" width="330"><br>
      <sub>Ruedas de imanes y posición de los sensores</sub>
    </td>
    <td align="center" width="60%">
      <img src="docs/images/v2_direccion.png" alt="Decodificador de la dirección con el display de 16 segmentos" width="480"><br>
      <sub>Decodificador de la dirección</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="v2/PCB/docs/render_3d.png" alt="Vista 3D de la PCB rev. 2.2 con sus componentes" width="620"><br>
  <sub>PCB rev. 2.2 en KiCad.</sub>
</p>

La placa actual es la **revisión 2.2**: dos capas, 54 componentes en la cara superior y
sin errores en las revisiones de KiCad (ERC y DRC). Los cinco sensores van en el cabezal
y se conectan con cables dupont.

- [Documentación de la PCB](v2/PCB/README.md)
- [Esquemático en PDF](v2/PCB/docs/esquematico.pdf)
- [Gerbers para fabricar](v2/PCB/fabricacion/README.md)
- [Lista de compra](v2/PCB/BOM/BOM_LCSC.csv)

### Diseño 3D

Las copas y la veleta giran sobre el [mismo eje](v2/3D/README.md), con tres rodamientos
608ZZ iguales, los de patineta. Los sensores quedan en piezas fijas y ningún cable
atraviesa una pieza que gira. La carpeta incluye el archivo nativo de Fusion, el STEP,
los STL y las instrucciones de impresión y armado.

<p align="center">
  <img src="v2/3D/docs/corte.png" alt="Corte del cabezal con sus partes rotuladas" width="820"><br>
  <sub>Corte del cabezal.</sub>
</p>

<p align="center">
  <img src="v2/3D/docs/explosion.png" alt="Despiece del anemómetro visto por delante y por detrás" width="560"><br>
  <sub>Despiece, por delante y por detrás.</sub>
</p>

Las piezas no se han impreso. El encaje con la placa y el giro de las copas y la veleta
se comprobaron en el modelo.

### Validación en ngspice

El circuito cumple en [ngspice](v2/validacion/README.md) las 4082 comprobaciones; 131 de
ellas confirman que lo simulado coincide con el esquemático de KiCad.

| Ensayo | Resultado |
| --- | --- |
| Velocidad, de 0 a 40 m/s | Error de 0,1 m/s como máximo |
| Dirección, giro completo en los dos sentidos | Letra correcta; cambia a 9,5° o menos del punto ideal |
| Respuesta a un cambio de 5 a 15 m/s | 1,7 s con la ventana de 0,87 s |
| Consumo | 47 a 71 mA según la lectura; 105 mA en el peor caso |
| Batería mínima | 5 V regulados hasta que baja a 5,5 V |

Quedan por comprobar en físico el factor K de las copas (cuánto más rápido va el viento
que ellas), la velocidad a la que arrancan, el campo real de los imanes y el brillo de
los displays a pleno sol.

### Construirlo

1. Pida la placa con los [gerbers](v2/PCB/fabricacion/README.md) y las piezas con la
   [lista de compra](v2/PCB/README.md#lista-de-compra).
2. Imprima los [STL](v2/3D/README.md#impresión) y consiga los
   [rodamientos, tornillos e imanes](v2/3D/README.md#lista-de-compra).
3. Suelde la placa y siga la [guía de armado](v2/3D/README.md#armado).
4. Ajuste RV1 según la [calibración](v2/PCB/README.md#calibración): primero en la mesa,
   con una frecuencia conocida, y después contra un anemómetro de referencia.

### Paper

[`Anemometro_v2.pdf`](v2/paper/Anemometro_v2.pdf) documenta solo la versión 2: circuito,
PCB, cabezal y caja, método de validación, resultados en ngspice y comparación con la
versión 1.

## Estructura del repositorio

| Ruta | Versión | Contenido |
| --- | --- | --- |
| [`v1/Diseños finales/`](v1/README.md#diseños-finales) | 1 | Diseños definitivos de Proteus, contenido de las EPROM y piezas de la maqueta |
| [`v1/Archivo/`](v1/README.md#resto-de-carpetas) | 1 | Versiones anteriores, pruebas y respaldos |
| [`v1/Documentación/`](v1/README.md#resto-de-carpetas) | 1 | Datos con los que se definieron las EPROM |
| [`v1/Images/`](v1/Images) | 1 | Fotos originales del montaje |
| [`v1/paper/`](v1/paper/Anemometro_v1.pdf) | 1 | Paper, con su fuente en LaTeX y los datos de simulación |
| [`v2/PCB/`](v2/PCB/README.md) | 2 | Proyecto de KiCad, lista de materiales y archivos de fabricación |
| [`v2/3D/`](v2/3D/README.md) | 2 | Diseño mecánico y piezas para imprimir |
| [`v2/validacion/`](v2/validacion/README.md) | 2 | Simulaciones en ngspice |
| [`v2/paper/`](v2/paper/Anemometro_v2.pdf) | 2 | Paper, con su fuente en LaTeX y los datos de las figuras |
| `docs/images/` | 1 y 2 | Imágenes de este README |

## Autores

- Maickol A. Fernández Obando — Escuela de Ingeniería Electrónica, Tecnológico de Costa Rica.
- Yerbis Vargas Morales — Escuela de Ingeniería Electrónica, Tecnológico de Costa Rica.

## Licencia

Este trabajo se distribuye bajo la licencia Creative Commons Attribution 4.0 (CC BY 4.0).
Los términos están en [LICENSE](LICENSE).
