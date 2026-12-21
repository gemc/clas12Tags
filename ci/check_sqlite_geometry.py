"""Validate the geometry dependencies GEMC resolves from a SQLite database."""

import argparse
from collections import defaultdict
from contextlib import closing
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET


def dependencies(mother, shape):
    if mother != "root":
        yield "mother", mother
    if shape.startswith("CopyOf "):
        yield "source", shape[len("CopyOf "):].strip()
    elif shape.startswith("ReplicaOf:"):
        yield "source", shape[len("ReplicaOf:"):].strip()
    elif shape.startswith("Operation:"):
        for operand in re.split(r"[-+*/]", shape.split(":", 1)[1].lstrip("@~ ")):
            yield "operand", operand.strip()


def snapshots(db, variations):
    data = defaultdict(lambda: defaultdict(dict))
    for table, shape in (("geometry", "type"), ("cad", "''")):
        rows = db.execute(f"SELECT system, variation, run, name, mother, {shape} FROM {table}")
        for system, variation, run, name, mother, kind in rows:
            if variation != variations.get(system, "default"):
                continue
            volumes = data[system][run]
            refs = tuple(dependencies(mother, kind))
            if name in volumes and volumes[name] != refs:
                raise ValueError(f"{system} run {run} has conflicting dependencies for {name}")
            volumes[name] = refs
    return data


def check_run(data, run, systems=None, native_targets=()):
    # Resolve each system independently, including CAD. A run may update only one of them.
    active = {}
    for system in data if systems is None else systems:
        effective = max((r for r in data.get(system, {}) if r <= run), default=None)
        if effective is not None:
            active[system] = effective
        elif systems is not None:
            yield f"RUNNO={run} missing system {system}"
    if active.get("target") in native_targets and active.get("target_cad", -1) < active["target"]:
        # RGC and RGL target configurations do not request the preceding target's CAD.
        active.pop("target_cad", None)

    volumes = {}
    for system, effective in active.items():
        for name, refs in data[system][effective].items():
            if name in volumes:
                yield f"RUNNO={run} duplicate volume {name} in {volumes[name][0]} and {system}"
            volumes[name] = system, refs

    # Only referenced volumes can participate in a cycle. Most volumes are leaves.
    referenced = set()
    for name, (system, refs) in volumes.items():
        for relation, dependency in refs:
            if dependency not in volumes:
                yield (f"RUNNO={run} {system} run {active[system]} volume {name} "
                       f"has missing {relation} {dependency!r}")
            else:
                referenced.add(dependency)
    graph = {name: [ref for _, ref in volumes[name][1]] for name in referenced}
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        yield f"RUNNO={run} cyclic geometry dependencies: {' -> '.join(error.args[1])}"


def card_systems(card):
    systems = {}
    for detector in ET.parse(card).iter("detector"):
        if detector.get("factory") in ("SQLITE", "SQLITECAD") and detector.get("variation") != "empty":
            systems[detector.attrib["name"]] = detector.get("variation", "default")
    # CTOF uses the native entry for readout only. Its volumes are all CAD.
    if "ctof_cad" in systems:
        systems.pop("ctof", None)
    return systems


def validate(data, args, systems):
    if args.gcard:
        yield from check_run(data, args.run, systems)
        return

    for system, *runs in args.expect:
        for run in map(int, runs):
            if run not in data.get(system, {}):
                yield f"Missing expected {system} snapshot at run {run}"

    transitions = {r for snapshots in data.values() for r in snapshots}
    if not transitions:
        yield "No default geometry snapshots"
    for run in [args.run, *sorted(transitions - {args.run})]:
        yield from check_run(data, run, native_targets=args.native_targets)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--gcard", type=Path)
    parser.add_argument("--expect", nargs="+", action="append", default=[])
    parser.add_argument("--native-targets", nargs="+", type=int, default=[])
    args = parser.parse_args()
    systems = card_systems(args.gcard) if args.gcard else {}
    with closing(sqlite3.connect(args.database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        data = snapshots(db, systems)
    errors = list(validate(data, args, systems))
    if errors:
        sys.exit("\n".join(errors[:30]) + f"\n{len(errors)} geometry errors in {args.database}")
    scope = args.gcard or f"all transitions in {len(data)} systems"
    print(f"SQLite geometry checks passed for {scope} and RUNNO={args.run}")


if __name__ == "__main__":
    main()
