"""
Phase 5: 도안 수정 라우터

사용자가 도안의 텍스트 요소(코수, 단수, 설명)를 수정할 때
변경 사항을 저장하는 엔드포인트입니다.
"""

from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Optional, List

# ── 라우터 정의 ───────────────────────────────────────
router = APIRouter()

# ── 요청/응답 데이터 모델 ─────────────────────────────

class EditableField(BaseModel):
    """수정 가능한 필드"""
    # 수정할 필드의 경로 (예: "patterns.0.stitch_count")
    field_path: str
    # 새로운 값
    value: str


class DraftUpdateRequest(BaseModel):
    """도안 수정 요청"""
    # 수정할 필드들
    updates: List[EditableField]


# ── 저장소 (프로덕션에서는 데이터베이스 사용) ────────
# {job_id: {"original": {...}, "draft": {...}}}
DRAFT_STORAGE = {}

# ── API 엔드포인트 ───────────────────────────────────

@router.patch("/{job_id}", tags=["draft"])
async def update_draft(job_id: str, request: DraftUpdateRequest) -> dict:
    """
    생성된 도안의 텍스트를 수정합니다.

    경로 매개변수:
        job_id: 도안 생성 작업 ID

    요청 본문:
    {
        "updates": [
            {
                "field_path": "patterns.0.stitch_count",
                "value": "30"
            },
            {
                "field_path": "patterns.0.description",
                "value": "원형으로 증가 - 8바퀴 증가"
            }
        ]
    }

    응답:
    {
        "job_id": "job_xxx",
        "status": "success",
        "message": "도안이 수정되었습니다",
        "updated_fields": 2
    }
    """
    # ── 1. 도안 데이터 로드 ────────────────────────────
    from routers.generate import GENERATION_JOBS

    if job_id not in GENERATION_JOBS:
        raise HTTPException(
            status_code=404,
            detail=f"도안을 찾을 수 없습니다: {job_id}"
        )

    job = GENERATION_JOBS[job_id]

    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail="완료된 도안만 수정할 수 있습니다"
        )

    # ── 2. 수정 사항 적용 ──────────────────────────────
    # 원본은 유지하고, draft에 수정 사항만 저장
    if job_id not in DRAFT_STORAGE:
        DRAFT_STORAGE[job_id] = {
            "original": job["result"].copy(),
            "draft": job["result"].copy(),
            "edits": []
        }

    draft = DRAFT_STORAGE[job_id]["draft"]
    updated_count = 0

    for update in request.updates:
        try:
            # ── 필드 경로 파싱 ─────────────────────────
            # 예: "patterns.0.stitch_count" → ["patterns", "0", "stitch_count"]
            path_parts = update.field_path.split(".")

            # ── 중첩된 딕셔너리/리스트 네비게이션 ─────
            current = draft
            for i, part in enumerate(path_parts[:-1]):
                # 숫자는 리스트 인덱스로 처리
                if part.isdigit():
                    current = current[int(part)]
                else:
                    current = current[part]

            # ── 최종 필드 업데이트 ────────────────────
            final_key = path_parts[-1]
            if final_key.isdigit():
                current[int(final_key)] = update.value
            else:
                current[final_key] = update.value

            updated_count += 1

            print(f"✏️ 수정됨: {update.field_path} = {update.value}")

        except (KeyError, IndexError, TypeError) as e:
            # 잘못된 경로는 무시하고 계속 진행
            print(f"⚠️ 수정 실패: {update.field_path} - {str(e)}")
            continue

    # ── 3. 수정 이력 기록 ──────────────────────────────
    DRAFT_STORAGE[job_id]["edits"].extend(request.updates)

    # ── 4. 응답 반환 ──────────────────────────────────
    return {
        "job_id": job_id,
        "status": "success",
        "message": f"{updated_count}개 항목이 수정되었습니다",
        "updated_fields": updated_count,
    }


@router.get("/{job_id}", tags=["draft"])
async def get_draft(job_id: str) -> dict:
    """
    수정된 도안(draft)을 조회합니다.
    원본이 없으면 현재 도안을 반환합니다.

    응답:
    {
        "job_id": "job_xxx",
        "is_edited": true,
        "draft": { 수정된 도안 },
        "original": { 원본 도안 },
        "edits": [ 수정 이력 ]
    }
    """
    # ── 1. draft 데이터 조회 ───────────────────────────
    if job_id not in DRAFT_STORAGE:
        # draft가 없으면 원본 도안 반환
        from routers.generate import GENERATION_JOBS

        if job_id not in GENERATION_JOBS:
            raise HTTPException(
                status_code=404,
                detail=f"도안을 찾을 수 없습니다: {job_id}"
            )

        job = GENERATION_JOBS[job_id]

        return {
            "job_id": job_id,
            "is_edited": False,
            "draft": job["result"],
            "original": None,
            "edits": []
        }

    # ── 2. draft가 있으면 반환 ────────────────────────
    draft_data = DRAFT_STORAGE[job_id]

    return {
        "job_id": job_id,
        "is_edited": len(draft_data["edits"]) > 0,
        "draft": draft_data["draft"],
        "original": draft_data["original"],
        "edits": draft_data["edits"],
    }


@router.delete("/{job_id}", tags=["draft"])
async def discard_draft(job_id: str) -> dict:
    """
    수정된 도안(draft)을 버리고 원본으로 되돌립니다.

    응답:
    {
        "job_id": "job_xxx",
        "status": "discarded",
        "message": "수정이 취소되었습니다"
    }
    """
    # ── 1. draft 삭제 ────────────────────────────────
    if job_id in DRAFT_STORAGE:
        del DRAFT_STORAGE[job_id]
        print(f"🔄 draft 취소됨: {job_id}")

    # ── 2. 응답 반환 ──────────────────────────────────
    return {
        "job_id": job_id,
        "status": "discarded",
        "message": "수정이 취소되고 원본으로 되돌려졌습니다"
    }
