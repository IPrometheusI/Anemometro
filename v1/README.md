# Anemómetro con veleta — v1

Proyecto 3 de EL-3217 Taller de Diseño Analógico. Esquemáticos y simulaciones en Proteus, y piezas 3D de la maqueta en SolidWorks.

## Estado

- **Dirección:** funcionó en el montaje.
- **Velocidad:** no funcionó. No se logró poner en marcha el LM2907 y se dañaron unas tres unidades. Causa probable de la falta de salida: el LM2907 de 8 pines necesita una señal que cruce por cero y la del diseño va de 0 a 5 V. Detalle y corrección en el artículo.

## Diseños finales

Corresponden a lo que se ve en las fotos de `Images/`.

| Parte | Esquemático | Último guardado | EPROM que carga |
|---|---|---|---|
| Velocidad | `Diseños finales/Velocidad/Anemómetro_V4.pdsprj` | 2023-11-03 | U4: `SPEED6Fixed.BIN` (enteros), U1: `SPEED_DECIMALS_1.BIN` (decimales) |
| Dirección | `Diseños finales/Dirección/Direcciones.pdsprj` (ánodo) | 2023-11-10 | U1–U4: `DIR.BIN`, `DIR2.BIN`, `DIR3.BIN`, `DIR4.BIN` |

Los `.BIN` deben quedarse en la misma carpeta que su `.pdsprj`: Proteus los busca solo por nombre.

### Maqueta 3D

Cada pieza tiene su archivo de SolidWorks (`.SLDPRT`) y su `.STL` para imprimir, en mm.

| Carpeta | Contenido |
|---|---|
| `Diseños finales/3D/Anemometro/` | `Direccion` (veleta, agujero de 26 mm) y `base` (placa de 150 × 150 mm con eje de 25 mm; en la maqueta tiene las esquinas recortadas) |
| `Diseños finales/3D/Anemo_NET/` | Anemómetro de copas, uniones del rodamiento, placa de montaje y un ensamble (`.SLDASM`). Modelo de terceros sin licencia: no está en el repositorio |

`Anemo_NET/` se conserva solo en la copia local de los autores, porque sin licencia no se puede redistribuir. Su ensamble busca las piezas por nombre: no separarlas ni renombrarlas.

## Artículo

`paper/Anemometro_v1.pdf` describe el diseño, el montaje y los errores encontrados, con sus correcciones. Mismo formato que el del Mixer v2.

- `paper/compilar.sh`: genera el PDF a partir de `Anemometro_v1.tex` (requiere `pdflatex`).
- `paper/datos/generar.py`: lee los diseños finales, comprueba conexiones y EPROM, simula en ngspice y escribe los `.dat` y `resumen.json`. Usa también `Archivo/Binarios anteriores/SPEED6.BIN`. El radio de las copas lo mide en el STL de `Anemo_NET/`; si no está, toma el valor guardado en `resumen.json`.
- `paper/figuras/`: recortes de las fotos de `Images/`.

## Resto de carpetas

- `Images/`: fotos originales de la implementación (13 de noviembre de 2023).
- `Documentación/`: `Dataset.xlsx` (relación frecuencia–voltaje–velocidad con la que se definió el contenido de las EPROM). El enunciado del proyecto es material del curso y no está en el repositorio.
- `Archivo/Versiones anteriores/`: conversor F/V, ADC y Anemómetro V1 a V3.
- `Archivo/Velocidad V1 (PROGRA.HEX)/`: versión paralela del circuito de velocidad.
- `Archivo/Dirección (cátodo)/`: versión previa de dirección, con los datos de las EPROM invertidos respecto a la final.
- `Archivo/Binarios anteriores/`: contenidos de EPROM que los diseños finales no usan.
- `Archivo/3D (ensamble con Arduino)/`: ensamble de las piezas de `Anemo_NET/` con un Arduino UNO, que no se usó en el montaje. Tampoco está en el repositorio.
- `Archivo/Respaldos Proteus/`: respaldos y autoguardados automáticos.

## Notas

- Errores detectados en los diseños finales, sin corregir en los archivos: la entrada del LM2907 no cruza por cero, `R2` = 52 kΩ corresponde a 15 V y no a 12 V, `SPEED6Fixed.BIN` no está alineado con `SPEED_DECIMALS_1.BIN` en 19 códigos y `C4` = 10 mF retiene la lectura. La lista completa y las correcciones están en la Tabla IV del artículo.
- El autoguardado de `Anemómetro_V4` es del 2023-11-14, posterior al último guardado, y tiene 3 cables menos. Se tomó como final el archivo guardado.
- En el esquemático final de dirección, U5 (27C512) no tiene archivo asignado.
- `Anemómetro_V2` y `Anemómetro_V3` son el mismo archivo y piden `SPEED5_HEXADD.BIN`, que no está en el proyecto.
- Para simular un respaldo hay que copiar a su lado el `.BIN` o `.HEX` que pida.
- Para abrir `Mounting plate Assembly.SLDASM` hay que copiarlo junto a las piezas de `Anemo_NET/`. También usa `arduino_uno_top.SLDPRT` y `arduino_uno_bottom.SLDPRT`, que no están en el proyecto.
