#!/usr/bin/env bash
set -euo pipefail
if (( $# != 3 )); then
    printf 'Usage: %s SOURCE_IMAGE SOURCE_TREE OUTPUT_IMAGE\n' "$0" >&2
    exit 2
fi
source_image=$1
source_tree=$2
output_dir=$(cd -- "$(dirname -- "$3")" && pwd -P)
image_name=$(basename -- "$3")
output_image=$output_dir/$image_name
output_checksum=$output_image.sha256
if [[ -e "$output_image" || -L "$output_image" || -e "$output_checksum" || -L "$output_checksum" ]]; then
    printf 'Output image or checksum already exists: %s\n' "$output_image" >&2
    exit 1
fi

work_dir=
mountpoint=
loop=
stage_dir=
cleanup() {
    local status=$?
    trap '' INT TERM HUP
    if [[ -n "$stage_dir" ]]; then
        if [[ "$stage_dir/$image_name.sha256" -ef "$output_checksum" &&
              ! "$stage_dir/$image_name" -ef "$output_image" ]]; then
            rm -f -- "$output_checksum" || status=1
        fi
        rm -rf -- "$stage_dir" || status=1
    fi
    if [[ -n "$mountpoint" ]] && mountpoint -q -- "$mountpoint"; then
        umount -- "$mountpoint" || exit 1
    fi
    if [[ -n "$loop" ]]; then
        losetup -d -- "$loop" || exit 1
    fi
    if [[ -n "$work_dir" ]]; then
        rm -rf -- "$work_dir" || status=1
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

work_dir=$(mktemp -d "${TMPDIR:-/tmp}/arctic-base.XXXXXXXX")
work=$work_dir/base.img
mountpoint=$work_dir/root
mkdir -- "$mountpoint"
stage_dir=$(mktemp -d "$output_dir/.arctic-base.XXXXXXXX")

python3 - "$source_image" "$work" <<'PY'
import subprocess, sys
process = subprocess.Popen(['zstd', '-dc', '--', sys.argv[1]], stdout=subprocess.PIPE)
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
loop=$(flock /run/lock/arctic-base-loop.lock losetup --find --show --partscan "$work")
mount "${loop}p2" "$mountpoint"
install -m755 "$source_tree/os/config/includes.chroot/usr/local/bin/arctic-menu-ui" "$mountpoint/usr/local/bin/arctic-menu-ui"
install -m755 "$source_tree/os/config/includes.chroot/usr/local/bin/arctic-console" "$mountpoint/usr/local/bin/arctic-console"
sync
umount "$mountpoint"
losetup -d "$loop"
loop=

zstd -T2 -3 "$work" -o "$stage_dir/$image_name"
# Контрольная сумма содержит имя готового образа без временного пути.
(cd -- "$stage_dir" && sha256sum -- "$image_name" > "$image_name.sha256")
# Атомарно занимаем каждое выходное имя. При сбое cleanup убирает нашу сумму.
ln -T -- "$stage_dir/$image_name.sha256" "$output_checksum"
ln -T -- "$stage_dir/$image_name" "$output_image"
