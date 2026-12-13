"""Build the distant Akagi watch from the published models and station roster."""
import argparse
import json
import math
from pathlib import Path
import struct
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


def lookout(fleet, work, gltfpack):
    reduced = work / "lookout-reduced.glb"
    subprocess.run([gltfpack, "-i", fleet / "lookout.glb", "-o", reduced, "-noq", "-kn", "-km", "-kv",
                    "-si", "0.034", "-se", "0.012", "-sa"], check=True)
    doc, chunk = unpack(reduced.read_bytes())
    # -noq permits direct access to the float UVs and normalized byte vertex colours.
    data = bytearray(chunk[8:])

    def attribute(primitive, name):
        accessor = doc["accessors"][primitive["attributes"][name]]
        view = doc["bufferViews"][accessor["bufferView"]]
        return view["byteOffset"] + accessor.get("byteOffset", 0), view["byteStride"], accessor["count"]

    # Sample the published albedo into the surviving vertices. The face texture and the
    # pre-existing brow/hair vertex colours both contribute to the distant head.
    resolution = 128
    pixels = {}
    srgb = [i / 255 for i in range(256)]
    linear = [s / 12.92 if s <= .04045 else ((s + .055) / 1.055) ** 2.4 for s in srgb]
    for part in doc["meshes"][0]["primitives"]:
        material = doc["materials"][part["material"]]
        pbr = material["pbrMetallicRoughness"]
        tint = pbr.get("baseColorFactor", [1, 1, 1, 1])
        texture = pbr.get("baseColorTexture")
        if texture:
            image = doc["textures"][texture["index"]]["source"]
            if image not in pixels:
                view = doc["bufferViews"][doc["images"][image]["bufferView"]]
                start = view["byteOffset"]
                pixels[image] = subprocess.run([
                    "ffmpeg", "-v", "error", "-i", "pipe:0", "-vf", f"scale={resolution}:{resolution}:flags=area",
                    "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"],
                    input=data[start:start + view["byteLength"]], stdout=subprocess.PIPE, check=True).stdout
            uv, uv_stride, _ = attribute(part, "TEXCOORD_0")
        color, stride, count = attribute(part, "COLOR_0")
        for i in range(count):
            if texture:
                u, v = struct.unpack_from("<2f", data, uv + i * uv_stride)
                pixel = 3 * (int(v % 1 * resolution) * resolution + int(u % 1 * resolution))
            for channel in range(3):
                index = color + stride * i + channel
                albedo = linear[pixels[image][pixel + channel]] if texture else 1
                data[index] = round(data[index] * tint[channel] * albedo)
        part["attributes"].pop("TEXCOORD_0", None)
        part["material"] = int(material["name"].startswith("Web Optics") and "strap" not in material["name"])

    doc["materials"] = [dict(name=name, pbrMetallicRoughness=dict(metallicFactor=metal, roughnessFactor=rough))
                        for name, metal, rough in [("Lookout uniform and skin", 0, .82), ("Binoculars", .23, .36)]]
    for key in ("images", "textures", "samplers"):
        doc.pop(key, None)
    reduced.write_bytes(pack(doc, chunk[:8] + data))
    subprocess.run([gltfpack, "-i", reduced, "-o", fleet / "exhibit/lookout-distance.glb", "-cc", "-ce", "ext",
                    "-kn", "-kv", "-noq"], check=True)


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
        lookout(args.fleet, Path(directory), args.gltfpack)
