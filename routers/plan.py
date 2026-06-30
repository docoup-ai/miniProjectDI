"""
Phase 4: 도안 뷰어 라우터

생성된 도안 정보를 조회하고 시각화하는 엔드포인트입니다.
"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional

# ── 라우터 정의 ───────────────────────────────────────
router = APIRouter()

# ── 주의: 이 파일에서는 generate.py의 GENERATION_JOBS를 참조합니다.
# 프로덕션에서는 데이터베이스를 사용해야 합니다.
# from routers.generate import GENERATION_JOBS  # 나중에 수정 필요

# ── API 엔드포인트 ───────────────────────────────────

@router.get("/{job_id}", tags=["plan"])
async def get_plan(job_id: str) -> dict:
    """
    생성된 도안 정보를 조회합니다.

    경로 매개변수:
        job_id: 도안 생성 작업 ID

    응답:
    {
        "job_id": "job_20260630_121000_abc123",
        "plan": {
            "title": "귀여운 판다",
            "description": "동글동글한 판다 인형",
            "materials": {"검정색": "20g", "흰색": "15g"},
            "needle_size": "5호",
            "estimated_size": "약 20cm",
            "difficulty": "초급",
            "patterns": [...],
            "instructions": [...]
        }
    }
    """
    # 주의: GENERATION_JOBS는 프로덕션에서 데이터베이스로 대체 필요
    # 현재는 메모리에만 저장되므로, 서버 재시작 시 데이터 손실

    # Phase 3: routers/generate.py의 GENERATION_JOBS를 동적으로 임포트
    from routers.generate import GENERATION_JOBS

    # ── 1. 도안 정보 조회 ──────────────────────────
    if job_id not in GENERATION_JOBS:
        raise HTTPException(
            status_code=404,
            detail=f"도안을 찾을 수 없습니다: {job_id}"
        )

    job = GENERATION_JOBS[job_id]

    # ── 2. 완료된 도안만 반환 ──────────────────────
    if job["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"도안이 아직 생성 중이거나 실패했습니다: {job['status']}"
        )

    # ── 3. 도안 정보 반환 ──────────────────────────
    return {
        "job_id": job_id,
        "session_id": job.get("session_id"),
        "plan": job["result"],
        "created_at": job.get("created_at"),
    }
