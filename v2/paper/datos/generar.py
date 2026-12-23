#!/usr/bin/env python3
"""Prepara los datos del artículo a partir de ../../validacion y calcula las cifras que cita el texto.

Lee los CSV de validacion/resultados, los datos del artículo de la v1 y el cálculo del campo de los
imanes, y simula el pulso de reinicio del contador. No modifica esas carpetas.
Uso: python3 generar.py   (requiere numpy y ngspice; tarda unos 3 s)
"""
import csv, json, math, os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); VAL = os.path.join(AQUI, '..', '..', 'validacion'); V1 = os.path.join(AQUI, '..', '..', '..', 'v1', 'paper', 'datos')
sys.path.insert(0, VAL); sys.dont_write_bytecode = True
import magnetico as mg, validar
R = {}

def lee(n): return list(csv.DictReader(open(f'{VAL}/resultados/{n}.csv')))
def guarda(n, cab, filas):
    with open(f'{AQUI}/{n}.dat', 'w') as f:
        f.write(' '.join(cab) + '\n'); f.writelines(' '.join(f'{v:.6g}' for v in x) + '\n' for x in filas)
def v1(n):
    l = [x.split() for x in open(f'{V1}/{n}.dat')]; return [dict(zip(l[0], map(float, x))) for x in l[1:]]
res = json.load(open(f'{VAL}/resultados/resumen.json'))
R['comprobaciones'] = {k: v['cumplen'][1] for k, v in res.items()} | {'total': sum(v['cumplen'][1] for v in res.values()), 'cumplen': sum(v['cumplen'][0] for v in res.values())}

# ---------------- imanes: campo a 3 mm e influencia de una rueda en los sensores de la otra ----------------
a = np.arange(0, 361, 2.0); c = mg.copas(a); s = {k: mg.veleta(k, a) for k in 'ABCD'}
guarda('campo', ['giro', 'copas', *'ABCD'], zip(a, c, *(s[k] for k in 'ABCD')))
# caras de los imanes: copas a 14,2 mm de los sensores de la veleta; veleta a 23,2 mm del de las copas (modelo 3D)
R['imanes'] = dict(copas_3mm_mT=float(c.max()), veleta_3mm_mT=float(s['A'].max()), copas_min_mT=res['imanes']['copas_min_mT'], veleta_min_mT=res['imanes']['veleta_min_mT'],
                   cruce_copas_en_veleta_mT=float(max(abs(mg.campo(mg.COPAS, p, a, 14.2)).max() for p in mg.SENSORES.values())),
                   cruce_veleta_en_copas_mT=float(abs(mg.campo(mg.VELETA, 0, a, 23.2)).max()))

# ---------------- velocidad: ventana, calibración y lectura con el mismo rotor de la v1 ----------------
R1, R2, RV1, C3, P = 1.2e6, 1e3, 2e6, 1e-6, 4
T = lambda x: math.log(2) * (R1 + RV1 * x + 2 * R2) * C3; TV = lambda r, K: 2 * math.pi * r * K / (0.1 * P)
R['ventana'] = dict(T_min=T(0), T_max=T(1), rK_min=T(0) * .1 * P / 2 / math.pi, rK_max=T(1) * .1 * P / 2 / math.pi, T_30mm=TV(.03, 3), K_min_30mm=T(0) * .1 * P / 2 / math.pi / .03, K_max_30mm=T(1) * .1 * P / 2 / math.pi / .03,
                    primera=math.log(3) / math.log(2), retencion_ms=math.log(2) * R2 * C3 * 1e3, error_T=max(abs(float(f['T_s']) / float(f['T_teoria_s']) - 1) for f in lee('ventana')),
                    espera_max_30mm_s=2 * TV(.03, 3), valida_30mm_s=(math.log(3) / math.log(2) + 1) * TV(.03, 3), error_tolerancias=[(.99 * .95 - 1), (1.01 * 1.05 - 1)])
R['calibracion'] = [dict(r=r, T=TV(r / 1e3, 3), lectura_100Hz=10 * TV(r / 1e3, 3), v_1000rpm=1000 / 60 * P * TV(r / 1e3, 3) / 10) for r in (20, 25, 30, 35, 40)]
f = [x for x in lee('velocidad') if x['rotor'].startswith('v1')]
guarda('lectura_v2', ['v', 'lec'], [(float(x['viento_m_s']), float(x['lectura_m_s'])) for x in f if float(x['viento_m_s']) <= 20])
guarda('lectura_v1', ['v', 'lec'], [(x['v'], x['rotor']) for x in v1('lectura')])
q1 = [x['rotor'] / x['v'] for x in v1('lectura')]
e = [abs(float(x['error_m_s'])) for x in lee('velocidad')]
R['velocidad'] = dict(casos=len(e), exactos=sum(x < .05 for x in e), un_paso=sum(x > .05 for x in e), error_max=max(e), pulsos_max_Hz=res['velocidad']['pulsos_max_Hz'], v1_lectura_entre_velocidad=[min(q1), max(q1)])

# ---------------- pulso de reinicio: final de la ventana y su flanco de subida, con RV1 al mínimo ----------------
d = validar.ng('Vq b_vel 0 -10\n', ['v(ventana)', 'v(mr)', 'v(vdd)'], 1.6 * T(0) + .02, '400u', {'giro': 0, 'ibar': 0}, ('alimentacion', 'velocidad'))
t = (d['t'] - validar.flancos(d, 'v(ventana)')[-1]) * 1e6; x = np.concatenate([np.arange(-1, 1.5, .02), np.arange(1.5, 10.01, .1)]); y = [np.interp(x, t, d[k]) for k in ('v(ventana)', 'v(mr)')]
guarda('pulso', ['t', 'ventana', 'mr'], zip(x, *y)); w = (t > -1) & (t < 20); u = t[w][d['v(mr)'][w] > .5 * d['v(vdd)'][-1]]
R['pulso'] = dict(ancho_us=float(u[-1] - u[0]), pico_V=float(d['v(mr)'][w].max()), VDD=float(d['v(vdd)'][-1]))

# ---------------- dirección: letra mostrada al girar, en el caso con más histéresis ----------------
RUM = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO']; D = lee('direccion'); fil = {}; his = {}
for sep, dx, bop in (('3', '0', '4.5'), ('4', '0.7', '15')):
    q = {}
    for x in D:
        if (x['separacion_mm'], x['dx_mm'], x['bop_mT']) == (sep, dx, bop): q.setdefault(x['sentido'], {})[int(x['rumbo_grados'])] = RUM.index(x['muestra'])
    o = lambda t, g: q[t][g] + 8 * (g > 180 and q[t][g] == 0); fil[sep] = [(g, o('horario', g), o('antihorario', g)) for g in range(360)]
    cam = lambda i: [next(g for g, *z in fil[sep] if z[i] >= k) for k in range(1, 9)]; h = [b - a for a, b in zip(cam(1), cam(0))]; his[f'{sep} mm, {bop} mT'] = [min(h), max(h)]
guarda('direccion', ['rumbo', 'horario', 'antihorario'], fil['4'])
R['direccion'] = dict(angulos=len(D), histeresis_grados=his, error_max_grados=res['direccion']['error_max_grados'], codigos={x['ABCD']: x['muestra'] for x in lee('sensores')})

# ---------------- sistema: escalón de viento y giro de la veleta ----------------
S = lee('sistema'); Ts = res['sistema']['T']; t1, t2, fin = 2.6 * Ts, 4.9 * Ts, 6.7 * Ts
guarda('sistema', ['t', 'lec'], [(float(x['t_s']), float(x['lectura_m_s'])) for x in S] + [(fin, float(S[-1]['lectura_m_s']))])
R['sistema'] = dict(T=Ts, t1=t1, t2=t2, fin=fin, sube_s=res['sistema']['sube_s'], baja_s=res['sistema']['baja_s'], letras=[(x['t_s'], x['letras'], x['rumbo_grados']) for x in S])

# ---------------- alimentación y calor en el regulador (MCP1703 en SOT-89: 153,3 °C/W) ----------------
A = lee('alimentacion'); tip = next(x for x in A if x['bateria_V'] == '9' and x['velocidad'] == '05.3' and x['sensor_mA'] == '4.8'); peor = max(A, key=lambda x: float(x['calor_mW']))
R['alimentacion'] = dict(tipica_mA=float(tip['corriente_mA']), horas_550mAh=550 / float(tip['corriente_mA']), calor_tipico_mW=float(tip['calor_mW']), calentamiento_tipico_C=float(tip['calor_mW']) * .1533,
                         calor_peor_mW=float(peor['calor_mW']), calentamiento_peor_C=float(peor['calor_mW']) * .1533, VDD=[(x['bateria_V'], x['VDD_V'], x['segmento_mA']) for x in A[:9]])
b = [(float(x['bateria_V']), float(x['VDD_V']), float(x['segmento_mA'])) for x in A[:9]]; n9 = next(x for x in b if x[0] == 9)
guarda('bateria', ['V', 'vdd', 'brillo'], sorted((v, 100 * a / n9[1], 100 * i / n9[2]) for v, a, i in b))
json.dump(R, open(f'{AQUI}/resumen.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(R, indent=1, ensure_ascii=False))
