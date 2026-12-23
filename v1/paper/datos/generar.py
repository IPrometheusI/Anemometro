#!/usr/bin/env python3
"""Genera los datos del artículo a partir de los diseños finales. Uso: python3 generar.py

Lee las conexiones de Proteus, comprueba el contenido de las EPROM, simula el conversor de
frecuencia a tensión en ngspice y mide el rotor en el STL. Requiere ngspice y numpy; tarda
unos 15 s, con las simulaciones en paralelo. No modifica los diseños.
"""
import json, math, os, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from extraer import netlist_proteus

AQUI = os.path.dirname(os.path.abspath(__file__)); FIN = os.path.join(AQUI, '..', '..', 'Diseños finales')
VEL, DIR = f'{FIN}/Velocidad', f'{FIN}/Dirección'
R, N = {}, {}                                    # resultados y número de comprobaciones


def guarda(n, cab, filas):
    with open(f'{AQUI}/{n}.dat', 'w') as f:
        f.write(' '.join(cab) + '\n'); f.writelines(' '.join(f'{v:.6g}' for v in x) + '\n' for x in filas)


def igual(ensayo, a, b, nota=''):
    N[ensayo] = N.get(ensayo, 0) + 1
    assert a == b, (ensayo, nota, a, b)


# ---------------- conexiones ----------------
V = netlist_proteus(f'{VEL}/Anemómetro_V4.pdsprj'); D = netlist_proteus(f'{DIR}/Direcciones.pdsprj')
v = {c[0]: c for c in V if len(c[0]) > 1}; d = {c[0]: c for c in D if len(c[0]) > 1}
u2, u3 = v['U2'][3], v['U3'][3]
for r, val in (('R1', '50k'), ('R2', '52k'), ('C1', '10uF'), ('C2', '100n'), ('C3', '1nF'), ('C4', '10mF'), ('1K', '100')):
    igual('conexiones', v[r][1], val, r)
igual('conexiones', u2['V+'], '12V'); igual('conexiones', u2['C'], '12V'); igual('conexiones', u2['TACHO+'], 'RELOJ60Hz')
igual('conexiones', v['C2'][3], {'+': u2['CC'], '-': 'GND'})
for r, p in (('R2', '1'), ('C1', '+')): igual('conexiones', v[r][3][p], u2['OPIN+'], r)
for r, p in (('R1', '1'), ('C4', '+')): igual('conexiones', v[r][3][p], u2['E'], r)
igual('conexiones', u2['OPIN-'], u2['E']); igual('conexiones', u3['0'], u2['E'])
for p in ('1', '4', '5', '8', '9'): igual('conexiones', u3[p], 'GND')      # VIN-, AGND, RD, CS y DGND
igual('conexiones', '2' in u3, False, 'VREF/2 libre'); igual('conexiones', (u3['6'], u3['7']), ('RELOJ10Hz',) * 2)
for m in ('U4', 'U1'):                                                     # A0-A7 = DB0-DB7; el resto a tierra
    for k in range(8): igual('conexiones', v[m][3][str(k)], u3[str(17 - k)])
    for k in range(8, 18): igual('conexiones', v[m][3][str(k)], 'GND')
seg = [c for c in D if c[2] == '16SEG-MPX1-CA-RED']
for m in ('U1', 'U2', 'U3', 'U4'):
    for k in range(8): igual('conexiones', d[m][3][str(k)], f'S{k + 1}'); igual('conexiones', d[m][3][str(18 + k)], f'E{m[1]}{"ABCDEFGH"[k]}')
    for k in range(8, 18): igual('conexiones', d[m][3][str(k)], 'GND')
R['direccion_R_a_tierra'] = sum(1 for r, c in d.items() if r[0] == 'R' and c[1] == '330' and 'GND' in c[3].values())
for s in seg: igual('conexiones', s[3]['8'], '5V')

# ---------------- EPROM de velocidad ----------------
lee = lambda p: open(p, 'rb').read()
INT, DEC = lee(f'{VEL}/SPEED6Fixed.BIN'), lee(f'{VEL}/SPEED_DECIMALS_1.BIN')
bcd = lambda b: (b >> 4) * 10 + (b & 15)
for k in range(256): igual('eprom_velocidad', all(x < 10 for b in (INT[k], DEC[k]) for x in (b >> 4, b & 15)), True, k)
ANT = lee(os.path.join(AQUI, '..', '..', 'Archivo', 'Binarios anteriores', 'SPEED6.BIN'))   # versión anterior de los enteros
tabla_lec = lambda ent: [bcd(ent[k]) + bcd(DEC[k]) / 100 for k in range(256)]
LEC, LEC6 = tabla_lec(INT), tabla_lec(ANT); ideal = [(k + 1) * 20 / 256 for k in range(256)]
adel = [k for k in range(255) if LEC[k + 1] < LEC[k]]; assert adel == [k for k in range(256) if INT[k] != ANT[k]]
con00 = [bcd(INT[k]) + (0 if k in adel else bcd(DEC[k]) / 100) for k in range(256)]          # otra corrección: decimales 99 -> 00
assert all(DEC[k] == 0x99 for k in adel) and all(b >= a for a, b in zip(con00, con00[1:]))
R['eprom_velocidad'] = dict(teorico_supera_entero=[k for k in adel if ideal[k] >= bcd(INT[k])], codigos_adelantados=adel, n=len(adel), ejemplo=[LEC[k] for k in (11, 12, 13)], ejemplo_SPEED6=[LEC6[k] for k in (11, 12, 13)],
    SPEED6_monotona=all(b >= a for a, b in zip(LEC6, LEC6[1:])), desde_20=LEC6.index(20.0), por_codigo=20 / 256,
    dif_max_SPEED6=max((abs(a - b), k) for k, (a, b) in enumerate(zip(LEC6, ideal))), dif_max_hasta_18=max(abs(a - b) for a, b in zip(LEC6[:224], ideal)))
guarda('eprom', ['k', 'final', 'anterior'], [(k, LEC[k], LEC6[k]) for k in range(256)])
codigo = lambda x: int(np.clip(math.floor(x / 5 * 256 + 0.5), 0, 255))
lectura = lambda x, t=LEC6: t[codigo(x)]

# ---------------- EPROM de dirección ----------------
E = [lee(f'{DIR}/{n}.BIN') for n in ('DIR', 'DIR2', 'DIR3', 'DIR4')]
LETRA = {(0xFF, 0xFF): '', (0xCC, 0x77): 'N', (0x30, 0xEE): 'E', (0x22, 0xEE): 'S', (0x00, 0xFF): 'O'}
nombre = lambda a: LETRA[E[0][a], E[1][a]] + LETRA[E[2][a], E[3][a]]
ROSA = ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO']
for a in range(256):
    igual('eprom_direccion', nombre(a), ROSA[a.bit_length() - 1] if bin(a).count('1') == 1 else '', a)
CAT = os.path.join(AQUI, '..', '..', 'Archivo', 'Dirección (cátodo)')
if os.path.isdir(CAT):
    c = [lee(f'{CAT}/{n}.BIN') for n in ('DIR', 'DIR2', 'DIR3', 'DIR4')]
    R['catodo_sin_programar_todo_encendido'] = sum(all(x[a] == 0xFF for x in c) for a in range(256))
R['direccion'] = dict(validas=8, apagadas=sum(nombre(a) == '' for a in range(256)),
    segmentos={l: 16 - bin(x[0]).count('1') - bin(x[1]).count('1') for x, l in LETRA.items() if l},
    dos_vecinos=[nombre((1 << i) | (1 << (i + 1) % 8)) for i in range(8)])

# ---------------- conversor de frecuencia a tensión: ecuaciones ----------------
VCC, CT, RL, CF, RE, I0 = 12.0, 100e-9, 52e3, 10e-6, 50e3, 180e-6         # C2, R2, C1 y R1 del archivo
f_de = lambda vel, r=0.05: vel / (2 * math.pi * r); HZ = VCC * CT * RL     # V por Hz


def rotor():
    """Radio de giro de las copas en el STL: esfera de una copa y eje de simetría de 120 grados.
    El modelo es de terceros y no está en el repositorio: si falta, se usa la medida guardada en resumen.json."""
    stl = f'{FIN}/3D/Anemo_NET/Wind speed Anemometer.STL'
    if not os.path.isfile(stl):
        with open(f'{AQUI}/resumen.json') as f: c = json.load(f)['conversor']
        return c['radio_STL_mm'] / 1000, c['puntos_por_copa']
    b = lee(stl); n = int.from_bytes(b[80:84], 'little')
    a = np.frombuffer(b[84:], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]), count=n)
    p = np.unique(a['v'].reshape(-1, 3).astype(float).round(3), axis=0)
    copa, eje, y, r = np.array([10.09, 112.34]), np.array([42.64, 67.84]), 20.04, 20.04; tot = []
    for t in (0, 2 * math.pi / 3, -2 * math.pi / 3):
        q = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]) @ (copa - eje) + eje
        tot.append(int((abs(np.sqrt((p[:, 0] - q[0]) ** 2 + (p[:, 2] - q[1]) ** 2 + (p[:, 1] - y) ** 2) - r) < 0.05).sum()))
    assert min(tot) > 400, tot                                             # las tres copas coinciden con el modelo
    return float(np.hypot(*(copa - eje))) / 1000, tot


RG, puntos = rotor()
esc = lambda r: HZ * f_de(1, r) / 5 * 20                                   # lectura / velocidad de la copa
R['conversor'] = dict(mV_por_Hz=1e3 * HZ, Hz_por_ms=f_de(1), V_a_64Hz=HZ * 64, codigo_a_64Hz=codigo(HZ * 64), lectura_a_64Hz=lectura(HZ * 64), lectura_a_64Hz_ideal=HZ * 64 * 4,
    escala_r50=esc(0.05), escala_rSTL=esc(RG), radio_STL_mm=1e3 * RG, puntos_por_copa=puntos,
    R2_para_r50=RL / esc(0.05), R2_para_rSTL=RL / esc(RG), Vcc_que_pide_52k=5 / (CT * RL * 64), error_a_15V=esc(0.05) * 15 / 12 - 1,
    f_max=I0 / (CT * VCC), f_max_min=140e-6 / (CT * VCC), v_max=I0 / (CT * VCC) / f_de(1), rizado_mV=1e3 * VCC / 2 * CT / CF, tau_filtro=RL * CF,
    tau_C4_10mF=RE * 10e-3, tau_C4_10uF=RE * 10e-6, escala_peor=[esc(0.05) * a for a in (0.9 * 0.99 * 0.95, 1.1 * 1.01 * 1.05)])
frc = lambda r, c: 1 / (r * c * math.log((5 - 1.8) / (5 - 3.1) * 3.1 / 1.8))
R['reloj_ADC_kHz'] = dict(archivo_100ohm_1nF=frc(100, 1e-9) / 1e3, tipico_10k_150pF=frc(10e3, 150e-12) / 1e3)
R['corrientes'] = dict(alto_330_mA=1e3 * 2.4 / 330, veces_IOH=2.4 / 330 / 400e-6, total_comun_mA=1e3 * (5 - 2 - 0.45) / 330,
    por_segmento_mA={l: 1e3 * (5 - 2 - 0.45) / 330 / s for l, s in R['direccion']['segmentos'].items()})


# ---------------- conversor: simulación ----------------
def simula(vel, T, c4=None, r2=RL, radio=0.05, dt=2e-5, entrada=None, ciclo=0.5, v0=None):
    """vel: velocidad de la copa en m/s o lista [(t, m/s), ...]. Devuelve t, V(OPIN+) y V(ADC).
    entrada: None (cuenta todos los pulsos), 'directa' (sensor de 0 a 5 V con 10 kohm en serie) o 'acoplada'
    (además 1 uF en serie y 10 kohm a tierra), ambas con los umbrales típicos de +-25 mV; ciclo: fracción en alto."""
    pares = vel if isinstance(vel, list) else [(0, vel), (T, vel)]
    v0 = VCC * CT * r2 * f_de(pares[0][1], radio) if v0 is None else v0
    pwl = ' '.join(f'{t:g} {f_de(x, radio):.8g}' for t, x in pares)
    onda = f'V(fase)-floor(V(fase)) < {ciclo}'
    etapa = f'Bobj obj 0 V={onda} ? {0.75 * VCC} : {0.25 * VCC}' if entrada is None else '\n'.join([
        f'Bsen s 0 V={onda} ? 5 : 0', 'Rsen s n 10k', 'Cpt tac 0 100p', *(['Cac n tac 1u', 'Rac tac 0 10k'] if entrada == 'acoplada' else ['Rdir n tac 1']),
        f'Valto alto 0 {0.75 * VCC}', f'Vbajo bajo 0 {0.25 * VCC}', 'Stac alto obj tac 0 umbral off', 'Robj obj bajo 10k', '.model umbral SW(vt=0 vh=25m ron=1 roff=1e9)'])
    cir = f"""conversor LM2907-8 con los valores de Anemometro_V4
Vcc vcc 0 {VCC}
Vf fr 0 pwl({pwl})
Bf 0 fase I=V(fr)
Cf fase 0 1
Rf fase 0 1e12
{etapa}
Bi x 0 V={I0}*max(-1,min(1,(V(obj)-V(cc))/0.1))
Bc 0 cc I=V(x)
CT cc 0 {CT}
Bp 0 p I=abs(V(x))
R2 p 0 {r2}
C1 p 0 {CF}
Bs 0 e I=max(0,min(10m,10*(V(p)-V(e))))
R1 e 0 {RE}
{f'C4 e 0 {c4}' if c4 else 'Cpar e 0 1n'}
.ic v(fase)=0 v(cc)={0.25 * VCC} v(p)={v0} v(e)={v0}
.options method=gear reltol=1e-5
.tran {dt} {T} 0 {dt} uic
.control
run
set wr_singlescale
wrdata s.txt v(p) v(e)
.endc
.end
"""
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/c.cir', 'w').write(cir)
        p = subprocess.run(['ngspice', '-b', 'c.cir'], cwd=t, capture_output=True, text=True, timeout=900)
        if not os.path.exists(f'{t}/s.txt'): raise SystemExit('ngspice falló:\n' + p.stdout[-2500:] + p.stderr[-2500:])
        s = np.loadtxt(f'{t}/s.txt').T; assert s[0, -1] > 0.999 * T, f'ngspice se detuvo en {s[0, -1]} s: ' + p.stdout[-600:]
        return s


hilos = ThreadPoolExecutor(max(1, min(6, (os.cpu_count() or 2) // 2)))


def punto(x, r2, radio):
    """Una velocidad constante: media, rizado y lecturas extremas con las dos EPROM de enteros."""
    f = f_de(x, radio); T = 4 + max(3, math.ceil(1.5 * f)) / f
    t, p, e = simula(x, T, r2=r2, radio=radio); m = t >= 4; tt = np.linspace(4, T, 20001); y = np.interp(tt, t, p)
    teo = VCC * CT * r2 * f; cod = range(codigo(e[m].min()), codigo(e[m].max()) + 1); assert abs(y.mean() / teo - 1) < 0.001, (x, y.mean(), teo)
    return dict(v=x, f=f, V=y.mean(), Vteo=teo, riz=1e3 * np.ptp(p[m]), rizteo=1e3 * VCC / 2 * CT / CF * (1 - VCC * f * CT / I0), lec=lectura(y.mean()),
        lmin=min(LEC6[k] for k in cod), lmax=max(LEC6[k] for k in cod), fmin=min(LEC[k] for k in cod), fmax=max(LEC[k] for k in cod))


perfil = [(0, 5), (2, 5), (2.001, 15), (8, 15), (8.001, 5), (16, 5)]                # cambio 5 -> 15 -> 5 m/s
casos = {n: hilos.submit(simula, perfil, 16, c4) for n, c4 in (('sin', None), ('u10', 10e-6), ('m10', 10e-3))}
A, B = [[hilos.submit(punto, x, *c) for x in range(1, 21)] for c in ((RL, 0.05), (RL / esc(RG), RG))]
A, B = [q.result() for q in A], [q.result() for q in B]; N['conversor'] = len(A) + len(B)
col = ['v', 'f', 'V', 'Vteo', 'riz', 'rizteo', 'lec', 'lmin', 'lmax', 'fmin', 'fmax']
guarda('conversor', col, [[a[c] for c in col] for a in A]); guarda('corregido', col, [[b[c] for c in col] for b in B])
guarda('lectura', ['v', 'archivo', 'rotor', 'corregido'], [(a['v'], a['lec'], lectura(HZ * f_de(a['v'], RG)), b['lec']) for a, b in zip(A, B)])
R['simulacion'] = dict(dif_max_pct=max(abs(100 * (a['V'] / a['Vteo'] - 1)) for a in A + B), rizado_mV=(A[0]['riz'], A[-1]['riz']), dif_rizado_mV=max(abs(a['riz'] - a['rizteo']) for a in A),
    oscila_max=max(a['lmax'] - a['lmin'] for a in A), oscila_min=min(a['lmax'] - a['lmin'] for a in A), oscila_max_archivo=max(a['fmax'] - a['fmin'] for a in A),
    velocidades_con_salto=[a['v'] for a in A if a['fmax'] - a['fmin'] > 0.9], lectura_archivo={a['v']: round(a['lec'], 2) for a in A},
    error_corregido=max((abs(b['lec'] - b['v']), b['v']) for b in B), lectura_corregida={b['v']: round(b['lec'], 2) for b in B}, oscila_corregido=max(b['lmax'] - b['lmin'] for b in B))

# respuesta a un cambio de velocidad: 5 -> 15 -> 5 m/s
# entrada del LM2907-8: sensor de 0 a 5 V directo y con acoplo capacitivo
ent = {k: hilos.submit(simula, x, 6, entrada=e, ciclo=c, v0=0) for k, (x, e, c) in dict(directa_5=(5, 'directa', 0.5), acoplada_5=(5, 'acoplada', 0.5),
    acoplada_1=(1, 'acoplada', 0.5), acoplada_20=(20, 'acoplada', 0.5), marca_10pct_20=(20, 'acoplada', 0.1)).items()}
R['entrada'] = {}
for k, q in ent.items():
    t, p, e = q.result(); x = float(k.split('_')[-1]); T = 1 / f_de(x); n = max(1, int(1.5 / T)); tt = np.linspace(6 - n * T, 6, 20001)
    med = float(np.trapezoid(np.interp(tt, t, p), tt) / (n * T)); R['entrada'][k] = dict(V=med, relacion=med / (HZ * f_de(x))); N['entrada'] = N.get('entrada', 0) + 1
    assert (med < 0.001) if k == 'directa_5' else True
    ent[k] = np.interp(np.arange(0, 6.001, 0.02), t, p)
guarda('entrada', ['t', 'directa', 'acoplada'], zip(np.arange(0, 6.001, 0.02), ent['directa_5'], ent['acoplada_5']))
R['entrada']['pulso_min_ms'] = 1e3 * CT * VCC / 2 / I0; R['entrada']['marca_min_64Hz'] = CT * VCC / 2 / I0 * 64; R['entrada']['V_max_salida'] = HZ * I0 / (CT * VCC)

esca = {}; v5, v15 = (HZ * f_de(x) for x in (5, 15))
for n in casos:
    t, p, e = casos[n].result(); N['escalon'] = N.get('escalon', 0) + 1
    tm = np.arange(0, 16.001, 0.02); esca[n] = np.interp(tm, t, e)
    su, ba = (t > 2) & (e >= v5 + 0.9 * (v15 - v5)), (t > 8) & (e <= v15 - 0.9 * (v15 - v5))
    R[f'escalon_{n}'] = dict(sube_90_s=float(t[su][0] - 2), baja_90_s=float(t[ba][0] - 8) if ba.any() else None, V_final=float(e[-1]), lectura_final=lectura(e[-1]))
guarda('escalon', ['t', 'ref', 'sin', 'u10', 'm10'], [(a, HZ * f_de(np.interp(a, *zip(*perfil))), esca['sin'][i], esca['u10'][i], esca['m10'][i]) for i, a in enumerate(tm)])
R['baja_90_C4_10mF_min'] = RE * 10e-3 * math.log(v15 / (v15 - 0.9 * (v15 - v5))) / 60

# rizado frente al condensador del filtro a 5 m/s: compromiso con la respuesta
R['filtro'] = [dict(C_uF=c, rizado_m_s=VCC / 2 * CT / (c * 1e-6) * (1 - VCC * f_de(5) * CT / I0) / 5 * 20, t90_s=math.log(10) * RL * c * 1e-6) for c in (10, 22, 47, 100)]
R['comprobaciones'] = dict(N, total=sum(N.values()))
json.dump(R, open(f'{AQUI}/resumen.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(R, indent=1, ensure_ascii=False))
