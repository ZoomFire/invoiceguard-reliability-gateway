#!/bin/sh
set -eu

if [ -n "${MOCK_PROVIDER_HOSTPORT:-}" ]; then
  export MOCK_PROVIDER_BASE_URL="http://${MOCK_PROVIDER_HOSTPORT}"
fi
if [ -n "${INVOICEGUARD_API_HOSTPORT:-}" ]; then
  export INVOICEGUARD_WEBHOOK_URL="http://${INVOICEGUARD_API_HOSTPORT}/api/v1/webhooks/mock-provider"
fi

if [ "${CHOWN_DATA_DIR:-0}" = "1" ]; then
  mkdir -p /app/.local
  chown -R invoiceguard:invoiceguard /app/.local
fi

exec gosu invoiceguard "$@"
