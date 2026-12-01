"""违法线索责任队移交、接手回执与巡护路线取证协同。

这个服务把「违法线索」交接过程中最容易被漏掉的三件事显式记下来：

1. **责任归属**：线索由哪个队移交、哪个单位/经办人实际接手，形成
   `线索接手回执`（receipt）。后续反馈权限只认这张回执。
2. **证据出处**：巡护路线现场取证的证据编号、原队、取证时间、材料归属
   固化在证据台账里；移交只改变保管单位，不改证据编号和原队。
3. **传输续办**：照片分片上传按证据编号 + 原件指纹幂等。断线、换队接手、
   重复补传都从原取证续办，不会另占一个证据号。

本模块的数据不放进 `app.store` 的业务表，避免改变既有模块数量；它是一张
围绕线索交接的协同台账。所有写操作都会追加审计事件，供「回看实际签办人
与证据原队」使用。
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.store import store

# ---------------------------------------------------------------------------
# 常量与内存台账
# ---------------------------------------------------------------------------

TEAM_WEST = "西队"
TEAM_EAST = "东队"

EVIDENCE: list[dict[str, Any]] = []
RECEIPTS: list[dict[str, Any]] = []
CREDENTIALS: list[dict[str, Any]] = []
EVENTS: list[dict[str, Any]] = []


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def _seed() -> None:
    """准备一宗正在交接的线索（ILLE-2026-002）。

    西队在移交前获准补拍一张现场照片，只传到一半就断线；证据 1 处于
    「传输中断」，西队仍持有补证凭据。东队尚未接手，回执也还不存在。
    """
    EVIDENCE.clear()
    RECEIPTS.clear()
    CREDENTIALS.clear()
    EVENTS.clear()

    EVIDENCE.extend([
        {
            "id": 1,
            "证据编号": "QV-2026-0031",
            "线索ID": 2,
            "线索编号": "ILLE-2026-002",
            "路线ID": 3,
            "现场": "东岭实验区（路线E段）盗伐现场",
            "材料名称": "盗伐现场全景照片.jpg",
            "原件指纹": "sha256:9f2c41d7e0b84a6c",
            "原队": TEAM_WEST,
            "取证时间": "2026-09-28 10:20",
            "材料归属": TEAM_WEST,
            "保管单位": TEAM_WEST,
            "取证经办人": "西队·李卫",
            "总块数": 4,
            "已收块": [0, 1],
            "状态": "传输中断",
            "采纳": False,
            "回巡护备查": False,
            "采纳待补": False,
            "处置去向": [
                {"时间": "2026-09-28 10:20", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "现场取证登记，原件归西队保管"},
                {"时间": "2026-09-28 10:35", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "移交前补证获批，开始补传全景照片"},
                {"时间": "2026-09-28 10:41", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "传输中断，已收 2/4 分片，待从原取证续传"},
            ],
        },
        {
            "id": 2,
            "证据编号": "QV-2026-0032",
            "线索ID": 2,
            "线索编号": "ILLE-2026-002",
            "路线ID": 3,
            "现场": "东岭实验区（路线E段）盗伐现场",
            "材料名称": "伐桩近景照片.jpg",
            "原件指纹": "sha256:4b7de91a02cc5f13",
            "原队": TEAM_WEST,
            "取证时间": "2026-09-28 10:12",
            "材料归属": TEAM_WEST,
            "保管单位": TEAM_WEST,
            "取证经办人": "西队·李卫",
            "总块数": 2,
            "已收块": [0, 1],
            "状态": "已上传",
            "采纳": False,
            "回巡护备查": False,
            "采纳待补": False,
            "处置去向": [
                {"时间": "2026-09-28 10:12", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "现场取证登记，原件归西队保管"},
                {"时间": "2026-09-28 10:18", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "照片上传完成"},
            ],
        },
        {
            "id": 3,
            "证据编号": "QV-2026-0007",
            "线索ID": 1,
            "线索编号": "ILLE-2026-001",
            "路线ID": 2,
            "现场": "清水河湿地外围（路线B段）捕鸟网现场",
            "材料名称": "捕鸟网拆除前后对比.jpg",
            "原件指纹": "sha256:11a0c3f8b622d9e4",
            "原队": TEAM_WEST,
            "取证时间": "2026-10-05 09:40",
            "材料归属": TEAM_WEST,
            "保管单位": "XX森林公安分局",
            "取证经办人": "西队·李卫",
            "总块数": 2,
            "已收块": [0, 1],
            "状态": "已上传",
            "采纳": True,
            "回巡护备查": True,
            "采纳待补": False,
            "处置去向": [
                {"时间": "2026-10-05 09:40", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "现场取证登记"},
                {"时间": "2026-10-06 14:00", "单位": "XX森林公安分局",
                 "经办人": "公安·周队", "说明": "随线索移交并办结采纳，已回巡护记录备查"},
            ],
        },
        {
            "id": 4,
            "证据编号": "QV-2026-0024",
            "线索ID": 3,
            "线索编号": "ILLE-2026-003",
            "路线ID": 1,
            "现场": "云顶山北坡（路线A段）兰科植物采集现场",
            "材料名称": "扣押兰科植物清点照片.jpg",
            "原件指纹": "sha256:73ee0b6a8c914d2f",
            "原队": TEAM_WEST,
            "取证时间": "2026-08-15 11:05",
            "材料归属": TEAM_WEST,
            "保管单位": "XX县林业局",
            "取证经办人": "西队·李卫",
            "总块数": 1,
            "已收块": [0],
            "状态": "已上传",
            "采纳": True,
            "回巡护备查": True,
            "采纳待补": False,
            "处置去向": [
                {"时间": "2026-08-15 11:05", "单位": TEAM_WEST,
                 "经办人": "西队·李卫", "说明": "现场取证登记"},
                {"时间": "2026-08-20 09:30", "单位": "XX县林业局",
                 "经办人": "林业局·王科", "说明": "办结采纳，已回巡护记录备查"},
            ],
        },
    ])

    # 西队移交前获批的补证凭据；移交不会自动作废这张在途凭据。
    CREDENTIALS.append({
        "凭据号": "UP-WEST-0001",
        "证据ID": 1,
        "单位": TEAM_WEST,
        "经办人": "西队·李卫",
        "用途": "移交前补证批准",
        "状态": "有效",
        "签发时间": "2026-09-28 10:35",
        "回执编号": None,
    })

    EVENTS.extend([
        {
            "id": 1, "线索ID": 2, "事件": "补充取证批准", "单位": TEAM_WEST,
            "经办人": "西队·李卫", "时间": "2026-09-28 10:35",
            "详情": "批准补拍「盗伐现场全景照片.jpg」，沿用原取证号 QV-2026-0031",
        },
        {
            "id": 2, "线索ID": 2, "事件": "传输中断", "单位": TEAM_WEST,
            "经办人": "西队·李卫", "时间": "2026-09-28 10:41",
            "详情": "已接收 2/4 分片，凭据 UP-WEST-0001 仍有效",
        },
    ])


_seed()


def reset_handover_state() -> None:
    """测试用：恢复到初始示例台账。"""
    _seed()


# ---------------------------------------------------------------------------
# 基础查询
# ---------------------------------------------------------------------------

def _clue(clue_id: int) -> dict[str, Any] | None:
    return store.find("illegal_clue", clue_id)


def _route(route_id: int | None) -> dict[str, Any] | None:
    if route_id is None:
        return None
    return store.find("patrol_route", int(route_id))


def _find_evidence(evidence_id: int) -> dict[str, Any] | None:
    for row in EVIDENCE:
        if int(row.get("id", 0)) == evidence_id:
            return row
    return None


def _receipt_for(clue_id: int) -> dict[str, Any] | None:
    for row in RECEIPTS:
        if int(row.get("线索ID", 0)) == clue_id:
            return row
    return None


def _evidence_for_clue(clue_id: int) -> list[dict[str, Any]]:
    return [row for row in EVIDENCE if int(row.get("线索ID", 0)) == clue_id]


def _credential(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    for row in CREDENTIALS:
        if row.get("凭据号") == token:
            return row
    return None


def _next_evidence_no() -> str:
    max_no = 0
    for row in EVIDENCE:
        value = str(row.get("证据编号", ""))
        suffix = value.rsplit("-", 1)[-1]
        if suffix.isdigit():
            max_no = max(max_no, int(suffix))
    return f"QV-2026-{max_no + 1:04d}"


def _next_receipt_no() -> str:
    max_no = 0
    for row in RECEIPTS:
        suffix = str(row.get("回执编号", "")).rsplit("-", 1)[-1]
        if suffix.isdigit():
            max_no = max(max_no, int(suffix))
    return f"JS-2026-{max_no + 1:04d}"


def _add_event(
    clue_id: int,
    event: str,
    unit: str,
    operator: str,
    detail: str,
) -> dict[str, Any]:
    row = {
        "id": max((int(item.get("id", 0)) for item in EVENTS), default=0) + 1,
        "线索ID": clue_id,
        "事件": event,
        "单位": unit,
        "经办人": operator,
        "时间": _now(),
        "详情": detail,
    }
    EVENTS.append(row)
    return row


def _dispose(evidence: dict[str, Any], unit: str, operator: str, note: str) -> None:
    evidence.setdefault("处置去向", []).append({
        "时间": _now(),
        "单位": unit,
        "经办人": operator,
        "说明": note,
    })


def _progress(evidence: dict[str, Any]) -> dict[str, Any]:
    total = int(evidence.get("总块数", 0) or 0)
    received = sorted({int(item) for item in evidence.get("已收块", [])})
    missing = [index for index in range(total) if index not in received]
    return {
        "总块数": total,
        "已收块数": len(received),
        "已收分片": received,
        "缺失分片": missing,
        "完成": total > 0 and not missing,
    }


def _evidence_view(evidence: dict[str, Any]) -> dict[str, Any]:
    """证据对外视图：把出处、当前保管、续传进度和处置去向一起给出。"""
    clue = _clue(int(evidence.get("线索ID", 0))) or {}
    route = _route(evidence.get("路线ID"))
    receipt = _receipt_for(int(evidence.get("线索ID", 0)))
    return {
        "id": evidence.get("id"),
        "证据编号": evidence.get("证据编号"),
        "线索ID": evidence.get("线索ID"),
        "线索编号": evidence.get("线索编号"),
        "路线ID": evidence.get("路线ID"),
        "路线名称": (route or {}).get("路线名称"),
        "现场": evidence.get("现场"),
        "材料名称": evidence.get("材料名称"),
        "原件指纹": evidence.get("原件指纹"),
        "原队": evidence.get("原队"),
        "取证时间": evidence.get("取证时间"),
        "材料归属": evidence.get("材料归属"),
        "取证经办人": evidence.get("取证经办人"),
        "当前保管单位": evidence.get("保管单位"),
        "状态": evidence.get("状态"),
        "上传进度": _progress(evidence),
        "采纳": bool(evidence.get("采纳")),
        "回巡护备查": bool(evidence.get("回巡护备查")),
        "采纳待补": bool(evidence.get("采纳待补")),
        "处置去向": list(evidence.get("处置去向", [])),
        "交接回执": (receipt or {}).get("回执编号"),
        "线索状态": clue.get("status"),
        "线索状态说明": clue.get("线索状态"),
    }


def _provenance(evidence: dict[str, Any]) -> dict[str, Any]:
    """回执里的证据出处快照：冻结移交当刻的原队、时间与材料归属。"""
    return {
        "证据ID": evidence.get("id"),
        "证据编号": evidence.get("证据编号"),
        "材料名称": evidence.get("材料名称"),
        "原件指纹": evidence.get("原件指纹"),
        "原队": evidence.get("原队"),
        "取证时间": evidence.get("取证时间"),
        "材料归属": evidence.get("材料归属"),
        "取证经办人": evidence.get("取证经办人"),
        "路线ID": evidence.get("路线ID"),
        "现场": evidence.get("现场"),
        "移交时状态": evidence.get("状态"),
        "移交时进度": _progress(evidence),
        "是否续传中": evidence.get("状态") != "已上传",
    }


def _receipt_view(receipt: dict[str, Any]) -> dict[str, Any]:
    return {
        "回执编号": receipt.get("回执编号"),
        "线索ID": receipt.get("线索ID"),
        "线索编号": receipt.get("线索编号"),
        "移交方": receipt.get("移交方"),
        "接手单位": receipt.get("接手单位"),
        "接手经办人": receipt.get("接手经办人"),
        "接手时间": receipt.get("接手时间"),
        "回执状态": receipt.get("回执状态"),
        "证据出处": list(receipt.get("证据出处", [])),
        "反馈签办人": receipt.get("反馈签办人"),
        "反馈单位": receipt.get("反馈单位"),
        "反馈时间": receipt.get("反馈时间"),
        "办结采纳材料": list(receipt.get("办结采纳材料", [])),
        "备注": receipt.get("备注", ""),
    }


def _issue_credential(
    evidence: dict[str, Any],
    unit: str,
    operator: str,
    purpose: str,
    receipt_no: str | None = None,
) -> dict[str, Any]:
    """登记一张续传凭据；同一证据可同时存在多张有效凭据（原队 + 接手队）。"""
    row = {
        "凭据号": f"UP-{uuid4().hex[:10].upper()}",
        "证据ID": evidence.get("id"),
        "单位": unit,
        "经办人": operator,
        "用途": purpose,
        "状态": "有效",
        "签发时间": _now(),
        "回执编号": receipt_no,
    }
    CREDENTIALS.append(row)
    return row


def _credential_view(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "凭据号": row.get("凭据号"),
        "证据ID": row.get("证据ID"),
        "证据编号": (_find_evidence(int(row.get("证据ID", 0))) or {}).get("证据编号"),
        "单位": row.get("单位"),
        "经办人": row.get("经办人"),
        "用途": row.get("用途"),
        "状态": row.get("状态"),
        "签发时间": row.get("签发时间"),
        "回执编号": row.get("回执编号"),
    }


def credentials_for_clue(clue_id: int) -> list[dict[str, Any]]:
    evidence_ids = {int(row["id"]) for row in _evidence_for_clue(clue_id)}
    return [
        _credential_view(row)
        for row in CREDENTIALS
        if int(row.get("证据ID", 0)) in evidence_ids
    ]


# ---------------------------------------------------------------------------
# 接手回执
# ---------------------------------------------------------------------------

def accept_handover(
    clue_id: int,
    unit: str,
    operator: str,
    evidence_ids: list[int] | None = None,
    fingerprints: list[str] | None = None,
) -> tuple[dict[str, Any] | None, str, int]:
    """接手单位签收线索，生成线索接手回执。

    - 只允许同一线索存在一张回执，重复接手直接返回冲突。
    - 如果调用方带上了「同一原件/原取证号」，必须能在该线索的证据台账里
      找到；找不到说明拿错了原件，拒绝接手。
    - 接手时自动为未传完的证据签发续传凭据，原队的在途凭据保持有效。
    """
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    if not unit.strip() or not operator.strip():
        return None, "办理接手回执必须提供接手单位和经办人", 400

    existing = _receipt_for(clue_id)
    if existing is not None:
        return None, (
            f"线索已由「{existing.get('接手单位')}」接手，"
            f"回执 {existing.get('回执编号')} 已生效，不能重复接手"
        ), 409

    evidence = _evidence_for_clue(clue_id)
    if not evidence:
        return None, "该线索还没有巡护路线取证记录，不能办理责任队移交", 409

    # 校验接手方拿到的原件是否属于本线索。
    provided = [int(item) for item in (evidence_ids or [])]
    known_ids = {int(row["id"]) for row in evidence}
    unknown = [item for item in provided if item not in known_ids]
    if unknown:
        return None, f"证据 {unknown} 不属于线索 {clue_id}，不能凭此接手", 400
    if fingerprints:
        known_fps = {str(row.get("原件指纹")) for row in evidence}
        unmatched = [item for item in fingerprints if item not in known_fps]
        if unmatched:
            return None, f"原件指纹 {unmatched} 与线索现有取证不匹配，不能接手", 400

    original_team = str(evidence[0].get("原队") or clue.get("原队") or TEAM_WEST)
    if unit == original_team:
        return None, f"「{unit}」是证据原队，不能自己接手自己的移交", 400

    receipt_no = _next_receipt_no()
    receipt: dict[str, Any] = {
        "回执编号": receipt_no,
        "线索ID": clue_id,
        "线索编号": clue.get("线索编号"),
        "移交方": original_team,
        "接手单位": unit,
        "接手经办人": operator,
        "接手时间": _now(),
        "回执状态": "已接手",
        "证据出处": [_provenance(row) for row in evidence],
        "反馈签办人": None,
        "反馈单位": None,
        "反馈时间": None,
        "办结采纳材料": [],
        "备注": "",
    }
    RECEIPTS.append(receipt)

    continuation: list[dict[str, Any]] = []
    for row in evidence:
        # 责任随回执转移：保管单位改为接手单位，但原队、取证时间和材料归属不变。
        previous = row.get("保管单位")
        row["保管单位"] = unit
        _dispose(
            row, unit, operator,
            f"随线索 {clue.get('线索编号')} 移交至{unit}（回执 {receipt_no}），"
            f"原保管单位：{previous}；原队与材料归属仍为{row.get('原队')}",
        )
        if row.get("状态") != "已上传":
            cred = _issue_credential(row, unit, operator, "接手续传", receipt_no)
            continuation.append(_credential_view(cred))
            _dispose(
                row, unit, operator,
                f"接手时拿到同一原件与取证号 {row.get('证据编号')}，可凭 {cred['凭据号']} 续传",
            )

    clue.update({
        "status": "已移交",
        "pending": False,
        "移交单位": unit,
        "线索状态": f"{unit}承办中",
        "责任单位": unit,
        "责任经办人": operator,
        "接手回执": receipt_no,
        "接手时间": receipt["接手时间"],
    })

    _add_event(
        clue_id, "办理接手回执", unit, operator,
        f"回执 {receipt_no}：从{original_team}接手 {len(evidence)} 份取证材料，"
        f"其中 {len(continuation)} 份需续传",
    )

    payload = _receipt_view(receipt)
    payload["续传凭据"] = continuation
    payload["线索状态"] = clue.get("status")
    payload["责任经办人"] = operator
    return payload, f"线索接手回执 {receipt_no} 已生成，责任单位为{unit}", 200


# ---------------------------------------------------------------------------
# 巡护路线取证登记与续传
# ---------------------------------------------------------------------------

def register_evidence(
    clue_id: int,
    unit: str,
    operator: str,
    values: dict[str, Any],
) -> tuple[dict[str, Any] | None, str, int, bool]:
    """登记一份巡护路线取证。

    原件指纹是幂等键：同一线索下重复登记同一原件时，返回原证据，不再
    分配新的证据号。这正是「西队从原页补传、东队拿到的同一原件不能另占
    一个证据号」的服务端保障。
    """
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404, False
    fingerprint = str(values.get("原件指纹") or values.get("fingerprint") or "").strip()
    if not fingerprint:
        return None, "登记取证必须提供原件指纹，用于同一原件的证据号去重", 400, False

    existing = next(
        (row for row in _evidence_for_clue(clue_id)
         if str(row.get("原件指纹")) == fingerprint),
        None,
    )
    if existing is not None:
        _add_event(
            clue_id, "重复原件沿用原证据号", unit, operator,
            f"原件 {fingerprint} 已登记为 {existing.get('证据编号')}，未分配新证据号",
        )
        return _evidence_view(existing), (
            f"同一原件已登记，沿用原取证号 {existing.get('证据编号')}，不另占证据号"
        ), 200, True

    receipt = _receipt_for(clue_id)
    if receipt is not None and unit != receipt.get("接手单位"):
        return None, (
            f"线索已由「{receipt.get('接手单位')}」接手，"
            f"「{unit}」不能新增取证材料；补传请沿用原取证号"
        ), 403, False

    route_id = values.get("路线ID") or values.get("route_id") or clue.get("linked_route_id")
    route = _route(route_id)
    total = int(values.get("总块数") or values.get("total_chunks") or 1)
    if total < 1:
        return None, "总块数必须大于 0", 400, False

    row: dict[str, Any] = {
        "id": max((int(item.get("id", 0)) for item in EVIDENCE), default=0) + 1,
        "证据编号": _next_evidence_no(),
        "线索ID": clue_id,
        "线索编号": clue.get("线索编号"),
        "路线ID": route_id,
        "现场": values.get("现场") or f"{clue.get('发现地点')}（{clue.get('线索编号')}）",
        "材料名称": values.get("材料名称") or values.get("material_name") or "现场照片.jpg",
        "原件指纹": fingerprint,
        "原队": unit,
        "取证时间": values.get("取证时间") or _now(),
        "材料归属": unit,
        "保管单位": unit,
        "取证经办人": operator,
        "总块数": total,
        "已收块": [],
        "状态": "待上传",
        "采纳": False,
        "回巡护备查": False,
        "采纳待补": False,
        "处置去向": [{
            "时间": _now(), "单位": unit, "经办人": operator,
            "说明": f"现场取证登记，原件归{unit}保管；路线：{(route or {}).get('路线名称') or route_id}",
        }],
    }
    EVIDENCE.append(row)
    _add_event(
        clue_id, "登记巡护路线取证", unit, operator,
        f"证据号 {row['证据编号']}，原件 {fingerprint}，路线 {(route or {}).get('路线名称') or route_id}",
    )
    return _evidence_view(row), f"取证 {row['证据编号']} 已登记", 201, False


def approve_supplement(
    clue_id: int,
    evidence_id: int,
    unit: str,
    operator: str,
    reason: str = "补充取证批准",
) -> tuple[dict[str, Any] | None, str, int]:
    """批准补证/续传并签发凭据。

    移交前只允许证据原队申请；移交后只允许接手单位新签凭据。原队手里
    已经在途的凭据不会被本操作作废，仍可继续续传。
    """
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    evidence = _find_evidence(evidence_id)
    if evidence is None or int(evidence.get("线索ID", 0)) != clue_id:
        return None, f"证据 {evidence_id} 不属于线索 {clue_id}", 404
    if not unit.strip() or not operator.strip():
        return None, "签发补证凭据必须提供单位和经办人", 400

    receipt = _receipt_for(clue_id)
    if receipt is None and unit != evidence.get("原队"):
        return None, f"移交前仅证据原队「{evidence.get('原队')}」可申请补证", 403
    if receipt is not None and unit != receipt.get("接手单位"):
        return None, (
            f"线索已由「{receipt.get('接手单位')}」接手，不再向「{unit}」新签补证凭据；"
            f"在途凭据仍可续传"
        ), 403

    cred = _issue_credential(evidence, unit, operator, reason, (receipt or {}).get("回执编号"))
    _dispose(evidence, unit, operator, f"{reason}，签发续传凭据 {cred['凭据号']}")
    _add_event(
        clue_id, "补充取证批准", unit, operator,
        f"证据 {evidence.get('证据编号')}（原件 {evidence.get('原件指纹')}）获准补证，"
        f"凭据 {cred['凭据号']}",
    )
    return _credential_view(cred), f"补证凭据 {cred['凭据号']} 已签发", 200


def upload_chunk(
    clue_id: int,
    evidence_id: int,
    token: str,
    chunk_index: int,
    unit: str | None = None,
    operator: str | None = None,
) -> tuple[dict[str, Any] | None, str, int]:
    """上传一个分片；断线重试、换队接手都写回同一份证据。

    - 已接收的分片重复提交视为幂等成功，便于客户端重试。
    - 凭据所属单位必须是证据原队或接手单位；凭据本身不因移交失效。
    - 上传完成不会生成新证据，只更新原证据的状态与处置去向。
    """
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    evidence = _find_evidence(evidence_id)
    if evidence is None or int(evidence.get("线索ID", 0)) != clue_id:
        return None, f"证据 {evidence_id} 不属于线索 {clue_id}", 404
    cred = _credential(token)
    if cred is None:
        return None, "续传凭据不存在或已失效，请从原取证重新申请", 403
    if int(cred.get("证据ID", 0)) != evidence_id:
        return None, "续传凭据与证据不匹配，不能跨证据使用", 403
    if cred.get("状态") != "有效":
        return None, f"续传凭据 {token} 已{cred.get('状态')}，不能继续上传", 403

    receipt = _receipt_for(clue_id)
    allowed_units = {str(evidence.get("原队"))}
    if receipt is not None:
        allowed_units.add(str(receipt.get("接手单位")))
    if str(cred.get("单位")) not in allowed_units:
        return None, f"「{cred.get('单位')}」无权续传该证据", 403

    total = int(evidence.get("总块数", 0) or 0)
    if chunk_index < 0 or chunk_index >= total:
        return None, f"分片序号 {chunk_index} 超出范围 0..{total - 1}", 400

    received = {int(item) for item in evidence.get("已收块", [])}
    if chunk_index in received:
        view = _evidence_view(evidence)
        view["本次结果"] = "重复分片，已幂等忽略"
        return view, (
            f"分片 {chunk_index} 已接收，仍从原取证 {evidence.get('证据编号')} 续办"
        ), 200

    received.add(chunk_index)
    evidence["已收块"] = sorted(received)
    progress = _progress(evidence)
    actor_unit = unit or str(cred.get("单位"))
    actor_operator = operator or str(cred.get("经办人"))

    if progress["完成"]:
        evidence["状态"] = "已上传"
        note = f"照片续传完成（{progress['已收块数']}/{total} 分片），证据号仍为 {evidence.get('证据编号')}"
        if receipt is not None:
            note += f"，保管单位为{receipt.get('接手单位')}"
        _dispose(evidence, actor_unit, actor_operator, note)
        _add_event(
            clue_id, "续传完成", actor_unit, actor_operator,
            f"证据 {evidence.get('证据编号')} 从原取证续办完成，未新增证据号",
        )
        if evidence.get("采纳待补"):
            _finalize_adoption(evidence, actor_unit, actor_operator)
    else:
        evidence["状态"] = "传输中断" if progress["已收块数"] else "待上传"
        _dispose(
            evidence, actor_unit, actor_operator,
            f"续传分片 {chunk_index} 已接收（{progress['已收块数']}/{total}），"
            f"剩余分片 {progress['缺失分片']}",
        )
        _add_event(
            clue_id, "续传分片", actor_unit, actor_operator,
            f"证据 {evidence.get('证据编号')} 已收 {progress['已收块数']}/{total} 分片",
        )

    view = _evidence_view(evidence)
    view["本次结果"] = "分片已接收"
    view["续传凭据"] = _credential_view(cred)
    return view, (
        f"分片 {chunk_index} 已写入原证据 {evidence.get('证据编号')}，"
        f"进度 {progress['已收块数']}/{total}"
    ), 200


def upload_status(
    clue_id: int,
    evidence_id: int,
    token: str,
) -> tuple[dict[str, Any] | None, str, int]:
    evidence = _find_evidence(evidence_id)
    if evidence is None or int(evidence.get("线索ID", 0)) != clue_id:
        return None, f"证据 {evidence_id} 不属于线索 {clue_id}", 404
    cred = _credential(token)
    if cred is None or int(cred.get("证据ID", 0)) != evidence_id:
        return None, "续传凭据无效或与证据不匹配", 403
    view = _evidence_view(evidence)
    view["续传凭据"] = _credential_view(cred)
    view["建议续传分片"] = view["上传进度"]["缺失分片"][:1]
    return view, f"证据 {evidence.get('证据编号')} 当前进度 {view['上传进度']['已收块数']}/{view['上传进度']['总块数']}", 200


# ---------------------------------------------------------------------------
# 反馈确认与办结材料回巡护记录
# ---------------------------------------------------------------------------

def _finalize_adoption(evidence: dict[str, Any], unit: str, operator: str) -> None:
    evidence["采纳"] = True
    evidence["回巡护备查"] = True
    evidence["采纳待补"] = False
    _dispose(
        evidence, unit, operator,
        f"办结采纳，材料回巡护记录备查（证据号 {evidence.get('证据编号')}，"
        f"原队 {evidence.get('原队')}）",
    )
    _add_event(
        int(evidence.get("线索ID", 0)), "材料回巡护备查", unit, operator,
        f"证据 {evidence.get('证据编号')} 办结采纳后回巡护记录备查",
    )


def confirm_feedback(
    clue_id: int,
    unit: str,
    operator: str,
    material_ids: list[int] | None = None,
    remark: str = "",
) -> tuple[dict[str, Any] | None, str, int]:
    """确认线索反馈。

    权限只认接手回执：必须由回执上的接手单位、接手经办人签办。其他单位
    （包括证据原队）发来的确认/修改请求一律拒绝。办结采纳的材料会写回
    巡护记录备查；仍在传输中的采纳材料挂起，等续传完成后自动归档。
    """
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    if not unit.strip() or not operator.strip():
        return None, "确认反馈必须提供办理单位和经办人", 400

    receipt = _receipt_for(clue_id)
    if receipt is None:
        return None, "该线索尚未办理线索接手回执，任何单位都不能确认反馈", 409
    if unit != receipt.get("接手单位"):
        return None, (
            f"跨单位修改反馈被拒绝：线索由「{receipt.get('接手单位')}」接手，"
            f"「{unit}」不是反馈责任单位"
        ), 403
    receiving_operator = str(receipt.get("接手经办人") or "")
    if receiving_operator and operator != receiving_operator:
        return None, (
            f"反馈权限校验未通过：接手回执 {receipt.get('回执编号')} 的经办人为"
            f"「{receiving_operator}」，当前经办人「{operator}」不能代签"
        ), 403

    evidence = _evidence_for_clue(clue_id)
    requested = [int(item) for item in (material_ids or [])]
    if requested:
        known = {int(row["id"]) for row in evidence}
        unknown = [item for item in requested if item not in known]
        if unknown:
            return None, f"材料 {unknown} 不属于线索 {clue_id}，不能采纳", 400
        adopted = [row for row in evidence if int(row["id"]) in requested]
    else:
        adopted = [row for row in evidence if row.get("状态") == "已上传"]

    pending: list[str] = []
    for row in adopted:
        if row.get("状态") != "已上传":
            row["采纳待补"] = True
            pending.append(str(row.get("证据编号")))
            _dispose(
                row, unit, operator,
                "办结反馈已采纳该材料，但照片仍在传输中，待续传完成自动回巡护备查",
            )
            _add_event(
                clue_id, "办结采纳（材料待续传）", unit, operator,
                f"证据 {row.get('证据编号')} 被采纳，待续传完成后归档",
            )
        else:
            _finalize_adoption(row, unit, operator)

    adopted_ids = [int(row["id"]) for row in adopted]
    receipt.update({
        "回执状态": "已反馈" if not pending else "已反馈（材料待补）",
        "反馈签办人": operator,
        "反馈单位": unit,
        "反馈时间": _now(),
        "办结采纳材料": adopted_ids,
        "备注": remark,
    })
    clue.update({
        "status": "已反馈",
        "pending": False,
        "线索状态": "已办结反馈" if not pending else "已反馈，材料待补",
        "反馈签办人": operator,
        "反馈单位": unit,
        "反馈时间": receipt["反馈时间"],
    })
    _add_event(
        clue_id, "确认反馈", unit, operator,
        f"回执 {receipt.get('回执编号')}：签办人 {operator}，采纳材料 {adopted_ids}"
        + (f"，待续传 {pending}" if pending else "，材料已回巡护备查"),
    )

    payload = _receipt_view(receipt)
    payload["实际签办人"] = operator
    payload["采纳材料"] = [_evidence_view(row) for row in adopted]
    payload["待续传材料"] = pending
    payload["线索状态"] = clue.get("status")
    message = f"线索反馈已由{unit}经办人{operator}确认"
    if pending:
        message += f"；材料 {'、'.join(pending)} 仍在传输，完成后自动回巡护备查"
    return payload, message, 200


# ---------------------------------------------------------------------------
# 查询视图
# ---------------------------------------------------------------------------

def clue_handover_detail(clue_id: int) -> tuple[dict[str, Any] | None, str, int]:
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    receipt = _receipt_for(clue_id)
    evidence = _evidence_for_clue(clue_id)
    payload = {
        "线索ID": clue_id,
        "线索编号": clue.get("线索编号"),
        "线索状态": clue.get("status"),
        "线索状态说明": clue.get("线索状态"),
        "移交单位": clue.get("移交单位"),
        "责任单位": clue.get("责任单位"),
        "责任经办人": clue.get("责任经办人"),
        "接手回执": _receipt_view(receipt) if receipt else None,
        "取证材料": [_evidence_view(row) for row in evidence],
        "续传凭据": credentials_for_clue(clue_id),
        "未传完材料": [
            _evidence_view(row) for row in evidence if row.get("状态") != "已上传"
        ],
    }
    if receipt:
        payload["反馈权限"] = {
            "允许单位": receipt.get("接手单位"),
            "允许经办人": receipt.get("接手经办人"),
            "依据": f"线索接手回执 {receipt.get('回执编号')}",
        }
    else:
        payload["反馈权限"] = None
    return payload, f"线索 {clue.get('线索编号')} 交接台账", 200


def clue_receipt(clue_id: int) -> tuple[dict[str, Any] | None, str, int]:
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    receipt = _receipt_for(clue_id)
    if receipt is None:
        return None, f"线索 {clue.get('线索编号')} 尚未生成接手回执", 404
    return _receipt_view(receipt), f"线索接手回执 {receipt.get('回执编号')}", 200


def clue_audit(clue_id: int) -> tuple[dict[str, Any] | None, str, int]:
    """回看实际签办人与证据原队。"""
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    receipt = _receipt_for(clue_id)
    evidence = _evidence_for_clue(clue_id)
    events = [row for row in EVENTS if int(row.get("线索ID", 0)) == clue_id]
    payload = {
        "线索ID": clue_id,
        "线索编号": clue.get("线索编号"),
        "实际签办人": (receipt or {}).get("反馈签办人") or clue.get("反馈签办人"),
        "反馈责任单位": (receipt or {}).get("接手单位") or clue.get("责任单位"),
        "接手经办人": (receipt or {}).get("接手经办人"),
        "证据原队": sorted({str(row.get("原队")) for row in evidence}),
        "证据清单": [
            {
                "证据编号": row.get("证据编号"),
                "原队": row.get("原队"),
                "取证时间": row.get("取证时间"),
                "材料归属": row.get("材料归属"),
                "当前保管单位": row.get("保管单位"),
                "状态": row.get("状态"),
                "回巡护备查": bool(row.get("回巡护备查")),
            }
            for row in evidence
        ],
        "审计事件": events,
    }
    return payload, f"线索 {clue.get('线索编号')} 签办与证据出处回查", 200


def feedback_permission(
    clue_id: int,
    unit: str,
    operator: str,
) -> tuple[dict[str, Any] | None, str, int]:
    """判定指定单位/经办人能否确认反馈，并把依据写清楚。"""
    clue = _clue(clue_id)
    if clue is None:
        return None, f"线索 {clue_id} 不存在或已归档", 404
    receipt = _receipt_for(clue_id)
    base = {
        "线索ID": clue_id,
        "线索编号": clue.get("线索编号"),
        "请求单位": unit,
        "请求经办人": operator,
        "线索状态": clue.get("status"),
    }
    if receipt is None:
        return {
            **base,
            "允许": False,
            "原因": "尚未生成线索接手回执",
            "允许单位": None,
            "允许经办人": None,
        }, "该线索尚无接手回执，所有单位均不可确认反馈", 200

    allowed_unit = str(receipt.get("接手单位"))
    allowed_operator = str(receipt.get("接手经办人") or "")
    evidence = _evidence_for_clue(clue_id)
    base.update({
        "允许单位": allowed_unit,
        "允许经办人": allowed_operator,
        "依据回执": receipt.get("回执编号"),
        "证据原队": str(evidence[0].get("原队")) if evidence else None,
    })
    if unit != allowed_unit:
        return {
            **base,
            "允许": False,
            "原因": f"「{unit}」不是接手单位，跨单位修改反馈须拒绝",
        }, f"「{unit}」无权确认反馈，责任单位为「{allowed_unit}」", 200
    if allowed_operator and operator != allowed_operator:
        return {
            **base,
            "允许": False,
            "原因": f"经办人与接手回执不一致（应为「{allowed_operator}」）",
        }, f"「{operator}」不是接手经办人，不能代签反馈", 200
    return {
        **base,
        "允许": True,
        "原因": "仅有实际接手的单位经办人可确认反馈",
    }, f"「{unit}」经办人「{operator}」可以确认反馈", 200


def route_evidence(route_id: int) -> tuple[dict[str, Any] | None, str, int]:
    """巡护路线视角：本路线取证、未传完照片、接手回执与办结备查材料。"""
    route = _route(route_id)
    if route is None:
        return None, f"路线 {route_id} 不存在或已归档", 404

    rows = [row for row in EVIDENCE if int(row.get("路线ID", 0) or 0) == route_id]
    items: list[dict[str, Any]] = []
    for row in rows:
        view = _evidence_view(row)
        receipt = _receipt_for(int(row.get("线索ID", 0)))
        view["接手回执"] = (receipt or {}).get("回执编号")
        view["接手单位"] = (receipt or {}).get("接手单位")
        view["接手经办人"] = (receipt or {}).get("接手经办人")
        view["对应现场"] = row.get("现场")
        items.append(view)

    incomplete = [item for item in items if item["状态"] != "已上传"]
    archived = [item for item in items if item["回巡护备查"]]
    payload = {
        "路线ID": route_id,
        "路线名称": route.get("路线名称"),
        "覆盖区域": route.get("覆盖区域"),
        "取证材料": items,
        "未传完照片": incomplete,
        "办结回巡护备查": archived,
        "回执索引": [
            {
                "线索ID": clue_id,
                "线索编号": (_receipt_for(clue_id) or {}).get("线索编号"),
                "回执编号": (_receipt_for(clue_id) or {}).get("回执编号"),
                "接手单位": (_receipt_for(clue_id) or {}).get("接手单位"),
                "接手经办人": (_receipt_for(clue_id) or {}).get("接手经办人"),
            }
            for clue_id in sorted({int(row.get("线索ID", 0)) for row in rows})
            if _receipt_for(clue_id) is not None
        ],
    }
    return payload, (
        f"路线「{route.get('路线名称')}」共 {len(items)} 份取证，"
        f"{len(incomplete)} 份待续传，{len(archived)} 份已回巡护备查"
    ), 200
