import base64
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import export_fleet_exhibit as exhibit


class FleetExhibitTest(unittest.TestCase):
    def test_module_map_follows_relative_reexports(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / 'parts').mkdir()
            (root / 'parts/roster.mjs').write_text('export const field = [];')
            (root / 'parts/stats.mjs').write_text('export const size = 4;')
            (root / 'parts/summary.mjs').write_text('export * from "./stats.mjs";')
            index = root / 'index.mjs'
            index.write_text('export {\n  field as FIELD\n} from "./parts/roster.mjs";\n'
                             'export * as stats from "./parts/summary.mjs";\n'
                             'export {local};\nconst local = 0;')
            key, mapping = exhibit.module_map(index, root)
            imports = mapping['imports']

            def source(name):
                return base64.b64decode(imports[name].split(',', 1)[1]).decode()

            self.assertIn('} from "fleet/parts/roster.mjs"', source(key))
            self.assertIn('export * as stats from "fleet/parts/summary.mjs"', source(key))
            self.assertIn('export * from "fleet/parts/stats.mjs"', source('fleet/parts/summary.mjs'))
            self.assertIn('export {local};', source(key))
            self.assertIn('fleet/parts/roster.mjs', imports)
            self.assertIn('fleet/parts/stats.mjs', imports)

    def test_shared_catalog_has_base_and_local_detail_for_every_ship(self):
        catalog = json.loads((exhibit.STATIC / "catalog.json").read_text())
        ships = {"ship", "yorktown", "arashi", "nowaki", "haruna", "northampton", "hammann", "sub"}
        models = catalog["models"]
        self.assertEqual({k[7:] for k in models if k.startswith("detail_")}, ships)
        for key in ships:
            for name in (key, "detail_" + key):
                with (exhibit.ROOT / models[name]).open("rb") as model:
                    self.assertEqual(model.read(4), b"glTF")
        entry, mapping = exhibit.module_map(exhibit.ROOT / "lib/fleet-exhibit/view.js")
        self.assertIn(entry, mapping["imports"])
        self.assertIn("fleet/lib/fleet-ocean.mjs", mapping["imports"])
        self.assertIn("fleet/lib/fleet-assets.mjs", mapping["imports"])
        layout = mapping["imports"]["fleet/lib/fleet-exhibit/flag-layout.json"]
        self.assertTrue(layout.startswith("data:application/json;base64,"))

    def test_offline_uses_current_files_and_survives_incomplete_export(self):
        with TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            assets = root / "runtime/fleet"
            assets.mkdir(parents=True)
            model = assets / "ship.glb"
            model.write_bytes(b"first")
            sample = "runtime/fleet/ship.glb"
            cold_ship = assets / "other.glb"
            cold_ship.write_bytes(b"another ship")
            catalog = {"sample": sample, "variants": [sample, "runtime/fleet/other.glb"]}
            display = {"sample": sample, "exhaust": {"ships": {"ship": [{"pos": [[1, 2, 3]]}]}}}
            (assets / "catalog.json").write_text(json.dumps(catalog))
            (assets / "exhibit.json").write_text(json.dumps(display))
            (root / "view.js").write_text('import {pose} from "./pose.js";')
            (root / "pose.js").write_text('export const pose=()=>import("./optional.js");\n'
                                          'export const byName=id=>import("./variant-"+id);')
            (root / "optional.js").write_text("export const value=1;")
            page = root / "midway-fleet.html"
            (root / "language.mjs").write_text('import "./messages.mjs";')
            (root / "messages.mjs").write_text('export const name="Fleet";')
            page.write_text('<html lang="zh-CN"><script type="module" src="language.mjs"></script>'
                            '<script type="module" src="view.js"></script></html>')
            output = root / "dist" / page.name
            with patch.multiple(exhibit, ROOT=root, STATIC=assets, ENTRY=page):
                for contents in (b"first", b"revised"):
                    model.write_bytes(contents)
                    exhibit.export(output)
                    html = output.read_text()
                    catalog_text = re.search(r'id="fleet-catalog">([^<]+)', html)[1]
                    exhibit_text = re.search(r'id="fleet-exhibit">([^<]+)', html)[1]
                    self.assertNotIn("base64", catalog_text + exhibit_text)
                    self.assertNotIn('"pos"', exhibit_text)
                    index = json.loads(catalog_text)["references"][0][1]
                    encoded = re.search(fr'id="fleet-asset-{index}">([^<]+)', html)[1]
                    self.assertEqual(base64.b64decode(encoded.split(",")[1]), contents)
                    self.assertEqual(html.count(encoded), 1)
                    self.assertEqual(html.count('type="importmap"'), 1)
                    self.assertLess(html.index('type="importmap"'), html.index('type="module"'))
                    self.assertIn('import "fleet/language.mjs";', html)
                    self.assertIn('"fleet/messages.mjs"', html)
                    self.assertIn('"fleet/pose.js"', html)
                    imports = json.loads(re.search(r'<script type="importmap">([^<]+)', html)[1])["imports"]
                    pose = base64.b64decode(imports["fleet/pose.js"].split(",")[1]).decode()
                    self.assertIn('import("fleet/optional.js")', pose)
                    self.assertIn("fleet/optional.js", imports)
                    self.assertIn('<html data-fleet-offline lang="zh-CN">', html)
                    self.assertIn('import("fleet/view.js").catch(window.fleetEntryError)', html)
                self.check_lazy_read(output)
                model.unlink()
                with self.assertRaises(FileNotFoundError):
                    exhibit.export(output)
                self.assertEqual(output.read_text(), html)

    def check_lazy_read(self, output):
        # Use the real JS reader on the small exported fixture. Track accesses
        # to script text so an eager decode is visible without timing a browser.
        script = r"""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {readFleetData} from './lib/fleet-assets.mjs';

const html = readFileSync(process.argv[1], 'utf8'), blocks = new Map(), reads = [];
const tags = /<script type="([^"]+)"( data-asset-blocks)? id="([^"]+)">([^<]*)<\/script>/g;
for (const [,type,marked,id,text] of html.matchAll(tags)) {
    blocks.set(id, {type, hasAttribute: name => !!marked && name === 'data-asset-blocks',
        get textContent() { if (id.startsWith('fleet-asset-')) reads.push(id); return text; },
        remove() { blocks.delete(id); }});
}
globalThis.document = {getElementById: id => blocks.get(id)};
const [catalog, exhibit] = await Promise.all([readFleetData('catalog'), readFleetData('exhibit')]);
assert.deepEqual(Object.keys(exhibit.exhaust.ships), ['ship']);
assert.deepEqual(reads, []);
const url = catalog.sample;
assert.equal(Buffer.from(url.split(',')[1], 'base64').toString(), 'revised');
assert.equal(catalog.variants[0], url);
assert.equal(exhibit.sample, url);
assert.equal(reads.length, 1);
assert.deepEqual(exhibit.exhaust.ships.ship, [{pos: [[1,2,3]]}]);
assert.equal(reads.length, 2);
assert.equal(await readFleetData('catalog'), catalog);
assert.equal([...blocks.keys()].filter(id => id.startsWith('fleet-asset-')).length, 1);

// Other offline exhibits still use an unmarked manifest of ordinary data URLs.
const legacy = await import('./lib/fleet-assets.mjs?legacy');
blocks.set('fleet-catalog', {hasAttribute: () => false, textContent: JSON.stringify({sample: url})});
assert.equal((await legacy.readFleetData('catalog')).sample, url);
"""
        subprocess.run(["node", "--input-type=module", "-e", script, str(output)],
                       cwd=Path(__file__).resolve().parents[1], check=True)
