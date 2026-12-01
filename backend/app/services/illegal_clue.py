"""违法线索：在线索接手回执上做责任归属与反馈权限判定。"""
from __future__ import annotations

from typing import Any

from app.services import clue_handover
from app.services.base import BaseModuleService


class IllegalClueService(BaseModuleService):
    MODULE = "illegal_clue"
    ENTITY = "线索"
    OPERATION_TERM = "审核移交"
    LIST_FIELDS = ["线索编号", "违法类型", "发现地点", "发现时间", "取证情况", "移交单位", "线索状态", "备注说明"]
    REQUIRED_FIELDS = ["线索编号", "违法类型", "发现地点"]
    STATUS_ORDER = ["草稿", "待审核", "已移交", "已反馈"]
    ACTION_RULES = {"审核移交": "已移交", "补充取证": "草稿", "确认反馈": "已反馈"}
    NEGATIVE_ACTIONS = []

    def run_action(
        self,
        entry_id: int,
        action: str,
        *,
        unit: str | None = None,
        operator: str | None = None,
    ) -> tuple[dict[str, Any] | None, str]:
        entry = self.get_entry(entry_id)
        if entry is None:
            return None, f"{self.ENTITY} {entry_id} 不存在或已归档"
        if action not in self.ACTION_RULES:
            return None, f"动作「{action}」不属于{self.MODULE}可执行范围"
        if not (unit or "").strip() or not (operator or "").strip():
            return None, f"执行「{action}」必须提供办理单位和经办人"

        if action == "审核移交":
            return self._review_handover(entry, unit.strip(), operator.strip())
        if action == "补充取证":
            return self._supplement(entry, unit.strip(), operator.strip())
        return self._confirm_feedback(entry, unit.strip(), operator.strip())

    def _review_handover(
        self, entry: dict[str, Any], unit: str, operator: str,
    ) -> tuple[dict[str, Any] | None, str]:
        receipt = clue_handover._receipt_for(int(entry["id"]))
        if receipt is not None:
            return None, (
                f"线索已由「{receipt.get('接手单位')}」接手，"
                f"回执 {receipt.get('回执编号')} 已生效，不能再次移交"
            )
        if not clue_handover._evidence_for_clue(int(entry["id"])):
            return None, "线索还没有巡护路线取证记录，不能办理责任队移交"
        entry.update({
            "status": "已移交",
            "pending": False,
            "移交单位": unit,
            "线索状态": "待接手单位签收",
            "移交经办人": operator,
        })
        clue_handover._add_event(
            int(entry["id"]), "审核移交", unit, operator,
            f"线索移交至{unit}，等待接手单位签收并生成接手回执",
        )
        return entry, f"线索已移交至{unit}，待接手单位签收"

    def _supplement(
        self, entry: dict[str, Any], unit: str, operator: str,
    ) -> tuple[dict[str, Any] | None, str]:
        receipt = clue_handover._receipt_for(int(entry["id"]))
        if receipt is not None:
            allowed = str(receipt.get("接手单位"))
            if unit != allowed:
                return None, (
                    f"线索已由「{allowed}」接手，「{unit}」不能修改取证；"
                    f"续传须使用原取证号上的在途凭据"
                )
            entry.update({"status": "草稿", "pending": True,
                          "线索状态": f"{unit}补充取证中"})
            clue_handover._add_event(
                int(entry["id"]), "补充取证", unit, operator, "接手单位发起补充取证")
            return entry, f"线索已回到{unit}补充取证"

        evidence = clue_handover._evidence_for_clue(int(entry["id"]))
        origin = str(evidence[0].get("原队")) if evidence else None
        if origin and unit != origin:
            return None, (
                f"移交前只有证据原队「{origin}」可以补充取证，「{unit}」无权办理"
            )
        entry.update({"status": "草稿", "pending": True,
                      "线索状态": f"{unit}补充取证中"})
        clue_handover._add_event(
            int(entry["id"]), "补充取证", unit, operator, "证据原队发起补充取证")
        return entry, f"线索已回到{unit}补充取证"

    def _confirm_feedback(
        self, entry: dict[str, Any], unit: str, operator: str,
    ) -> tuple[dict[str, Any] | None, str]:
        receipt = clue_handover._receipt_for(int(entry["id"]))
        if receipt is None:
            return None, "该线索尚未生成线索接手回执，任何单位都不能确认反馈"
        if unit != receipt.get("接手单位"):
            return None, (
                f"跨单位修改反馈被拒绝：反馈责任单位为「{receipt.get('接手单位')}」，"
                f"「{unit}」无权确认"
            )
        receiving = str(receipt.get("接手经办人") or "")
        if receiving and operator != receiving:
            return None, (
                f"反馈权限校验未通过：接手回执经办人为「{receiving}」，"
                f"「{operator}」不能代签"
            )
        payload, message, status = clue_handover.confirm_feedback(
            int(entry["id"]), unit, operator)
        if status >= 400:
            return None, message
        return entry, message
