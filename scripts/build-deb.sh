#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
engine="${1:-}"
if [[ -z "$engine" || ! -f "$engine" ]]; then
  echo "Usage: bash scripts/build-deb.sh /path/to/original-ermod-engine-v0.9.0-archive" >&2
  exit 2
fi
expected='93627dbce456e9bb4f6a03ab131a898e335352280521edc15bb9b6ddfe3a519d'
actual="$(sha256sum -- "$engine" | cut -d' ' -f1)"
[[ "$expected" == "$actual" ]] || { echo 'Engine checksum mismatch; use the original release archive.' >&2; exit 1; }
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
cp -a "$root/package/." "$stage/"
install -m 644 -- "$engine" "$stage/usr/lib/patrick-util/eng.tgz"
chmod 755 "$stage/usr/bin/patrick-util" "$stage/usr/bin/patrick-search"
find "$stage" -type d -name __pycache__ -prune -exec rm -rf {} +
find "$stage" -type f -name '*.pyc' -delete
version="$(sed -n 's/^Version: //p' "$stage/DEBIAN/control")"
mkdir -p "$root/dist"
dpkg-deb --root-owner-group --build "$stage" "$root/dist/patrick-util_${version}_amd64.deb"
sha256sum "$root/dist/patrick-util_${version}_amd64.deb"
