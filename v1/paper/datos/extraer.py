"""Lee las conexiones y los valores directamente de los diseños de Proteus (.pdsprj).

Es la parte de Proteus del extractor del artículo del mezclador, con los generadores de reloj añadidos.
"""
import re, struct, zipfile

# ---------- Proteus: registros binarios de ROOT.DSN ----------
def _pines(cdb):
    """{ref: [nombres de pin en orden]} a partir de ROOT.CDB"""
    res = {}
    for m in re.finditer(rb'[\x02-\x05](?=[A-Z])', cdb):
        L = m.group()[0]; p = m.end(); ref = cdb[p:p + L]; p += L
        if not re.fullmatch(rb'[A-Z]+\d+', ref): continue
        n = int.from_bytes(cdb[p:p + 4], 'little'); p += 4
        if not 1 <= n <= 20: continue
        pines = []
        for _ in range(n):
            par = []
            for _ in range(2):
                l = cdb[p]; par.append(cdb[p + 1:p + 1 + l]); p += 1 + l
            if any(len(q) > 6 or not all(32 <= c < 127 for c in q) for q in par): break
            pines.append(par[0].decode())
        if len(pines) == n: res.setdefault(ref.decode(), pines)
    return res

def _texto(b):
    """Último texto con prefijo de longitud (0xFF, longitud, caracteres)."""
    for m in reversed(list(re.finditer(rb'(?s)\xff(?=([\x01-\x1e]))', b))):
        t = b[m.end() + 1:m.end() + 1 + m.group(1)[0]]
        if len(t) == m.group(1)[0] and all(32 <= c < 127 for c in t): return t.decode()
    return ''

def netlist_proteus(ruta):
    """Lista de (ref, valor, símbolo, {pin: nodo}); los nodos con nombre usan su etiqueta."""
    z = zipfile.ZipFile(ruta); d = z.read('ROOT.DSN'); pin = _pines(z.read('ROOT.CDB'))
    malla = lambda x, y: x % 12700 == 0 and y % 12700 == 0 and abs(x) < 4e7 and abs(y) < 4e7
    u32 = lambda p: struct.unpack_from('<I', d, p)[0]; xy = lambda p: struct.unpack_from('<ii', d, p)
    cable, etiq = {}, {}
    for m in re.finditer(rb'WIRE\0(\0\0|\x01\0\xff[\x01-\x10])', d):
        j = m.start(); ini = d.rfind(b'\xc0\x9e\0\0\0\x40', j - 60, j)
        if ini < 0: continue
        if d[j + 5]:
            nom = d[j + 9:j + 9 + d[j + 8]].decode('latin1').upper(); k = d.find(b'WIRE LABEL', j, j + 90) + 15
        else: nom, k = None, j + 7
        n = struct.unpack_from('<H', d, k)[0]
        if not 2 <= n <= 60: continue
        pts = [xy(k + 2 + 8 * i) for i in range(n)]
        if all(malla(*p) for p in pts):
            cable[ini - 6] = pts
            if nom: etiq[ini - 6] = nom
    par = {}
    def f(a):
        par.setdefault(a, a)
        while par[a] != a: a = par[a]
        return a
    def une(a, b): par[f(a)] = f(b)
    for w, pts in cable.items(): une(pts[0], pts[-1]); une(('w', w), pts[0])
    for w, nom in etiq.items(): une(('w', w), ('e', nom))
    ini = min(min(cable) - 3000, d.find(b'ISIS CIRCUIT FILE'))
    def destino(t):
        if t in cable: return ('w', t)
        for k in (0, 1, 2):
            if t + 9 + k <= len(d) and d[t + k] == 1 and malla(*xy(t + k + 1)): return xy(t + k + 1)
    for m in re.finditer(rb'\$TER(GROUND|INPUT|OUTPUT)|\$DCGEN|\$DCLOCK|\$PULSEGEN', d[ini:]):
        p = ini + m.start(); k = re.compile(rb'(TERMINAL|GENERATOR) LABEL').search(d, p, p + 400)
        if not k: continue
        if m.group() == b'$TERGROUND': nom = 'GND'
        elif m.group() in (b'$DCLOCK', b'$PULSEGEN'):
            v = re.search(rb'\{(CLOCK|FREQ)=([\d.]+)\}', d[k.end():k.end() + 260]); nom = 'RELOJ' + v.group(2).decode() + 'Hz'
        elif m.group() == b'$DCGEN':
            v = re.search(rb'\{VALUE=([^}]*)\}', d[k.end():k.end() + 260]); nom = v.group(1).decode() + 'V'
        else: nom = re.search(rb'Q\d', d[p:k.start()]).group().decode()
        for q in range(k.end(), k.end() + 330):
            t = u32(q); g = ('w', t) if t in cable else destino(t) if ini < t < len(d) - 20 else None
            if g: une(g, ('e', nom)); break
    ids = {}
    def nodo(t):
        r = f(t)
        for a in list(par):
            if a[0] == 'e' and f(a) == r: return a[1]
        return ids.setdefault(r, f'n{len(ids) + 1}')
    res = []
    for m in re.finditer(rb'(?s)(?=([\x01-\x28])\x00([\x02-\x14]))', d[ini:]):
        p = ini + m.start(); n, L = d[p], d[p + 2]; sim = d[p + 3:p + 3 + L]; q = p + 3 + L
        if not re.fullmatch(rb'[A-Z0-9$][A-Za-z0-9_\-$ ]+', sim) or not malla(*xy(q)): continue
        if d.rfind(b'PROPERTIES', p - 300, p) < 0: continue
        ctx = d[max(ini, p - 700):p]; c = ctx.rfind(b'COMPONENT ID'); a = ctx[:c]; a = a[:a.rfind(b'Default Font')]
        ref = _texto(a); v = ctx[c + 12:ctx.rfind(b'COMPONENT VALUE')]; val = _texto(v[:v.rfind(b'Default Font')])
        nom = pin.get(ref) if len(pin.get(ref, [])) == n else None
        con = {}
        for k in range(n):
            t = u32(q + 25 + 4 * k)
            if t: con[(nom[k] if nom and nom[k] else str(k))] = nodo(destino(t))
        res.append((ref, val, sim.decode(), con))
    return res

if __name__ == '__main__':
    import os
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Diseños finales')
    for a in ('Velocidad/Anemómetro_V4', 'Dirección/Direcciones'):
        print('\n==', a)
        for c in netlist_proteus(f'{base}/{a}.pdsprj'): print(*c)
