"""通用接口契约；模块字段由领域服务持有，不再为每个模块复制一份模型类。"""
from __future__ import annotations

from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class PageResult(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int = 1
    size: int = 20


class ActionResult(BaseModel):
    ok: bool
    message: str
    entry: dict[str, Any] | None = None


class EntryPayload(BaseModel):
    values: dict[str, Any] = Field(default_factory=dict)
    remark: str | None = None


class ActionPayload(BaseModel):
    action: str
    remark: str | None = None
    # 交接相关动作需要证明办理单位与经办人；其他模块忽略这两个字段。
    unit: str | None = None
    operator: str | None = None


class HandoverAcceptPayload(BaseModel):
    """接手单位签收线索：证明实际接手的单位和经办人。"""

    unit: str
    operator: str
    evidence_ids: list[int] = Field(default_factory=list)
    fingerprints: list[str] = Field(default_factory=list)


class EvidencePayload(BaseModel):
    """巡护路线现场取证登记；原件指纹用于同一原件的证据号去重。"""

    unit: str
    operator: str
    values: dict[str, Any] = Field(default_factory=dict)


class SupplementPayload(BaseModel):
    unit: str
    operator: str
    reason: str = "补充取证批准"


class ChunkPayload(BaseModel):
    token: str
    index: int
    unit: str | None = None
    operator: str | None = None


class FeedbackPayload(BaseModel):
    unit: str
    operator: str
    material_ids: list[int] = Field(default_factory=list)
    remark: str = ""
