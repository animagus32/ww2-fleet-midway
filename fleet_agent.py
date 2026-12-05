"""Model-assisted moves for the fleet board game."""
import json
from threading import Lock

import fleet_provider

SIDES = ("red", "blue")
ACTIONS = ("advance", "guard", "contest")
CHOICE_FIELDS = {
    "policy": ("free", "guard", "press"),
    "action": ACTIONS,
    "lane": ("upper", "middle", "lower"),
    "zone": ("red", "center", "blue"),
    "kind": ("旗舰", "轻型护航", "重型护航", "战斗机", "攻击机", "轻型机群", "重型机群"),
}
SIDE_LOCKS = {side: Lock() for side in SIDES}
PROMPT = """你在玩一个虚构的双边棋盘小游戏。输入是棋子所在的格区、耐久百分比与开局偏好。
双方编号 0 是旗舰，每架飞机都有独立编号。旗舰耐久先归零的一方输，300 秒后比较旗舰剩余耐久。
为指定 side 的每枚存活棋子从三个游戏动作中选一个：advance 争夺对方旗舰，guard 照应己方旗舰，
contest 参与附近的棋子交锋。结合棋局变化和各棋子的 policy（free 自由、guard 照应、press 争胜）选择。
仅返回 JSON {"decisions":[{"id":"棋子编号","action":"动作枚举","reason":"一句中文，说明与当前棋局的关系","reasonEn":"同一句理由的简短英文翻译"}]}。"""


def clean_snapshot(body):
    side, elapsed, units = (body.get(key) for key in ("side", "time", "units"))
    if side not in SIDES or type(elapsed) is not int or not 0 <= elapsed <= 300:
        raise ValueError("对局状态无效。")
    if not isinstance(units, list) or len(units) not in (10, 18):
        raise ValueError("对局的双方单位数量无效。")
    remaining = {f"{team}{slot}" for team in SIDES for slot in range(len(units) // 2)}
    cleaned = []
    for unit in units:
        if not isinstance(unit, dict):
            raise ValueError("单位状态无效。")
        uid, hp = unit.get("id"), unit.get("hp")
        if not isinstance(uid, str) or uid not in remaining or type(hp) is not int or not 0 <= hp <= 100:
            raise ValueError("单位编号或耐久无效。")
        if any(unit.get(key) not in options for key, options in CHOICE_FIELDS.items()):
            raise ValueError("单位方针或格区无效。")
        remaining.remove(uid)
        cleaned.append({"id": uid, "hp": hp, **{key: unit[key] for key in CHOICE_FIELDS}})
    return {"side": side, "time": elapsed, "units": cleaned}


def clean_decisions(reply, allowed):
    entries = reply.get("decisions") if isinstance(reply, dict) else None
    if not isinstance(entries, list):
        return []
    result = []
    seen = set()
    for item in entries[:10]:
        if not isinstance(item, dict):
            continue
        uid, action, reason = (item.get(key) for key in ("id", "action", "reason"))
        if (not isinstance(uid, str) or uid not in allowed or uid in seen or action not in ACTIONS
                or not isinstance(reason, str) or not reason.strip()):
            continue
        result.append({"id": uid, "action": action, "reason": reason.strip()[:90]})
        reason_en = item.get("reasonEn")
        if isinstance(reason_en, str) and reason_en.strip():
            result[-1]["reasonEn"] = reason_en.strip()[:240]
        seen.add(uid)
    return result


def decide(body):
    board = clean_snapshot(body)
    side = board["side"]
    allowed = {u["id"] for u in board["units"] if u["hp"] and u["id"].startswith(side)}
    fallback = {"provider": "local", "decisions": []}
    lock = SIDE_LOCKS[side]
    if not allowed or not lock.acquire(blocking=False):
        return fallback
    try:
        reply, provider = fleet_provider.call_json_llm(
            PROMPT, json.dumps(board, ensure_ascii=False),
            validator=lambda value: bool(clean_decisions(value, allowed)),
        )
        decisions = clean_decisions(reply, allowed)
        return {"provider": provider, "decisions": decisions} if decisions else fallback
    finally:
        lock.release()
