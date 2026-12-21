#!/usr/bin/env bash
# Runs a beta key through real Moonbase via POST <api-base>/v1/activate, the same calls STOG makes.
# Ported from the staging stack (stog-activation deploy/scripts), so one script checks both.
#
#   acceptance-moonbase.sh <key> <api-base>
#   acceptance-moonbase.sh STOG-XXXX-XXXX-XXXX https://earjar.com/api        production (VITE_BACKEND_ENDPOINT)
#   acceptance-moonbase.sh STOG-XXXX-XXXX-XXXX https://api-staging.proxm.co.za staging
#   acceptance-moonbase.sh STOG-XXXX-XXXX-XXXX http://localhost:8080          local backend
#
# Needs a FRESH key (approved, no activations yet), from a throwaway account; revoke it afterwards
# by rejecting that application in the Admin view. Uses up both of the key's devices.
# Checks: device 1 -> 200; device 1 again -> same trial; device 2 -> 200; device 3 -> 409; bad key -> 404.
# Decodes the token payload (no signature check) and prints exp (days from now) and p:id (product id).
# Makes 5 activate calls (the limit is 10 a minute per IP), so it is safe to run once a minute.
set -uo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <key> <api-base>" >&2; exit 2; }
key="$1"; api="${2%/}"
command -v jq >/dev/null || { echo "jq required" >&2; exit 2; }
fail=0
ok()  { echo "PASS  $*"; }
bad() { echo "FAIL  $*"; fail=1; }

activate() { # <key> <device> -> sets code, body
  local out
  out=$(curl -sS --max-time 25 -w '\n%{http_code}' -X POST "$api/v1/activate" \
    -H 'Content-Type: application/json' \
    -d "$(jq -nc --arg k "$1" --arg d "$2" '{key:$k,deviceSignature:$d,deviceName:("acceptance "+$d),platform:"acceptance-script",appVersion:"0.0.0",pluginFormat:"VST3"}')") || { code=000; body=""; return; }
  code="${out##*$'\n'}"; body="${out%$'\n'*}"
}
payload() { # <jwt> -> decoded payload JSON (base64url, unverified)
  local p; p=$(printf '%s' "$1" | cut -d. -f2 | tr '_-' '/+')
  while [ $(( ${#p} % 4 )) -ne 0 ]; do p="$p="; done
  printf '%s' "$p" | base64 -d 2>/dev/null
}

run=$(date +%s)
d1="accept-$run-1"; d2="accept-$run-2"; d3="accept-$run-3"

activate "$key" "$d1"
if [ "$code" = 200 ]; then ok "device 1 -> 200"; else bad "device 1 -> $code $body"; fi
tok1=$(jq -r '.token // empty' <<<"$body")
if [ -n "$tok1" ]; then
  pl=$(payload "$tok1")
  exp=$(jq -r '.exp // empty' <<<"$pl"); p=$(jq -r '.["p:id"] // .aud // empty' <<<"$pl")
  now=$(date +%s)
  echo "      exp=$exp (in $(( (exp - now) / 86400 )) days; expect ~30)  p=$p  expiresAt=$(jq -r .expiresAt <<<"$body")"
fi

activate "$key" "$d1"
tok1b=$(jq -r '.token // empty' <<<"$body")
if [ "$code" = 200 ] && [ -n "$tok1b" ]; then
  if [ "$(payload "$tok1b" | jq -c '{exp,aud}')" = "$(payload "$tok1" | jq -c '{exp,aud}')" ]; then
    ok "device 1 again -> 200, same trial (exp/product identical)"
  else bad "device 1 again -> different trial"; fi
else bad "device 1 again -> $code $body"; fi

activate "$key" "$d2"
[ "$code" = 200 ] && ok "device 2 -> 200" || bad "device 2 -> $code $body"

activate "$key" "$d3"
if [ "$code" = 409 ] && [ "$(jq -r .error <<<"$body")" = device_limit_reached ]; then ok "device 3 -> 409 device_limit_reached"
else bad "device 3 -> $code $body"; fi

activate "STOG-ZZZZ-ZZZZ-ZZZZ" "$d1"
if [ "$code" = 404 ] && [ "$(jq -r .error <<<"$body")" = invalid_key ]; then ok "bad key -> 404 invalid_key"
else bad "bad key -> $code $body"; fi

echo "Now check the Moonbase dashboard: the trial(s) should show no customer."
exit $fail
