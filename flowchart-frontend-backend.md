# 뜨개 인형 도안 생성 서비스 — 프론트엔드 / 백엔드 플로우차트

> **참조 문서**: `prd.md` (v2026-06-29) · `ARCHITECTURE-SPINE.md`  
> **범위**: AI 분석 모드 단일 경로 (데모 모드 제외)  
> **기술 스택**: FastAPI (백엔드) · Vanilla JS (프론트엔드) · Anthropic API (외부)

---

## 전체 흐름

```mermaid
flowchart TD
  %% ── 스타일 정의 ──────────────────────────────────────────
  classDef fe    fill:#e8f5e9,stroke:#388e3c,stroke-width:1.5px,color:#1b5e20
  classDef be    fill:#e8f0fe,stroke:#4a6fa5,stroke-width:1.5px,color:#1a3a6c
  classDef ext   fill:#f3e5f5,stroke:#9c27b0,stroke-width:1.5px,color:#4a1570
  classDef judge fill:#fff8e1,stroke:#f9a825,stroke-width:1.5px,color:#7b5c3a
  classDef err   fill:#ffebee,stroke:#e53935,stroke-width:1.5px,color:#b71c1c
  classDef term  fill:#fce4ec,stroke:#e91e8c,stroke-width:1.8px,color:#880e4f

  %% ═══════════════════════════════════════════════
  %% 프론트엔드 영역
  %% ═══════════════════════════════════════════════
  subgraph FE["🖥 프론트엔드 (Vanilla JS + index.html)"]
    direction TB
    F1(["🌐 서비스 진입\nlocalhost:8000"])
    F2["🔑 API 키 입력\nsk-ant-*** 저장 (JS 변수)"]
    F3["📸 사진 파일 선택\n클릭 / 드래그&드롭"]
    F4{{"파일 수\n≤ 3장?"}}
    F5["🖼 미리보기 렌더링\n정면·측면·후면 배지\naccuracyHint 표시"]
    F6{{"추가 사진\n업로드?"}}
    F7["🖱 도안 생성하기 클릭\nanalyze() 호출"]
    F8{{"API 키\n입력됨?"}}
    F9["⏳ 로딩 상태 진입\n스피너 표시\n버튼 disabled"]
    F10["🖼 이미지 → base64 변환\n(최대 3장)"]
    F13["📊 결과 화면 렌더링\nSVG 인형 + 부위 목록\n번호 버튼 배치"]
    F14["👆 부위 클릭\nopenModal(part, idx)"]
    F15["🔍 상세 모달\n그림도안 SVG · 글도안 테이블\n팁 박스"]
    F16(["✅ 완료\n모달 닫기 → 결과 화면 유지"])
    ERR1["⚠️ API 키 없음\n'API 키를 입력해주세요'"]
    ERR3["⚠️ JSON 파싱 실패\n'도안 데이터를 찾을 수 없어요'"]
  end

  %% ═══════════════════════════════════════════════
  %% 백엔드 영역
  %% ═══════════════════════════════════════════════
  subgraph BE["⚙️ 백엔드 (FastAPI)"]
    direction TB
    B1["GET /\nstatic/index.html 반환"]
    B2["POST /upload\nUploadFile 수신"]
    B3{{"session_id\n있음?"}}
    B4["create_session()\nuuid4 생성\ntmp/{uuid}/ 폴더 생성"]
    B5["touch_session()\n접근 시각 갱신"]
    B6{{"기존 파일 수\n< 3?"}}
    B7["original_N.ext 저장\ntmp/{uuid}/original_1~3.ext"]
    B8["JSON 반환\nsession_id · filename · image_count"]
    B9["HTTP 400 반환\n'최대 3장까지 업로드할 수 있습니다'"]
    B10["POST /session/close\ndelete_session()\ntmp/{uuid}/ 폴더 삭제"]
    B11[["🕐 백그라운드 태스크\n60초마다 만료 세션 스캔\n1시간 경과 → 자동 삭제"]]
  end

  %% ═══════════════════════════════════════════════
  %% 외부 API
  %% ═══════════════════════════════════════════════
  subgraph EXT["☁️ 외부 (Anthropic API)"]
    direction TB
    E1["POST /v1/messages\nclaude-sonnet-4-6\nmodel + images + prompt"]
    E2{{"HTTP\n응답 성공?"}}
    E3["PatternData JSON\n텍스트 블록 추출"]
    E4{{"JSON\n파싱 성공?"}}
    ERR2["⚠️ API 오류\n상태코드 표시\n(401/429/5xx)"]
  end

  %% ═══════════════════════════════════════════════
  %% 연결 — 진입 흐름
  %% ═══════════════════════════════════════════════
  F1 -- "GET /" --> B1
  B1 -- "HTML 응답" --> F2
  F2 --> F3

  %% ═══════════════════════════════════════════════
  %% 연결 — 사진 업로드
  %% ═══════════════════════════════════════════════
  F3 --> F4
  F4 -- "초과" --> ERR1
  F4 -- "정상" --> B2
  B2 --> B3
  B3 -- "없음" --> B4
  B3 -- "있음" --> B5
  B4 --> B6
  B5 --> B6
  B6 -- "정상" --> B7
  B6 -- "초과" --> B9
  B9 -- "400 에러" --> ERR1
  B7 --> B8
  B8 -- "session_id 반환" --> F5
  F5 --> F6
  F6 -- "추가" --> F3
  F6 -- "생성" --> F7

  %% ═══════════════════════════════════════════════
  %% 연결 — AI 분석
  %% ═══════════════════════════════════════════════
  F7 --> F8
  F8 -- "없음" --> ERR1
  F8 -- "있음" --> F9
  F9 --> F10
  F10 -- "base64 이미지 + 프롬프트" --> E1
  E1 --> E2
  E2 -- "실패" --> ERR2
  E2 -- "성공" --> E3
  E3 --> E4
  E4 -- "실패" --> ERR3
  E4 -- "성공" --> F13

  %% ═══════════════════════════════════════════════
  %% 연결 — 결과 및 모달
  %% ═══════════════════════════════════════════════
  F13 --> F14
  F14 --> F15
  F15 --> F16

  %% ═══════════════════════════════════════════════
  %% 연결 — 오류 복구
  %% ═══════════════════════════════════════════════
  ERR1 -. "재시도" .-> F7
  ERR2 -. "재시도" .-> F7
  ERR3 -. "재시도" .-> F7

  %% ═══════════════════════════════════════════════
  %% 연결 — 세션 정리 (NFR-03)
  %% ═══════════════════════════════════════════════
  F16 -. "beforeunload\nsendBeacon" .-> B10
  B11 -. "자동 만료" .-> B10

  %% ═══════════════════════════════════════════════
  %% 스타일 적용
  %% ═══════════════════════════════════════════════
  class F1,F2,F3,F5,F7,F9,F10,F13,F14,F15,F16 fe
  class F4,F6,F8 judge
  class B1,B2,B3,B4,B5,B6,B7,B8,B9,B10,B11 be
  class E1,E2,E3,E4 ext
  class ERR1,ERR2,ERR3 err
```

---

## 레이어별 책임 요약

| 레이어 | 기술 | 책임 |
|--------|------|------|
| **프론트엔드** | Vanilla JS · HTML · CSS | 파일 선택, 드래그&드롭, 미리보기 렌더링, 로딩 상태 관리, 결과 SVG·모달 렌더링, 오류 메시지 표시 |
| **백엔드** | FastAPI (Python) | 정적 파일 서빙, 세션(UUID) 생성/삭제, 이미지 파일 저장(`tmp/{uuid}/`), 세션 만료 자동 정리 |
| **외부 API** | Anthropic API | 이미지 Vision 분석, PatternData JSON 생성 (`claude-sonnet-4-6`) |

---

## 주요 분기 조건

| 분기 | 조건 | Yes 경로 | No 경로 |
|------|------|----------|---------|
| 파일 수 확인 | `selectedFiles + newFiles ≤ 3` | POST /upload 진행 | 오류 메시지 |
| 세션 존재 여부 | `session_id` 쿼리 파라미터 유무 | `touch_session()` | `create_session()` |
| 저장 가능 여부 | 기존 `original_*` 파일 수 < 3 | 파일 저장 | HTTP 400 반환 |
| API 키 유효성 | `apiKey !== ''` | 로딩 진입 | 오류 메시지 |
| API 응답 성공 | HTTP 2xx | JSON 추출 | 오류 메시지 (상태코드) |
| JSON 파싱 성공 | `JSON.parse()` 예외 없음 | 결과 렌더링 | 오류 메시지 |

---

## 오류 복구 경로

| 오류 | 원인 | 복구 |
|------|------|------|
| `⚠️ API 키 없음` | `apiKey` 빈 문자열 | API 키 입력 후 재시도 |
| `⚠️ API 오류` | HTTP 401 / 429 / 5xx | 버튼 재활성 → 재클릭 재시도 |
| `⚠️ JSON 파싱 실패` | 응답 텍스트에 유효 JSON 없음 | 사진 교체 후 재생성 |

---

## NFR 대응

| NFR | 요구사항 | 구현 위치 |
|-----|---------|-----------|
| NFR-01 | 30초 이내 도안 생성 | 프론트엔드 타임아웃 설정 · claude-sonnet-4-6 선택 |
| NFR-02 | PDF 300dpi 이상 | 백엔드 ReportLab (Story 2.3) |
| NFR-03 | 세션 종료 시 사진 즉시 삭제 | `beforeunload → POST /session/close` + 1시간 자동 정리 |
| NFR-04 | HTTPS | 배포 환경 설정 (개발 환경 제외) |
| NFR-05 | Chrome · Safari · Edge 지원 | Vanilla JS (빌드 없음, AD-1) |
