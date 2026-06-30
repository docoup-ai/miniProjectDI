import os
import uuid
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List

# ── 라우터 정의 ───────────────────────────────────────
router = APIRouter()

# ── 설정 ───────────────────────────────────────────────
UPLOAD_DIR = Path("uploads")  # 임시 파일 저장 디렉토리
UPLOAD_DIR.mkdir(exist_ok=True)  # 없으면 생성

MAX_FILE_SIZE = 10 * 1024 * 1024  # 최대 10MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic"}

# ── 헬퍼 함수 ───────────────────────────────────────

def validate_image(file: UploadFile) -> bool:
    """
    업로드된 파일이 유효한 이미지인지 검증합니다.
    - 파일 확장자 확인
    - 파일 크기 확인
    """
    # 파일 확장자 확인
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"지원하지 않는 파일 형식입니다. ({file_ext}) 지원: JPG, PNG, GIF, WebP, HEIC"
        )

    # 파일 크기 확인 (10MB 초과)
    if file.size and file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"파일 크기가 너무 큽니다. (최대 10MB, 현재 {file.size / 1024 / 1024:.1f}MB)"
        )

    return True

def save_uploaded_file(file: UploadFile, session_id: str) -> str:
    """
    업로드된 파일을 서버에 저장하고 파일 경로를 반환합니다.

    파일 구조:
    uploads/
    ├── session_id_1/
    │   ├── 0_original_filename.jpg
    │   ├── 1_original_filename.png
    │   └── ...
    ├── session_id_2/
    │   └── ...
    """
    # 세션별 디렉토리 생성
    session_dir = UPLOAD_DIR / session_id
    session_dir.mkdir(exist_ok=True)

    # 원본 파일 확장자 유지
    file_ext = Path(file.filename).suffix.lower()

    # 파일명 생성 (타이ム스탐프 + UUID로 중복 방지)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_filename = f"{timestamp}_{uuid.uuid4().hex[:8]}{file_ext}"

    file_path = session_dir / unique_filename

    # 파일 저장
    with open(file_path, "wb") as f:
        f.write(file.file.read())

    return str(file_path)

# ── API 엔드포인트 ───────────────────────────────────

@router.post("/", tags=["upload"])
async def upload_images(files: List[UploadFile] = File(...)) -> dict:
    """
    여러 장의 뜨개 인형 사진을 업로드합니다.

    요청:
    - files: 최대 3장의 이미지 파일 (FormData)

    응답:
    {
        "session_id": "abc123def456",  # 세션 ID (도안 생성 시 사용)
        "uploaded_count": 2,            # 업로드 성공한 파일 수
        "files": [
            {
                "filename": "image_1.jpg",
                "size": 1024576,
                "url": "/static/uploads/abc123def456/20260630_120930_a1b2c3d4.jpg"
            },
            ...
        ]
    }
    """
    # ── 0. 디버그: 받은 파일 정보 출력 ────────────
    print(f"📥 업로드 요청 받음: {len(files) if files else 0}개 파일")
    if files:
        for f in files:
            print(f"   - {f.filename} ({f.size / 1024 / 1024:.2f} MB)")

    # ── 1. 업로드 파일 수 확인 ────────────────────
    if not files or len(files) == 0:
        raise HTTPException(
            status_code=400,
            detail="최소 1장 이상의 이미지 파일을 업로드해주세요"
        )

    if len(files) > 3:
        raise HTTPException(
            status_code=400,
            detail=f"최대 3장까지만 업로드할 수 있습니다 (현재 {len(files)}장)"
        )

    # ── 2. 세션 ID 생성 (도안 생성할 때 사용) ──
    session_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

    # ── 3. 파일 저장 ──────────────────────────────
    uploaded_files = []

    for file in files:
        try:
            # 파일 검증
            validate_image(file)

            # 파일 저장
            file_path = save_uploaded_file(file, session_id)

            # 응답 데이터 구성
            uploaded_files.append({
                "filename": file.filename,
                "size": file.size,
                "saved_path": file_path,  # 서버 내부 경로
                "url": f"/static/uploads/{session_id}/{Path(file_path).name}"  # 클라이언트 접근 경로
            })

        except HTTPException as e:
            # 한 파일 실패해도 다른 파일은 계속 진행
            uploaded_files.append({
                "filename": file.filename,
                "error": e.detail
            })

    # ── 4. 응답 반환 ──────────────────────────────
    return {
        "session_id": session_id,
        "uploaded_count": len([f for f in uploaded_files if "error" not in f]),
        "total_count": len(files),
        "files": uploaded_files,
        "message": f"{len([f for f in uploaded_files if 'error' not in f])}장의 사진이 성공적으로 업로드되었습니다"
    }
