#!/usr/bin/env bash
# Build and install lugtty-git from this checkout.
#
# Snapshots the current working tree (tracked + untracked files respecting
# .gitignore), builds the package in a temporary directory with makepkg,
# installs it with pacman, and resets any running lugtty server so the new
# binary is used. User configuration files are never modified by this script;
# on first run lugtty itself seeds ~/.config/lugtty/lugtty.kdl if missing.
#
# Usage: scripts/setup_lugtty_git.sh [--keep-build]
set -Eeuo pipefail

ROOT=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
PKGDIR="$ROOT/packaging/aur/lugtty-git"
KEEP_BUILD=0

case "${1:-}" in
    "") ;;
    --keep-build) KEEP_BUILD=1 ;;
    -h|--help)
        sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
        exit 0
        ;;
    *)
        echo "setup_lugtty_git: unknown argument '$1' (try --help)" >&2
        exit 2
        ;;
esac

say()  { printf 'setup_lugtty_git: %s\n' "$*"; }
die()  { printf 'setup_lugtty_git: error: %s\n' "$*" >&2; exit 1; }

[ "${EUID:-$(id -u)}" -ne 0 ] || die "run as your normal user, not root (makepkg refuses root; sudo is used only for pacman)"
for cmd in git tar gzip sha256sum pacman makepkg sudo; do
    command -v "$cmd" >/dev/null 2>&1 || die "missing required command: $cmd"
done
[ -f "$PKGDIR/PKGBUILD" ] && [ -f "$PKGDIR/lugtty.install" ] || die "missing packaging files in $PKGDIR"
git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1 || die "$ROOT is not a Git checkout"

sudo_args=()
[ -n "${SUDO_ASKPASS:-}" ] && sudo_args=(-A)
run_privileged() {
    if [ "${EUID:-$(id -u)}" -eq 0 ]; then "$@"; else sudo "${sudo_args[@]}" "$@"; fi
}

# -- dependencies ------------------------------------------------------------
missing=()
for pkg in git clang lld binutils fakeroot zstd; do
    pacman -T "$pkg" >/dev/null 2>&1 || missing+=("$pkg")
done
if [ "${#missing[@]}" -gt 0 ]; then
    say "installing missing build dependencies: ${missing[*]}"
    run_privileged pacman -S --needed --noconfirm "${missing[@]}"
fi

# -- source snapshot + package version --------------------------------------
pkgver_base=$(
    git -C "$ROOT" describe --long --tags --abbrev=7 2>/dev/null \
        | sed 's/^v//;s/\([^-]*-g\)/r\1/;s/-/./g'
) || pkgver_base=""
if [ -z "$pkgver_base" ]; then
    pkgver_base="r$(git -C "$ROOT" rev-list --count HEAD).g$(git -C "$ROOT" rev-parse --short=7 HEAD)"
fi
if [ -n "$(git -C "$ROOT" status --porcelain --untracked-files=normal)" ]; then
    pkgver="${pkgver_base}.dirty"
    say "working tree is dirty: building snapshot as $pkgver"
else
    pkgver="$pkgver_base"
fi
[[ "$pkgver" =~ ^[A-Za-z0-9._+]+$ ]] || die "invalid generated pkgver: $pkgver"

build_root=$(mktemp -d "${TMPDIR:-/tmp}/lugtty-git-build.XXXXXX")
cleanup() {
    if [ "$KEEP_BUILD" -eq 1 ]; then
        say "kept build directory: $build_root"
    else
        rm -rf "$build_root"
    fi
}
trap cleanup EXIT

stage="$build_root/stage"
mkdir -p "$stage/lugtty"
list="$build_root/files.list"
: > "$list"
while IFS= read -r -d '' rel; do
    if [ -e "$ROOT/$rel" ] || [ -L "$ROOT/$rel" ]; then
        printf '%s\0' "$rel" >> "$list"
    fi
done < <(git -C "$ROOT" ls-files -co --exclude-standard -z)
tar -C "$ROOT" --null -T "$list" -cf "$build_root/source.tar"
tar -C "$stage/lugtty" -xf "$build_root/source.tar"
[ -f "$stage/lugtty/package.blood" ] || die "source snapshot is missing package.blood"

tar -C "$stage" -czf "$build_root/lugtty-local-src.tar.gz" lugtty
snapshot_sha256=$(sha256sum "$build_root/lugtty-local-src.tar.gz" | awk '{print $1}')

cp "$PKGDIR/PKGBUILD" "$build_root/PKGBUILD"
cp "$PKGDIR/lugtty.install" "$build_root/lugtty.install"
mkdir -p "${XDG_CACHE_HOME:-$HOME/.cache}/lugtty-makepkg"
export SRCDEST="${SRCDEST:-${XDG_CACHE_HOME:-$HOME/.cache}/lugtty-makepkg}"

say "building lugtty-git $pkgver from working-tree snapshot"
(
    cd "$build_root"
    export LUGTTY_LOCAL_SRC=1
    export LUGTTY_LOCAL_SHA256="$snapshot_sha256"
    export LUGTTY_PKGVER="$pkgver"
    makepkg --noconfirm --force
)
pkgfile=$(find "$build_root" -maxdepth 1 -type f -name 'lugtty-git-*.pkg.tar.*' | sort | head -n 1)
[ -n "$pkgfile" ] && [ -f "$pkgfile" ] || die "makepkg did not produce a lugtty-git package"
built_version=$(pacman -Qp "$pkgfile" | awk '{print $2}')
[ "$built_version" = "$pkgver-1" ] || die "package version mismatch: got '$built_version', expected '$pkgver-1'"
say "built $(basename "$pkgfile") ($built_version)"
mkdir -p "$PKGDIR"
cp -f "$pkgfile" "$PKGDIR/"
say "package: $PKGDIR/$(basename "$pkgfile")"

# -- install -----------------------------------------------------------------
say "installing package (sudo required)"
run_privileged pacman -U --noconfirm "$pkgfile"
pacman -Q lugtty-git >/dev/null 2>&1 || die "lugtty-git is not installed after pacman -U"
[ -x /usr/bin/lugtty ] || die "/usr/bin/lugtty is missing or not executable"
[ -f /etc/lugtty/lugtty.kdl ] || die "/etc/lugtty/lugtty.kdl is missing"

# -- reset any running lugtty server ----------------------------------------
reset_servers() {
    local d pid owner cmd exe pids=()
    if [ -x /usr/bin/lugtty ]; then
        XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}" /usr/bin/lugtty shutdown >/dev/null 2>&1 || true
    fi
    for d in /proc/[0-9]*; do
        [ -r "$d/cmdline" ] && [ -r "$d/exe" ] || continue
        pid=${d##*/}
        [ "$pid" = "$$" ] && continue
        owner=$(stat -c %u "$d" 2>/dev/null || true)
        [ "$owner" = "$(id -u)" ] || continue
        cmd=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null || true)
        case " $cmd " in *" __server "*) ;; *) continue ;; esac
        exe=$(readlink -f "$d/exe" 2>/dev/null || true)
        exe=${exe% (deleted)}
        [ "${exe##*/}" = "lugtty" ] || continue
        pids+=("$pid")
    done
    if [ "${#pids[@]}" -gt 0 ]; then
        say "resetting running lugtty server(s): ${pids[*]}"
        kill -TERM "${pids[@]}" 2>/dev/null || true
        for _ in $(seq 1 50); do
            local alive=0 p
            for p in "${pids[@]}"; do [ -d "/proc/$p" ] && alive=1; done
            [ "$alive" -eq 0 ] && break
            sleep 0.1
        done
        for p in "${pids[@]}"; do [ -d "/proc/$p" ] && kill -KILL "$p" 2>/dev/null || true; done
    fi
}
reset_servers

say "installed: $(pacman -Q lugtty-git)"
say "binary: /usr/bin/lugtty"
say "system example: /etc/lugtty/lugtty.kdl"
say "first run will create ~/.config/lugtty/lugtty.kdl only if it does not already exist"
