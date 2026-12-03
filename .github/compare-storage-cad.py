"""Compare KiCad and fabrication output from matching clean builds."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile

from kicad_gerber_geometry import geometry
from kicad_pcb_order import canonical_board


def fabrication_contents(path):
    with ZipFile(path) as archive:
        assert archive.testzip() is None, path
        members = {name: archive.read(name) for name in archive.namelist()}
    assert sum(data.rstrip().endswith(b"M02*") for data in members.values()) == 11, members.keys()
    assert any(name.endswith(".drl") and data.startswith(b"M48") for name, data in members.items())
    normalized = {}
    for name, data in members.items():
        if data.rstrip().endswith(b"M02*"):
            normalized[name] = geometry(data)
        elif name.endswith(".gbrjob"):
            job = json.loads(data)
            job.get("Header", {}).pop("CreationDate", None)
            normalized[name] = job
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
        return canonical_board(path.read_text())
    if suffix == ".rpt":
        report = path.read_text()
        assert report.strip(), path
        assert "; error" not in report, path
        return [
            line for line in report.splitlines()
            if not line.startswith(("** Created on", "ERC report ("))
        ]
    result = path.read_bytes()
    assert result, path
    return result


def main():
    board, source_dir, destination_dir = sys.argv[1:]
    source, destination = Path(source_dir), Path(destination_dir)
    outputs = (
        "BOM.csv", "erc.rpt", "drc.rpt",
        f"{board}-cpl.csv", f"{board}-gerbers.zip",
        f"{board}.kicad_pcb", f"{board}.kicad_pro", f"{board}.kicad_sch",
    )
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
