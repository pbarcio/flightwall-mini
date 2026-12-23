#!/bin/bash
# The wall on a USB port of this Linux computer (USB-A to USB-A cable, the wall's own power UNPLUGGED). Needs Docker.
#   usb.sh look      is it there, and is it what we expect? Changes nothing
#   usb.sh backup    save the whole original memory (holds the Wi-Fi password: stays in a private folder)
#   usb.sh install   write our firmware. Refuses without a good backup of this very board
#   usb.sh update    write only the firmware; the wall keeps its Wi-Fi
#   usb.sh restore   put the original back
set -euo pipefail
cd "$(dirname "$0")"
[ -f ../deploy.env ] && . ../deploy.env
SAFE=${WALL_SAFE:-$HOME/flightwall-original}
SIZE=8388608
die() { echo "STOP: $*" >&2; exit 1; }

port() {
  for _ in $(seq 1 20); do
    for p in /dev/ttyACM*; do
      [ -e "$p" ] && [ "$(udevadm info -q property -n "$p" | sed -n 's/^ID_VENDOR_ID=//p')" = 303a ] && { echo "$p"; return; }
    done
    sleep 0.5
  done
  die "no ESP32 on the USB ports of this computer"
}
tool() {
  docker run --rm --device-cgroup-rule='c 166:* rmw' -v /dev:/dev -v "$PWD/out":/out:ro -v "$SAFE":/safe flightwall-builder esptool --chip esp32s3 --port "$PORT" "$@"
}

ACTION=${1:-look}
case "$ACTION" in look|backup|install|update|restore) ;; *) die "look, backup, install, update or restore" ;; esac
docker image inspect flightwall-builder >/dev/null 2>&1 || die "run build.sh first"
mkdir -p "$SAFE"; chmod 700 "$SAFE"
PORT=$(port); echo "found on $PORT"
INFO=$(tool --after no-reset flash-id) || die "it doesn't answer: hold the button on the board while plugging the cable in, then try again"
echo "$INFO" | grep -iE "^(chip type|features|mac|detected flash size|manufacturer|device)" || true
MAC=$(echo "$INFO" | sed -n 's/^MAC: *//p' | head -1 | tr -d ': '); [ -n "$MAC" ] || die "couldn't read its number"
echo "$INFO" | grep -qiE "flash size: *8MB" || die "this board doesn't have 8 MB, the firmware isn't made for it"
SEC=$(tool --after no-reset get-security-info); echo "$SEC" | grep -iE "secure boot|flash encryption" || true
echo "$SEC" | grep -qiE "secure boot: *disabled" && echo "$SEC" | grep -qiE "flash encryption: *disabled" || die "this board is locked or its state is unclear, look at it first"
B="$SAFE/original-$MAC.bin"

good() { [ -f "$B" ] && [ "$(stat -c %s "$B")" = $SIZE ] && [ -f "$B.sha256" ] && (cd "$SAFE" && sha256sum -c --quiet "$(basename "$B").sha256"); }

case "$ACTION" in
  look) good && echo "backup: there and good" || echo "backup: none yet" ;;
  backup)
    good && { echo "there is a good backup already: $B"; exit 0; }
    tool --after no-reset read-flash 0 $SIZE "/safe/new.bin"
    # what we saved must be what is on the board, and must be a real program
    tool --after no-reset verify-flash 0 /safe/new.bin
    [ "$(stat -c %s "$SAFE/new.bin")" = $SIZE ] && [ "$(head -c1 "$SAFE/new.bin" | od -An -tx1 | tr -d " ")" = e9 ] || die "the backup doesn't look right"
    mv "$SAFE/new.bin" "$B"; chmod 600 "$B"; (cd "$SAFE" && sha256sum "$(basename "$B")" > "$(basename "$B").sha256")
    echo "saved: $B" ;;
  install)
    good || die "no good backup of this board, run: usb.sh backup"
    [ -f out/wall-full.bin ] || die "run build.sh first"
    tool write-flash --flash-mode keep --flash-size keep 0 /out/wall-full.bin && echo "installed: the wall should show its QR code" ;;
  update)
    good || die "no good backup of this board, run: usb.sh backup"
    [ -f out/boot_app0.bin ] || die "run build.sh first"
    tool write-flash --flash-mode keep --flash-size keep 0xe000 /out/boot_app0.bin 0x10000 /out/wall.bin && echo "updated" ;;
  restore)
    good || die "no good backup of this board"
    tool write-flash --flash-mode keep --flash-size keep 0 "/safe/$(basename "$B")" && echo "the original is back" ;;
esac
