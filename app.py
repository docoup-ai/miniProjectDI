from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# 라우터 파일들을 import 합니다
from routers import upload, generate, plan, draft, export

# ── 앱 인스턴스 ──────────────────────────────────────────────
app = FastAPI(
    title="뜨개 인형 도안 생성 서비스",
    description="사진을 업로드하면 30초 안에 뜨개 도안을 자동 생성해주는 서비스",
    version="0.1.0",
)

# ── CORS 설정 ─────────────────────────────────────────────────
# 브라우저에서 fetch() 호출 시 교차 출처 차단을 방지합니다.
# 개발 중에는 모든 출처를 허용하고, 배포 시 실제 도메인으로 교체하세요.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # 배포 시 → ["https://yourdomain.com"] 으로 변경
    allow_credentials=True,
    allow_methods=["*"],        # GET, POST, PATCH, DELETE 모두 허용
    allow_headers=["*"],
)

# ── Static 파일 서빙 ──────────────────────────────────────────
# /static 경로로 CSS, JS, 이미지 등 정적 파일을 제공합니다.
# 예: /static/css/style.css → static/css/style.css 파일
app.mount("/static", StaticFiles(directory="static"), name="static")

# ── 업로드된 파일 서빙 ────────────────────────────────────────
# /static/uploads 경로로 사용자가 업로드한 이미지를 제공합니다.
# 예: /static/uploads/session_id/image.jpg → uploads/session_id/image.jpg
from pathlib import Path
Path("uploads").mkdir(exist_ok=True)  # uploads 폴더 없으면 생성
app.mount("/static/uploads", StaticFiles(directory="uploads"), name="uploads")

# ── 템플릿 설정 ───────────────────────────────────────────────
# Jinja2로 HTML 파일을 렌더링합니다.
# templates/ 폴더 안의 .html 파일을 라우터에서 불러다 씁니다.
templates = Jinja2Templates(directory="templates")

# ── 라우터 등록 ───────────────────────────────────────────────
# 기능별로 파일을 분리하고, prefix로 URL 그룹을 만듭니다.
# Phase별로 활성화됩니다.

# Phase 2: 사진 업로드
app.include_router(upload.router, prefix="/api/upload", tags=["upload"])

# Phase 3: 도안 생성 (Claude Vision API 사용)
app.include_router(generate.router, prefix="/api/generate", tags=["generate"])

# Phase 4: 도안 뷰어 (API)
app.include_router(plan.router, prefix="/api/plan", tags=["plan"])

# Phase 5: 도안 수정 (텍스트 인라인 편집)
app.include_router(draft.router, prefix="/api/draft", tags=["draft"])

# Phase 6: 내보내기 (PNG/PDF 다운로드)
app.include_router(export.router, prefix="/api/export", tags=["export"])

# ── 헬스체크 ─────────────────────────────────────────────────
# 서버가 정상 동작하는지 확인하는 가장 간단한 엔드포인트입니다.
# 브라우저에서 http://localhost:8000/health 로 접속해 확인하세요. 업로드 화면이 표시됩니다]
@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok"}

# ── 루트 페이지 (S-01: 업로드 화면) ───────────────────────
# http://localhost:8000/ 접속 시 사진 업로드 화면을 반환합니다.
@app.get("/", tags=["pages"])
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

# ── 도안 뷰어 페이지 (S-03: 도안 시각화) ───────────────────
# http://localhost:8000/plan 접속 시 생성된 도안을 시각적으로 표시합니다.
# 도안 데이터는 sessionStorage에서 JavaScript로 로드됩니다.
@app.get("/plan", tags=["pages"])
def view_plan(request: Request):
    return templates.TemplateResponse("viewer.html", {"request": request})
