"""
Phase 3: 도안 생성 라우터

Claude Vision API를 사용해 뜨개 인형 사진을 분석하고,
30초 이내에 부위별 도안 정보를 생성하는 엔드포인트입니다.
"""

import os
import json
import uuid
import base64
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
import anthropic

# ── 환경 변수 로드 ────────────────────────────────────
load_dotenv()
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

if not ANTHROPIC_API_KEY:
    raise ValueError("❌ ANTHROPIC_API_KEY 환경 변수가 설정되지 않았습니다. .env 파일을 확인하세요.")

# ── Anthropic 클라이언트 초기화 ─────────────────────
client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

# ── 라우터 정의 ───────────────────────────────────────
router = APIRouter()

# ── 설정 ───────────────────────────────────────────────
UPLOADS_DIR = Path("uploads")
GENERATION_TIMEOUT = 30  # 도안 생성 최대 시간 (초)

# ── 도안 생성 작업 저장소 (프로덕션에서는 데이터베이스 사용) ─
# {job_id: {"status": "processing/completed", "result": {...}, "error": "..."}}
GENERATION_JOBS = {}

# ── 요청/응답 데이터 모델 ─────────────────────────────

class GenerateRequest(BaseModel):
    """도안 생성 요청"""
    session_id: str  # Phase 2에서 반환받은 세션 ID


class PlanPattern(BaseModel):
    """부위별 패턴 정보"""
    part: str                   # 부위명 (머리, 몸통, 팔, 다리 등)
    stitch_count: int          # 총 코 수
    row_count: Optional[int]   # 단 수 (해당하는 경우)
    description: str           # 뜨기 방법 설명


class PlanInfo(BaseModel):
    """생성된 도안 정보"""
    title: str                         # 도안 제목
    description: str                   # 도안 설명
    materials: Dict[str, str]         # 필요한 재료 (색상: 개수)
    needle_size: str                  # 바늘 호수
    estimated_size: str               # 완성 예상 크기
    difficulty: str                   # 난이도 (초급/중급/상급)
    patterns: list[PlanPattern]       # 부위별 패턴
    instructions: list[str]           # 단계별 뜨기 순서


# ── 핸들러 함수 ───────────────────────────────────────

def image_to_base64(image_path: str) -> str:
    """
    이미지 파일을 base64로 인코딩합니다.
    (Claude Vision API 사용 시 필요)
    """
    with open(image_path, "rb") as image_file:
        return base64.standard_b64encode(image_file.read()).decode("utf-8")


def analyze_image_with_claude(image_paths: list[str]) -> Dict[str, Any]:
    """
    Claude Vision API를 사용해 뜨개 인형 사진을 분석하고
    도안 정보를 생성합니다.

    Args:
        image_paths: 업로드된 이미지 파일 경로 리스트

    Returns:
        도안 정보 딕셔너리
    """
    # ── 0. 사용 가능한 모델 목록 (안정성 순서) ──────
    # API 키가 지원하는 모델을 순서대로 시도합니다
    AVAILABLE_MODELS = [
        "claude-opus-4-8",    # 🟡 3.5 Sonnet
    ]

    # ── 1. 이미지 데이터 준비 ──────────────────────
    # Vision API 사용을 위해 이미지를 base64로 인코딩
    image_content = []

    for i, image_path in enumerate(image_paths):
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"이미지 파일을 찾을 수 없습니다: {image_path}")

        # 이미지 파일 타입 결정
        file_ext = Path(image_path).suffix.lower()
        media_type_map = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".heic": "image/heic",
        }
        media_type = media_type_map.get(file_ext, "image/jpeg")

        # base64 인코딩
        image_base64 = image_to_base64(image_path)

        # Vision API 형식으로 추가
        image_content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": media_type,
                "data": image_base64,
            },
        })

        # 각 이미지에 대한 설명 추가
        image_content.append({
            "type": "text",
            "text": f"이미지 {i+1}:"
        })

    # ── 2. Claude에 요청 (모델 자동 선택) ──────────
    # Vision API를 사용해 이미지 분석 및 도안 생성
    # 사용 가능한 모델을 순서대로 시도합니다
    response = None
    selected_model = None
    last_error = None

    for model in AVAILABLE_MODELS:
        try:
            print(f"🔄 모델 시도: {model}")

            response = client.messages.create(
                model=model,
                max_tokens=2000,
                messages=[
                    {
                        "role": "user",
                        "content": image_content + [
                            {
                                "type": "text",
                                "text": """
당신은 뜨개 도안 전문가입니다. 제공된 뜨개 인형 사진을 분석하고,
따라할 수 있는 상세한 뜨개 도안을 JSON 형식으로 생성하세요.

## 응답 형식 (JSON):
{
    "title": "인형명 (예: 귀여운 판다)",
    "description": "인형의 특징 설명",
    "materials": {
        "검정색": "20g",
        "흰색": "15g",
        "분홍색": "5g"
    },
    "needle_size": "5호 또는 6호",
    "estimated_size": "약 20cm",
    "difficulty": "초급",
    "patterns": [
        {
            "part": "머리",
            "stitch_count": 24,
            "row_count": 15,
            "description": "원형으로 증가 - 6바퀴 증가"
        },
        {
            "part": "몸통",
            "stitch_count": 24,
            "row_count": 20,
            "description": "원형 유지 - 20단"
        },
        {
            "part": "팔 (2개)",
            "stitch_count": 12,
            "row_count": 15,
            "description": "원형 유지 - 15단씩"
        },
        {
            "part": "다리 (2개)",
            "stitch_count": 12,
            "row_count": 18,
            "description": "원형 유지 - 18단씩"
        }
    ],
    "instructions": [
        "1. 머리를 먼저 뜬다",
        "2. 머리 아래에 몸통을 붙인다",
        "3. 양쪽 팔을 붙인다",
        "4. 양쪽 다리를 붙인다",
        "5. 눈과 코를 자수로 그린다"
    ]
}

## 요구사항:
- JSON만 반환하세요 (다른 텍스트 없음)
- stitch_count와 row_count는 숫자로
- description은 상세하지만 간결하게
- 실제로 만들 수 있는 현실적인 수치를 제시하세요
"""
                            }
                        ],
                    }
                ],
            )

            # ── 성공 ────────────────────────────────
            selected_model = model
            print(f"✅ 모델 선택 성공: {model}")
            break

        except Exception as e:
            # ── 모델 실패, 다음 모델 시도 ─────────
            error_msg = str(e)
            print(f"❌ 모델 실패: {model} - {error_msg[:100]}")
            last_error = error_msg
            continue

    # ── 모든 모델 실패 ──────────────────────────────
    if response is None:
        raise Exception(f"❌ 모든 모델 사용 불가. 마지막 오류: {last_error}")

    # ── 3. 응답 파싱 ──────────────────────────────
    response_text = response.content[0].text

    # JSON 추출 (마크다운 코드블록 제거)
    if response_text.startswith("```"):
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]
        response_text = response_text.strip()

    plan_data = json.loads(response_text)

    print(f"✅ 도안 생성 완료 (모델: {selected_model})")
    return plan_data


# ── API 엔드포인트 ───────────────────────────────────

@router.post("/", tags=["generate"])
async def generate_plan(request: GenerateRequest) -> dict:
    """
    뜨개 인형 사진을 분석하고 도안을 생성합니다.

    요청:
    {
        "session_id": "20260630_120930_a1b2c3d4"
    }

    응답:
    {
        "job_id": "job_20260630_121000_abc123",
        "status": "processing",
        "message": "도안 생성 중입니다. 30초 이내에 완료됩니다."
    }
    """
    # ── 1. 세션 폴더에서 업로드된 이미지 찾기 ────
    session_id = request.session_id
    session_dir = UPLOADS_DIR / session_id

    if not session_dir.exists():
        raise HTTPException(
            status_code=404,
            detail=f"세션을 찾을 수 없습니다: {session_id}"
        )

    # 이미지 파일 목록 가져오기
    image_files = sorted([
        str(f) for f in session_dir.glob("*")
        if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}
    ])

    if not image_files:
        raise HTTPException(
            status_code=400,
            detail=f"세션에 이미지가 없습니다: {session_id}"
        )

    print(f"📸 분석할 이미지: {len(image_files)}개")
    for img in image_files:
        print(f"  - {img}")

    # ── 2. 작업 ID 생성 ────────────────────────────
    job_id = f"job_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

    # ── 3. 백그라운드에서 도안 생성 ────────────────
    # 실제 환경에서는 Celery, RabbitMQ 등 사용
    # 여기서는 동기 처리 후 즉시 저장
    try:
        print(f"🎨 Claude Vision API로 도안 분석 중... ({job_id})")

        # Claude Vision API 호출
        plan_data = analyze_image_with_claude(image_files)

        # ── 4. 결과 저장 ──────────────────────────
        GENERATION_JOBS[job_id] = {
            "status": "completed",
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "result": plan_data,
            "error": None,
        }

        print(f"✅ 도안 생성 완료: {job_id}")

    except Exception as e:
        print(f"❌ 도안 생성 실패: {str(e)}")
        GENERATION_JOBS[job_id] = {
            "status": "failed",
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "result": None,
            "error": str(e),
        }

    # ── 5. 응답 반환 ──────────────────────────────
    return {
        "job_id": job_id,
        "status": "processing",
        "message": "도안 생성을 시작했습니다. 약 30초 내에 완료됩니다.",
    }


@router.get("/{job_id}", tags=["generate"])
async def get_generation_status(job_id: str) -> dict:
    """
    도안 생성 진행 상태를 조회합니다.

    경로 매개변수:
        job_id: 생성 작업 ID

    응답 (처리 중):
    {
        "job_id": "job_20260630_121000_abc123",
        "status": "processing",
        "progress": 50
    }

    응답 (완료):
    {
        "job_id": "job_20260630_121000_abc123",
        "status": "completed",
        "plan": { ... },
        "message": "도안이 생성되었습니다!"
    }

    응답 (실패):
    {
        "job_id": "job_20260630_121000_abc123",
        "status": "failed",
        "error": "오류 메시지"
    }
    """
    # ── 1. 작업 조회 ──────────────────────────────
    if job_id not in GENERATION_JOBS:
        raise HTTPException(
            status_code=404,
            detail=f"작업을 찾을 수 없습니다: {job_id}"
        )

    job = GENERATION_JOBS[job_id]
    status = job["status"]

    # ── 2. 상태에 따른 응답 ────────────────────────
    if status == "processing":
        return {
            "job_id": job_id,
            "status": "processing",
            "message": "도안 생성 중입니다...",
        }

    elif status == "completed":
        return {
            "job_id": job_id,
            "status": "completed",
            "plan": job["result"],
            "message": "✅ 도안이 생성되었습니다!",
        }

    elif status == "failed":
        return {
            "job_id": job_id,
            "status": "failed",
            "error": job["error"],
            "message": "❌ 도안 생성에 실패했습니다.",
        }

    else:
        raise HTTPException(
            status_code=500,
            detail=f"알 수 없는 상태: {status}"
        )
