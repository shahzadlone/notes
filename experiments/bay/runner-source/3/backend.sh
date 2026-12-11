#!/usr/bin/env bash
# Worker callable by experiment controller/Herdr. Absolutely no default user runtime.
set -euo pipefail
exp=$(cd "$(dirname "$0")/.." && pwd); d=$exp/.lab/microtools
backend=${1:?3 or 5}; phase=${2:?old or new}; action=${3:?}; slot=${4:-0}; shift 4 || true
[[ $backend =~ ^(3|5)$ && $phase =~ ^(old|new)$ && $slot =~ ^[0-9]+$ ]] || exit 2
work=$exp/$backend; p=$work; [[ $phase = new ]] && p=$work/new
name=b${backend}p$slot
# h5/newh deliberately short: Linux AF_UNIX sun_path limit.
export HOME=$p/h$backend; export XDG_CONFIG_HOME=$HOME/.config XDG_CACHE_HOME=$HOME/.cache XDG_DATA_HOME=$HOME/.local/share XDG_STATE_HOME=$HOME/.local/state
unset DOCKER_HOST DOCKER_CONTEXT SSH_AUTH_SOCK MSB_SERVER_URL MSB_API_KEY || :
mkdir -p "$HOME" "$p/boxes" "$work/new/exports"
if [[ $backend = 3 ]]; then
 export MSB_HOME=$p/m
 m() { "$d/msb/msb" "$@"; }; socket=$p/model.sock
 case $action in
  model) umask 077; exec socat UNIX-LISTEN:"$socket",mode=0600,fork TCP4:127.0.0.1:28746;;
  template) m image ls --format json;;
  create) m create --name "$name" -c 1 -m "${GUEST_MEM_MIB:-576}M" --root-disk 2G --no-net --vsock "$socket:28746" --pull never baybench:local;;
  start) m start "$name";;
  bridge) m exec -d "$name" -- /usr/local/bin/inside bridge "$slot" 3;;
  init) m exec "$name" -- /usr/local/bin/inside init "$slot" 3; m exec "$name" -- sh -c 'echo "startup: {setupWizard: false, changelogMode: hidden}" > "$HOME/.omp/agent/config.yml"';;
  exec) m exec --no-tty "$name" -- "$@";;
  interact) exec "$d/msb/msb" exec -t "$name" -- /usr/local/bin/inside "$1" "$slot" 3;;
  stop) m stop "$name";;
  list) m ls --format json;;
  stats) m metrics "$name" --format json;;
  export) m snap create --sandbox "$name" -o "$work/new/exports/$name.msb";;
  rm) m rm "$name";;
  image) cp --reflink=auto "$d/msb-image.tar" "$p/base-image.tar"; m image load -i "$p/base-image.tar" -t baybench:local;;
  import) m create --name "$name" --vsock "$socket:28746" --from-snapshot "$work/new/exports/$name.msb";;
  empty) mkdir -p "$MSB_HOME"/{lib,bin}; ln -sf "$d/msb/msb" "$MSB_HOME/bin/msb"; ln -sf "$d/msb/libkrunfw.so.5.6.1" "$MSB_HOME/lib/libkrunfw.so.5"; ln -sf libkrunfw.so.5 "$MSB_HOME/lib/libkrunfw.so"; m ls --format json;;
  *) exit 2;;
 esac
else
 terra=$d/terra/terra
 t() { "$terra" --project "$p/boxes" "$@"; }
 case $action in
  template)
   # Setup-only mount: dedicated file bundle directory; never an agent home, checkout, or management socket.
   mkdir -p "$d/terra-input"; tar --exclude='./opt/bench/omp' --owner=0 --group=0 -cf "$d/terra-input/payload.tar" -C "$d/inputs/root" .; ln -f "$d/musl/omp-linux-musl-x64" "$d/terra-input/omp"
   ln -f "$d/cxx.tar" "$d/terra-input/cxx.tar"
   sed -e "s|@INPUT@|$d/terra-input|" -e "s/@MEM@/${GUEST_MEM_MIB:-576}/" "$work/recipe.yaml.in" >"$p/boxes/base.yaml"
   t "$p/boxes/base.yaml" setup --trust-recipe; t base storage export "$p/base.terra";;
  create) t "$name" storage import --trust-recipe "$p/base.terra"; t "$name" -d;;
  start) t "$name" -d; if ! t "$name" exec -T -- test -s /usr/lib/libstdc++.so.6; then t "$name" sync "$d/cxx.tar" :/home/terri/cxx.tar; t "$name" exec --root -T -- sh -ec 'tar xf /home/terri/cxx.tar -C / && rm /home/terri/cxx.tar; /usr/local/bin/omp --version'; fi;;
  bridge|empty|image) :;; # integrated model-only broker; embedded base
  init) t "$name" exec -- /usr/local/bin/inside init "$slot" 5 model.bench; t "$name" exec -- sh -c 'echo "startup: {setupWizard: false, changelogMode: hidden}" > "$HOME/.omp/agent/config.yml"';;
  exec) t "$name" exec -T -- "$@";;
  interact) exec "$terra" --project "$p/boxes" "$name" exec -t -- /usr/local/bin/inside "$1" "$slot" 5;;
  stop) t "$name" stop;;
  list) t ls --json;;
  export) t "$name" storage export "$work/new/exports/$name.terra";;
  import) t "$name" storage import --trust-recipe "$work/new/exports/$name.terra"; t "$name" -d;;
  rm) t "$name" rm --purge;;
  *) exit 2;;
 esac
fi
