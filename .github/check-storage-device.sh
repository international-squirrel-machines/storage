#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
mode="${1:?choose cad, firmware or mechanical}"
device="${2:?choose a non-SATA storage device}"
case "$device" in
  flash-cards) parts=(card_shell reader) ;;
  ide|nvme|scsi) parts=(carrier lid) ;;
  thumbdrives) parts=(cap stick) ;;
  *)
    echo "unsupported storage device: $device" >&2
    exit 2
    ;;
esac

generator="build_${device//-/_}.py"
board="ism-$device"
target="ism_${device//-/_}"
source="$root/.deps/source"
artifacts="$root/artifacts/$device"
mkdir -p "$artifacts"
git -C "$root" rev-parse HEAD > "$artifacts/destination-revision.txt"
git -C "$source" rev-parse HEAD > "$artifacts/source-revision.txt"

build_cad() {
  local checkout="$1" helpers="$2" generator_path="$3" project="$4" output="$5"
  mkdir -p "$output"
  rm -f "$project"/kicad/{erc,drc}.rpt \
    "$project"/kicad/"$board".kicad_{pcb,pro,sch} \
    "$project"/fab/{BOM.csv,"$board"-cpl.csv,"$board"-gerbers.zip}
  PYTHONPATH="$helpers" /usr/bin/python3 "$generator_path" 2>&1 | tee "$output/generator.log"
  cp "$project"/kicad/{erc,drc}.rpt "$project"/kicad/"$board".kicad_{pcb,pro,sch} "$output/"
  cp "$project"/fab/{BOM.csv,"$board"-cpl.csv,"$board"-gerbers.zip} "$output/"
}

build_firmware() {
  local project="$1" output="$2"
  local input="$root/.deps/firmware-input"
  local build="$root/.deps/firmware-build"
  mkdir -p "$output"
  # Use matching paths and leave Pico SDK's compiler architecture flags intact.
  rm -rf "$input" "$build"
  cp -R "$project/firmware" "$input"
  cmake -S "$input" -B "$build" -G Ninja -DPICO_BOARD=pico 2>&1 | tee "$output/configure.log"
  cmake --build "$build" --target "$target" 2>&1 | tee "$output/build.log"
  test -s "$build/$target.uf2"
  cp "$build/$target.uf2" "$output/"
  sha256sum "$output/$target.uf2"
}

build_mechanical() {
  local project="$1" output="$2"
  mkdir -p "$output"
  for part in "${parts[@]}"; do
    rm -f "$project/shell/$part.stl" "$project/shell/$part.step"
  done
  bash "$project/shell/export.sh" 2>&1 | tee "$output/export.log"
  for part in "${parts[@]}"; do
    test -s "$project/shell/$part.stl"
    test -s "$project/shell/$part.step"
    cp "$project/shell/$part.stl" "$project/shell/$part.step" "$output/"
  done
}

case "$mode" in
  cad)
    # scripts/ and common/ are pinned checkouts (ism_hw REPO_ROOT = parents[2]).
    test -d "$root/scripts/ism_hw"
    test -d "$root/common/kicad"
    build_cad "$source" "$source/scripts" \
      "$source/scripts/$generator" "$source/storage/$device" "$artifacts/source"
    build_cad "$root" "$root/scripts" \
      "$root/$device/scripts/$generator" "$root/$device" "$artifacts/destination"
    PYTHONPATH="$root/scripts" /usr/bin/python3 "$root/.github/compare-storage-cad.py" "$board" \
      "$artifacts/source" "$artifacts/destination"
    ;;
  firmware)
    build_firmware "$source/storage/$device" "$artifacts/source"
    build_firmware "$root/$device" "$artifacts/destination"
    cmp "$artifacts/source/$target.uf2" "$artifacts/destination/$target.uf2"
    ;;
  mechanical)
    build_mechanical "$source/storage/$device" "$artifacts/source"
    build_mechanical "$root/$device" "$artifacts/destination"
    test -f "$root/scripts/compare_openscad_stl.py"
    for part in "${parts[@]}"; do
      /usr/bin/python3 -B "$root/scripts/compare_openscad_stl.py" \
        "$artifacts/source/$part.stl" "$artifacts/destination/$part.stl"
      cmp "$artifacts/source/$part.step" "$artifacts/destination/$part.step"
    done
    ;;
  *)
    echo "unknown output mode: $mode" >&2
    exit 2
    ;;
esac
