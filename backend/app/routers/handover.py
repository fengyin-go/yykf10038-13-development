"""违法线索交接协同 API：接手回执、取证出处、续传、反馈权限与回查。

前缀：/api/handover。注意它必须在通用资源路由之前注册，否则会被
`/api/{module}` 的动态路径抢先匹配。
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from app.schemas import (
    ChunkPayload,
    EvidencePayload,
    FeedbackPayload,
    HandoverAcceptPayload,
    SupplementPayload,
)
from app.services import clue_handover

router = APIRouter(prefix="/api/handover", tags=["线索交接"])


def _result(payload: object, message: str, status: int) -> dict | JSONResponse:
    if status == 404:
        raise HTTPException(status_code=404, detail=message)
    body = {"ok": status < 400, "message": message, "status": status, "data": payload}
    if status >= 400:
        return JSONResponse(status_code=status, content=body)
    return body


@router.get("/clues/{clue_id}", response_model=None)
def get_clue_handover(clue_id: int) -> dict:
    """线索交接台账：回执、取证材料、续传凭据和反馈权限。"""
    payload, message, status = clue_handover.clue_handover_detail(clue_id)
    return _result(payload, message, status)


@router.get("/clues/{clue_id}/receipt", response_model=None)
def get_receipt(clue_id: int) -> dict:
    """线索接手回执，含冻结的证据出处快照。"""
    payload, message, status = clue_handover.clue_receipt(clue_id)
    return _result(payload, message, status)


@router.get("/clues/{clue_id}/feedback-permission", response_model=None)
def get_feedback_permission(clue_id: int, unit: str, operator: str) -> dict:
    """判定指定单位/经办人能否确认反馈。"""
    payload, message, status = clue_handover.feedback_permission(clue_id, unit, operator)
    return _result(payload, message, status)


@router.post("/clues/{clue_id}/accept", response_model=None)
def accept_handover(clue_id: int, body: HandoverAcceptPayload) -> dict:
    """接手单位签收线索并生成回执。重复接手返回 409。"""
    payload, message, status = clue_handover.accept_handover(
        clue_id, body.unit, body.operator, body.evidence_ids, body.fingerprints)
    return _result(payload, message, status)


@router.post("/clues/{clue_id}/evidence", response_model=None)
def register_evidence(clue_id: int, body: EvidencePayload) -> dict | JSONResponse:
    """登记巡护路线取证；同一原件沿用原取证号，不另占证据号。"""
    payload, message, status, reused = clue_handover.register_evidence(
        clue_id, body.unit, body.operator, body.values)
    result = _result(payload, message, status)
    if isinstance(result, dict):
        result["reused"] = reused
    return result


@router.post("/clues/{clue_id}/evidence/{evidence_id}/supplement", response_model=None)
def approve_supplement(clue_id: int, evidence_id: int, body: SupplementPayload) -> dict:
    """批准补证/续传并签发凭据（移交后向接手单位签发）。"""
    payload, message, status = clue_handover.approve_supplement(
        clue_id, evidence_id, body.unit, body.operator, body.reason)
    return _result(payload, message, status)


@router.get("/clues/{clue_id}/evidence/{evidence_id}/upload", response_model=None)
def get_upload_status(clue_id: int, evidence_id: int, token: str) -> dict:
    """凭续传凭据查询进度和缺失分片。"""
    payload, message, status = clue_handover.upload_status(clue_id, evidence_id, token)
    return _result(payload, message, status)


@router.post("/clues/{clue_id}/evidence/{evidence_id}/upload", response_model=None)
def upload_chunk(clue_id: int, evidence_id: int, body: ChunkPayload) -> dict:
    """上传分片；断线重试和换队接手都写回原证据号。"""
    payload, message, status = clue_handover.upload_chunk(
        clue_id, evidence_id, body.token, body.index, body.unit, body.operator)
    return _result(payload, message, status)


@router.post("/clues/{clue_id}/feedback", response_model=None)
def confirm_feedback(clue_id: int, body: FeedbackPayload) -> dict:
    """确认反馈；只有接手单位经办人可签办，跨单位请求一律拒绝。"""
    payload, message, status = clue_handover.confirm_feedback(
        clue_id, body.unit, body.operator, body.material_ids, body.remark)
    return _result(payload, message, status)


@router.get("/clues/{clue_id}/audit", response_model=None)
def get_audit(clue_id: int) -> dict:
    """回看实际签办人、证据原队和完整审计事件。"""
    payload, message, status = clue_handover.clue_audit(clue_id)
    return _result(payload, message, status)


@router.get("/routes/{route_id}/evidence", response_model=None)
def get_route_evidence(route_id: int) -> dict:
    """巡护路线取证台账：出处、未传完照片、接手回执与回巡护备查材料。"""
    payload, message, status = clue_handover.route_evidence(route_id)
    return _result(payload, message, status)
