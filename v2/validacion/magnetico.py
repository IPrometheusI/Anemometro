#!/usr/bin/env python3
"""Campo de las ruedas de imanes sobre los sensores Hall (numpy).

Las dos ruedas son la misma pieza: ocho imanes de 6 x 2 mm sobre un radio de 11 mm.
  Copas:  polos alternados N-S-N-S...  -> cuatro pulsos por vuelta.
  Veleta: cuatro N hacia la punta y cuatro S hacia la cola -> media vuelta de cada signo.
Los sensores son del tipo SS41F (TO-92S), con la cara marcada hacia los imanes. Signo: + = polo sur.
Uso:  python3 magnetico.py     genera resultados/magnetico.csv y termina con error si algo no cumple
"""
import csv, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
BR = 1.17                       # remanencia de un N35 (el kit no indica el grado), T
D, H, RM = 6.0, 2.0, 11.0       # diámetro y alto del imán, y radio de la rueda, en mm
ZH = -0.5                       # el elemento Hall está 0,5 mm por debajo de la cara marcada
UMBRAL = 15.0                   # umbral máximo del SS41F a 25 grados, mT
SEP = (2.0, 3.0, 4.0)           # separación entre los imanes y la cara marcada, mm
COPAS, VELETA = [1, -1] * 4, [-1] * 4 + [1] * 4
SENSORES = {'A': 67.5, 'B': 112.5, 'C': 157.5, 'D': 202.5}   # grados desde el norte, en sentido horario


def _disco(R, n=9):
    P, A = [], []
    for k in range(n):
        r, m = (k + .5) * R / n, 6 * (k + 1); t = (np.arange(m) + .5) * 2 * np.pi / m
        P.append(np.c_[r * np.cos(t), r * np.sin(t)]); A.append(np.full(m, 2 * np.pi * r * R / n / m))
    return np.vstack(P), np.concatenate(A)

def campo(signos, ang_sensor, giro, sep, dx=0.0, dy=0.0, rs=RM):
    """Bz en mT en un sensor a ang_sensor grados cuando la rueda gira 'giro' grados (vector).
    sep: distancia de los imanes a la cara marcada del sensor; dx, dy: descentrado del eje, en mm."""
    P, A = _disco(D / 2); g = np.radians(np.atleast_1d(giro)); n = len(signos)
    x, y = rs * np.sin(np.radians(ang_sensor)), rs * np.cos(np.radians(ang_sensor)); B = np.zeros(len(g))
    for k, s in enumerate(signos):
        a = g + np.radians((k + .5) * 360 / n)
        cx, cy = RM * np.sin(a) + dx, RM * np.cos(a) + dy
        ux, uy = x - cx[:, None] - P[:, 0], y - cy[:, None] - P[:, 1]
        for z, q in ((sep - ZH, 1), (sep - ZH + H, -1)):
            B += s * q * BR / (4 * np.pi) * np.sum(A * z / (ux**2 + uy**2 + z * z) ** 1.5, 1)
    return B * 1e3

def veleta(sensor, rumbo, sep=3.0, dx=0.0, dy=0.0):
    """Campo en un sensor de dirección con la veleta apuntando a 'rumbo' (0 = N, 90 = E)."""
    return campo(VELETA, SENSORES[sensor], np.asarray(rumbo) - 90.0, sep, dx, dy)

def copas(giro, sep=3.0, dx=0.0, dy=0.0):
    return campo(COPAS, 0.0, giro, sep, dx, dy)


def main():
    filas, mal = [], 0; a = np.arange(0, 360, 1.0)
    for sep in SEP:
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-.7, .7)):
            c = copas(a, sep, dx, dy); err, piso = 0, 1e9
            for s, p in SENSORES.items():
                b = veleta(s, a, sep, dx, dy); d = (a - p + 180) % 360 - 180           # 0 = imán sobre el sensor
                ideal = np.where(np.abs(d) < 90, -1, 1); corte = np.abs(np.abs(d) - 90)
                malos = b * ideal < UMBRAL; err = max(err, corte[malos].max() if malos.any() else 0)
                piso = min(piso, np.abs(b[corte > 22]).min())
            ok = min(c.max(), -c.min()) > 2 * UMBRAL and err < 11.25 and piso > 1.3 * UMBRAL; mal += not ok
            filas.append([sep, dx, dy, c.max(), c.min(), piso, err, 'sí' if ok else 'NO'])
            print('separación {:.0f} mm, descentrado ({:+.1f}, {:+.1f}) mm: copas {:+.0f}/{:+.0f} mT, veleta >= {:.0f} mT, error de cambio <= {:.0f}°  {}'.format(*filas[-1]))
    os.makedirs(f'{AQUI}/resultados', exist_ok=True)
    with open(f'{AQUI}/resultados/magnetico.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow('separacion_mm,dx_mm,dy_mm,copas_max_mT,copas_min_mT,veleta_min_mT,error_cambio_grados,cumple'.split(','))
        w.writerows([[f'{v:.4g}' if isinstance(v, float) else v for v in x] for x in filas])
    sys.exit(bool(mal))

if __name__ == '__main__': main()
