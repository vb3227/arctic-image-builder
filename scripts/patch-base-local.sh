#!/usr/bin/env bash
set -euo pipefail
source_image=$1
source_tree=$2
output_image=$3
work=/dev/shm/iwb-base.img
mountpoint=/mnt/iwb-base
python3 - "$source_image" "$work" <<'PY'
import subprocess, sys
process = subprocess.Popen(['zstd','-dc',sys.argv[1]], stdout=subprocess.PIPE)
with open(sys.argv[2], 'wb') as target:
    while chunk := process.stdout.read(1024 * 1024):
        if chunk.count(0) == len(chunk):
            target.seek(len(chunk), 1)
        else:
            target.write(chunk)
    target.truncate()
if process.wait():
    raise SystemExit('base decompression failed')
PY
loop=$(losetup --find --show --partscan "$work")
cleanup() { mountpoint -q "$mountpoint" && umount "$mountpoint"; losetup -d "$loop"; }
trap cleanup EXIT
mkdir -p "$mountpoint"
mount "${loop}p2" "$mountpoint"
install -m755 "$source_tree/os/config/includes.chroot/usr/local/bin/arctic-menu-ui" "$mountpoint/usr/local/bin/arctic-menu-ui"
install -m755 "$source_tree/os/config/includes.chroot/usr/local/bin/arctic-console" "$mountpoint/usr/local/bin/arctic-console"
sync
umount "$mountpoint"
losetup -d "$loop"
trap - EXIT
zstd -T2 -3 -f "$work" -o "$output_image"
sha256sum "$output_image" > "$output_image.sha256"
