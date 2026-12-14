#!/usr/bin/env bash
# Roda no POD (ou num teste local). Instala o que falta, baixa o Blender 4.5.17 (se preciso) e chama o render_manager.py.
# Variaveis: JOB_DIR (padrao /root/job) | BLENDER_BIN (usa esse Blender e pula o download) | BLENDER_HOME (onde instalar)
set -u
JOB_DIR="${JOB_DIR:-/root/job}"
PACK="$JOB_DIR/pack"
LOG="$JOB_DIR/bootstrap.log"
mkdir -p "$JOB_DIR/logs"
exec > >(tee -a "$LOG") 2>&1
say() { echo "[bootstrap $(date +%H:%M:%S)] $*"; }
fail() { say "ERRO: $*"; python3 - "$JOB_DIR" "$*" <<'PY'
import json,sys,time
d,msg=sys.argv[1:3]
json.dump(dict(state='failed',total=0,done=0,errors=[msg],updated=time.time(),final=True),open(d+'/progress.json','w'))
open(d+'/DONE','w').write('failed')
PY
  exit 1; }

BLENDER_VERSION=$(python3 -c "import json;print(json.load(open('$PACK/job.json'))['blender']['version'])")
BLENDER_URL=$(python3 -c "import json;print(json.load(open('$PACK/job.json'))['blender']['url'])")
BLENDER_SHA=$(python3 -c "import json;print(json.load(open('$PACK/job.json'))['blender']['sha256'])")
say "Blender alvo: $BLENDER_VERSION"
command -v nvidia-smi >/dev/null && nvidia-smi -L || say "aviso: nvidia-smi ausente"

SUDO=""; [ "$(id -u)" != "0" ] && command -v sudo >/dev/null && SUDO="sudo"
apt_install() { command -v apt-get >/dev/null || return 0; $SUDO apt-get update -qq >/dev/null 2>&1; DEBIAN_FRONTEND=noninteractive $SUDO apt-get install -y -qq --no-install-recommends "$@" >/dev/null 2>&1 || say "aviso: apt falhou para $*"; }

BLENDER="${BLENDER_BIN:-}"
if [ -z "$BLENDER" ]; then
  HOME_DIR="${BLENDER_HOME:-/opt}"
  BLENDER="$HOME_DIR/blender-$BLENDER_VERSION-linux-x64/blender"
  if [ ! -x "$BLENDER" ]; then
    command -v xz >/dev/null || apt_install xz-utils
    command -v curl >/dev/null || apt_install curl ca-certificates
    mkdir -p "$HOME_DIR" || fail "nao consegui criar $HOME_DIR"
    TARBALL="$HOME_DIR/blender-$BLENDER_VERSION.tar.xz"
    ok=0
    for url in "$BLENDER_URL" "https://mirror.clarkson.edu/blender/release/Blender4.5/blender-$BLENDER_VERSION-linux-x64.tar.xz" "https://ftp.nluug.nl/pub/graphics/blender/release/Blender4.5/blender-$BLENDER_VERSION-linux-x64.tar.xz"; do
      say "baixando $url"
      curl -fL --retry 4 --retry-delay 3 --connect-timeout 20 -o "$TARBALL" "$url" || { say "download falhou"; continue; }
      got=$(sha256sum "$TARBALL" | cut -d' ' -f1)
      if [ "$got" = "$BLENDER_SHA" ]; then ok=1; break; else say "sha256 diferente ($got)"; fi
    done
    [ "$ok" = 1 ] || fail "nao consegui baixar o Blender $BLENDER_VERSION com sha256 valido"
    say "extraindo"; tar -xJf "$TARBALL" -C "$HOME_DIR" || fail "falha ao extrair o Blender"; rm -f "$TARBALL"
  fi
fi
[ -x "$BLENDER" ] || fail "Blender nao encontrado: $BLENDER"
if ldd "$BLENDER" 2>/dev/null | grep -q "not found"; then
  say "instalando bibliotecas que faltam"
  apt_install libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libxkbcommon0 libsm6 libice6 libglib2.0-0 libx11-6 libxext6
fi
ldd "$BLENDER" 2>/dev/null | grep "not found" && say "AVISO: ainda faltam bibliotecas"
export BLENDER
"$BLENDER" --version | head -1

say "detectando GPUs (OptiX/CUDA)"
"$BLENDER" -b --factory-startup -noaudio -P "$PACK/pod/blender_runner.py" -- --probe --device "${DEVICE:-auto}" 2>&1 | grep -E "RUNNER:|Error|OPTIX|CUDA" | head -10

python3 - "$JOB_DIR" "$BLENDER" <<'PY'
import json,sys
d,b=sys.argv[1:3]; p=json.load(open(d+'/params.json')); p['blender']=b; json.dump(p,open(d+'/params.json','w'))
PY
say "iniciando render_manager"
exec python3 "$PACK/pod/render_manager.py"
