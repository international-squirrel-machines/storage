"""Compare CAD, fabrication, and enclosure outputs from matching SATA builds."""

import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile


def fabrication_contents(path):
    from kicad_gerber_geometry import geometry

    with ZipFile(path) as archive:
        assert archive.testzip() is None, path
        members = {name: archive.read(name) for name in archive.namelist()}
    assert sum(data.rstrip().endswith(b"M02*") for data in members.values()) == 11, members.keys()
    assert any(name.endswith(".drl") and data.startswith(b"M48") for name, data in members.items())
    normalized = {}
    for name, data in members.items():
        if name.endswith(".gbrjob"):
            job = json.loads(data)
            job.get("Header", {}).pop("CreationDate", None)
            normalized[name] = job
        elif data.rstrip().endswith(b"M02*"):
            normalized[name] = geometry(data)
        else:
            normalized[name] = [
                line for line in data.splitlines()
                if b"TF.CreationDate" not in line
                and not line.startswith((b"; Created by ", b"; DRILL file "))
            ]
    return normalized


def comparable(path):
    suffix = path.suffix
    if suffix == ".zip":
        return fabrication_contents(path)
    if suffix == ".kicad_pcb":
        from kicad_pcb_order import canonical_board

        return canonical_board(path.read_text(encoding="utf-8"))
    if suffix == ".rpt":
        report = path.read_text()
        assert report.strip(), path
        assert "; error" not in report, path
        return [
            line for line in report.splitlines()
            if not line.startswith(("** Created on", "ERC report ("))
        ]
    result = path.read_bytes()
    if suffix == ".stl":
        lines = result.splitlines()
        if len(lines) > 2 and lines[0].startswith(b"solid ") and lines[-1].startswith(b"endsolid "):
            body = b"\n".join(lines[1:-1])
            facets = re.findall(rb"(?m)^ *facet normal [^\n]+\n(?:[^\n]*\n){5} *endfacet$", body)
            if facets and len(b"\n".join(facets)) == len(body):
                return lines[0], lines[-1], sorted(facets)
    if suffix == ".kicad_sch":
        result = result.replace(b"SATA:ISM_SATA7", b"ISM:ISM_SATA7")
    if path.name in ("sym-lib-table", "fp-lib-table"):
        # Drop the project-local SATA library line and normalize the depth of
        # ${KIPRJMOD}/…/common (monorepo storage/sata vs flattened sata/).
        lines = []
        for line in result.splitlines():
            if b'(lib (name "SATA")' in line:
                continue
            line = re.sub(
                rb"\$\{KIPRJMOD\}(?:/\.\.)+/common/",
                b"${KIPRJMOD}/<repo>/common/",
                line,
            )
            lines.append(line)
        result = b"\n".join(lines)
    assert result, path
    return result


def main():
    mode, board, source_dir, destination_dir = sys.argv[1:]
    source, destination = Path(source_dir), Path(destination_dir)
    outputs = (
        "sym-lib-table", "fp-lib-table", "BOM.csv", "erc.rpt", "drc.rpt",
        f"{board}-cpl.csv", f"{board}-gerbers.zip",
        f"{board}.kicad_pcb", f"{board}.kicad_pro", f"{board}.kicad_sch",
    )
    if mode == "mechanical":
        outputs = ("carrier.stl", "lid.stl", "carrier.step", "lid.step")
    else:
        for table, library in (("sym-lib-table", "SATA.kicad_sym"), ("fp-lib-table", "SATA.pretty")):
            assert f"${{KIPRJMOD}}/{library}" in (destination / table).read_text(), table
    different = []
    for name in outputs:
        if comparable(source / name) == comparable(destination / name):
            print(f"Equivalent: {name}")
        else:
            different.append(name)
    if different:
        raise SystemExit(f"Output differences: {', '.join(different)}")


if __name__ == "__main__":
    main()
