#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ $EUID != 0 || $# -lt 1 || $# -gt 2 || $1 != *.img ]]; then
    printf 'Usage: sudo bash build-image.sh NEW_IMAGE.img [ARCTIC_PROFILE]\n' >&2
    exit 2
fi
. /etc/os-release
[[ ${ID:-} == cachyos ]] || { printf 'Run this in CachyOS.\n' >&2; exit 2; }
output=$(realpath -m -- "$1")
[[ ! -e "$output" && ! -e "$output.sha256" ]] ||
    { printf 'Choose an unused image path.\n' >&2; exit 2; }

stage_dir=$(mktemp -d -- "$(dirname -- "$output")/.arctic-image.XXXXXX")
stage=$stage_dir/arctic.img
work=
loop=
cleanup() {
    if [[ -n "$work" ]] && mountpoint -q "$work"; then
        umount -R -- "$work" || return
    fi
    if [[ -n "$loop" ]]; then
        losetup -d -- "$loop" || return
    fi
    rm -f -- "$stage" "$stage_dir/checksum"
    rmdir -- "$stage_dir"
    if [[ -n "$work" ]]; then
        rmdir -- "$work"
    fi
}
trap cleanup EXIT

work=$(mktemp -d /mnt/arctic-image.XXXXXX)
truncate -s 16G -- "$stage"
sfdisk -- "$stage" <<'EOF'
label: gpt
size=1GiB, type=U, name="Arctic EFI"
type=L, name="Arctic Linux"
EOF
loop=$(losetup --find --show --partscan -- "$stage")
udevadm settle
mkfs.fat -F 32 -n ARCTICEFI "${loop}p1"
mkfs.ext4 -m 0 -L ARCTICROOT "${loop}p2"
mount "${loop}p2" "$work"
mkdir -- "$work/efi"
mount "${loop}p1" "$work/efi"
bash "$here/install.sh" "$work" "${2:-$here/arctic-vanilla-26.3}"
fstrim "$work" || true
umount -R -- "$work"
losetup -d -- "$loop"
loop=
hash=$(sha256sum < "$stage")
printf '%s  %s\n' "${hash%% *}" "$(basename -- "$output")" > "$stage_dir/checksum"
ln -T -- "$stage" "$output"
ln -T -- "$stage_dir/checksum" "$output.sha256"
