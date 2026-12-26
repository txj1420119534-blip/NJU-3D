#!/usr/bin/env bash
# 用法  BLENDER="$(bash tools/setup_blender.sh)" && "$BLENDER" --version
# 可选  BLENDER="$(bash tools/setup_blender.sh --pinned)"  固定使用 4.5.16
# 标准输出仅返回可执行文件路径。未修改 PATH 或系统安装。
set -euo pipefail
version=4.5.16
base=https://download.blender.org/release/Blender4.5
pkg="blender-${version}-linux-x64"
root="$HOME/.local/opt/nju-blender"
dest="$root/$pkg"
case "${1:-}" in
    ''|--pinned) ;;
    *) echo "用法  bash tools/setup_blender.sh [--pinned]" >&2; exit 2 ;;
esac

show_binary() {
    printf 'Blender %s  %s\n后续命令可用  %q -b --factory-startup --version\n' "$2" "$1" "$1" >&2
    printf '%s\n' "$1"
}

if [[ -z ${1:-} ]] && bin="$(type -P blender)" && info="$("$bin" --version 2>/dev/null)"; then
    if [[ $info =~ ^Blender[[:space:]]+(([0-9]+)\.([0-9]+)(\.[0-9]+)?) ]]; then
        if (( BASH_REMATCH[2] > 4 || (BASH_REMATCH[2] == 4 && BASH_REMATCH[3] >= 3) )); then
            show_binary "$bin" "${BASH_REMATCH[1]}"
            exit 0
        fi
    fi
fi

if [[ "$(uname -s)-$(uname -m)" != Linux-x86_64 ]]; then
    echo "自动安装包只适用于 Linux x86_64。请先在 PATH 中提供 Blender 4.3 或更高版本。" >&2
    exit 1
fi

check_version() {
    local info
    info="$("$1" --version)" || return 1
    [[ ${info%%$'\n'*} == "Blender $version"* ]] || { echo "版本校验失败" >&2; return 1; }
}

if [[ ! -e "$dest" ]]; then
    for cmd in curl sha256sum awk tar xz; do
        command -v "$cmd" >/dev/null || { echo "缺少 $cmd" >&2; exit 1; }
    done
    mkdir -p "$root"
    stage="$(mktemp -d "$root/.stage.XXXXXXXX")"
    trap 'rm -rf -- "$stage"' EXIT
    (
        cd "$stage"
        fetch() { curl -fsSL --proto '=https' --retry 3 --connect-timeout 25 "$base/$1" -o "$1"; }
        echo "正在下载官方校验表和 Linux 安装包，需允许访问 download.blender.org。" >&2
        fetch "blender-$version.sha256"
        hash="$(awk -v name="$pkg.tar.xz" '{sub(/^\*/, "", $2); if ($2 == name) print $1}' "blender-$version.sha256")"
        [[ "$hash" =~ ^[[:xdigit:]]{64}$ ]] || { echo "未匹配到唯一的 SHA-256 值" >&2; exit 1; }
        fetch "$pkg.tar.xz"
        printf '%s  %s\n' "$hash" "$pkg.tar.xz" | sha256sum --check - >&2
        tar -xJf "$pkg.tar.xz" --no-same-owner
        check_version "./$pkg/blender"
        mv -Tn "$pkg" "$dest"
    )
fi
check_version "$dest/blender"
show_binary "$dest/blender" "$version"
