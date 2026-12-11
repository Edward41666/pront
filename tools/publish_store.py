#!/usr/bin/env python3
"""Monta a loja (repositório Mihon) a partir dos APKs compilados.

Varre os módulos de extensão em src/<lang>/<site>/, lê o
build/keiyoushi-source-info.json gerado pelo assembleRelease, copia os APKs
para public/apk/ e os ícones para public/icon/, e escreve:

  public/index.min.json   -> índice legado (lista de extensões)
  public/index.json       -> mesmo índice, identado (debug)
  public/repo.json        -> metadata do repositório (formato novo do Mihon)
  public/index.html       -> página estática da loja (GitHub Pages)

Formato esperado pelo Mihon 2026+:
  - URL do repositório: <base>/index.min.json
  - o app busca <base>/repo.json (meta + signingKeyFingerprint)
  - o índice legado referencia "apk": "<arquivo>.apk" e o app prefixa /apk/
  - ícones em /icon/<pkg>.png
  - o fingerprint precisa ser o SHA-256 (hex minúsculo) do certificado que
    assina os APKs, senão a instalação é recusada.

O fingerprint vem da variável SIGNING_KEY_FINGERPRINT (o workflow extrai do
keystore) ou, na ausência dela, tenta ler de signingkey.jks com keytool.
Sem nenhum dos dois, grava "NO_SIGNING_KEY" e avisa.

Uso:
    python3 tools/publish_store.py
    python3 tools/publish_store.py --mixed-nsfw
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# ContentWarning no source-info.json: UNSPECIFIED=0, SAFE=1, MIXED=2, NSFW=3
SAFE, MIXED, NSFW = 1, 2, 3

STORE_NAME = "Loja de Extensões PT-BR"
STORE_SHORT = "PTBR"
NO_SIGNING_KEY = "NO_SIGNING_KEY"


def normalize_fingerprint(value: str) -> str:
    hexdigits = "".join(ch for ch in value.lower() if ch in "0123456789abcdef")
    return hexdigits


def fingerprint_from_keystore(root: Path) -> str | None:
    keystore = root / "signingkey.jks"
    if not keystore.exists():
        return None
    alias = os.environ.get("ALIAS", "loja")
    store_pass = os.environ.get("KEY_STORE_PASSWORD")
    if not store_pass:
        return None
    try:
        result = subprocess.run(
            [
                "keytool", "-list", "-v",
                "-keystore", str(keystore),
                "-storepass", store_pass,
                "-alias", alias,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"aviso: não foi possível ler o keystore: {error}", file=sys.stderr)
        return None
    for line in result.stdout.splitlines():
        if "SHA256:" in line:
            value = line.split("SHA256:", 1)[1].strip()
            normalized = normalize_fingerprint(value)
            if len(normalized) == 64:
                return normalized
    return None


def resolve_fingerprint(root: Path) -> str:
    env_value = os.environ.get("SIGNING_KEY_FINGERPRINT", "")
    if env_value.strip():
        normalized = normalize_fingerprint(env_value)
        if len(normalized) == 64:
            return normalized
        print("aviso: SIGNING_KEY_FINGERPRINT não parece SHA-256; ignorando", file=sys.stderr)

    from_keystore = fingerprint_from_keystore(root)
    if from_keystore:
        return from_keystore

    print(
        "aviso: sem fingerprint de assinatura — gravando NO_SIGNING_KEY. "
        "O Mihon 2026+ recusa instalar extensões que não casem com a chave do repositório.",
        file=sys.stderr,
    )
    return NO_SIGNING_KEY


def find_icon(root: Path, module: str, theme: str | None) -> Path | None:
    names = ["mipmap-xxxhdpi", "mipmap-xxhdpi", "mipmap-xhdpi", "mipmap-hdpi", "mipmap-mdpi"]
    module_dir = root / "src" / Path(*module.split(".")) / "res"
    candidates: list[Path] = [module_dir / name / "ic_launcher.png" for name in names]
    if theme:
        candidates += [root / "lib-multisrc" / theme / "res" / name / "ic_launcher.png" for name in names]
    candidates += [
        root / "core" / "src" / "main" / "res" / name / "ic_launcher.png" for name in names
    ]
    return next((path for path in candidates if path.exists()), None)


def collect(root: Path, mixed_is_nsfw: bool) -> tuple[list[dict], list[str]]:
    entries: list[dict] = []
    problems: list[str] = []
    seen_pkgs: set[str] = set()

    for info_file in sorted(root.glob("src/*/*/build/keiyoushi-source-info.json")):
        info = json.loads(info_file.read_text(encoding="utf-8"))
        pkg = info["packageName"]

        if pkg in seen_pkgs:
            problems.append(f"pacote duplicado: {pkg}")
            continue

        apk_dir = info_file.parent / "outputs" / "apk" / "release"
        apk = next(iter(sorted(apk_dir.glob("*.apk"))), None)
        if apk is None:
            problems.append(f"sem APK: {pkg}")
            continue

        sources = info.get("sources", [])
        if not sources:
            problems.append(f"sem fontes: {pkg}")
            continue

        cw = info.get("contentWarning", SAFE)
        nsfw = 1 if cw == NSFW or (cw == MIXED and mixed_is_nsfw) else 0

        seen_pkgs.add(pkg)
        entries.append(
            {
                "_apk": apk,
                "_icon": find_icon(root, info["module"], info.get("theme")),
                "name": info["name"],
                "pkg": pkg,
                "apk": apk.name,
                "lang": sources[0]["lang"],
                "code": int(info["versionCode"]),
                "version": str(info["versionName"]),
                "nsfw": nsfw,
                "sources": [
                    {
                        "name": source["name"],
                        "lang": source["lang"],
                        "id": int(source["id"]),
                        "baseUrl": source["baseUrl"],
                    }
                    for source in sources
                ],
            }
        )

    entries.sort(key=lambda entry: (entry["name"].casefold(), entry["pkg"]))
    return entries, problems


def build_html(entries: list[dict]) -> str:
    rows = []
    for entry in entries:
        site = entry["sources"][0]["baseUrl"]
        badge = ' <span class="tag">NSFW</span>' if entry["nsfw"] else ""
        rows.append(
            "<tr>"
            f'<td><a href="{html.escape(site)}">{html.escape(entry["name"])}</a>{badge}</td>'
            f"<td>{html.escape(entry['lang'])}</td>"
            f"<td>{html.escape(entry['version'])}</td>"
            f"<td>{len(entry['sources'])}</td>"
            "</tr>"
        )

    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(STORE_NAME)}</title>
<style>
:root {{ color-scheme: dark; }}
body {{ margin: 0; font: 15px/1.5 system-ui, sans-serif; background: #101418; color: #e6e6e6; }}
main {{ max-width: 780px; margin: 0 auto; padding: 32px 20px 64px; }}
h1 {{ font-size: 24px; margin: 0 0 4px; }}
p.sub {{ color: #9aa4ad; margin: 0 0 24px; }}
.repo {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
.repo input {{ flex: 1 1 320px; padding: 10px 12px; border-radius: 8px; border: 1px solid #2c353d; background: #141a20; color: #e6e6e6; font-family: ui-monospace, monospace; }}
button {{ padding: 10px 16px; border: 0; border-radius: 8px; background: #2e7d5b; color: #fff; cursor: pointer; }}
table {{ width: 100%; border-collapse: collapse; margin-top: 28px; }}
th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #222a31; }}
th {{ color: #9aa4ad; font-weight: 600; font-size: 13px; text-transform: uppercase; letter-spacing: .04em; }}
tbody tr:hover {{ background: #161d24; }}
a {{ color: #64b5f6; text-decoration: none; }}
.tag {{ font-size: 11px; background: #5a2e2e; color: #ffb3b3; padding: 1px 6px; border-radius: 4px; }}
ol {{ padding-left: 20px; color: #c7cdd3; }}
li {{ margin: 6px 0; }}
footer {{ margin-top: 40px; color: #6f7a84; font-size: 13px; }}
</style>
</head>
<body>
<main>
<h1>{html.escape(STORE_NAME)}</h1>
<p class="sub">Repositório de extensões em português para Mihon / Tachiyomi &middot; atualizado em {updated}</p>

<h2>Adicionar no Mihon</h2>
<ol>
<li>Abra <strong>Mais &rarr; Configurações &rarr; Navegar &rarr; Extensões</strong>.</li>
<li>Toque em <strong>Repositórios</strong> e depois no <strong>+</strong>.</li>
<li>Cole a URL abaixo e confirme.</li>
</ol>
<div class="repo">
<input id="repo-url" readonly value="">
<button onclick="navigator.clipboard.writeText(document.getElementById('repo-url').value)">Copiar</button>
</div>
<script>
const base = location.href.replace(/index\\.html.*$/, '').replace(/\\/?$/, '/');
document.getElementById('repo-url').value = base + 'index.min.json';
</script>

<table>
<thead><tr><th>Extensão</th><th>Idioma</th><th>Versão</th><th>Fontes</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>

<footer>{len(entries)} extensões no índice.</footer>
</main>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera o repositório Mihon (index.min.json + APKs).")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--out", type=Path, default=None, help="diretório de saída (padrão: <root>/public)")
    parser.add_argument(
        "--mixed-nsfw",
        action="store_true",
        help="marcar extensões MIXED como NSFW no índice legado",
    )
    parser.add_argument(
        "--website",
        default=None,
        help="URL do projeto exibida no repo.json (padrão: GITHUB_REPOSITORY ou 'https://github.com')",
    )
    args = parser.parse_args()

    root: Path = args.root.resolve()
    out: Path = (args.out or root / "public").resolve()

    entries, problems = collect(root, args.mixed_nsfw)
    if not entries:
        sys.exit("nenhuma extensão compilada encontrada — rode os assembleRelease antes")

    if out.exists():
        shutil.rmtree(out)
    (out / "apk").mkdir(parents=True)
    (out / "icon").mkdir()

    for entry in entries:
        apk: Path = entry.pop("_apk")
        icon: Path | None = entry.pop("_icon")
        shutil.copy2(apk, out / "apk" / apk.name)
        if icon is not None:
            shutil.copy2(icon, out / "icon" / f"{entry['pkg']}.png")
        else:
            print(f"aviso: sem ícone para {entry['pkg']}", file=sys.stderr)

    website = args.website or "https://github.com"
    repo_slug = os.environ.get("GITHUB_REPOSITORY")
    if not args.website and repo_slug:
        owner, _, repo = repo_slug.partition("/")
        website = f"https://{owner}.github.io/{repo}"

    fingerprint = resolve_fingerprint(root)

    (out / "index.json").write_text(
        json.dumps(entries, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out / "index.min.json").write_text(
        json.dumps(entries, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    (out / "repo.json").write_text(
        json.dumps(
            {
                "index_v2": None,
                "meta": {
                    "name": STORE_NAME,
                    "shortName": STORE_SHORT,
                    "website": website,
                    "signingKeyFingerprint": fingerprint,
                },
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (out / "index.html").write_text(build_html(entries), encoding="utf-8")

    for entry in entries:
        print(f"{entry['lang']:<6} {entry['name']:<28} code={entry['code']:<10} nsfw={entry['nsfw']}")

    if problems:
        print("\naviso: " + "; ".join(problems), file=sys.stderr)

    print(f"\n{len(entries)} extensões -> {out}")
    print(f"fingerprint: {fingerprint}")


if __name__ == "__main__":
    main()
