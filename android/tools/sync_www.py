#!/usr/bin/env python3
"""Copia o app web (index.html + data/) para app/src/main/assets/www.

Uso:  python3 tools/sync_www.py /caminho/do/repositorio-web
O repositório web é o que tem index.html e a pasta data/ (hinario-violao.zip -> repo/).
Remove o link do Google Fonts: o app Android roda 100% offline com as fontes do sistema.
"""
import os, re, shutil, sys

src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'src', 'main', 'assets', 'www')
html = open(os.path.join(src, 'index.html'), encoding='utf8').read()
html = re.sub(r'<link[^>]*fonts\.googleapis\.com[^>]*>\s*', '', html)
html = re.sub(r'<link[^>]*(?:rel="manifest"|rel="icon"|rel="apple-touch-icon")[^>]*>\s*', '', html)  # PWA não é usado dentro do app
shutil.rmtree(dst, ignore_errors=True)
os.makedirs(os.path.join(dst, 'data'))
open(os.path.join(dst, 'index.html'), 'w', encoding='utf8').write(html)
for f in os.listdir(os.path.join(src, 'data')):
    if f.endswith('.json'):
        shutil.copy(os.path.join(src, 'data', f), os.path.join(dst, 'data', f))
print('www atualizado:', len(os.listdir(os.path.join(dst, 'data'))), 'arquivos de dados')
