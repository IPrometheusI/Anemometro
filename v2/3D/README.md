# Diseño 3D del anemómetro · v2

Caja para la [placa rev 2.2](../PCB/README.md) y cabezal con copas y veleta en un solo eje. El
conjunto mide **208 mm de alto**; la caja, 92 × 108 × 32 mm. Son 14 piezas impresas,
sin soportes, y los tres rodamientos son iguales: 608ZZ, los de patineta.

![Vistas del anemómetro](docs/vistas.png)

**Aún no se ha impreso.** El encaje se comprobó en Fusion con el modelo STEP de la placa; ver
[Comprobaciones](#comprobaciones) y [Pendiente de comprobar en físico](#pendiente-de-comprobar-en-físico).

| Archivo | Uso |
| --- | --- |
| [`anemometro_v2.f3d`](anemometro_v2.f3d) | Diseño editable de Fusion, con parámetros y giros. |
| [`anemometro_v2.step`](anemometro_v2.step) | Conjunto para otros programas CAD. |
| [`stl/`](stl) | Las piezas, ya orientadas para imprimir. `casquillo` se imprime dos veces. |
| [`anterior/`](anterior) | Versión con rodamientos 683ZZ y 6801ZZ, por si hace falta volver. |

## Cómo funciona

![Corte del cabezal](docs/corte.png)

- **Copas.** Giran con una varilla de 3 mm que baja por el cuello hasta su rueda de imanes. La sostienen
  dos 608ZZ, uno arriba y otro en el fondo de la jaula; dos casquillos llevan su agujero de 8 mm a 3 mm.
- **Veleta.** Gira por fuera del mismo cuello, sobre el tercer 608ZZ, con sus imanes debajo.
- **Sensores.** Los cinco van dentro del cabezal y ningún cable atraviesa una pieza que gira. La
  jaula separa los cables de la rueda.
- **Caja.** La batería va encima de la placa y se cambia por detrás. El interruptor, RV1 y los pines
  T, GND y F se alcanzan desde el frente.

## Lista de compra

Además de la placa, los sensores y los imanes:

| Cantidad | Pieza | Dónde va |
| ---: | --- | --- |
| 3 | Rodamiento 608ZZ (8 × 22 × 7 mm) | Dos en las copas y uno en la veleta |
| 1 | Varilla lisa de acero de 3 mm, cortada a 72 mm | Eje de las copas |
| 16 | Imanes de 6 × 2 mm del kit | 8 en la veleta y 8 en la rueda de las copas |
| 5 | Tornillo de botón M3 × 12 (ISO 7380) | Cuatro cierran la caja y sujetan la placa; uno balancea la veleta, en la nariz |
| 3 | Tornillo de botón M3 × 16 (ISO 7380) | Techo, jaula y mástil |
| 1 | Tornillo de botón M3 × 8 (ISO 7380) | Tapa de la batería |
| 1 | Tornillo Allen M2.5 × 8 (ISO 4762) | Fija las copas a la varilla |
| 2 | Tornillo Allen M2.5 × 4 (ISO 4762) | Rueda de las copas y portarrodamiento |
| 1 | Inserto térmico ruthex M3 × 5,7 | Rosca de la tapa de la batería |
| | Alcohol isopropílico y aceite fino, de máquina de coser | Lavar y lubricar los rodamientos |
| 5 | Cable dupont hembra-hembra de 3 hilos y 20 cm | Sensores |
| 1 | Cable de broche de 9 V a enchufe de 5,5 × 2,1 mm | Batería; mejor con enchufe acodado |
| 1 | Tuerca de 1/4"-20 (opcional) | Trípode de cámara, bajo la caja |

La tornillería sale del catálogo de fijaciones de Astra3D y está modelada en el ensamble. Todos los
tornillos se aprietan con una llave Allen de 2 mm. Roscan directo en el plástico, así que apriételos con
suavidad; solo la tapa de la batería lleva inserto, porque se abre a menudo.

Con un enchufe recto hay 30 mm entre el jack y el techo de la caja, contando la curva del cable.

## Impresión

PETG o ASA si va a estar al sol; PLA para usarlo en interiores. Capa de 0,2 mm, boquilla de 0,4 mm y
sin soportes. En total son unos 160 g si se imprime todo macizo.

| Pieza | Volumen | Indicaciones |
| --- | ---: | --- |
| `caja_frente` | 47,2 cm³ | El frente va en la cama. La barra entre los displays es un puente de 21 mm. |
| `caja_trasera` | 25,0 cm³ | |
| `mastil` | 14,1 cm³ | |
| `copas` | 8,2 cm³ | Con borde de adherencia (*brim*): las copas apoyan poco. |
| `techo_sensores` | 6,2 cm³ | Relleno de 100 %: el cuello mide 8 mm y sostiene los dos rotores. |
| `jaula` | 5,8 cm³ | Con borde de adherencia. |
| `veleta` | 5,2 cm³ | Relleno de 100 %, para que quede balanceada. |
| `tapa_bateria` | 3,6 cm³ | |
| `portarrodamiento` | 2,5 cm³ | Con borde de adherencia. |
| `rueda_copas` | 2,4 cm³ | |
| `cola` | 1,3 cm³ | Relleno de 100 %. |
| `boton` | 1,0 cm³ | |
| `casquillo` | 0,4 cm³ | **Imprima dos**, con relleno de 100 %. |

Imprima primero `techo_sensores`, `veleta`, `casquillo` y `rueda_copas`, y pruebe en ellas los
rodamientos y los imanes. Si aprietan o quedan flojos, cambie `j_rod` o `j_iman` en Fusion antes de seguir. Las letras
grabadas se pueden rellenar con marcador de pintura.

## Armado

![Vista explosionada](docs/explosion.png)

### Imanes y sensores

![Imanes y sensores](docs/imanes_y_sensores.png)

1. Identifique los polos con la placa, como se explica en [Mecánica](../PCB/README.md#mecánica).
2. Pegue los imanes al ras. El color de la figura es **el polo que queda a la vista**.
3. Ponga los sensores A, B, C y D en el techo, con la marca hacia el fondo del alojamiento. Vistos
   desde arriba y en sentido horario: A y B a los lados de la E; C y D a los lados de la S.
4. Ponga el sensor de velocidad en la jaula, con la marca hacia arriba y las patas por la ranura.
5. Abra un poco las patas, dóblelas hacia abajo, conecte los dupont y fije cada sensor con una gota de
   silicona caliente. Ninguna pata debe tocar a otra.

### Rodamientos

**Lávelos antes de armar.** La grasa de fábrica es demasiado espesa para unas copas tan pequeñas: con
ella no arrancarían hasta unos 3 a 5 m/s.

1. Déjelos en alcohol isopropílico, gírelos y repita con alcohol limpio hasta que salgan sueltos. Hágalo
   en un lugar ventilado y lejos del fuego.
2. Séquelos por completo y ponga **una sola gota** de aceite fino en cada uno. Al soplarlos deben girar
   libres varios segundos.

### Cabezal

1. Meta a presión un 608ZZ en la veleta, otro en el portarrodamiento y otro en la jaula, este último desde
   abajo. Empuje siempre por el aro exterior. Si alguno queda flojo, fíjelo con una gota de pegamento en
   ese aro, sin que entre al rodamiento.
2. Ponga un casquillo en el rodamiento del portarrodamiento y otro en el de la jaula, los dos con la
   pestaña hacia arriba. Pegue la cola en su ranura.
3. Ponga la veleta en el cuello, baje el portarrodamiento hasta que toque el aro interior y apriete su
   tornillo M2.5 × 4 con suavidad.
4. Fije la varilla en las copas con el M2.5 × 8, pásela por el cuello y ponga abajo la rueda de imanes. Deje
   unos 0,4 mm entre la rueda y el techo y apriete su M2.5 × 4, con la cabeza al lado contrario de la del
   tornillo de las copas.
5. Balancee la veleta: con el eje horizontal no debe caer hacia ningún lado. Corrija metiendo o
   sacando el M3 × 12 de la nariz.
6. Suba la jaula hasta el techo: la varilla entra en el casquillo de abajo y la ranura del sensor queda
   entre la N y la O. Compruebe que las copas giren libres.
7. Pase los cinco cables por el mástil y ponga los tres M3 × 16. El dupont del sensor de velocidad va
   acostado contra el cono. **La N debe quedar hacia la parte de atrás de la caja**; si no coincide, gire
   el mástil media vuelta.

### Caja

1. Meta el inserto en la caja trasera con el cautín, por el hueco de la tapa, hasta que quede a ras. Déjelo
   enfriar antes de atornillar.
2. Ponga el botón en su ranura, desde dentro, y la tuerca de trípode con una gota de pegamento.
3. Recorte a 3 mm las patas soldadas de la placa. Conecte los cables: velocidad en J2 y A, B, C y D en
   J3 a J6.
4. Meta la placa y el mástil a la vez, desde atrás. La palanca de SW1 entra en la horquilla del botón.
5. Conecte el enchufe de la batería, encaje los ganchos de la tapa trasera y ponga los cuatro M3 × 12.
6. Ponga la batería y su tapa, con el M3 × 8.

## Uso y calibración

Sostenga la caja vertical, con la parte de atrás hacia el norte: así la N del techo apunta al norte y
usted ve el display de frente. Con copas de 30 mm, el ajuste inicial es **14.1 con 100 Hz en F**; siga
[Calibración](../PCB/README.md#calibración).

La caja no es impermeable: tiene aberturas para los displays, el botón y la ventilación. No la levante
por las copas: el cuello es de plástico y mide 8 mm.

## Parámetros

Están en *Modificar → Cambiar parámetros*. Los más útiles:

| Parámetro | Valor | Notas |
| --- | ---: | --- |
| `r_copas` | 30 mm | Probado de 20 a 40 mm. La cola se aparta sola. Cambia la calibración. |
| `d_copa` | 25 mm | Probado de 20 a 28 mm. |
| `sep` | 3 mm | Del imán al sensor; entre 2 y 4 mm. |
| `j_rod`, `j_iman` | 0,1 y 0,15 mm | Ajuste de rodamientos e imanes, según la impresora. |
| `d_rosca`, `d_pris` | 2,7 y 2,2 mm | Agujeros para roscar M3 y M2.5, según la impresora. |
| `r_imanes` | 11 mm | No lo cambie: es el radio validado para los sensores. |

La caja depende de las medidas de la placa y no conviene cambiarla.

## Comprobaciones

| Comprobación | Resultado |
| --- | --- |
| Choques entre las piezas, la placa y lo comprado | ninguno |
| Giro de las copas y la veleta, 36 posiciones, con las cabezas de los tornillos | sin choques |
| Imanes de una rueda sobre los sensores de la otra (cálculo) | 1,4 mT como máximo; la señal es de 71 mT en las copas |
| Freno magnético de los tornillos y rodamientos de acero (cálculo) | menos de un 10 % del par del viento a 1 m/s en las copas y un 17 % en la veleta |
| Fricción de los dos 608ZZ de las copas (estimación) | con grasa, arranque a 3 a 5 m/s; lavados y con aceite, por debajo de 1 m/s |
| Balance de la veleta, maciza y con el M3 × 12 (cálculo) | 1 g·mm |
| Mallas STL | cerradas; voladizos planos de hasta 2 mm y puentes de hasta 21 mm (la barra entre los displays) |

## Pendiente de comprobar en físico

- La velocidad de arranque, que depende de lo limpios que queden los rodamientos. Con aceite en vez de
  grasa se ensucian antes: repita el lavado si las copas se ponen lentas.
- El factor K de estas copas, que son cónicas. Se corrige con RV1.
- El ajuste de los rodamientos, los imanes, los ganchos y las roscas en su impresora.
- El tamaño del enchufe de la batería, que varía según el cable.
