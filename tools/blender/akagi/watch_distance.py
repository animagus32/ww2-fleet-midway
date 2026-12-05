"""Build the distant Akagi watch from the published models and station roster."""
import argparse
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from aircraft_drive_assets import pack, unpack


def faces(fleet, work, gltfpack):
    doc, binary = unpack((fleet / "portrait.glb").read_bytes())
    # The viewer binds the original materials and textures to both meshes.
    for material in doc["materials"]:
        material["pbrMetallicRoughness"].pop("baseColorTexture", None)
    for key in ("images", "textures", "samplers"):
        doc.pop(key, None)
    geometry = work / "geometry.glb"
    geometry.write_bytes(pack(doc, binary))
    subprocess.run([gltfpack, "-i", geometry, "-o", fleet / "exhibit/watch-distance.glb",
                    "-cc", "-noq", "-kn", "-kv", "-si", "0.02", "-se", "0.04", "-sa"], check=True)


def stations(fleet, work, gltfpack):
    roster = json.loads((fleet / "exhibit.json").read_text())["watchRoster"]
    ships = ("carrier", "arashi", "nowaki", "haruna")
    doc, binary = unpack((fleet / "watch.glb").read_bytes())
    # Simplify each body in its own coordinates, before distributing it along the deck.
    names = {"display__kit_" + ship for ship in ships}
    names.update("display__" + row["role"] for ship in ships for row in roster[ship])
    doc["nodes"] = [n for n in doc["nodes"] if n.get("name") in names]
    doc["scenes"] = [{"nodes": list(range(len(doc["nodes"])))}]
    source, reduced = work / "stations.glb", work / "figures.glb"
    source.write_bytes(pack(doc, binary))
    subprocess.run([gltfpack, "-i", source, "-o", reduced, "-noq", "-kn",
                    "-si", "0.10", "-se", "0.025", "-sa", "-sv"], check=True)
    doc, binary = unpack(reduced.read_bytes())
    shapes = {n["name"]: doc["meshes"][n["mesh"]] for n in doc["nodes"]}
    paint = doc["materials"][0]
    doc.update(nodes=[], meshes=[], materials=[])
    for index, ship in enumerate(ships):
        # Separate material names preserve one batch per independently moving ship.
        doc["materials"].append(dict(paint, name=ship))
        layout = [("kit_" + ship, {})]
        for row in roster[ship]:
            angle = math.radians(row["heading"]) * .5
            layout.append((row["role"], dict(translation=[row["x"], row["z"], -row["y"]],
                                             rotation=[0, math.sin(angle), 0, math.cos(angle)],
                                             scale=[row["scale"]] * 3)))
        for key, transform in layout:
            shape = shapes["display__" + key]
            doc["nodes"].append(dict(transform, mesh=len(doc["meshes"])))
            doc["meshes"].append({"primitives": [dict(p, material=index) for p in shape["primitives"]]})
    doc["scenes"] = [{"nodes": list(range(len(doc["nodes"])))}]
    source.write_bytes(pack(doc, binary))
    subprocess.run([gltfpack, "-i", source, "-o", reduced, "-noq", "-km", "-mm", "-cc"], check=True)
    doc, binary = unpack(reduced.read_bytes())
    batches = [p for mesh in doc["meshes"] for p in mesh["primitives"]]
    assert len(batches) == len(ships) == len({p["material"] for p in batches})
    doc["meshes"] = [{"primitives": [p]} for p in batches]
    doc["nodes"] = [{"name": "station__" + doc["materials"][p["material"]]["name"], "mesh": i}
                    for i, p in enumerate(batches)]
    doc["scenes"] = [{"nodes": list(range(len(batches)))}]
    (fleet / "exhibit/watch-stations.glb").write_bytes(pack(doc, binary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fleet", type=Path)
    parser.add_argument("--gltfpack", default="gltfpack")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        faces(args.fleet, Path(directory), args.gltfpack)
        stations(args.fleet, Path(directory), args.gltfpack)
