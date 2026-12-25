#!/usr/bin/env bash
# Run inside the MSYS2 UCRT64 shell on Windows. The installer itself runs no downloads.
set -euo pipefail
if [[ "${MSYSTEM:-}" != UCRT64 ]]; then
  echo "Use an MSYS2 UCRT64 shell." >&2
  exit 1
fi
repo="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
bundle="$repo/engine-bundle"
sources="$work/ffmpeg-source"
mkdir -p "$bundle/bin" "$bundle/licenses" "$sources" "$repo/release"
archive="$sources/ffmpeg-9.1.tar.xz"
sha="1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433"
# The user's uploaded official release archive was identified by this SHA-256.
# A developer can supply the original archive, or CI retrieves the same upstream bytes.
if [[ -n "${CYBER_FFMPEG_SOURCE:-}" ]]; then
  cp "$CYBER_FFMPEG_SOURCE" "$archive"
else
  curl --fail --location --retry 3 --connect-timeout 30 --max-time 600 \
    "https://ffmpeg.org/releases/ffmpeg-9.1.tar.xz" -o "$archive"
fi
printf '%s  %s\n' "$sha" "$archive" | sha256sum --check
tar -xf "$archive" -C "$work"
cd "$work/ffmpeg-9.1"
# Use FFmpeg's built-in codecs and the same six external encoders used in CYBER.
# Keep FFmpeg GPL as a separate executable; CYBER invokes it as a subprocess.
./configure \
  --prefix="$work/ffmpeg-install" \
  --arch=x86_64 --target-os=mingw32 --cc=gcc --cxx=g++ \
  --enable-gpl --enable-version3 \
  --disable-shared --enable-static --disable-autodetect \
  --enable-libx264 --enable-libmp3lame --enable-libvpx \
  --enable-libopus --enable-libvorbis \
  --disable-ffplay --disable-doc --disable-debug --disable-stripping \
  --extra-ldflags=-static-libgcc
make -j"$(nproc)"
cp ffmpeg.exe ffprobe.exe "$bundle/bin/"
cp COPYING.GPLv3 COPYING.LGPLv3 LICENSE.md "$bundle/licenses/"
cp ffbuild/config.mak config.h "$sources/"
cp "$repo/build-ffmpeg-windows.sh" "$sources/"
# Recursively copy *only* DLLs actually imported from UCRT64. Windows system DLLs
# are provided by the operating system, not packaged. Collect source package names
# for the linked codecs and runtime libraries including transitives.
declare -A seen owner_packages
codec_packages=(mingw-w64-ucrt-x86_64-libx264 mingw-w64-ucrt-x86_64-lame
  mingw-w64-ucrt-x86_64-libvpx mingw-w64-ucrt-x86_64-opus
  mingw-w64-ucrt-x86_64-libvorbis mingw-w64-ucrt-x86_64-libogg)
for pkg in "${codec_packages[@]}"; do owner_packages["$pkg"]=1; done
collect_deps() {
  local file="$1" dll dep pkg
  while IFS= read -r dll; do
    dll="${dll%$'\r'}"
    [[ -n "$dll" ]] || continue
    dep="/ucrt64/bin/$dll"
    [[ -f "$dep" ]] || continue
    [[ -z "${seen[${dll,,}]:-}" ]] || continue
    seen["${dll,,}"]=1
    cp "$dep" "$bundle/bin/"
    pkg="$(pacman -Qoq "$dep")"
    owner_packages["$pkg"]=1
    collect_deps "$dep"
  done < <(objdump -p "$file" | awk '/DLL Name:/ {print $3}')
}
collect_deps "$bundle/bin/ffmpeg.exe"
collect_deps "$bundle/bin/ffprobe.exe"
# Preserve matching MSYS2 source-only archives (including upstream source and
# packaging recipes) for every linked package. Fail before publication if absent.
declare -A source_seen
for pkg in "${!owner_packages[@]}"; do
  desc=''
  for candidate in /var/lib/pacman/local/"$pkg"-*/desc; do
    [[ -f "$candidate" ]] || continue
    if [[ "$(awk '$0=="%NAME%"{getline;print;exit}' "$candidate")" == "$pkg" ]]; then
      desc="$candidate"; break
    fi
  done
  [[ -n "$desc" ]] || { echo "Missing package metadata: $pkg"; exit 1; }
  base="$(awk '$0=="%BASE%"{getline;print;exit}' "$desc")"
  ver="$(awk '$0=="%VERSION%"{getline;print;exit}' "$desc")"
  # Source archive names omit the pacman epoch.
  ver="${ver##*:}"
  [[ -n "$base" && -n "$ver" ]] || { echo "Cannot determine source package: $pkg"; exit 1; }
  srcname="$base-$ver.src.tar.zst"
  printf '%s\t%s\t%s\n' "$pkg" "$ver" "$srcname" >> "$sources/msys2-linked-packages.tsv"
  if [[ -z "${source_seen[$srcname]:-}" ]]; then
    source_seen["$srcname"]=1
    curl --fail --location --retry 3 --connect-timeout 30 --max-time 600 \
      "https://mirror.msys2.org/mingw/sources/$srcname" -o "$sources/$srcname"
    tar -tf "$sources/$srcname" >/dev/null
  fi
  # Copy actual license notices from the installed package.
  while IFS= read -r notice; do
    if [[ -f "$notice" ]]; then
      mkdir -p "$bundle/licenses/$pkg"
      cp "$notice" "$bundle/licenses/$pkg/$(basename "$notice")"
    fi
  done < <(pacman -Qlq "$pkg" | grep '/share/licenses/' || true)
done
printf '%s\n' "FFmpeg 9.1 source SHA-256: $sha" > "$bundle/BUILD-INFO.txt"
printf '%s\n' 'Source archive: CYBER-V.0.3-FFmpeg-source.tar, available next to the installer on the same GitHub release.' >> "$bundle/BUILD-INFO.txt"
printf '%s\n' 'https://github.com/smarthome94000/cyber-convertor/releases/tag/v0.3' >> "$bundle/BUILD-INFO.txt"
cp "$sources/msys2-linked-packages.tsv" "$bundle/licenses/"
"$bundle/bin/ffmpeg.exe" -version >> "$bundle/BUILD-INFO.txt"
"$bundle/bin/ffprobe.exe" -version >> "$bundle/BUILD-INFO.txt"
cp "$bundle/BUILD-INFO.txt" "$sources/"
cp -r "$bundle/licenses" "$sources/"
# The source tar contains compressed, matching source archives and the recipe.
tar -C "$work" -cf "$repo/release/CYBER-V.0.3-FFmpeg-source.tar" ffmpeg-source
echo "Offline engine bundle ready: $bundle"
