"""
Phase 6: 내보내기 라우터 (간소화 버전)

생성된 도안을 HTML 또는 마크다운 형식으로 내보내는 엔드포인트입니다.
- HTML: 웹 브라우저에서 보기/인쇄 가능
- Markdown: 텍스트 에디터에서 편집 가능

주의: Windows 환경의 GTK 라이브러리 문제로 인해
PDF/PNG 변환은 온라인 도구 또는 별도 서비스 사용을 권장합니다.
"""

import io
import os
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse

# ── 라우터 정의 ───────────────────────────────────────
router = APIRouter()

# ── 설정 ───────────────────────────────────────────────
EXPORT_DIR = Path("exports")  # 내보낸 파일 저장 디렉토리
EXPORT_DIR.mkdir(exist_ok=True)

# ── 헬퍼 함수 ───────────────────────────────────────

def generate_plan_html(plan: dict) -> str:
    """
    도안 데이터를 HTML로 변환합니다.
    이 HTML은 PNG/PDF 렌더링에 사용됩니다.

    Args:
        plan: 도안 정보 딕셔너리

    Returns:
        렌더링 가능한 HTML 문자열
    """
    # ── 1. 패턴 HTML 생성 ──────────────────────────
    patterns_html = ""
    for pattern in plan.get("patterns", []):
        patterns_html += f"""
        <div class="pattern-item">
            <h3>{pattern.get('part', '부위')}</h3>
            <p>
                <strong>코:</strong> {pattern.get('stitch_count', 0)}
                {f'<strong>단:</strong> {pattern.get("row_count", 0)}' if pattern.get('row_count') else ''}
            </p>
            <p><em>{pattern.get('description', '')}</em></p>
        </div>
        """

    # ── 2. 재료 목록 HTML 생성 ────────────────────
    materials_html = ""
    for color, amount in plan.get("materials", {}).items():
        materials_html += f"<li>{color}: {amount}</li>"

    # ── 3. 지시사항 HTML 생성 ────────────────────
    instructions_html = ""
    for i, instruction in enumerate(plan.get("instructions", []), 1):
        instructions_html += f"<li>{instruction}</li>"

    # ── 4. 전체 HTML 조합 ──────────────────────────
    html_content = f"""
    <!DOCTYPE html>
    <html lang="ko">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{plan.get('title', '뜨개 도안')}</title>
        <style>
            /* ── 페이지 설정 ────────────────────────── */
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto", sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #FFF;
            }}

            /* ── 제목 ────────────────────────────────── */
            h1 {{
                color: #8B6F47;
                text-align: center;
                border-bottom: 3px solid #8B6F47;
                padding-bottom: 10px;
                margin-bottom: 20px;
            }}

            h2 {{
                color: #8B6F47;
                margin-top: 20px;
                border-left: 4px solid #8B6F47;
                padding-left: 10px;
            }}

            /* ── 정보 박스 ────────────────────────────── */
            .info-box {{
                background-color: #F5F5F5;
                padding: 15px;
                border-radius: 8px;
                margin: 15px 0;
            }}

            .spec-row {{
                display: flex;
                justify-content: space-between;
                padding: 8px 0;
                border-bottom: 1px solid #DDD;
            }}

            .spec-row:last-child {{
                border-bottom: none;
            }}

            /* ── 목록 ────────────────────────────────── */
            ul, ol {{
                margin: 10px 0;
                padding-left: 20px;
            }}

            li {{
                margin: 5px 0;
            }}

            /* ── 패턴 아이템 ────────────────────────── */
            .pattern-item {{
                background-color: #F9F7F4;
                padding: 12px;
                margin: 10px 0;
                border-radius: 6px;
                border-left: 3px solid #8B6F47;
            }}

            .pattern-item h3 {{
                margin: 0 0 8px 0;
                color: #8B6F47;
            }}

            .pattern-item p {{
                margin: 5px 0;
            }}

            /* ── 페이지 나누기 (PDF) ──────────────────── */
            .page-break {{
                page-break-after: always;
            }}

            /* ── 인쇄 스타일 (PDF 300dpi) ──────────── */
            @media print {{
                body {{
                    margin: 0;
                    padding: 10mm;
                }}

                h1 {{
                    page-break-after: avoid;
                }}

                h2 {{
                    page-break-after: avoid;
                }}

                .pattern-item {{
                    page-break-inside: avoid;
                }}
            }}
        </style>
    </head>
    <body>
        <!-- ── 제목 섹션 ──────────────────────────── -->
        <h1>{plan.get('title', '뜨개 도안')}</h1>
        <p style="text-align: center; color: #666;">
            {plan.get('description', '')}
        </p>

        <!-- ── 도안 스펙 ──────────────────────────── -->
        <div class="info-box">
            <h2>📋 도안 스펙</h2>
            <div class="spec-row">
                <span><strong>난이도:</strong></span>
                <span>{plan.get('difficulty', '초급')}</span>
            </div>
            <div class="spec-row">
                <span><strong>바늘 호수:</strong></span>
                <span>{plan.get('needle_size', '-')}</span>
            </div>
            <div class="spec-row">
                <span><strong>완성 크기:</strong></span>
                <span>{plan.get('estimated_size', '-')}</span>
            </div>
        </div>

        <!-- ── 필요한 재료 ────────────────────────── -->
        <h2>🧵 필요한 재료</h2>
        <ul>
            {materials_html}
        </ul>

        <!-- ── 부위별 패턴 ────────────────────────── -->
        <h2>📐 부위별 패턴</h2>
        {patterns_html}

        <!-- ── 단계별 지시사항 ──────────────────── -->
        <h2>📝 단계별 뜨는 순서</h2>
        <ol>
            {instructions_html}
        </ol>

        <!-- ── 하단 정보 ──────────────────────────── -->
        <div style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #DDD; text-align: center; color: #999; font-size: 12px;">
            <p>생성일시: {datetime.now().strftime('%Y년 %m월 %d일 %H:%M')}</p>
            <p>뜨개 인형 도안 생성 서비스에서 자동 생성됨</p>
        </div>
    </body>
    </html>
    """

    return html_content


# ── API 엔드포인트 ───────────────────────────────

@router.get("/html/{job_id}", tags=["export"])
async def export_html(job_id: str) -> FileResponse:
    """
    도안을 HTML 파일로 내보냅니다.
    웹 브라우저에서 열어보거나 인쇄할 수 있습니다.

    경로 매개변수:
        job_id: 도안 생성 작업 ID

    응답:
        HTML 파일 (다운로드)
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
            detail="완료된 도안만 내보낼 수 있습니다"
        )

    plan = job["result"]

    # ── 2. draft 데이터가 있으면 사용 ─────────────────
    from routers.draft import DRAFT_STORAGE
    if job_id in DRAFT_STORAGE:
        plan = DRAFT_STORAGE[job_id]["draft"]
        print(f"💾 draft 데이터 사용: {job_id}")

    # ── 3. HTML 생성 ───────────────────────────────────
    html_content = generate_plan_html(plan)

    # ── 4. HTML 파일로 저장 ────────────────────────────
    try:
        print(f"📄 HTML 생성 중... ({job_id})")

        # 파일명 생성
        filename = f"{plan.get('title', '도안')}_{job_id}.html"
        filename = filename.replace(' ', '_')  # 공백 제거
        filename = filename.replace('/', '-')  # 슬래시 제거

        # 파일 저장
        export_path = EXPORT_DIR / filename
        with open(export_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        print(f"✅ HTML 생성 완료: {filename}")

        # ── 5. 파일 응답 반환 ──────────────────────────
        return FileResponse(
            export_path,
            media_type="text/html",
            filename=filename
        )

    except Exception as e:
        print(f"❌ HTML 생성 실패: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"HTML 생성 실패: {str(e)}"
        )


@router.get("/markdown/{job_id}", tags=["export"])
async def export_markdown(job_id: str) -> FileResponse:
    """
    도안을 Markdown 형식으로 내보냅니다.
    텍스트 에디터나 노션 같은 도구에서 편집할 수 있습니다.

    경로 매개변수:
        job_id: 도안 생성 작업 ID

    응답:
        Markdown 파일 (.md) (다운로드)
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
            detail="완료된 도안만 내보낼 수 있습니다"
        )

    plan = job["result"]

    # ── 2. draft 데이터가 있으면 사용 ─────────────────
    from routers.draft import DRAFT_STORAGE
    if job_id in DRAFT_STORAGE:
        plan = DRAFT_STORAGE[job_id]["draft"]
        print(f"💾 draft 데이터 사용: {job_id}")

    # ── 3. Markdown 생성 ───────────────────────────────
    try:
        print(f"📝 Markdown 생성 중... ({job_id})")

        # ── 패턴 마크다운 생성 ────────────────────────
        patterns_md = ""
        for pattern in plan.get("patterns", []):
            patterns_md += f"""
### {pattern.get('part', '부위')}
- **코:** {pattern.get('stitch_count', 0)}
{f'- **단:** {pattern.get("row_count", 0)}' if pattern.get('row_count') else ''}
- **설명:** {pattern.get('description', '')}
"""

        # ── 재료 마크다운 생성 ────────────────────────
        materials_md = ""
        for color, amount in plan.get("materials", {}).items():
            materials_md += f"- {color}: {amount}\n"

        # ── 지시사항 마크다운 생성 ────────────────────
        instructions_md = ""
        for i, instruction in enumerate(plan.get("instructions", []), 1):
            instructions_md += f"{i}. {instruction}\n"

        # ── 전체 마크다운 조합 ────────────────────────
        md_content = f"""# {plan.get('title', '뜨개 도안')}

{plan.get('description', '')}

## 📋 도안 스펙

| 항목 | 내용 |
|------|------|
| 난이도 | {plan.get('difficulty', '초급')} |
| 바늘 호수 | {plan.get('needle_size', '-')} |
| 완성 크기 | {plan.get('estimated_size', '-')} |

## 🧵 필요한 재료

{materials_md}

## 📐 부위별 패턴

{patterns_md}

## 📝 단계별 뜨는 순서

{instructions_md}

---

**생성일시:** {datetime.now().strftime('%Y년 %m월 %d일 %H:%M')}

**출처:** 뜨개 인형 도안 생성 서비스에서 자동 생성됨
"""

        # 파일명 생성
        filename = f"{plan.get('title', '도안')}_{job_id}.md"
        filename = filename.replace(' ', '_')  # 공백 제거
        filename = filename.replace('/', '-')  # 슬래시 제거

        # 파일 저장
        export_path = EXPORT_DIR / filename
        with open(export_path, 'w', encoding='utf-8') as f:
            f.write(md_content)

        print(f"✅ Markdown 생성 완료: {filename}")

        # ── 파일 응답 반환 ──────────────────────────
        return FileResponse(
            export_path,
            media_type="text/markdown",
            filename=filename
        )

    except Exception as e:
        print(f"❌ Markdown 생성 실패: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Markdown 생성 실패: {str(e)}"
        )
