#!/usr/bin/env python3
"""Valida la v2 del anemómetro en ngspice y compara el circuito simulado con el esquemático de KiCad.

Uso:  python3 validar.py             todos los ensayos (termina con error si algo no cumple)
      python3 validar.py velocidad   solo los ensayos indicados
"""
import csv, fcntl, json, math, os, random, re, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import magnetico as mg

AQUI = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(AQUI, 'resultados')
SCH = os.path.join(AQUI, '..', 'PCB', 'anemometro.kicad_sch')
CLI = os.environ.get('KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
HILOS = int(os.environ.get('HILOS', max(2, min(8, (os.cpu_count() or 4) - 2))))
R, FALLOS, N = {}, [], [0]
POLOS = 4                                   # pulsos por vuelta de las copas
R1, R2, RV1, C3 = 1.2e6, 1e3, 2e6, 1e-6     # valores de la ventana de medida
T_TEO = lambda giro, c=C3: math.log(2) * (R1 + RV1 * giro + 2 * R2) * c
GIRO = lambda T: (T / math.log(2) / C3 - R1 - 2 * R2) / RV1
T_ROTOR = lambda rk: 2 * math.pi * rk * 10 / POLOS                  # ventana para leer 0,1 m/s por cuenta
SEG = {0: 'abcdef', 1: 'bc', 2: 'abdeg', 3: 'abcdg', 4: 'bcfg', 5: 'acdfg', 6: 'cdefg', 7: 'abc', 8: 'abcdefg', 9: 'abcfg'}
LETRA = {'N': 'cdghlr', 'S': 'abdefhop', 'E': 'abefghop', 'O': 'abcdefgh', ' ': ''}
RUMBOS = ['N ', 'NE', ' E', 'SE', 'S ', 'SO', ' O', 'NO']            # texto que muestran los dos dígitos


def cumple(cond, texto):
    N[0] += 1
    if not cond: FALLOS.append(texto); print('   NO CUMPLE:', texto)
    return bool(cond)

def guarda(nombre, cab, filas):
    with open(f'{RES}/{nombre}.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(cab)
        w.writerows([[f'{v:.6g}' if isinstance(v, float) else v for v in x] for x in filas])

def ng(cuerpo, vec, T, paso, params=None, bloques=('alimentacion', 'velocidad', 'direccion'), ajustes=None, desde=0, t=170, vbat=9):
    """Simula los bloques de la placa desde el encendido. ajustes = {referencia: valor nuevo}."""
    with tempfile.TemporaryDirectory() as d:
        lib = open(f'{AQUI}/modelos.lib').read()
        for k, v in (params or {}).items(): lib, n = re.subn(rf'(?m)^(\.param (?=.*\b{k}=).*?\b{k}=)\S+', rf'\g<1>{v}', lib); assert n == 1, k
        c = '* anemómetro v2\n' + lib
        for b in bloques:
            s = open(f'{AQUI}/{b}.inc').read()
            for ref, val in (ajustes or {}).items(): s = re.sub(rf'(?m)^({ref} \S+ \S+) \S+$', rf'\g<1> {val}', s)
            c += s
        if vbat is not None: c += f'Vbatt vbat 0 pwl(0 0 0.5m {vbat})\n'
        c += (f'{cuerpo}\n.options method=gear reltol=@TOL@\n.control\nset wr_singlescale\nset wr_vecnames\nsave time {" ".join(vec)}\n'
              f'tran {paso} {T} {desde} {paso} uic\nwrdata s.txt {" ".join(vec)}\nquit\n.endc\n.end\n')
        # ngspice puede cortarse si dos flancos casi coinciden: se exige llegar al final y, si no, se repite con otra tolerancia
        for tol in ('2e-3', '1e-3', '4e-3'):
            open(f'{d}/c.cir', 'w').write(c.replace('@TOL@', tol))
            p = subprocess.run(['ngspice', '-b', 'c.cir'], cwd=d, capture_output=True, text=True, timeout=t)
            if not os.path.exists(f'{d}/s.txt'): continue
            x = np.loadtxt(f'{d}/s.txt', skiprows=1); os.remove(f'{d}/s.txt')
            if x[-1, 0] > .999 * float(T): return {'t': x[:, 0], **{v: x[:, i + 1] for i, v in enumerate(vec)}}
        raise RuntimeError('simulación incompleta\n' + (p.stdout + p.stderr)[-2500:])

def par(f, casos):
    with ThreadPoolExecutor(HILOS) as ex: return list(ex.map(f, casos))

def media(d, v, a, b):
    m = (d['t'] >= a) & (d['t'] <= b); return float(np.trapezoid(d[v][m], d['t'][m]) / (d['t'][m][-1] - d['t'][m][0]))
def flancos(d, v, nivel=2.5, sube=True):
    x = d[v] > nivel; i = np.where(x[1:] & ~x[:-1] if sube else ~x[1:] & x[:-1])[0]
    a, b = d[v][i], d[v][i + 1]; return d['t'][i] + (nivel - a) / (b - a) * (d['t'][i + 1] - d['t'][i])
def pwl(nombre, nodo, t, y): return f'V{nombre} {nodo} 0 pwl(' + ' '.join(f'{a:.7g} {b:.5g}' for a, b in zip(t, y)) + ')\n'
SCAN = 3 / (1.5e3)                          # barrido completo de los tres dígitos con C7 = 1 nF, s
def quieta(rumbo): return ''.join(f'V{s} b_{s.lower()} 0 {float(mg.veleta(s, rumbo)[0]):.4g}\n' for s in 'ABCD')
def i1(d, s): return f'i(v.xds1.v{s}{d})'
def i2(k, s): return f'i(v.xds2.v{s}{k})'
def lee(I, umbral=0.25):
    """Segmentos encendidos a partir de sus corrientes medias, en mA."""
    return ''.join(s for s in 'abcdefg' if I[s] > umbral)
VDIR = [i2(k, s) for k in (1, 2) for s in 'abcdefghlopr']
def letras(d, a, b):
    """Texto de las dos letras y corrientes medias entre a y b, en mA."""
    I = [{s: media(d, i2(k, s), a, b) * 1e3 for s in 'abcdefghlopr'} for k in (1, 2)]
    v = [''.join(s for s in 'abcdefghlopr' if q[s] > .25) for q in I]
    return ''.join(next((L for L, p in LETRA.items() if p == x), '?') for x in v), I


# ---------------------------------------------------------------- ensayos
def imanes():
    """Las ruedas de imanes dan campo de sobra y la veleta cambia de letra donde debe."""
    a = np.arange(0, 360, 1.0); peor = [1e9, 1e9, 0]
    for sep in mg.SEP:
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-.7, .7)):
            c = mg.copas(a, sep, dx, dy); peor[0] = min(peor[0], c.max(), -c.min())
            cumple(min(c.max(), -c.min()) > 2 * mg.UMBRAL, f'copas a {sep} mm: {c.max():.1f} mT')
            for s, p in mg.SENSORES.items():
                b = mg.veleta(s, a, sep, dx, dy); g = np.abs((a - p + 180) % 360 - 180); lej = np.abs(g - 90)
                mal = b * np.where(g < 90, -1, 1) < mg.UMBRAL; e = float(lej[mal].max()) if mal.any() else 0
                peor[1] = min(peor[1], float(np.abs(b[lej > 22]).min())); peor[2] = max(peor[2], e)
                cumple(e < 22.5 / 2, f'sensor {s} a {sep} mm: cambia con {e:.0f}° de error')
    R['imanes'] = dict(copas_min_mT=float(peor[0]), veleta_min_mT=peor[1], error_max_grados=peor[2])

def ventana():
    """Período de la ventana de medida y pulso de reinicio, con tolerancias y 5 V al 3 %."""
    casos = [(g, 5, 1, 1, 1) for g in (0, .25, .5, .75, 1)] + [(0, v, r, c, u) for v in (4.85, 5.15) for r in (.95, 1.05) for c in (.95, 1.05) for u in (1,)]
    def uno(x):
        g, v, r, c, _ = x
        aj = {'R3': f'{1e3*r:g}', 'R4': f'{47e3*r:g}', 'C5': f'{220*c:g}p', 'C6': f'{100*c:g}p'}; T = T_TEO(g)
        return x, ng('Vq b_vel 0 -10\n', ['v(ventana)', 'v(mr)', 'v(vdd)'], 1.6 * T + 1.02 * T + 5e-3, '400u', {'giro': g, 'ibar': 0, 'vldo': v}, ('alimentacion', 'velocidad'), aj)
    filas = []
    for (g, v, r, c, _), d in par(uno, casos):
        s = flancos(d, 'v(ventana)'); b = flancos(d, 'v(ventana)', sube=False); T = s[-1] - s[-2]; teo = T_TEO(g)
        w = (d['t'] > s[-1] - 1e-6) & (d['t'] < s[-1] + 60e-6); t = (d['t'][w] - s[-1]) * 1e6; m = d['v(mr)'][w]; vd = d['v(vdd)'][-1]
        en = lambda f: t[m > f * vd]; ancho = en(.5)[-1] - en(.5)[0]; ret = en(.3)[0]
        cae = t[(t > t[m.argmax()]) & (m < .1 * m.max())][0] - t[(t > t[m.argmax()]) & (m < .9 * m.max())][0]
        filas.append([g, v, r, c, teo, T, (s[-1] - b[-1]) * 1e3, m.max(), ancho, ret, cae])
        cumple(abs(T / teo - 1) < 0.005, f'ventana giro {g}: {T:.4f} s, se esperaban {teo:.4f} s')
        cumple(m.max() > .7 * vd and ancho > 1.2, f'reinicio: pico {m.max():.2f} V, ancho {ancho:.1f} us'); cumple(0.03 < ret and cae < 13.5, f'reinicio: retardo {ret:.2f} us, caída {cae:.1f} us')
    guarda('ventana', ['giro', 'VDD', 'factor_R', 'factor_C', 'T_teoria_s', 'T_s', 'latch_ms', 'pico_MR_V', 'ancho_MR_us', 'retardo_MR_us', 'caida_MR_us'], filas)
    R['ventana'] = dict(T_min=filas[0][5], T_max=filas[4][5], rK_min=filas[0][5] * POLOS / 20 / math.pi, rK_max=filas[4][5] * POLOS / 20 / math.pi,
                        latch_ms=filas[0][6], MR_ancho_us=[min(f[8] for f in filas), max(f[8] for f in filas)], MR_pico_V=min(f[7] for f in filas), MR_retardo_us=min(f[9] for f in filas))

ROTORES = [('v1: r = 55 mm, K = 1', 0.0551), ('r = 30 mm, K = 3', 0.090), ('r = 40 mm, K = 3', 0.120)]
VEL = [0, 0.3, 1, 2, 3, 5, 7.5, 10, 15, 20, 30, 40]
def velocidad():
    """Lectura frente a la velocidad del viento para tres rotores, con sensores SS41F y A3144."""
    rnd = random.Random(7); casos = [(n, rk, v, rnd.random(), rnd.choice(mg.SEP), rnd.choice(((1, 1), (4.5, 4.5), (15, 15), (1, 15), (15, 1), (6, -4), (16, -5)))) for n, rk in ROTORES for v in VEL]
    B = {s: mg.copas(np.arange(0, 90, 2.0), s, .7, .7).max() for s in mg.SEP}
    def uno(x):
        n, rk, v, fase, sep, (bo, br) = x; T = T_ROTOR(rk); f = POLOS * v / (2 * math.pi * rk)
        d = ng(f'Bq b_vel 0 V={B[sep]:.4g}*sin(6.2831853*({f:.7g}*time+{fase:.4f}))\n', ['v(ventana)', 'v(xu3.cuenta)'], 1.6 * T + 1.01 * T + 4e-3, '300u',
               {'giro': f'{GIRO(T - .0007):.6f}', 'ibar': 0, 'bop': bo, 'brp': br}, ('alimentacion', 'velocidad'))
        s = flancos(d, 'v(ventana)'); return n, rk, v, f, s[-1] - s[-2], round(float(d['v(xu3.cuenta)'][-1])) / 10
    filas = [list(x) + [x[5] - x[2]] for x in par(uno, casos)]
    for f in filas: cumple(abs(f[6]) < 0.1001 + 0.004 * f[2], f'{f[0]}: {f[2]} m/s se lee {f[5]}')
    guarda('velocidad', ['rotor', 'rK_m', 'viento_m_s', 'pulsos_Hz', 'ventana_s', 'lectura_m_s', 'error_m_s'], filas)
    R['velocidad'] = dict(casos=len(filas), error_max=max(abs(f[6]) for f in filas), error_max_20=max(abs(f[6]) for f in filas if f[2] <= 20), pulsos_max_Hz=max(f[3] for f in filas))

# Cuenta rápida: con C3 = 10 nF la primera ventana dura 13 ms en vez de 1,3 s. El tren de n pulsos cabe en ella y el
# LED se mide después, con la cuenta retenida; los 6 ms finales son tres barridos completos de los tres dígitos.
# C11 baja a 10 pF porque el filtro de entrada, pensado para 0 a 500 Hz, no deja pasar los 84 kHz de esta prueba.
# El paso de 1 us es necesario: los pulsos llegan a 84 kHz y con 10 us ngspice se salta algunos.
T1_C = math.log(3) * (R1 + 2 * R2) * 10e-9; FIN_C = T1_C + 7.5e-3
RAPIDO = {'C3': '10n', 'C11': '10p'}
def PULSOS(n):
    f = max(n, 1) / (T1_C - 2.5e-3); return f'Bq b_vel 0 V=(time-1.5m)*({1.5e-3 + n/f:.8g}-time)>0 ? 40*sin(6.2831853*{f:.8g}*(time-1.5m)) : -30\n'

def calibracion():
    """Frecuencia conocida en el pin F de J7, con el sensor de las copas en alto y en bajo: a 100 Hz la lectura es 10·T y a 400 Hz, 40·T."""
    casos = [(T, f, b) for T in (0.8330, T_ROTOR(0.090), T_ROTOR(0.120), 2.2190) for f in (100, 400) for b in (-30, 30)]
    def uno(x):
        T, f, b = x; g = min(1, max(0, GIRO(T - .0007)))
        d = ng(f'Vq b_vel 0 {b}\nVcal cal_f 0 pulse(0 5 1.3m 1u 1u {.5/f:.6g} {1/f:.6g})\n', ['v(ventana)', 'v(xu3.cuenta)', 'v(pulsos)'], 1.6 * T + 1.01 * T + 4e-3, '300u', {'giro': f'{g:.6f}', 'ibar': 0}, ('alimentacion', 'velocidad'))
        s = flancos(d, 'v(ventana)'); p = d['v(pulsos)'][d['t'] > .1]; return T, f, {-30: 'alto', 30: 'bajo'}[b], s[-1] - s[-2], round(float(d['v(xu3.cuenta)'][-1])) / 10, float(p.min()), float(p.max())
    filas = par(uno, casos)
    for T, f, b, Tm, lec, lo, hi in filas:
        cumple(abs(lec - f * Tm / 10) <= .1001, f'calibración a {f} Hz, sensor en {b}: lee {lec} con T = {Tm:.4f} s'); cumple(lo < 1 and hi > 4, f'calibración, sensor en {b}: la entrada va de {lo:.2f} a {hi:.2f} V')
    guarda('calibracion', ['T_buscada_s', 'F_Hz', 'sensor', 'T_s', 'lectura_m_s', 'entrada_min_V', 'entrada_max_V'], filas)
    R['calibracion'] = dict(error_max=max(abs(x[4] - x[1] * x[3] / 10) for x in filas), entrada_min_V=max(x[5] for x in filas), entrada_max_V=min(x[6] for x in filas))

def display():
    """Números en las tres posiciones y los ocho rumbos: patrón, corriente de cada segmento y punto decimal."""
    nums = [12, 345, 678, 901, 234, 567, 890, 123, 456, 789, 0, 888]
    vec = ['v(xu3.cuenta)', 'v(vdd)'] + [i1(d, s) for d in (1, 2, 3) for s in list('abcdefg') + ['dp']] + VDIR
    def uno(x): return x, ng(quieta(45 * (x[0] % 8)) + PULSOS(x[1]), vec, FIN_C, '1u', {'giro': 0}, ajustes=RAPIDO)
    filas, on, off, dp, lon, loff = [], [], [], [], [], []
    for (j, n), d in par(uno, list(enumerate(nums))):
        k = round(float(d['v(xu3.cuenta)'][-1])); b = d['t'][-1]; a = b - 6e-3
        cumple(k == n, f'display: se contaron {k} de {n}')
        txt, L = letras(d, a, b); cumple(txt == RUMBOS[j % 8], f'letras: "{txt}", se esperaba "{RUMBOS[j % 8]}"')
        for q, c in zip(L, RUMBOS[j % 8]): lon += [q[s] for s in LETRA[c]]; loff += [q[s] for s in q if s not in LETRA[c]]
        for i, cif in enumerate(f'{k:03d}', 1):
            I = {s: media(d, i1(i, s), a, b) * 1e3 for s in list('abcdefg') + ['dp']}; v = lee(I); esp = SEG[int(cif)]
            cumple(v == esp, f'{k:03d}, dígito {i}: encienden {v}, se esperaba {esp}'); cumple((I['dp'] > .25) == (i == 2), f'{k:03d}: punto en el dígito {i} = {I["dp"]:.2f} mA')
            on += [I[s] for s in esp]; off += [I[s] for s in 'abcdefg' if s not in esp]; dp += [I['dp']] if i == 2 else []
            filas.append([k, i, int(cif)] + [I[s] for s in list('abcdefg') + ['dp']])
    cumple(min(on) > 1.2 and max(on) / min(on) < 1.25, f'segmentos: {min(on):.2f} a {max(on):.2f} mA'); cumple(max(off) < 0.03, f'segmento apagado con {max(off):.3f} mA')
    cumple(min(lon) > 1.1 and max(lon) / min(lon) < 1.35, f'letras: {min(lon):.2f} a {max(lon):.2f} mA'); cumple(max(loff) < 0.03, f'letra: segmento apagado con {max(loff):.3f} mA')
    guarda('display', ['cuenta', 'digito', 'cifra'] + [f'{s}_mA' for s in 'abcdefg'] + ['punto_mA'], filas)
    R['display'] = dict(encendido_mA=[min(on), max(on)], apagado_mA=max(off), punto_mA=[min(dp), max(dp)], letra_mA=[min(lon), max(lon)], letra_apagado_mA=max(loff))

# Barrido rápido e ideal para girar la veleta en poco tiempo; el barrido real del XD4553 se prueba en 'display' y 'sistema'
TB = 60e-6; BARRIDO = ''.join(f'V{n} x{n} 0 pulse(5 0 {t0}u 0.2u 0.2u 19.4u 60u)\nR{n} x{n} {n}_n 250\n' for n, t0 in (('ds1', 0.2), ('ds3', 40.2)))
def direccion():
    """La veleta gira 360° en ambos sentidos; se leen las letras en cada grado con el campo calculado."""
    # separación, descentrado y umbrales: SS41F típico, SS41F extremo, A3144 de dos fabricantes
    casos = [(sgn, *c) for sgn in (1, -1) for c in ((3, 0, 0, 4.5, 4.5), (2, .7, .7, 1, 15), (4, .7, -.7, 15, 15), (3, -.7, .7, 6, -4), (4, -.7, .7, 16, -5))]
    def uno(c):
        sgn, sep, dx, dy, bo, br = c; g = np.arange(-45, 361, 1.0); t = TB * np.round(50 + (g + 45)); x = g if sgn > 0 else -g; cu = BARRIDO
        # el campo cambia en escalones de un grado, uno por barrido
        tt = np.c_[t, t + TB - 1e-6].ravel()
        for s in 'ABCD': cu += pwl(s, f'b_{s.lower()}', tt, np.repeat(mg.veleta(s, x, sep, dx, dy), 2))
        return c, g, t, x, ng(cu, VDIR, t[-1] + 2 * TB, '1u', {'bop': bo, 'brp': br}, ('alimentacion', 'direccion'))
    filas, corr, desv, desva = [], [], 0, 0
    for c, g, t, x, d in par(uno, casos):
        for gi, ti, xi in zip(g, t, x):
            if gi < 0: continue
            j0, j1 = np.searchsorted(d['t'], (ti, ti + TB)); m = {v: d[v][j0:j1] for v in ['t'] + VDIR}
            txt, I = letras(m, ti, ti + TB)
            r = xi % 360; esp = RUMBOS[int((r + 22.5) // 45) % 8]; borde = abs((r + 22.5) % 45 - (45 if (r + 22.5) % 45 > 22.5 else 0))
            if txt != esp and c[5] > 0: desv = max(desv, borde)
            if txt != esp and c[5] < 0: desva = max(desva, borde)
            cumple(txt == esp or (borde <= 11.5 and txt in RUMBOS), f'veleta a {r:.0f}° (caso {c}): muestra "{txt}", se esperaba "{esp}"')
            corr += [I[k][s] for k in (0, 1) for s in LETRA[txt[k]]] if '?' not in txt else []
            filas.append(['horario' if c[0] > 0 else 'antihorario', c[1], c[2], c[3], 'SS41F' if c[5] > 0 else 'A3144', c[4], c[5], int(r), txt.strip(), esp.strip()])
    guarda('direccion', ['sentido', 'separacion_mm', 'dx_mm', 'dy_mm', 'sensor', 'bop_mT', 'brp_mT', 'rumbo_grados', 'muestra', 'esperado'], filas)
    # las 16 combinaciones de los sensores: 8 válidas y 8 que solo pueden darse con un sensor averiado o suelto
    def comb(k): return k, ng(BARRIDO + ''.join(f'V{s} b_{s.lower()} 0 {-30 if k >> i & 1 else 30}\n' for i, s in enumerate('ABCD')), VDIR, 2e-3, '1u', bloques=('alimentacion', 'direccion'))
    tab = []
    for k, d in par(comb, range(16)):
        txt, _ = letras(d, 2e-3 - 3 * TB, 2e-3)
        A, B, C, D = (k >> i & 1 for i in range(4)); esp = ('N' if not C and not D else 'S' if C and D else ' ') + ('O' if not A and not B else 'E' if A and B else ' ')
        cumple(txt == esp, f'sensores {A}{B}{C}{D}: "{txt}"'); tab.append([f'{A}{B}{C}{D}', txt.strip() or '(apagado)'])
    guarda('sensores', ['ABCD', 'muestra'], tab)
    R['direccion'] = dict(angulos=len(filas), error_max_grados=float(desv), error_max_A3144=float(desva))

def alimentacion():
    """Tensión, corriente y brillo con la batería de 9,6 V a 5 V, consumo por lectura y sensor, y polaridad invertida."""
    vec = ['v(vdd)', 'i(vbatt)', 'v(xu3.cuenta)'] + [i1(3, s) for s in 'abcdefg']
    def uno(x): vb, n, r, ih = x; return x, ng(quieta(r) + PULSOS(n), vec, FIN_C, '1u', {'giro': 0, 'ihall': f'{ih}m'}, ajustes=RAPIDO, vbat=vb)
    def ritmo(vb):
        s = flancos(ng('Vq b_vel 0 -10\n', ['v(ventana)'], 1.6 * T_TEO(0) + 1.02 * T_TEO(0) + 5e-3, '400u', {'giro': 0, 'ibar': 0}, ('alimentacion', 'velocidad'), vbat=vb), 'v(ventana)', 2.0); return s[-1] - s[-2]
    bat = [9.6, 9, 8, 7, 6.5, 6, 5.5, 5.2, 5]; lect = [(9, 0, 0, 4.8), (9, 128, 180, 4.8), (9, 111, 90, 4.8), (9, 53, 45, 1.6), (9, 53, 45, 6.8), (9, 888, 225, 10)]; filas = []
    ven = dict(zip(bat, par(ritmo, bat)))
    for (vb, n, r, ih), d in par(uno, [(v, 53, 45, 4.8) for v in bat] + lect):
        b = d['t'][-1]; a = b - 6e-3; I = -media(d, 'i(vbatt)', a, b) * 1e3; vd = media(d, 'v(vdd)', a, b); k = round(float(d['v(xu3.cuenta)'][-1]))
        seg = [media(d, i1(3, s), a, b) * 1e3 for s in SEG[k % 10]]
        filas.append([vb, f'{k/10:04.1f}', RUMBOS[r // 45].strip(), ih, vd, I, sum(seg) / len(seg), ven[vb] / ven[9] - 1, (vb - vd) * I])
        cumple(k == n, f'{vb} V: cuenta {k} de {n}'); cumple(vd > (4.85 if vb >= 5.5 else 4.4), f'{vb} V: VDD = {vd:.2f} V'); cumple(I < 130, f'{vb} V: {I:.0f} mA')
    # polaridad invertida: cada mitad de la placa por separado, con la batería ya estable en -9,6 V (sin alimentación, el conjunto se calcula muy lento)
    def al_reves(b):
        d = ng((quieta(0) if b == 'direccion' else '') + 'Vq b_vel 0 -10\n', ['i(vbatt)', 'v(vdd)'], 1e-3, '20u', {'giro': 0, 'ibar': 0}, ('alimentacion', b), RAPIDO, vbat=-9.6)
        return float(np.abs(d['i(vbatt)'][d['t'] > .7e-3]).max()) * 1e3, float(np.abs(d['v(vdd)']).max())
    inv = par(al_reves, ['velocidad', 'direccion']); fuga = max(x[0] for x in inv)
    for (i, v), b in zip(inv, ('velocidad', 'dirección')): cumple(i < .1 and v < .3, f'polaridad invertida, {b}: {i:.3f} mA y VDD = {v:.2f} V')
    guarda('alimentacion', ['bateria_V', 'velocidad', 'rumbo', 'sensor_mA', 'VDD_V', 'corriente_mA', 'segmento_mA', 'cambio_ventana', 'calor_mW'], filas)
    fb = filas[:len(bat)]; cumple(max(abs(x[7]) for x in fb) < .01, 'la ventana cambia con la batería')
    R['alimentacion'] = dict(corriente_mA=[min(x[5] for x in filas), max(x[5] for x in filas)], tipica_mA=fb[1][5], tipica_1mA6=filas[-3][5], tipica_6mA8=filas[-2][5], VDD_a_5V5=fb[6][4], brillo_5V=fb[-1][6] / fb[1][6], cambio_ventana=max(abs(x[7]) for x in fb), invertida_mA=fuga, calor_mW=max(x[8] for x in filas))

def sistema():
    """Placa completa: el viento pasa de 5 a 15 y vuelve a 5 m/s mientras la veleta gira de N a SE."""
    IBAR = 0.3e-6                            # barrido 17 veces más lento, para acortar el cálculo
    rk = 0.0551; T = T_ROTOR(rk); fz = POLOS / (2 * math.pi * rk); t1, t2, fin = 2.6 * T, 4.9 * T, 6.7 * T
    # la fase del rotor es la integral de la frecuencia
    fase = f'(time<{t1:.6g} ? {5*fz:.7g}*time : (time<{t2:.6g} ? {5*fz*t1:.7g}+{15*fz:.7g}*(time-{t1:.6g}) : {5*fz*t1+15*fz*(t2-t1):.7g}+{5*fz:.7g}*(time-{t2:.6g})))'
    gt = np.linspace(0, fin, 200); gr = np.interp(gt, [t1, t1 + T, t2, t2 + T], [0, 90, 90, 135])
    c = f'Bq b_vel 0 V=45*sin(6.2831853*{fase})\n' + ''.join(pwl(s, f'b_{s.lower()}', gt, mg.veleta(s, gr)) for s in 'ABCD')
    d = ng(c, ['v(ventana)', 'v(xu3.cuenta)', 'v(vdd)', 'i(vbatt)'] + VDIR, f'{fin:.6g}', '200u', {'giro': f'{GIRO(T - .0007):.6f}', 'ibar': IBAR})
    s = flancos(d, 'v(ventana)'); filas = []
    for a in s[1:]:
        g = float(np.interp(a, gt, gr)); txt, _ = letras(d, a - 2 * SCAN * 5e-6 / IBAR - 2e-3, a - 2e-3)
        j = np.searchsorted(d['t'], min(a + 2e-3, d['t'][-1]))
        filas.append([float(a), 5.0 if a < t1 or a > t2 else 15.0, round(float(d['v(xu3.cuenta)'][j])) / 10, int(g), txt.strip()])
        cumple('?' not in txt and (txt == RUMBOS[int((g + 22.5) // 45) % 8] or abs((g + 22.5) % 45 - 22.5) > 14), f'sistema a {a:.2f} s: "{txt}" con la veleta a {g:.0f}°')
    ult = [x for x in filas if x[0] < t1][-1], [x for x in filas if x[0] < t2][-1], filas[-1]
    for x in ult: cumple(abs(x[2] - x[1]) <= .15, f'sistema a {x[0]:.2f} s: {x[2]} en vez de {x[1]} m/s')
    sube = next(x[0] for x in filas if x[0] > t1 and abs(x[2] - 15) <= .15) - t1; baja = next(x[0] for x in filas if x[0] > t2 and abs(x[2] - 5) <= .15) - t2
    cumple(max(sube, baja) < 2 * T, f'respuesta: {sube:.2f} s al subir y {baja:.2f} s al bajar')
    guarda('sistema', ['t_s', 'viento_m_s', 'lectura_m_s', 'rumbo_grados', 'letras'], filas)
    R['sistema'] = dict(T=T, sube_s=sube, baja_s=baja, corriente_mA=-media(d, 'i(vbatt)', T, fin) * 1e3, primera_ventana=float(s[1] - s[0]) / T)

def kicad():
    """Mismas piezas, valores y conexiones en ngspice y en el esquemático de KiCad."""
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', f'{d}/n.xml', SCH], check=True, capture_output=True); x = ET.parse(f'{d}/n.xml').getroot()
    val = {c.get('ref'): c.findtext('value') for c in x.iter('comp')}; K = {}; ALIAS = {'gnd': '0', '+5v': 'vdd'}
    for n in x.iter('net'):
        nom = n.get('name').lstrip('/').lower(); nom = 'nc' if nom.startswith('unconnected') else ALIAS.get(nom, nom)
        for p in n.findall('node'): K.setdefault(p.get('ref'), {})[p.get('pin')] = nom
    S, H = {}, {}                            # H: sensores, que se conectan con cables a J2 ... J6
    for b in ('alimentacion', 'velocidad', 'direccion'):
        for l in open(f'{AQUI}/{b}.inc'):
            f = l.split()
            if not f or l[0] in '*.': continue
            ref = f[0][1:] if f[0][0] == 'X' else f[0]; (H if ref[0] == 'H' else S)[ref] = (f[1:-1], f[-1])
    num = lambda s: (lambda m: float(m[1]) * {'': 1, 'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'k': 1e3, 'M': 1e6, 'meg': 1e6}[m[2]])(re.match(r'([\d.]+)\s*(meg|[pnukM]?)', s.replace(',', '.')))
    for ref, (nod, v) in S.items():
        if not cumple(ref in K, f'{ref} no está en el esquemático'): continue
        # diodo sencillo: en KiCad el pin 1 es el cátodo
        ped = {'1': nod[1], '2': nod[0]} if v == 'B5819W' else {str(i + 1): n for i, n in enumerate(nod)}
        dif = {p: (n, K[ref].get(p, 'nc')) for p, n in ped.items() if K[ref].get(p, 'nc') != ('nc' if n.startswith('nc_') else n)}
        cumple(not dif, f'{ref}: diferencias SPICE/KiCad {dif}')
        if ref[0] in 'RC' and ref[1].isdigit(): cumple(abs(num(val[ref]) / num(v) - 1) < 1e-6, f'{ref}: {v} en SPICE y {val[ref]} en KiCad')
        if ref.startswith('RN'): cumple(val[ref].split()[-1] == v[3:], f'{ref}: {v} y {val[ref]}')
    extra = sorted(r for r in K if r not in S); cumple(extra == [f'J{k}' for k in range(1, 8)], f'piezas sin simular: {extra}'); cumple(K.get('J1') == {'1': 'vbat', '2': '0', '3': '0'}, f"J1: {K.get('J1')}")
    # cada sensor va pata a pata con su conector: 1 = +5 V, 2 = GND, 3 = salida
    for k, h in enumerate(('HV', 'HA', 'HB', 'HC', 'HD'), 2): cumple(K.get(f'J{k}') == dict(zip('123', H[h][0][:3])), f"J{k}: {K.get(f'J{k}')} y {h}: {H[h][0][:3]}")
    cumple(K.get('J7') == {'1': 'ventana', '2': '0', '3': 'cal_f'}, f"J7: {K.get('J7')}")
    R['kicad'] = dict(comparados=len(S), solo_kicad=extra)


ENSAYOS = [imanes, ventana, velocidad, calibracion, display, direccion, alimentacion, sistema, kicad]
if __name__ == '__main__':
    os.makedirs(RES, exist_ok=True); pedidos = sys.argv[1:]; j = f'{RES}/resumen.json'
    for e in ENSAYOS:
        if pedidos and e.__name__ not in pedidos: continue
        t0, n0, f0 = time.time(), N[0], len(FALLOS); print(f'{e.__name__}...', flush=True); e()
        n, m = N[0] - n0, N[0] - n0 - (len(FALLOS) - f0); R[e.__name__]['cumplen'] = [m, n]
        print(f'   {m} de {n} comprobaciones, {time.time()-t0:.1f} s', flush=True)
    with open(j, 'a+') as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); t = f.read(); todo = json.loads(t) if t and pedidos else {}
        todo.update(json.loads(json.dumps(R, default=float))); f.seek(0); f.truncate(); json.dump(todo, f, indent=1, ensure_ascii=False)
    print(f'\nTotal: {N[0]-len(FALLOS)} de {N[0]} comprobaciones cumplen.')
    sys.exit(bool(FALLOS))
