# Hinário no Violão

App web que ensina hinos no violão em estilo **fingerstyle**: toca o arranjo, mostra a tablatura rolando e uma mão no braço do violão com os dedos numerados.

Cada hino (480 no total) foi arranjado automaticamente a partir da partitura em 4 vozes (`.mxl`):

- **Melodia** (soprano) nas cordas agudas, em casas baixas.
- **Baixo na tônica** do acorde nos tempos fortes.
- **Notas do acorde nos contratempos**, de preferência em cordas soltas.
- **Baixos de passagem** antes de cada troca de tônica.
- **Acordes simples de 1ª posição** (C, D, E, G, A, Am, Em, Dm, G7, C7, D7, A7, E7, B7). O tom é adaptado para ficar perto da 1ª casa; quando possível, o app oferece o capotraste para voltar ao tom original.
- **Mão que mantém o formato do acorde**: a tônica fica sempre pressionada e só os dedos necessários saem para fazer a melodia.

No app: velocidade 0,6×/0,8×/1×, repetir, letra por sílaba, mostrar/ocultar a mão, inverter as cordas e cores por corda ou por dedo.

## Rodar

O app busca os dados com `fetch`, então precisa de um servidor (abrir o arquivo direto não funciona):

```bash
python3 -m http.server 8000
# abra http://localhost:8000
```

Para publicar, ative o **GitHub Pages** (Settings → Pages → Deploy from a branch → `main` / root). Não há etapa de build.

O áudio só começa depois de tocar em ▶ (regra dos navegadores). As fontes vêm do Google Fonts; sem internet o app usa fontes do sistema.

## Estrutura

```
index.html        app completo (HTML, CSS e JS em um só arquivo)
data/             hinos já arranjados (index.json + hinos-0..11.json)
src/
  mxparse.py      leitor de MusicXML compactado (.mxl)
  arrange.py      análise das 4 vozes, escolha de acordes e tom
  finger.py       arranjo fingerstyle, digitação e poses da mão
  build_data.py   gera data/ a partir dos .mxl
mxl/              coloque aqui os .mxl e o index.json dos hinos
```

## Regerar os dados

Coloque em `mxl/` os arquivos `001.mxl … 480.mxl` e o `index.json` (lista com `n`, `file`, `title`, `author`), depois:

```bash
python3 src/build_data.py
```

Só usa a biblioteca padrão do Python 3. Também é possível apontar outra pasta: `HINOS_DIR=/caminho python3 src/build_data.py`.

## Observações

- Acordes, tom e digitação são calculados por regras e podem divergir do que um violonista escolheria em algum trecho.
- O app toca cada hino uma vez, sem seguir os sinais de repetição e as casas 1 e 2 da partitura (use "Repetir").
- Os dados em `data/` contêm melodia e letra dos hinos. Confirme os direitos antes de tornar o repositório público.
