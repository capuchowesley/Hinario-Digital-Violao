# Hinário Fingerstyle

Aplicativo para aprender hinos no violão (fingerstyle): tablatura rolando com linha de reprodução, braço do violão
mostrando as notas que estão soando (cordas soltas como `0`), áudio do arranjo, letra sincronizada e gravação de vídeo da tela.
480 hinos arranjados automaticamente a partir de partituras MusicXML.

Três formas de usar, todas a partir deste repositório:

| Versão | Como |
|---|---|
| **Site / PWA instalável** | GitHub Pages (raiz do repositório). No Chrome/Android: menu → *Instalar app* ou o botão **⤓ Instalar app**. No iPhone: Safari → Compartilhar → *Adicionar à Tela de Início*. Funciona offline depois da primeira visita. |
| **APK** (instalação direta) | GitHub Actions → *Android (APK e AAB)* → artefato `hinario-fingerstyle-apk`. Veja `android/LEIA-ME-APK.md`. |
| **AAB** (Google Play) | Mesmo workflow → artefato `hinario-fingerstyle-aab`. Precisa da chave de assinatura (instruções no mesmo arquivo). |

## Estrutura

    index.html            app (HTML + CSS + JS em um arquivo)
    manifest.webmanifest  PWA: nome, ícones, cores
    sw.js                 service worker (offline). Aumente VERSION a cada publicação
    icons/, favicon.ico   ícones do PWA (192, 512, maskable, Apple) e capturas para a instalação
    data/                 hinos já arranjados (index.json + hinos-0..11.json)
    docs/privacidade.html política de privacidade (exigida pela Play Store)
    android/              projeto Android (APK/AAB), ícones, materiais da loja
    .github/workflows/    build automático do APK e do AAB
    src/ e mxl/           gerador dos dados a partir das partituras .mxl

## PWA — publicar no GitHub Pages

*Settings → Pages → Deploy from a branch → main / (root)*. O arquivo `.nojekyll` já está incluso.
Ao mudar o app, aumente `VERSION` em `sw.js` para os aparelhos receberem a atualização.

## Regerar os dados dos hinos

Coloque os `.mxl` em `mxl/` (não são versionados) e rode:

    HINOS_DIR=mxl/ python3 -I src/build_data.py

## Aviso

Confirme que você tem direito de distribuir as letras e músicas dos hinos antes de publicar em lojas.
