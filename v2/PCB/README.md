# PCB del anemómetro con veleta · revisión 2.2

Proyecto KiCad 10 de la [versión 2 del anemómetro](../README.md): velocidad del viento en tres
dígitos (XX.X m/s) y dirección en letras, sin microcontrolador y con una batería de 9 V. La placa
mide **86 × 66 mm**, tiene 2 capas y todas las piezas van en la cara superior. Los sensores van
en el cabezal y se conectan con cables dupont.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/render_3d_top.png" alt="Cara superior de la PCB rev 2.2" width="420"><br>
      <sub>Cara superior: conectores de los sensores arriba a la derecha</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/render_3d_bottom.png" alt="Cara inferior de la PCB rev 2.2" width="420"><br>
      <sub>Cara inferior: ecuaciones, calibración, tabla de los sensores y polos de los imanes</sub>
    </td>
  </tr>
</table>

| Archivo | Uso |
| --- | --- |
| [Proyecto KiCad](anemometro.kicad_pro) | Esquemático y placa. |
| [Esquemático PDF](docs/esquematico.pdf) | Conexiones y notas de diseño. |
| [Gerbers para fabricar](fabricacion/anemometro_gerbers.zip) | Paquete listo para JLCPCB. |
| [BOM de la placa](BOM/BOM.csv) | Valores, referencias y huellas. |
| [BOM de compra LCSC](BOM/BOM_LCSC.csv) | Códigos LCSC, existencias y precios para un anemómetro. |
| [Modelo STEP](docs/anemometro.step) | Placa con sus piezas, para diseñar la carcasa. |
| [Validación en ngspice](../validacion/README.md) | Velocidad, dirección, displays y batería. |

## Funcionamiento

- **Velocidad.** El sensor de las copas da cuatro pulsos por vuelta. U3 (XD4553) los cuenta durante
  la ventana que marca U2 (TLC555). Al cerrarla, el display toma la cuenta y el contador vuelve a
  cero. RV1 ajusta la ventana para que cada pulso valga 0,1 m/s.
- **Dirección.** Cuatro sensores leen la rueda de la veleta. U5 (74HC139) convierte su código en
  N, S, E y O; U6 y U7 encienden los segmentos de cada letra. La primera letra del display es N o S
  y la segunda, E u O.
- **Alimentación.** D1 protege contra la polaridad invertida y U1 da 5 V hasta que la batería baja
  a unos 5,5 V.

## Conexiones

| Conector | Pines |
| --- | --- |
| J1 | 9 V, conector de barril de 5,5 × 2,1 mm con el **positivo al centro**. No conecte más de 9 V: U1 se calentaría demasiado. |
| J2 (VEL) | Sensor de las copas: 1 = +5 V, 2 = GND, 3 = salida. |
| J3 a J6 (A, B, C, D) | Sensores de la veleta, con el mismo orden de pines. |
| J7 (T, GND, F) | [Calibración](#calibración), junto a RV1. |
| SW1 | Encendido con la palanca hacia ON. |

La batería se conecta con un cable de broche de 9 V a conector de barril.

Los sensores son **Hall SS41F** o similares (US1881, por ejemplo), con forma de transistor. Los
pines de cada conector siguen el orden de sus patas, así que cada sensor lleva su propio cable
dupont de tres hilos, sin empalmes ni resistencias. Un A3144 también funciona en la simulación. Un
sensor analógico, como el 49E, no sirve. Compruebe el orden de patas si usa otro modelo.

## Mecánica

<img src="docs/ruedas_imanes.svg" alt="Polos de las ruedas, posición de los sensores y cableado" width="760">

| Elemento | Medida |
| --- | --- |
| Ruedas de las copas y de la veleta | Ø30 mm aprox., con 8 imanes a 11 mm del eje |
| Imanes | 6 × 2 mm; se usan 16 de los del kit |
| Del imán a la cara marcada del sensor | 2 a 4 mm |
| Sensores de la veleta | a 11 mm del eje, a 67,5°, 112,5°, 157,5° y 202,5° del norte |
| Sensor de las copas | a 11 mm del eje, en cualquier ángulo |
| Descentrado admitido | 1 mm |

El dibujo indica **el polo que mira al sensor**. Las dos ruedas solo se diferencian en el orden de
los polos. Si la veleta marca el rumbo contrario, gire su rueda 180°.

**Para reconocer los polos** use la propia placa: conecte un solo sensor en A y deje libres B, C y D.
Al acercar la cara sur de un imán a la marca del sensor, el display muestra «S»; con la cara norte,
«SE». La lectura se mantiene al retirar el imán.

### Placa

Las cotas parten de la esquina superior izquierda: X hacia la derecha, Y hacia abajo.

| Elemento | Posición o medida |
| --- | --- |
| Placa | 86 × 66 × 1,6 mm, esquinas de radio 3 mm |
| Agujeros M3 (Ø3,2 mm) | (4, 4), (82, 4), (4, 62) y (82, 62) |
| Conector J1 | centro en X = 12,5, al ras del borde superior; 9 mm de ancho y 11 mm de alto |
| Palanca de SW1 | centro en X = 25,5; sobresale 4 mm del borde superior |
| Displays | centros en (29,5, 52) y (66, 52); 8 y 7 mm de alto |
| Tornillo de ajuste de RV1 | arriba a la derecha, se gira desde la cara superior |
| Alto de las piezas | J1 11 mm; C3 10,5 mm; RV1 10 mm; con los dupont puestos, unos 17 mm |
| Batería de 9 V | 48,5 × 26,5 × 17,5 mm; cabe debajo de la placa |

## Calibración

RV1 es el único ajuste de la placa: fija cuánto tiempo **T** se cuentan los pulsos de las copas antes
de mostrar la lectura. En sentido horario, T aumenta y la lectura sube. Los tres pines junto a RV1
(J7) sirven para ajustarlo:

| Pin | Uso |
| --- | --- |
| T | Salida de la ventana: 5 V durante T y 0 V durante 0,7 ms. Para osciloscopio o analizador lógico. |
| GND | Tierra del instrumento. |
| F | Entrada de una frecuencia conocida, de 0 a 5 V. No hace falta quitar el sensor de las copas. |

El T necesario es **T = 5·π·r·K**, con r en metros. K es la velocidad del viento entre la de las
copas; suele estar cerca de 3, pero depende del diseño.

| Radio r, con K = 3 | T | Lectura con 100 Hz en F | Vueltas de RV1 (aprox.) | Lectura al girar a 1000 rpm |
| ---: | ---: | ---: | ---: | ---: |
| 20 mm | 0,94 s | 9.4 | 2 | 6,3 m/s |
| 25 mm | 1,18 s | 11.8 | 6 | 7,9 m/s |
| **30 mm** | **1,41 s** | **14.1** | **10** | **9,4 m/s** |
| 35 mm | 1,65 s | 16.5 | 15 | 11,0 m/s |
| 40 mm | 1,88 s | 18.8 | 19 | 12,6 m/s |

Las vueltas se cuentan desde el tope antihorario y varían de un trimmer a otro (28 ± 2 en total), así que
guíese por la lectura.

RV1 cubre r·K de 0,053 a 0,141 m, es decir, radios de 18 a 47 mm con K = 3. Con las tolerancias
de las piezas conviene quedarse entre 20 y 40 mm.

### 1. Ajuste en la mesa

1. Deje quietas las copas y aplique 100 Hz entre F y GND. Sirve un generador en onda cuadrada de 0 a
   5 V o un Arduino de 5 V con `tone(8, 100);` en `setup()`, el pin 8 a F y su GND a GND.
2. El display muestra **10·T**. Gire RV1 hasta leer el valor de la tabla; para copas de 30 mm, 14.1.
   Espere dos lecturas después de cada giro.
3. Para afinar, use 400 Hz: el display muestra 40·T, es decir, 56.5 para copas de 30 mm.

Con un osciloscopio se puede medir T directamente en el pin T. Sin instrumentos, gire el eje a una
velocidad conocida y use la última columna.

### 2. Corrección con viento real

El paso anterior supone K = 3. Para corregirlo:

1. Compare con un anemómetro de referencia en el mismo viento, a 5 m/s o más. También sirve un
   automóvil a velocidad constante en un día sin viento: 36 km/h son 10 m/s.
2. Calcule el nuevo valor: **lectura a 100 Hz × velocidad de referencia ÷ velocidad mostrada**. Por
   ejemplo, si la referencia da 10,0 m/s, el display 8,0 y estaba en 14.1, el nuevo valor es 17.6.
3. Repita el ajuste en la mesa con ese valor.

La dirección no necesita ajuste eléctrico: basta orientar hacia el norte la marca de la base.

## Fabricación (JLCPCB)

Suba [`fabricacion/anemometro_gerbers.zip`](fabricacion/anemometro_gerbers.zip) con 2 capas, FR-4,
1,6 mm y cobre de 1 oz. El DRC con las reglas de JLCPCB
([`anemometro.kicad_dru`](anemometro.kicad_dru)) y el ERC no dan errores ni avisos, no quedan
conexiones pendientes y la placa coincide con el esquemático.

| Parámetro | Diseño | Mínimo JLCPCB |
| --- | --- | --- |
| Tamaño y espesor | 86 × 66 mm, 1,6 mm | 3 × 3 mm |
| Pistas | 0,27 mm señal, 0,4 mm alimentación; 0,2 mm en algunas entradas a pads | 0,10 mm |
| Separación | 0,2 mm señal, 0,25 mm planos de GND | 0,10 mm |
| Cobre al borde | 0,5 mm | 0,2 mm |
| Vías (taladro / diámetro) | 0,35 / 0,7 mm | 0,15 / 0,25 mm |
| Anillo de los pads | 0,25 mm | 0,18 mm; recomendado 0,25 mm |
| Ranuras metalizadas | SW1 0,7 × 1,5 mm; J1 1 × 3 mm | 0,5 mm de ancho; largo ≥ 2 veces el ancho |
| Separación entre agujeros | 0,62 mm | 0,45 mm |
| Serigrafía | texto ≥ 1,0 mm, líneas ≥ 0,15 mm | 1,0 / 0,15 mm |

Los mínimos son los mismos de la placa del Mixer v2, tomados de la
[página de capacidades de JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities). Algunos trazos
finos del logo quedan por debajo de 0,15 mm y pueden salir más tenues.

## Armado

- Suelde primero las piezas SMD y deje para el final J1, C3, RV1 y los displays, que son los más altos.
- Limpie bien el flux alrededor de U2, C3, R1 y RV1. La ventana usa resistencias de megaohmios y los
  residuos pueden alterarla.
- Antes de poner los sensores, encienda la placa: debe marcar 00.0 y «SE».

## Lista de compra

La [lista de compra](BOM/BOM_LCSC.csv) tiene 31 códigos y 54 componentes para la placa, más los
cinco sensores, todos con existencias en LCSC (consulta del 22 de diciembre de 2026). La placa
cuesta **6,63 USD** en piezas y los sensores, 0,78 USD. Con los pedidos mínimos de cada código, la
compra queda en 20,34 USD sin envío. Para actualizarla, ejecute `python3 BOM/bom_lcsc.py --live`
desde esta carpeta.

Los códigos con menos existencias son el XD4553 (171), el SN74HC11 (625) y el display de letras
FJ3291BH (882).

No se incluyen la batería, el cable de broche a conector de barril, los cables dupont, los imanes
ni las piezas mecánicas.

## Pendiente de comprobar en físico

- El valor de K y la velocidad de arranque de las copas.
- El campo de los imanes del kit, cuyo grado no indica el vendedor, y la separación real con los
  sensores.
- El brillo de los displays a pleno sol: cada segmento recibe unos 1,5 mA de media.
- El calentamiento de U1: según su hoja de datos, unos 44 °C sobre el ambiente con una lectura
  típica.
- El ajuste de SW1, DS1 y DS2 en sus huellas, que son propias.
- El sentido de giro de RV1.
