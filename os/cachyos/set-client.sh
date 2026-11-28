#!/usr/bin/env bash
set -euo pipefail

if [[ $EUID != 0 || $# -lt 1 || $# -gt 2 ]]; then
    printf 'Usage: sudo arctic-set-client EXPORTED_PROFILE [MOUNTED_OS_ROOT]\n' >&2
    exit 2
fi

profile=$(realpath -e -- "$1")
root=$(realpath -e -- "${2:-/}")
store="${root%/}/usr/local/share/arctic-profiles"
etc="${root%/}/etc/arctic"
id=$(jq -er '.id | select(type == "string" and test("\\A[A-Za-z0-9][A-Za-z0-9_-]*\\z"))' "$profile/instance.json")
[[ -s "$profile/minecraft/options.txt" && -z $(find "$profile" ! -type f ! -type d -print -quit) ]]
[[ $(jq -r '.java_path // empty, .game_folder // empty' "$profile/instance.json") == '' ]]
if [[ -e "$profile/rustcraft" ]]; then
    if ! file -b -- "$profile/rustcraft" | grep -Eq '^ELF 64-bit LSB (pie )?executable, x86-64,' ||
        ! jq -e '.loader.type == "vanilla"' "$profile/instance.json" >/dev/null; then
        printf 'Rustcraft requires an x86-64 Linux executable and a vanilla instance.\n' >&2
        exit 1
    fi
fi
install -dm755 "$store" "$etc"
exec 9>"$etc/.set-client.lock"
flock 9
selection=$(mktemp "$etc/.instance.XXXXXX")
staging=
cleanup() {
    if [[ -n "$staging" ]]; then rm -rf -- "$staging"; fi
    rm -f -- "$selection"
}
trap cleanup EXIT
if [[ -d "$store/$id" ]]; then
    diff -qr -- "$profile" "$store/$id" >/dev/null || {
        printf 'Profile %s already exists with different files. Export the new revision with a new ID.\n' "$id" >&2
        exit 1
    }
else
    staging=$(mktemp -d "$store/.import.XXXXXX")
    cp -R -- "$profile/." "$staging/"
    find "$staging" -type d -exec chmod 0755 {} +
    find "$staging" -type f -exec chmod 0644 {} +
    if [[ -f "$staging/rustcraft" ]]; then chmod 0755 -- "$staging/rustcraft"; fi
    mv -T -- "$staging" "$store/$id"
fi
printf '%s\n' "$id" > "$selection"
chmod 644 "$selection"
mv -fT -- "$selection" "$etc/instance"
printf 'Default profile set to %s. It will be imported on the next login.\n' "$id"
