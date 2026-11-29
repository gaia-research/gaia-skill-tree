#!/usr/bin/env bash
# Session-only preparation feasibility pilot (Heaven #301 / Tree #2563).
# Disposable: every write is meant to land under $ROOT. HOME is redirected to
# $ROOT/fakehome so any leak is observable without touching the real HOME.
# Variant A ("naive"): install into a session prefix but leave tool caches at
#   their defaults (which then resolve under the fake HOME) -> measures leakage.
# Variant B ("confined"): also pin caches/config into the session root.
set -u
OUT="${1:?output dir}"
mkdir -p "$OUT"
MARK="$OUT/marker"; touch "$MARK"; sleep 1
report() { echo "$*" | tee -a "$OUT/pilot.log"; }

run_variant() {
  local name="$1" confined="$2"
  local ROOT; ROOT="$(mktemp -d -t heaven-prep-pilot-XXXX)"
  local FH="$ROOT/fakehome"; mkdir -p "$FH"
  local S="$ROOT/session"; mkdir -p "$S/bin"
  report "== variant $name root=$ROOT confined=$confined"
  local envs=(HOME="$FH" PATH="/usr/local/bin:/usr/bin:/bin" HTTPS_PROXY="${HTTPS_PROXY:-}" HTTP_PROXY="${HTTP_PROXY:-}" NO_PROXY="${NO_PROXY:-}" \
              SSL_CERT_FILE="${SSL_CERT_FILE:-/root/.ccr/ca-bundle.crt}" NODE_EXTRA_CA_CERTS="${NODE_EXTRA_CA_CERTS:-/root/.ccr/ca-bundle.crt}" \
              REQUESTS_CA_BUNDLE="${REQUESTS_CA_BUNDLE:-/root/.ccr/ca-bundle.crt}" PIP_CERT="${PIP_CERT:-/root/.ccr/ca-bundle.crt}" \
              npm_config_cafile="/root/.ccr/ca-bundle.crt")
  if [ "$confined" = yes ]; then
    envs+=(npm_config_cache="$S/.npm-cache" npm_config_userconfig="$S/.npmrc" npm_config_update_notifier=false \
           PIP_CACHE_DIR="$S/.pip-cache" PIP_CONFIG_FILE=/dev/null PYTHONUSERBASE="$S/.pyuser" \
           XDG_CACHE_HOME="$S/.xdg-cache" XDG_CONFIG_HOME="$S/.xdg-config" XDG_DATA_HOME="$S/.xdg-data")
  fi
  # 1. Python CLI into a session venv (graphify -> PyPI package graphifyy).
  local t0=$SECONDS
  env -i "${envs[@]}" /usr/local/bin/python3 -m venv "$S/py" >"$OUT/$name-venv.log" 2>&1
  env -i "${envs[@]}" "$S/py/bin/pip" install --disable-pip-version-check -q graphifyy >"$OUT/$name-pip.log" 2>&1
  report "pip install graphifyy exit=$? secs=$((SECONDS-t0))"
  # 2. Node CLI into a session prefix (firecrawl-cli).
  t0=$SECONDS
  env -i "${envs[@]}" "$(command -v npm)" install --prefix "$S/node" --no-fund --no-audit firecrawl-cli >"$OUT/$name-npm.log" 2>&1
  report "npm install firecrawl-cli exit=$? secs=$((SECONDS-t0))"
  # 3. Functional probes by ABSOLUTE PATH, no PATH mutation, no activation.
  env -i "${envs[@]}" "$S/py/bin/graphify" --help >"$OUT/$name-graphify-help.txt" 2>&1; report "probe graphify --help exit=$? (abs path, no activate)"
  env -i "${envs[@]}" "$S/py/bin/graphify" --version >"$OUT/$name-graphify-version.txt" 2>&1; report "probe graphify --version exit=$? out=$(head -c 120 "$OUT/$name-graphify-version.txt" | tr '\n' ' ')"
  local fc="$S/node/node_modules/.bin/firecrawl"
  env -i "${envs[@]}" PATH="$(dirname "$(command -v node)"):/usr/bin:/bin" "$fc" --version >"$OUT/$name-firecrawl-version.txt" 2>&1; report "probe firecrawl --version exit=$? out=$(head -c 120 "$OUT/$name-firecrawl-version.txt" | tr '\n' ' ')"
  # Credential-gated op without a key must fail closed (no key supplied).
  env -i "${envs[@]}" PATH="$(dirname "$(command -v node)"):/usr/bin:/bin" "$fc" scrape https://example.com >"$OUT/$name-firecrawl-nokey.txt" 2>&1; report "probe firecrawl scrape (no key) exit=$? out=$(head -c 160 "$OUT/$name-firecrawl-nokey.txt" | tr '\n' ' ')"
  # 4. Leak accounting.
  report "fakehome entries: $(cd "$FH" && find . -mindepth 1 -maxdepth 3 | head -20 | tr '\n' ' ')"
  report "fakehome size: $(du -sh "$FH" | cut -f1)  session size: $(du -sh "$S" | cut -f1)"
  # 5. Cleanup = rm of the session root only; then verify nothing remains.
  rm -rf "$ROOT"; report "cleanup: root removed=$([ -e "$ROOT" ] && echo no || echo yes)"
}

run_variant A no
run_variant B yes
# Writes outside session roots during the run (real HOME + common system dirs).
report "== files newer than marker outside pilot roots (real HOME, /usr/local, /etc, /tmp top-level):"
find /root /usr/local /etc -newer "$MARK" -xdev -not -path '/root/.claude*' -not -path '/root/.ccr*' 2>/dev/null | grep -v -E '^/tmp/claude-0' | head -40 | tee -a "$OUT/pilot.log"
find /tmp -maxdepth 1 -newer "$MARK" 2>/dev/null | grep -v claude-0 | tee -a "$OUT/pilot.log"
report "== done"
