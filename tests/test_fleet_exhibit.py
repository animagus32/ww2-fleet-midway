import base64
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import export_fleet_exhibit as exhibit


class FleetExhibitTest(unittest.TestCase):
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
            for name in ("catalog", "exhibit"):
                (assets / (name + ".json")).write_text('{"sample":"runtime/fleet/ship.glb"}')
            (root / "view.js").write_text('import {pose} from "./pose.js";')
            (root / "pose.js").write_text("export const pose=1;")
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
                    encoded = json.loads(re.search(r'id="fleet-catalog">([^<]+)', html)[1])["sample"]
                    self.assertEqual(base64.b64decode(encoded.split(",")[1]), contents)
                    self.assertEqual(html.count('type="importmap"'), 1)
                    self.assertLess(html.index('type="importmap"'), html.index('type="module"'))
                    self.assertIn('import "fleet/language.mjs";', html)
                    self.assertIn('"fleet/messages.mjs"', html)
                    self.assertIn('"fleet/pose.js"', html)
                    self.assertIn('<html data-fleet-offline lang="zh-CN">', html)
                    self.assertIn('import("fleet/view.js").catch(window.fleetEntryError)', html)
                model.unlink()
                with self.assertRaises(FileNotFoundError):
                    exhibit.export(output)
                self.assertEqual(output.read_text(), html)
