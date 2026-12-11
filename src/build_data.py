"""Gera data/index.json e data/hinos-N.json a partir dos arquivos .mxl da pasta mxl/.

Uso:  python3 src/build_data.py            (usa ./mxl)
      HINOS_DIR=/caminho/dos/mxl python3 src/build_data.py
Requer apenas Python 3 (biblioteca padrão).
"""
import os, sys, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arrange
from finger import build

D = arrange.D
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
CHUNK = 40

def main():
    idx = json.load(open(D + 'index.json', encoding='utf8'))
    hinos = []
    for it in idx:
        path = D + it['file']
        h = build(path)
        h['lyr'] = arrange.arrange(path)['lyr']
        h['n'], h['t'] = it['n'], it['title']
        hinos.append(h)
        print('ok', it['n'], it['title'])
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith('.json'): os.remove(os.path.join(OUT, f))
    index = []
    for ci in range(math.ceil(len(hinos) / CHUNK)):
        recs = []
        for h in hinos[ci * CHUNK:(ci + 1) * CHUNK]:
            recs.append(dict(n=h['n'], t=h['t'], ts=h['ts'], bpm=h['bpm'], okey=h['okey'], skey=h['skey'],
                             k=h['k'], cap=h['cap'], ms=h['ms'], ch=h['ch'], nt=h['nt'], pz=h['pz'],
                             lyr=h['lyr'], end=h['end']))
            index.append(dict(n=h['n'], t=h['t'], okey=h['okey'], skey=h['skey'], cap=h['cap'], c=ci))
        with open(os.path.join(OUT, 'hinos-%d.json' % ci), 'w', encoding='utf8') as f:
            f.write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in recs) + '\n]\n')
    with open(os.path.join(OUT, 'index.json'), 'w', encoding='utf8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in index) + '\n]\n')
    print('pronto:', len(hinos), 'hinos')

if __name__ == '__main__':
    main()
