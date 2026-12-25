# Hinário Fingerstyle — projeto Android (APK e AAB)

Aplicativo Android que embute o app web, 100% offline e sem permissões.

| | |
|---|---|
| Pacote | `br.com.hinario.violao` |
| Android | 10 ou mais novo (minSdk 29) · alvo **Android 16 / API 36** (exigência atual da Google Play) |
| Ferramentas | JDK 17 · Gradle 8.11.1 (wrapper incluso) · Android Gradle Plugin 8.9.1 · compileSdk 36 |
| Saídas | **APK** (instalar direto, lojas alternativas, testes) e **AAB** (Google Play) |
| Vídeos gravados | galeria, pasta Filmes/Hinario Fingerstyle |

## 1. Gerar pelo GitHub (recomendado, sem instalar nada)

O workflow `.github/workflows/android.yml` (na raiz do repositório) copia o site para dentro do app, compila e
guarda o **APK** e o **AAB** em *Actions → execução → Artifacts*. Roda sozinho a cada envio que mude `android/`,
`index.html` ou `data/`, ou manualmente em *Actions → Android (APK e AAB) → Run workflow*.

O `versionCode` é o número da execução (sempre cresce, como a Play exige). O nome da versão pode ser digitado ao rodar manualmente.

## 2. Chave de assinatura (obrigatória para a Play Store)

A Play recusa AAB assinado com a chave de debug. Crie uma chave **uma vez** e guarde-a com cuidado (e uma cópia de segurança):

    keytool -genkeypair -v -keystore release.jks -alias hinario -keyalg RSA -keysize 2048 -validity 10000

No GitHub: *Settings → Secrets and variables → Actions → New repository secret*:

| Secret | Valor |
|---|---|
| `KEYSTORE_BASE64` | saída de `base64 -w0 release.jks` |
| `KEYSTORE_PASSWORD` | senha do keystore |
| `KEY_ALIAS` | `hinario` |
| `KEY_PASSWORD` | senha da chave |

Com os secrets, o workflow assina APK e AAB sozinho. Sem eles, sai com a chave de debug (o APK instala; o AAB não serve para a Play).

Compilando no seu computador, crie `android/keystore.properties` (já está no `.gitignore`):

    storeFile=release.jks
    storePassword=SUA_SENHA
    keyAlias=hinario
    keyPassword=SUA_SENHA

## 3. Compilar no computador

Requer JDK 17 e Android SDK 36 (`ANDROID_HOME`). Na pasta `android/`:

    python3 tools/sync_www.py ..                 # copia index.html + data/ do site
    ./gradlew :app:assembleRelease               # app/build/outputs/apk/release/app-release.apk
    ./gradlew :app:bundleRelease                 # app/build/outputs/bundle/release/app-release.aab
    # opções: -PversionCode=2 -PversionName=1.1

Ou abra a pasta `android/` no Android Studio (*File → Open*) e use *Build → Generate Signed App Bundle / APK*.

## 4. Publicar na Google Play

1. Crie a conta de desenvolvedor e o app no Play Console.
2. Ative o **Play App Signing** e envie o `.aab` (primeiro em *Teste interno*).
3. Ficha da loja: textos em `store/listing-pt-BR.md`, ícone `store/icon-512.png`, gráfico `store/feature-graphic-1024x500.png`, capturas em `store/screenshots/`.
4. Política de privacidade: publique `docs/privacidade.html` pelo GitHub Pages e use o endereço (ajuste o nome de usuário no endereço).
5. Preencha *Segurança dos dados*, *Classificação de conteúdo* e *Público-alvo* (respostas sugeridas no arquivo da ficha).
6. Contas de desenvolvedor pessoais novas precisam de teste fechado (grupo de testadores por um período) antes da produção. Confira as regras atuais no Play Console.
7. Direitos autorais: confirme que você pode distribuir as letras e músicas dos hinos nas lojas.

## 5. Atualizar o app

Mudou o site (`index.html`, `data/`)? Basta enviar ao GitHub: o workflow gera novos APK/AAB. Para atualizar a
loja, envie o novo AAB (o `versionCode` sobe sozinho). Mudou o nome da versão? Use `-PversionName` ou o campo do workflow.

## Como funciona

- `MainActivity.java`: WebView que serve os arquivos de `assets/www` em `https://appassets.androidplatform.net`
  (origem segura: `fetch`, Web Audio e `MediaRecorder` funcionam). Links externos abrem no navegador.
- Tela cheia do Android 15/16 (edge-to-edge) tratada com margens para barras, câmera e teclado; Voltar fecha a janela aberta antes de sair
  (compatível com o gesto de voltar previsto).
- Ao sair da tela, a música e a gravação pausam. Tela fica ligada enquanto o app está aberto. Rotação travada em retrato em celulares.
- Salvar vídeo: o JavaScript envia o arquivo em partes para `AndroidBridge`, que grava na galeria (MediaStore, sem permissão).
- `app/src/main/assets/www/` não é versionado: é gerado por `tools/sync_www.py`.
