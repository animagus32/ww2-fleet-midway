from http.server import ThreadingHTTPServer
from threading import Thread
from unittest import TestCase
from unittest.mock import patch

import requests

import fleet_agent
import serve


def board(size=5):
    return {"side": "red", "time": 1, "units": [
        {"id": f"{side}{i}", "hp": 0 if i == 4 else 100, "policy": "free", "action": "guard",
         "lane": "upper", "zone": "center", "kind": "旗舰" if not i else "轻型护航"}
        for side in ("red", "blue") for i in range(size)
    ]}


class FleetAgentTest(TestCase):
    def test_response_whitelist_and_duplicates(self):
        items = [{"id": uid, "action": action, "reason": reason} for uid, action, reason in (
            ("red1", "advance", "争夺对方旗舰"), ("blue2", "guard", "越界"), ("red2", "bogus", "无效"),
            ("red1", "guard", "重复"), ("red4", "guard", "退场"), ("red2", "guard", " ")
        )]
        with patch.object(fleet_agent.fleet_provider, "call_json_llm", return_value=({"decisions": items}, "openai")):
            self.assertEqual(fleet_agent.decide(board()), {"provider": "openai", "decisions": items[:1]})

    def test_individual_aircraft_decisions(self):
        state = board(9)
        for unit in state["units"]:
            if int(unit["id"][-1]) >= 3:
                unit["kind"] = "战斗机"
        actions = [{"id": "red8", "action": "guard", "reason": "六号机照应旗舰。", "reasonEn": "Aircraft six guards the flagship."}]
        with patch.object(fleet_agent.fleet_provider, "call_json_llm", return_value=({"decisions": actions}, "test")):
            self.assertEqual(fleet_agent.decide(state)["decisions"], actions)
        state["units"][-1]["id"] = "red8"
        with self.assertRaises(ValueError):
            fleet_agent.clean_snapshot(state)

    def test_offline_works_without_credentials(self):
        with patch.object(fleet_agent.fleet_provider, "load_provider_config", return_value=("",) * 7), \
             patch.object(fleet_agent.fleet_provider.requests, "post", side_effect=AssertionError("unexpected network request")):
            self.assertEqual(fleet_agent.decide(board()), {"provider": "local", "decisions": []})

    def test_loopback_endpoint(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), serve.FleetHandler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            origin = f"http://127.0.0.1:{server.server_port}"
            url = origin + "/api/fleet/decide"
            try:
                for page in ("/", *(f"/{name}" for name in sorted(serve.PAGES))):
                    self.assertEqual(requests.get(origin + page, timeout=3).status_code, 200)
                catalog = requests.get(origin + "/runtime/fleet/catalog.json",
                                       headers={"Accept-Encoding": "gzip"}, timeout=3)
                self.assertIn("detail_ship", catalog.json()["models"])
                self.assertEqual(catalog.headers["Cache-Control"], "no-cache")
                self.assertEqual(catalog.headers.get("Content-Encoding"), "gzip")
                self.assertLess(int(catalog.headers["Content-Length"]), len(catalog.content))
                self.assertIn("ETag", catalog.headers)
                self.assertEqual(requests.get(origin + "/runtime/fleet/catalog.json",
                                              headers={"If-None-Match": catalog.headers["ETag"]}, timeout=3).status_code, 304)
                dauntless = requests.get(origin + "/runtime/fleet/dauntless.glb",
                                         headers={"Accept-Encoding": "gzip"}, timeout=3)
                self.assertEqual(dauntless.status_code, 200)
                self.assertIsNone(dauntless.headers.get("Content-Encoding"))
                self.assertIn("ETag", dauntless.headers)
                self.assertEqual(requests.get(origin + "/tools/blender/akagi/akagi-1942.html", timeout=3).status_code, 404)
                self.assertEqual(requests.get(origin + "/.env.example", timeout=3).status_code, 404)
                self.assertEqual(requests.get(origin + "/", headers={"Host": "example.test"}, timeout=3).status_code, 403)
                self.assertEqual(requests.post(url, json=board(), timeout=3).status_code, 403)
                with patch.object(fleet_agent.fleet_provider, "call_json_llm", return_value=(None, "local")) as llm:
                    def post(data):
                        return requests.post(url, json=data, headers={"Origin": origin}, timeout=3)
                    invalid = board()
                    invalid["units"][1]["id"] = "red0"
                    self.assertEqual(post(invalid).status_code, 400)
                    self.assertEqual(post({"side": [], "time": 0}).status_code, 400)
                    llm.assert_not_called()
                    with fleet_agent.SIDE_LOCKS["red"]:
                        self.assertEqual(post(board()).json()["provider"], "local")
                    self.assertEqual(post(board()).json(), {"provider": "local", "decisions": []})
                    llm.assert_called_once()
            finally:
                server.shutdown()
                thread.join()
