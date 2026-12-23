# Validación SPICE · anemómetro v2 (revisión 2.2)

Ensayos en ngspice 47 del circuito completo del
[esquemático de la revisión 2.2](../PCB/anemometro.kicad_sch): imanes y sensores, ventana de
medida, contador, displays, letras de dirección y alimentación con batería de 9 V.

**Resultado.** Cumplen **4082 de 4082** comprobaciones. De ellas, 131 confirman que el
circuito simulado y el esquemático de KiCad tienen las mismas piezas, valores y conexiones. Todo es
simulación; falta comprobarlo con la placa armada.

## Resultados

| Ensayo | Resultado |
| --- | --- |
| Velocidad, 0 a 40 m/s con tres rotores (36 casos) | error de 0,1 m/s como máximo |
| Calibración con 100 y 400 Hz en el pin F (16 casos) | la lectura da 10·T y 40·T, con un error de un dígito como máximo |
| Ventana de medida | 0,833 a 2,220 s según RV1, igual a la fórmula |
| Pulso de reinicio del contador | 2,8 a 3,5 µs de ancho; el XD4553 pide 1,2 µs |
| Respuesta a un cambio de viento de 5 a 15 m/s | 1,7 s con la ventana de 0,87 s |
| Primera lectura al encender | con la ventana de 0,87 s, válida a los 2,2 s; la anterior sale alta |
| Números y letras (12 lecturas y los ocho rumbos) | todos correctos, sin segmentos fantasma |
| Corriente media por segmento | 1,4 a 1,6 mA en la velocidad; 1,4 a 1,5 mA en las letras |
| Dirección, giro de 360° en los dos sentidos (3610 ángulos) | letra correcta; cambia a 9,5° o menos del punto ideal |
| Imanes de 6 × 2 mm a 2, 3 y 4 mm, con el eje descentrado hasta 1 mm | campo ≥ 21 mT; un SS41F necesita 15 mT como máximo |
| Sensor sin memoria (A3144) en la veleta | los ocho rumbos correctos |
| Consumo con 9 V | 47 a 71 mA según la lectura, con sensores de 4,8 mA; 105 mA en el peor caso |
| Batería mínima | 5 V regulados hasta 5,5 V; con 5 V aún lee bien y brilla un 23 % menos |
| Polaridad invertida | 1 µA |
| Calor en el regulador | 0,29 W con una lectura típica; 0,44 W en el peor caso |

Con 71 mA, una alcalina de 9 V de unos 550 mAh da cerca de 8 horas. Los cinco sensores gastan unos
24 mA; con unos de 1,6 mA (CH441TB, LCSC C2879973) el consumo baja a 55 mA y da unas 10 horas.

## Comparación con la v1

El escalón de 5 a 15 y de vuelta a 5 m/s es el mismo que se usó para la v1, con su mismo rotor
(r = 55 mm). La v2 llega a la lectura correcta en dos ventanas de medida: la primera contiene
parte del viento anterior y la segunda ya es completa.

## Alcance de los modelos

- Los modelos de [`modelos.lib`](modelos.lib) son funcionales y se ajustaron con las hojas de datos.
  Reproducen umbrales, tiempos, consumo y corrientes de salida. No incluyen la temperatura ni los
  cables de los sensores.
- El campo de los imanes se calcula en [`magnetico.py`](magnetico.py) con imanes N35 de 6 × 2 mm.
  No se ha medido.
- **Las copas no están modeladas.** Su factor K (viento entre velocidad de la copa) depende de la
  forma y del tamaño, así que el ajuste final se hace con RV1 contra un anemómetro de referencia.
- Para medir los segmentos se acelera la cuenta con C3 = 10 nF y C11 = 10 pF; el resto queda igual.
- La polaridad invertida se calcula por mitades de la placa, que comparten el diodo y el regulador.

## Reproducir

```sh
python3 validar.py             # todos los ensayos; termina con error si algo no cumple
python3 validar.py velocidad   # solo los indicados
python3 magnetico.py           # campo de las ruedas de imanes
```

Requiere ngspice, numpy y KiCad 10. Ensayos: `imanes`, `ventana`, `velocidad`, `calibracion`, `display`,
`direccion`, `alimentacion`, `sistema` y `kicad`. Pueden correrse varios grupos en paralelo;
`HILOS=2` limita las simulaciones simultáneas de cada uno.

| Archivo | Contenido |
| --- | --- |
| [`alimentacion.inc`](alimentacion.inc) | Interruptor, diodo y regulador de 5 V |
| [`velocidad.inc`](velocidad.inc) | Ventana de medida, sensor de las copas, contador y display |
| [`direccion.inc`](direccion.inc) | Sensores de la veleta, decodificador y display de letras |
| [`resultados/`](resultados) | Datos en CSV y [`resumen.json`](resultados/resumen.json) |
