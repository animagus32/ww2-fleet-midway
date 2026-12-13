"""Export the live fleet exhibit as a self-contained HTML with native ES modules."""
import argparse
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

try:
    from export_core import ROOT, STATIC, embed_file, inline_page_modules, module_map, script_json
except ImportError:  # imported as tools.export_fleet_exhibit
    from tools.export_core import ROOT, STATIC, embed_file, inline_page_modules, module_map, script_json

ENTRY = ROOT / "midway-fleet.html"


def manifest_files(value, path=()):
    if isinstance(value, str) and value.startswith("runtime/fleet/"):
        yield path, value
    elif isinstance(value, (dict, list)):
        entries = value.items() if isinstance(value, dict) else enumerate(value)
        for key, child in entries:
            yield from manifest_files(child, (*path, key))


def export(output):
    output = output.resolve()
    if output.is_relative_to(STATIC) or output == ENTRY:
        raise ValueError("Choose an export path outside the runtime assets and the live page")

    page = ENTRY.read_text().replace('<html ', '<html data-fleet-offline ', 1)
    page = re.sub(r'<a\b[^>]*\bdata-online\b[^>]*>.*?</a>', "", page)
    page = re.sub(r'(?:src|poster)="(runtime/fleet/[^"]+)"',
                  lambda m: m[0].replace(m[1], embed_file(m[1], ROOT, STATIC)), page)
    page = re.sub(r'<link rel="stylesheet" href="([^"]+)">',
                  lambda m: "<style>\n" + (ROOT / m[1]).read_text() + "</style>", page)
    scripts = []
    blocks = []
    files = {}
    for key in ("catalog", "exhibit"):
        manifest = json.loads((STATIC / f"{key}.json").read_text())
        references = []
        for path, name in manifest_files(manifest):
            if name not in files:
                files[name] = len(blocks)
                blocks.append(("application/octet-stream", embed_file(name, ROOT, STATIC)))
            references.append((path, files[name]))
        # Each ship has its own dense table of exhaust vertices and indices.
        # Leave these out of the startup JSON until the ship is displayed.
        if key == "exhibit":
            ships = manifest.get("exhaust", {}).get("ships", {})
            for ship, plumes in ships.items():
                references.append((("exhaust", "ships", ship), len(blocks)))
                blocks.append(("application/json", script_json(plumes)))
                ships[ship] = None
        packed = {"manifest": manifest, "references": references}
        scripts.append(f'<script type="application/json" data-asset-blocks id="fleet-{key}">{script_json(packed)}</script>')
    for index, (mime, payload) in enumerate(blocks):
        scripts.append(f'<script type="{mime}" id="fleet-asset-{index}">{payload}</script>')
    page = inline_page_modules(page, scripts, ROOT, entry_error="window.fleetEntryError")

    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=output.parent, encoding="utf-8", delete=False) as temp:
        pending = Path(temp.name)
        try:
            temp.write(page)
            temp.flush()
            pending.chmod(0o644)
            os.replace(pending, output)
        finally:
            pending.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    target = parser.parse_args().output
    export(target)
    print(f"{target} ({target.stat().st_size / 1048576:.1f} MiB)")
