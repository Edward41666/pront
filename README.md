# Loja de Extensões PT-BR

Repositório de extensões em português para **Mihon** (e forks do Tachiyomi), no formato de repositório de extensões do app. Reúne **31 fontes pt-BR**: as 22 da loja original e **9 exclusivas que não existem no keiyoushi**, como complemento ao catálogo dele. Publica sozinho via GitHub Actions + GitHub Pages.

**URL do repositório:**

```
https://edward41666.github.io/pront/index.min.json
```

É essa URL que você cola no Mihon.

---

## 1. Publicar a loja (uma vez)

1. Crie um repositório no GitHub (pode ser privado? não — o Mihon precisa acessar a URL pública; use público).
2. Envie o conteúdo desta pasta para a branch `main`.
3. Em **Settings → Actions → General**, permita a execução de workflows.
4. Em **Settings → Pages**, defina **Source: GitHub Actions**.
5. Configure a assinatura — **obrigatório**, veja a seção abaixo.
6. Faça um push na `main` e acompanhe a aba **Actions**. No fim do workflow, a loja está no ar.

Sem a chave de assinatura o build usa o debug keystore do runner: cada execução gera uma assinatura diferente e o Mihon **recusa a instalação** — o app valida o SHA-256 do certificado do APK contra o `signingKeyFingerprint` do `repo.json`. Gere a chave antes do primeiro build de verdade.

### Assinatura estável

```bash
tools/setup_signing.sh
```

O script gera `signingkey.jks` (fora do controle de versão) e imprime os 4 secrets para configurar em **Settings → Secrets and variables → Actions**:

| Secret | Valor |
|---|---|
| `SIGNING_KEY` | `signingkey.jks` em base64 |
| `ALIAS` | alias da chave (`loja`) |
| `KEY_STORE_PASSWORD` | senha do keystore |
| `KEY_PASSWORD` | senha da chave |

O workflow extrai o SHA-256 do certificado direto do keystore e o `tools/publish_store.py` grava em `repo.json`. Para builds locais, exporte `SIGNING_KEY_FINGERPRINT` (hex minúsculo, sem dois-pontos) ou deixe `signingkey.jks`, `ALIAS` e `KEY_STORE_PASSWORD` no ambiente que o script lê com `keytool`.

Faça backup do `signingkey.jks`. Trocar a chave quebra as atualizações já instaladas.

## 2. Usar no Mihon

1. **Mais → Configurações → Navegar → Lojas de extensões**.
2. Toque em **+**.
3. Cole `https://edward41666.github.io/pront/index.min.json` (precisa terminar em `/index.min.json`).
4. Abra a listagem de extensões, instale as que quiser.

O Mihon novo busca o `index.min.json` e, em seguida, o `repo.json` (metadados + fingerprint da chave). O index.min.json é o formato legado, ainda aceito pelo Mihon e pelos forks; a instalação só é liberada se o APK estiver assinado com a chave cujo SHA-256 está no `repo.json`. Se o fingerprint não bater, o app mostra o erro "Extension isn't signed with the key of ...". O formato foi conferido contra o código-fonte do Mihon v0.19.9 (repo.json + index legado) e v0.21.3 (validação de assinatura na instalação).

## 3. Fontes incluídas (31)

As 9 últimas linhas marcadas com **†** são exclusivas desta loja — não estão no keiyoushi.

| Extensão | Site | Motor |
|---|---|---|
| AuraToons **†** | auratoons.com | dedicada |
| Blitz Toons | blitztoons.com | dedicada |
| BRScans | brscans.vercel.app | dedicada |
| Duo Scans | duoscanlators.blogspot.com | zeistmanga |
| Fleur Blanche | squadxfbs.com | madara |
| FlowerManga.net | flowermangas.net | madara |
| GALAX Scans | galaxscanlator.blogspot.com | zeistmanga |
| GoMangas **†** | gomangas.com | dedicada |
| Hipertoon | hipertoon.com | hiper |
| HQ Now! | hq-now.com | dedicada |
| Leitor de Mangas | leitordemangas.com | aurora |
| Leitura Manga | leituramanga.net | dedicada |
| Ler 999 | ler999.blogspot.com | zeistmanga |
| Ler Mangá Online **†** | lermangaonline.com.br | dedicada |
| Lura Toon | luratoons.net | dedicada |
| ManHQ **†** | manhq.com.br | dedicada |
| Manga Livre.to | mangalivre.to | madara |
| Manga NXY | manganyx.com | aurora |
| Manga Online TV **†** | mangaonline.tv | dedicada |
| Mangá Verde **†** | mangaverde.net | dedicada |
| NeoToons **†** | neotoons.com.br | dedicada |
| OneReader | onereader.net | dedicada |
| Reino Mangá **†** | reinomanga.com.br | dedicada |
| Saikai Scan | housesaikai.net | dedicada |
| Suki Mangás **†** | sukimangas.com | dedicada |
| SuperHQ | superhq.net | dedicada |
| TaimuMangas | beta.taimumangas.com | dedicada |
| Tia Manhwa | tiamanhwa.com | madara |
| ToonLivre | toonlivre.net | dedicada |
| ToonBr | beta.toonbr.com | dedicada |
| Tsundoku Traduções | tsundoku.com.br | mangathemesia |

Todas são `pt-BR`. Extensões marcadas como `MIXED` no metadata saem como seguras no índice legado; use `python3 tools/publish_store.py --mixed-nsfw` se quiser marcá-las como NSFW.

O código das extensões foi derivado de [keiyoushi/extensions-source](https://github.com/keiyoushi/extensions-source) (commit `845bdca`, Apache-2.0) e das 9 fontes novas de [Jhoorodre/seanime-provider](https://github.com/Jhoorodre/seanime-provider) (fork de awerkori/fonte-extensoes, Apache-2.0), e continua sob a mesma licença. Créditos no `NOTICE`.

## 4. Adicionar uma fonte nova

Dentro desta pasta:

```bash
# fonte em cima de um tema multisrc existente (madara, zeistmanga, aurora...)
python3 ext-bootstrap.py -n "Nome da Fonte" -l pt-BR -u https://site.com -m madara

# fonte totalmente dedicada (ParsedHttpSource/KeiSource puro)
python3 ext-bootstrap.py -n "Nome da Fonte" -l pt-BR -u https://site.com
```

O script cria `src/pt/<nome>/` com `build.gradle.kts`, manifesto e um esqueleto de source em `src/eu/kanade/tachiyomi/extension/pt/<nome>/`. Edite o `.kt` e, se o site não for o tema padrão, ajuste seletores/URLs. Módulos multisrc normalmente só precisam declarar o tema; sites que fogem do padrão podem sobrescrever métodos.

Detalhes do formato do `keiyoushi { ... }` estão nos módulos existentes — copie um deles.

Também dá para copiar módulos mantidos do upstream:

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/keiyoushi/extensions-source /tmp/up
git -C /tmp/up sparse-checkout set src/pt lib lib-multisrc
cp -r /tmp/up/src/pt/<modulo> src/pt/
```

## 5. Estrutura

```
src/pt/<site>/                 # um módulo por extensão
  build.gradle.kts             # metadata (nome, versão, tema, fonte)
  res/mipmap-*/ic_launcher.png # ícone
  src/eu/kanade/tachiyomi/extension/pt/<site>/
lib/                           # utilitários compartilhados
lib-multisrc/                  # temas base (madara, zeistmanga, aurora, ...)
core/ stub/ compiler/          # runtime, API e gerador de código das extensões
common/                        # manifesto/proguard compartilhados
tools/publish_store.py         # monta index.min.json, repo.json, ícones e APKs
tools/setup_signing.sh         # keystore de assinatura
.github/workflows/build.yml    # CI: compila, publica no Pages
```

O Pages serve `public/` com `index.min.json`, `repo.json`, `apk/` e `icon/`. O `repo.json` carrega o nome da loja e o SHA-256 do certificado de assinatura; é ele que o Mihon usa para validar cada APK.

O build usa: Gradle 9.9, AGP 9.5, Kotlin 2.4, Java 25 (configurado no workflow).

## 6. Manutenção

- Fontes quebram quando o site muda o HTML. O build continua passando (é compilação, não scraping); a correção é no seletor do `.kt`.
- Para atualizar uma extensão do upstream, recopie o diretório do módulo e ajuste o `name`/`versionCode` se necessário.
- Cada `assembleRelease` gera `build/keiyoushi-source-info.json`; é dele que o índice é montado.

## Licença

Apache-2.0. Veja `LICENSE`. Base de código herdada de Keiyoushi Extensions / Tachiyomi Extensions; créditos em `NOTICE`.
