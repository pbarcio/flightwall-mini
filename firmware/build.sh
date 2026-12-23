#!/bin/sh
# Test and compile the wall's firmware. Results in firmware/out:
#   wall.bin       the firmware alone (what the wall takes over Wi-Fi)
#   wall-full.bin  everything for the first time over USB, written at address 0
# With --publish the server offers it, and every connected wall updates itself. Raise VERSION first.
# WALL_SERVER (in ../deploy.env) is the address the wall suggests during its setup, like 192.168.1.20:8770.
set -e
cd "$(dirname "$0")"
[ -f ../deploy.env ] && . ../deploy.env
V=$(cat VERSION)
RUN="docker run --rm -v flightwall-pio:/pio"
docker build -q -t flightwall-builder builder >/dev/null
$RUN -v "$PWD/..":/fw:ro -e PYTHONDONTWRITEBYTECODE=1 flightwall-builder python -m unittest tests.test_firmware
$RUN -v "$PWD":/fw -e WALL_SERVER="${WALL_SERVER:-192.168.1.20:8770}" flightwall-builder sh -c 'set -e
  pio run -d /fw >/tmp/log 2>&1 || { tail -40 /tmp/log; exit 1; }
  grep -E "^(RAM|Flash):|warning:" /tmp/log || true
  mkdir -p out; B=.pio/build/wall; cp $B/firmware.bin out/wall.bin; cp /pio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin out/
  esptool --chip esp32s3 merge-bin -o out/wall-full.bin --flash-mode dio --flash-freq 80m --flash-size 8MB 0x0 $B/bootloader.bin 0x8000 $B/partitions.bin 0xe000 /pio/packages/framework-arduinoespressif32/tools/partitions/boot_app0.bin 0x10000 $B/firmware.bin | tail -1
  esptool --chip esp32s3 image-info out/wall.bin | grep -iE "flash size|flash mode|validation|checksum"'
SUM=$(sha256sum out/wall.bin | cut -d' ' -f1); SIZE=$(stat -c %s out/wall.bin)
echo "version $V, $SIZE bytes, sha256 $SUM"
if [ "$1" = "--publish" ]; then
  D=${DATA:-../data}/firmware
  mkdir -p "$D"
  cp out/wall.bin "$D/wall.bin.new" && mv "$D/wall.bin.new" "$D/wall.bin"
  echo "{\"version\": \"$V\", \"sha256\": \"$SUM\", \"size\": $SIZE}" > "$D/latest.json.new" && mv "$D/latest.json.new" "$D/latest.json"
  echo "published"
fi
