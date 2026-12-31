#!/bin/sh
# Runs once at install/update time inside the Flatpak sandbox (offline, only
# the runtime /usr and /app/extra are bound). Unpacks the official Soundscaper
# .deb (Electron app, codecs, native hosts) into /app/extra/Soundscaper and
# removes the archive.
set -eu

extra_root="${EXTRA_ROOT:-/app/extra}"
cd "$extra_root"
[ -f soundscaper.deb ] || { echo "missing extra-data: soundscaper.deb" >&2; exit 1; }

rm -rf Soundscaper work
mkdir -p work

bsdtar -xf soundscaper.deb -C work
found=0
for f in work/data.tar.*; do
    [ -f "$f" ] || continue
    bsdtar --no-same-owner -xf "$f" -C work
    found=1
done
[ "$found" = 1 ] || { echo "data.tar.* missing from soundscaper.deb" >&2; exit 1; }

[ -x work/opt/Soundscaper/soundscaper ] || { echo "Soundscaper binary missing after unpack" >&2; exit 1; }
[ -s work/opt/Soundscaper/resources/app.asar ] || { echo "app.asar missing after unpack" >&2; exit 1; }

mv work/opt/Soundscaper Soundscaper
rm -rf work soundscaper.deb
