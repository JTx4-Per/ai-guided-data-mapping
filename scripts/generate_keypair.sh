#!/usr/bin/env bash
# Generate an RSA key pair for Snowflake key-pair JWT auth.
# The private key stays on the application host; the public key is registered
# on the AGDM_SVC_USER via the GRANT script.
#
# Usage:  ./scripts/generate_keypair.sh ./secrets/agdm
# Outputs:
#   ./secrets/agdm_rsa_key.p8       (PKCS#8 private key)
#   ./secrets/agdm_rsa_key.pub      (matching public key, base64 PEM body)

set -euo pipefail

PREFIX="${1:-./secrets/agdm}"
mkdir -p "$(dirname "${PREFIX}")"

PRIV="${PREFIX}_rsa_key.p8"
PUB="${PREFIX}_rsa_key.pub"

openssl genrsa 2048 \
  | openssl pkcs8 -topk8 -inform PEM -outform PEM -nocrypt -out "${PRIV}"
openssl rsa -in "${PRIV}" -pubout -out "${PUB}"

chmod 600 "${PRIV}"
echo "Wrote ${PRIV} (mode 600) and ${PUB}"
echo
echo "Register the public key on the Snowflake user:"
echo "  ALTER USER AGDM_SVC_USER SET RSA_PUBLIC_KEY = '<paste body of ${PUB} without BEGIN/END lines>';"
