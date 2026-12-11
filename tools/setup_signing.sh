#!/usr/bin/env bash
# Gera o keystore de assinatura da loja e mostra os secrets para o GitHub.
#
# Rode UMA vez:
#     tools/setup_signing.sh
#
# Depois configure em GitHub -> Settings -> Secrets and variables -> Actions:
#     SIGNING_KEY         -> conteúdo do signingkey.jks em base64 (impresso abaixo)
#     ALIAS               -> alias da chave
#     KEY_STORE_PASSWORD  -> senha do keystore
#     KEY_PASSWORD        -> senha da chave
#
# Guarde o signingkey.jks: a mesma chave precisa assinar todas as versões,
# senão o Android recusa atualizar a extensão instalada.

set -euo pipefail
cd "$(dirname "$0")/.."

if [ -f signingkey.jks ]; then
    echo "signingkey.jks já existe — abortando para não sobrescrever a chave." >&2
    echo "Apague o arquivo manualmente se quiser gerar outra (atualizações vão quebrar)." >&2
    exit 1
fi

if ! command -v keytool >/dev/null 2>&1; then
    echo "keytool não encontrado. Instale um JDK (pkg install openjdk-21 no Termux)." >&2
    exit 1
fi

rand_hex() {
    if command -v openssl >/dev/null 2>&1; then
        openssl rand -hex 16
    else
        od -An -N16 -tx1 /dev/urandom | tr -d ' \n'
    fi
}

ALIAS="${ALIAS:-loja}"
STORE_PASS="$(rand_hex)"
KEY_PASS="$STORE_PASS"

keytool -genkeypair \
    -keystore signingkey.jks \
    -alias "$ALIAS" \
    -keyalg RSA \
    -keysize 4096 \
    -validity 36500 \
    -storepass "$STORE_PASS" \
    -keypass "$KEY_PASS" \
    -dname "CN=PT-BR Extension Store, O=PT-BR Extension Store, C=BR"

B64="$(base64 < signingkey.jks | tr -d '\n')"
FP="$(keytool -list -v -keystore signingkey.jks -storepass "$STORE_PASS" -alias "$ALIAS" \
    | sed -n 's/^.*SHA256: //p' | head -n1 | tr -d ':' | tr 'A-F' 'a-f')"

echo
echo "Keystore gerado: $(pwd)/signingkey.jks"
echo "Fingerprint SHA-256: $FP"
echo
echo "Configure estes 4 secrets em GitHub -> Settings -> Secrets and variables -> Actions:"
echo
echo "  SIGNING_KEY        = $B64"
echo "  ALIAS              = $ALIAS"
echo "  KEY_STORE_PASSWORD = $STORE_PASS"
echo "  KEY_PASSWORD       = $KEY_PASS"
echo
echo "O arquivo signingkey.jks está no .gitignore — faça backup dele fora do repositório."
