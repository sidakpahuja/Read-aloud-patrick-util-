#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
src="$root/package/usr/lib/patrick-util"
if [[ $# -eq 0 ]]; then
  cd "$src"
  python3 -B -m unittest -v test_speech test_reader test_dictation test_discovery test_switches
else
  engine="$(realpath -- "$1")"
  expected='93627dbce456e9bb4f6a03ab131a898e335352280521edc15bb9b6ddfe3a519d'
  [[ "$(sha256sum -- "$engine" | cut -d' ' -f1)" == "$expected" ]] || { echo 'Engine checksum mismatch.' >&2; exit 1; }
  stage="$(mktemp -d)"
  trap 'rm -rf -- "$stage"' EXIT
  cp -a "$src/." "$stage/"
  install -m 644 -- "$engine" "$stage/eng.tgz"
  cd "$stage"
  python3 -B -m unittest discover -v
fi
