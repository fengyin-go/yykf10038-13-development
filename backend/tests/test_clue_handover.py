"""线索接手回执、取证续传与反馈权限的 API 测试。

覆盖两条队交错办理的真实场景：
西队补证传到一半断线，东队接手后又各自续传，最后只有东队经办人能签反馈。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.services import clue_handover

CLUE_ID = 2
EVIDENCE_ID = 1
ORIGINAL_FP = "sha256:9f2c41d7e0b84a6c"
SECOND_FP = "sha256:4b7de91a02cc5f13"


@pytest.fixture(autouse=True)
def reset_state() -> None:
    clue_handover.reset_handover_state()


def accept_east(client: TestClient) -> dict:
    resp = client.post(
        f"/api/handover/clues/{CLUE_ID}/accept",
        json={
            "unit": "东队",
            "operator": "东队·赵敏",
            "evidence_ids": [1, 2],
            "fingerprints": [ORIGINAL_FP, SECOND_FP],
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True
    return body["data"]


def tokens(client: TestClient) -> dict[str, str]:
    data = client.get(f"/api/handover/clues/{CLUE_ID}").json()["data"]
    return {row["单位"]: row["凭据号"] for row in data["续传凭据"]}


class TestPreHandoverState:
    def test_clue_has_incomplete_evidence_from_west(self, client: TestClient):
        body = client.get(f"/api/handover/clues/{CLUE_ID}").json()
        data = body["data"]
        assert data["接手回执"] is None
        assert data["反馈权限"] is None
        pending = data["未传完材料"]
        assert len(pending) == 1
        item = pending[0]
        assert item["证据编号"] == "QV-2026-0031"
        assert item["原队"] == "西队"
        assert item["材料归属"] == "西队"
        assert item["状态"] == "传输中断"
        assert item["上传进度"]["已收分片"] == [0, 1]
        assert item["上传进度"]["缺失分片"] == [2, 3]
        assert item["路线ID"] == 3

    def test_receipt_missing_before_accept(self, client: TestClient):
        resp = client.get(f"/api/handover/clues/{CLUE_ID}/receipt")
        assert resp.status_code == 404

    def test_original_team_cannot_accept_own_handover(self, client: TestClient):
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/accept",
            json={"unit": "西队", "operator": "西队·李卫"},
        )
        assert resp.status_code == 400
        assert "原队" in resp.json()["message"]

    def test_accept_rejects_foreign_evidence(self, client: TestClient):
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/accept",
            json={"unit": "东队", "operator": "东队·赵敏", "evidence_ids": [3]},
        )
        assert resp.status_code == 400
        assert "不属于" in resp.json()["message"]

    def test_accept_rejects_unknown_fingerprint(self, client: TestClient):
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/accept",
            json={
                "unit": "东队",
                "operator": "东队·赵敏",
                "fingerprints": ["sha256:deadbeef"],
            },
        )
        assert resp.status_code == 400
        assert "指纹" in resp.json()["message"]

    def test_accept_requires_existing_evidence(self, client: TestClient):
        created = client.post(
            "/api/illegal_clue",
            json={"values": {
                "线索编号": "ILLE-2026-099",
                "违法类型": "非法占用",
                "发现地点": "无名沟",
            }},
        ).json()["entry"]
        resp = client.post(
            f"/api/handover/clues/{created['id']}/accept",
            json={"unit": "东队", "operator": "东队·赵敏"},
        )
        assert resp.status_code == 409
        assert "取证" in resp.json()["message"]


class TestAcceptHandover:
    def test_receipt_records_responsibility_and_provenance(self, client: TestClient):
        receipt = accept_east(client)
        assert receipt["回执编号"] == "JS-2026-0001"
        assert receipt["移交方"] == "西队"
        assert receipt["接手单位"] == "东队"
        assert receipt["接手经办人"] == "东队·赵敏"
        assert receipt["回执状态"] == "已接手"
        origins = {item["证据编号"]: item for item in receipt["证据出处"]}
        assert origins["QV-2026-0031"]["原队"] == "西队"
        assert origins["QV-2026-0031"]["取证时间"] == "2026-09-28 10:20"
        assert origins["QV-2026-0031"]["材料归属"] == "西队"
        assert origins["QV-2026-0031"]["移交时进度"]["缺失分片"] == [2, 3]
        assert origins["QV-2026-0031"]["是否续传中"] is True

    def test_custody_moves_but_origin_stays(self, client: TestClient):
        accept_east(client)
        data = client.get(f"/api/handover/clues/{CLUE_ID}").json()["data"]
        evidence = next(e for e in data["取证材料"] if e["id"] == EVIDENCE_ID)
        assert evidence["当前保管单位"] == "东队"
        assert evidence["原队"] == "西队"
        assert evidence["材料归属"] == "西队"
        assert evidence["取证时间"] == "2026-09-28 10:20"
        assert evidence["交接回执"] == "JS-2026-0001"
        assert any("移交至东队" in step["说明"] for step in evidence["处置去向"])

    def test_west_credential_survives_handover(self, client: TestClient):
        accept_east(client)
        data = client.get(f"/api/handover/clues/{CLUE_ID}").json()["data"]
        west = next(c for c in data["续传凭据"] if c["单位"] == "西队")
        assert west["凭据号"] == "UP-WEST-0001"
        assert west["状态"] == "有效"
        east = next(c for c in data["续传凭据"] if c["单位"] == "东队")
        assert east["用途"] == "接手续传"
        assert east["回执编号"] == "JS-2026-0001"

    def test_duplicate_accept_conflicts(self, client: TestClient):
        accept_east(client)
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/accept",
            json={"unit": "东队", "operator": "东队·赵敏"},
        )
        assert resp.status_code == 409
        assert "已由" in resp.json()["message"]

    def test_clue_status_updated(self, client: TestClient):
        accept_east(client)
        clue = client.get("/api/illegal_clue/2").json()
        assert clue["status"] == "已移交"
        assert clue["责任单位"] == "东队"
        assert clue["接手回执"] == "JS-2026-0001"


class TestEvidenceIdentity:
    def test_same_original_reuses_evidence_number(self, client: TestClient):
        accept_east(client)
        before = client.get(f"/api/handover/clues/{CLUE_ID}").json()["data"]["取证材料"]
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence",
            json={
                "unit": "西队",
                "operator": "西队·李卫",
                "values": {"原件指纹": ORIGINAL_FP, "材料名称": "盗伐现场全景照片.jpg"},
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["reused"] is True
        assert body["data"]["证据编号"] == "QV-2026-0031"
        after = client.get(f"/api/handover/clues/{CLUE_ID}").json()["data"]["取证材料"]
        assert len(after) == len(before)
        assert len({row["证据编号"] for row in after}) == len(after)

    def test_new_original_after_handover_only_by_receiving_unit(self, client: TestClient):
        accept_east(client)
        rejected = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence",
            json={
                "unit": "西队",
                "operator": "西队·李卫",
                "values": {"原件指纹": "sha256:new-west-original", "总块数": 1},
            },
        )
        assert rejected.status_code == 403
        accepted = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence",
            json={
                "unit": "东队",
                "operator": "东队·赵敏",
                "values": {"原件指纹": "sha256:new-east-original", "总块数": 1},
            },
        )
        assert accepted.status_code == 200
        assert accepted.json()["status"] == 201
        assert accepted.json()["data"]["证据编号"] == "QV-2026-0033"


class TestResumableUpload:
    def test_west_resumes_from_original_with_old_token(self, client: TestClient):
        accept_east(client)
        west_token = tokens(client)["西队"]
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": west_token, "index": 2},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["证据编号"] == "QV-2026-0031"
        assert data["id"] == EVIDENCE_ID
        assert data["上传进度"]["已收分片"] == [0, 1, 2]
        assert data["上传进度"]["缺失分片"] == [3]
        assert data["当前保管单位"] == "东队"
        assert data["处置去向"][-1]["单位"] == "西队"

    def test_east_resumes_with_continuation_token(self, client: TestClient):
        accept_east(client)
        east_token = tokens(client)["东队"]
        before = client.get("/api/handover/clues/2").json()["data"]["取证材料"]
        first = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": east_token, "index": 3},
        ).json()["data"]
        assert first["上传进度"]["缺失分片"] == [2]
        assert first["证据编号"] == "QV-2026-0031"
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": east_token, "index": 2},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["上传进度"]["完成"] is True
        assert data["状态"] == "已上传"
        after = client.get("/api/handover/clues/2").json()["data"]["取证材料"]
        assert len(after) == len(before)
        assert data["证据编号"] == "QV-2026-0031"

    def test_interleaved_uploads_stay_on_same_evidence(self, client: TestClient):
        accept_east(client)
        token_map = tokens(client)
        west = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": token_map["西队"], "index": 2},
        ).json()["data"]
        east = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": token_map["东队"], "index": 2},
        ).json()["data"]
        assert east["本次结果"] == "重复分片，已幂等忽略"
        east = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": token_map["东队"], "index": 3},
        ).json()["data"]
        assert west["证据编号"] == east["证据编号"] == "QV-2026-0031"
        assert east["上传进度"]["完成"] is True
        assert west["本次结果"] == "分片已接收"
        origin = [step for step in east["处置去向"] if "原取证" in step["说明"]]
        assert origin

    def test_duplicate_chunk_is_idempotent(self, client: TestClient):
        accept_east(client)
        west_token = tokens(client)["西队"]
        first = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": west_token, "index": 2},
        ).json()["data"]
        second = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": west_token, "index": 2},
        ).json()["data"]
        assert first["上传进度"] == second["上传进度"]
        assert "幂等" in second["本次结果"]
        assert len(second["处置去向"]) >= len(first["处置去向"])

    def test_invalid_token_and_range_rejected(self, client: TestClient):
        accept_east(client)
        bad = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": "UP-NOPE", "index": 2},
        )
        assert bad.status_code == 403
        east_token = tokens(client)["东队"]
        out = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": east_token, "index": 9},
        )
        assert out.status_code == 400

    def test_token_cannot_be_used_on_another_evidence(self, client: TestClient):
        accept_east(client)
        east_token = tokens(client)["东队"]
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/2/upload",
            json={"token": east_token, "index": 0},
        )
        assert resp.status_code == 403
        assert "不匹配" in resp.json()["message"]

    def test_upload_status_reports_next_chunk(self, client: TestClient):
        accept_east(client)
        west_token = tokens(client)["西队"]
        data = client.get(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            params={"token": west_token},
        ).json()["data"]
        assert data["建议续传分片"] == [2]
        assert data["交接回执"] == "JS-2026-0001"


class TestFeedbackPermission:
    def test_no_receipt_means_nobody_can_confirm(self, client: TestClient):
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/feedback",
            json={"unit": "东队", "operator": "东队·赵敏"},
        )
        assert resp.status_code == 409

    def test_other_unit_rejected(self, client: TestClient):
        accept_east(client)
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/feedback",
            json={"unit": "西队", "operator": "西队·李卫"},
        )
        assert resp.status_code == 403
        assert "跨单位" in resp.json()["message"]

    def test_wrong_operator_in_receiving_unit_rejected(self, client: TestClient):
        accept_east(client)
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/feedback",
            json={"unit": "东队", "operator": "东队·王强"},
        )
        assert resp.status_code == 403
        assert "经办人" in resp.json()["message"]

    def test_receiving_operator_confirms_and_materials_archived(self, client: TestClient):
        accept_east(client)
        east_token = tokens(client)["东队"]
        client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": east_token, "index": 2},
        )
        client.post(
            f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
            json={"token": east_token, "index": 3},
        )
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/feedback",
            json={"unit": "东队", "operator": "东队·赵敏", "material_ids": [1, 2]},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["反馈签办人"] == "东队·赵敏"
        assert data["回执状态"] == "已反馈"
        assert data["待续传材料"] == []
        assert all(item["回巡护备查"] for item in data["采纳材料"])
        audit = client.get(f"/api/handover/clues/{CLUE_ID}/audit").json()["data"]
        assert audit["实际签办人"] == "东队·赵敏"
        assert audit["证据原队"] == ["西队"]

    def test_feedback_with_incomplete_material_defers_archive(self, client: TestClient):
        accept_east(client)
        resp = client.post(
            f"/api/handover/clues/{CLUE_ID}/feedback",
            json={"unit": "东队", "operator": "东队·赵敏", "material_ids": [1]},
        )
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert data["待续传材料"] == ["QV-2026-0031"]
        assert data["回执状态"] == "已反馈（材料待补）"
        material = data["采纳材料"][0]
        assert material["采纳待补"] is True
        assert material["回巡护备查"] is False

        # 续传完成后自动回巡护备查，不需要再点一次反馈。
        west_token = tokens(client)["西队"]
        for index in (2, 3):
            client.post(
                f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
                json={"token": west_token, "index": index},
            )
        evidence = client.get(f"/api/handover/clues/{CLUE_ID}").json()["data"]["取证材料"]
        row = next(e for e in evidence if e["id"] == EVIDENCE_ID)
        assert row["采纳"] is True
        assert row["回巡护备查"] is True
        assert row["采纳待补"] is False
        assert any("回巡护记录备查" in step["说明"] for step in row["处置去向"])

    def test_permission_endpoint(self, client: TestClient):
        accept_east(client)
        west = client.get(
            f"/api/handover/clues/{CLUE_ID}/feedback-permission",
            params={"unit": "西队", "operator": "西队·李卫"},
        ).json()["data"]
        assert west["允许"] is False
        assert west["允许单位"] == "东队"
        east = client.get(
            f"/api/handover/clues/{CLUE_ID}/feedback-permission",
            params={"unit": "东队", "operator": "东队·赵敏"},
        ).json()["data"]
        assert east["允许"] is True
        assert east["依据回执"] == "JS-2026-0001"
        assert east["证据原队"] == "西队"


class TestGenericClueActions:
    def test_feedback_via_illegal_clue_route_enforces_receipt(self, client: TestClient):
        accept_east(client)
        west = client.post(
            "/api/illegal_clue/2/actions",
            json={"action": "确认反馈", "unit": "西队", "operator": "西队·李卫"},
        ).json()
        assert west["ok"] is False
        assert "跨单位" in west["message"]
        east = client.post(
            "/api/illegal_clue/2/actions",
            json={"action": "确认反馈", "unit": "东队", "operator": "东队·赵敏"},
        ).json()
        assert east["ok"] is True
        assert east["entry"]["status"] == "已反馈"
        assert east["entry"]["反馈签办人"] == "东队·赵敏"

    def test_action_requires_unit_and_operator(self, client: TestClient):
        resp = client.post(
            "/api/illegal_clue/2/actions", json={"action": "确认反馈"},
        ).json()
        assert resp["ok"] is False
        assert "办理单位和经办人" in resp["message"]

    def test_supplement_before_handover_only_by_original_team(self, client: TestClient):
        rejected = client.post(
            "/api/illegal_clue/2/actions",
            json={"action": "补充取证", "unit": "东队", "operator": "东队·赵敏"},
        ).json()
        assert rejected["ok"] is False
        assert "原队" in rejected["message"]
        allowed = client.post(
            "/api/illegal_clue/2/actions",
            json={"action": "补充取证", "unit": "西队", "operator": "西队·李卫"},
        ).json()
        assert allowed["ok"] is True

    def test_supplement_after_handover_only_by_receiving_unit(self, client: TestClient):
        accept_east(client)
        rejected = client.post(
            "/api/illegal_clue/2/actions",
            json={"action": "补充取证", "unit": "西队", "operator": "西队·李卫"},
        ).json()
        assert rejected["ok"] is False
        allowed = client.post(
            "/api/illegal_clue/2/actions",
            json={"action": "补充取证", "unit": "东队", "operator": "东队·赵敏"},
        ).json()
        assert allowed["ok"] is True


class TestRouteAudit:
    def test_route_lists_evidence_and_receipts(self, client: TestClient):
        accept_east(client)
        body = client.get("/api/handover/routes/3/evidence").json()
        data = body["data"]
        assert data["路线名称"] == "东岭实验区拓展线"
        assert len(data["取证材料"]) == 2
        assert len(data["未传完照片"]) == 1
        assert data["未传完照片"][0]["证据编号"] == "QV-2026-0031"
        assert data["回执索引"][0]["回执编号"] == "JS-2026-0001"
        assert data["回执索引"][0]["接手单位"] == "东队"

    def test_route_archive_materials_after_completion(self, client: TestClient):
        accept_east(client)
        east_token = tokens(client)["东队"]
        for index in (2, 3):
            client.post(
                f"/api/handover/clues/{CLUE_ID}/evidence/{EVIDENCE_ID}/upload",
                json={"token": east_token, "index": index},
            )
        client.post(
            f"/api/handover/clues/{CLUE_ID}/feedback",
            json={"unit": "东队", "operator": "东队·赵敏"},
        )
        data = client.get("/api/handover/routes/3/evidence").json()["data"]
        assert data["未传完照片"] == []
        archived = {row["证据编号"] for row in data["办结回巡护备查"]}
        assert archived == {"QV-2026-0031", "QV-2026-0032"}
        for row in data["办结回巡护备查"]:
            assert row["原队"] == "西队"

    def test_unknown_route_404(self, client: TestClient):
        assert client.get("/api/handover/routes/999/evidence").status_code == 404
