#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project=$(dirname -- "$here")

die() { printf '%s\n' "$*" >&2; exit 1; }

[[ $# -ge 1 && $# -le 2 && $EUID -eq 0 ]] ||
    die 'Usage: sudo bash install.sh MOUNTED_SSD_ROOT [ARCTIC_PROFILE]'
. /etc/os-release
[[ ${ID:-} == cachyos && $(uname -m) == x86_64 ]] ||
    die 'Start the official CachyOS live system in x86-64 UEFI mode.'
for tool in pacstrap genfstab arch-chroot curl jq; do
    command -v "$tool" >/dev/null || die "Missing host tool: $tool"
done

target=$(realpath -e -- "$1")
profile=$(realpath -e -- "${2:-$here/arctic-vanilla-26.3}")
[[ "$target" == /mnt/* || "$target" == /mnt ]] ||
    die 'Mount the SSD root at /mnt or a directory below /mnt.'
[[ $(findmnt -nro FSTYPE --mountpoint "$target") == ext4 ]] ||
    die 'The SSD root must be a mounted ext4 partition.'
[[ $(findmnt -nro FSTYPE --mountpoint "$target/efi") == vfat ]] ||
    die 'Mount the SSD EFI partition at TARGET/efi.'
root_device=$(findmnt -nro SOURCE --mountpoint "$target")
efi_device=$(findmnt -nro SOURCE --mountpoint "$target/efi")
disk=$(lsblk -dnro PKNAME -- "$root_device")
[[ -n "$disk" && "$disk" == "$(lsblk -dnro PKNAME -- "$efi_device")" ]] ||
    die 'The root and EFI partitions must be on the same SSD.'
[[ -d /sys/firmware/efi || $(lsblk -dnro TYPE -- "/dev/$disk") == loop ]] ||
    die 'Boot the live system in UEFI mode for installation to a physical SSD.'
[[ $(lsblk -dnro PARTTYPE -- "$efi_device") == c12a7328-f81f-11d2-ba4b-00a0c93ec93b ]] ||
    die 'Set the FAT32 partition type to EFI System Partition on GPT.'
[[ $(findmnt -Rrn -o TARGET --mountpoint "$target" | wc -l) == 2 ]] ||
    die 'Only the root and EFI filesystems may be mounted under the target.'
[[ -z $(find "$target" -mindepth 1 -maxdepth 1 ! -name lost+found ! -name efi -print -quit) &&
   -z $(find "$target/efi" -mindepth 1 -maxdepth 1 -print -quit) ]] ||
    die 'Installation requires an empty root and an empty EFI partition.'

instance=$(jq -er '.id | select(type == "string" and test("\\A[A-Za-z0-9][A-Za-z0-9_-]*\\z"))' "$profile/instance.json")
[[ -s "$profile/minecraft/options.txt" ]] || die 'An exported Arctic profile is required.'
[[ $(jq -r '.java_path // empty, .game_folder // empty' "$profile/instance.json") == '' ]] ||
    die 'Export the profile without machine-specific Java and game paths.'
[[ -z $(find "$profile" ! -type f ! -type d -print -quit) ]] ||
    die 'The profile must contain only regular files and directories.'

tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
sed '/^[[:space:]]*SigLevel[[:space:]]*=.*TrustAll/d' /etc/pacman.conf > "$tmp/pacman.conf"
curl --fail --silent --show-error --location --retry 2 \
    https://github.com/brksfrb/arctic-launcher/releases/download/v0.6.6/arctic-linux-x64 \
    --output "$tmp/arctic"
printf '%s  %s\n' d8f222b625d869d86b5a803341bac7a4ece8ae6a9e164935c2047eeae53aa885 "$tmp/arctic" |
    sha256sum --check --status || die 'Arctic Launcher checksum mismatch.'

printf 'Installing Arctic on %s (root %s, EFI %s)\n' "$disk" "$root_device" "$efi_device"
mapfile -t packages < <(tr -d '\r' < "$here/packages")
pacstrap -C "$tmp/pacman.conf" "$target" "${packages[@]}"
install -m 644 "$tmp/pacman.conf" "$target/etc/pacman.conf"
install -m 644 /etc/pacman.d/*mirrorlist* "$target/etc/pacman.d/"
genfstab -U "$target" > "$target/etc/fstab"
awk 'BEGIN {OFS="\t"} $2 == "/efi" && $3 == "vfat" {
    gsub(/(^|,)(u|f|d)mask=[0-7]+/, "", $4)
    sub(/^,/, "", $4)
    $4 = $4 ",fmask=0133,dmask=0022"
} $3 != "swap" {print}' "$target/etc/fstab" > "$tmp/fstab"
install -m644 "$tmp/fstab" "$target/etc/fstab"
printf '%s\n' ARCTIC-PACK-1 > "$target/efi/ARCTIC.ID"
install -Dm755 "$tmp/arctic" "$target/usr/local/bin/arctic"
install -Dm755 "$here/set-client.sh" "$target/usr/local/sbin/arctic-set-client"
install -Dm755 "$here/arctic-rustcraft" "$target/usr/local/libexec/arctic-rustcraft"
install -Dm755 "$here/arctic-import-pack" "$target/usr/local/bin/arctic-import-pack"
sed -i 's/\r$//' "$target/usr/local/bin/arctic-import-pack"
overlay="$project/config/includes.chroot"
for file in usr/local/bin/arctic-console usr/local/bin/arctic-game usr/local/bin/arctic-menu-ui \
    etc/xdg/openbox/arctic.xml etc/polkit-1/rules.d/49-arctic-network.rules; do
    mode=644
    [[ "$file" != usr/local/bin/* ]] || mode=755
    install -Dm"$mode" "$overlay/$file" "$target/$file"
    sed -i 's/\r$//' "$target/$file"
done
sed -i 's/\r$//' "$target/usr/local/sbin/arctic-set-client"
bash "$here/set-client.sh" "$profile" "$target"
install -m644 "$here/offline-name" "$target/etc/arctic/offline-name"

install -dm755 "$target/etc/systemd/system/getty@tty1.service.d"
cat > "$target/etc/systemd/system/getty@tty1.service.d/autologin.conf" <<'EOF'
[Service]
ExecStart=
ExecStart=-/usr/bin/agetty --autologin arctic --noclear %I $TERM
EOF
printf '%s\n' arctic-ssd > "$target/etc/hostname"
printf '%s\n' 'en_US.UTF-8 UTF-8' > "$target/etc/locale.gen"
printf '%s\n' 'LANG=en_US.UTF-8' > "$target/etc/locale.conf"
arch-chroot "$target" locale-gen
arch-chroot "$target" useradd -m -s /bin/bash arctic
cat > "$target/home/arctic/.bash_profile" <<'EOF'
if [[ -z ${DISPLAY:-} && ${XDG_VTNR:-} == 1 ]]; then
    exec /usr/local/bin/arctic-console
fi
EOF
arch-chroot "$target" chown arctic:arctic /home/arctic/.bash_profile
arch-chroot "$target" systemctl set-default multi-user.target
arch-chroot "$target" systemctl enable NetworkManager.service systemd-timesyncd.service getty@tty1.service
printf '\n%s\n' 'MODULES+=(xhci_pci usb_storage uas sd_mod ext4)' >> "$target/etc/mkinitcpio.conf"
arch-chroot "$target" mkinitcpio -P
printf '\nGRUB_TOP_LEVEL=/boot/vmlinuz-linux-cachyos\nGRUB_DISABLE_OS_PROBER=true\n' >> "$target/etc/default/grub"
arch-chroot "$target" grub-install --target=x86_64-efi --efi-directory=/efi --removable --no-nvram
arch-chroot "$target" grub-mkconfig -o /boot/grub/grub.cfg
test -s "$target/efi/EFI/BOOT/BOOTX64.EFI"
for kernel in linux-cachyos linux-cachyos-lts; do
    test -s "$target/boot/vmlinuz-$kernel"
    test -s "$target/boot/initramfs-$kernel.img"
    grep -Fq "/boot/vmlinuz-$kernel " "$target/boot/grub/grub.cfg"
done
printf 'Arctic SSD installed. Default game profile: %s\n' "$instance"
