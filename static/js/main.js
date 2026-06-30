// ────────────────────────────────────────────────────
// 뜨개 인형 도안 생성 서비스 - 메인 JavaScript
// ────────────────────────────────────────────────────

// ── API 기본 설정 ──────────────────────────────────
// 서버와 통신할 때 사용할 기본 설정들
const API_BASE_URL = window.location.origin; // http://localhost:8000

// ── 유틸리티 함수 ──────────────────────────────────

/**
 * fetch를 사용해 서버에 POST 요청을 보냅니다.
 * @param {string} endpoint - API 엔드포인트 (예: "/api/upload")
 * @param {object} data - 보낼 데이터 (JSON으로 자동 변환)
 * @returns {Promise} 서버 응답 JSON
 */
async function postRequest(endpoint, data = {}) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            throw new Error(`서버 오류: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error("POST 요청 실패:", error);
        throw error;
    }
}

/**
 * fetch를 사용해 서버에 GET 요청을 보냅니다.
 * @param {string} endpoint - API 엔드포인트 (예: "/api/status/123")
 * @returns {Promise} 서버 응답 JSON
 */
async function getRequest(endpoint) {
    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            method: "GET",
            headers: {
                "Content-Type": "application/json"
            }
        });

        if (!response.ok) {
            throw new Error(`서버 오류: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error("GET 요청 실패:", error);
        throw error;
    }
}

/**
 * FormData를 사용해 서버에 파일을 업로드합니다.
 * @param {string} endpoint - API 엔드포인트 (예: "/api/upload")
 * @param {File[]} files - 업로드할 파일 배열
 * @returns {Promise} 서버 응답 JSON
 */
async function uploadFiles(endpoint, files) {
    try {
        // ── FormData 생성: 모든 파일을 'files' 이름으로 추가 ────
        // FastAPI의 List[UploadFile] = File(...)은 모든 파일이
        // 같은 이름('files')으로 와야 리스트로 인식됩니다
        const formData = new FormData();
        files.forEach((file, index) => {
            // ✅ 수정: file_0, file_1 → files, files, files
            formData.append('files', file);
            console.log(`📤 파일 ${index + 1}: ${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`);
        });

        console.log(`📨 ${files.length}개 파일을 ${endpoint}로 업로드 중...`);

        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            method: "POST",
            body: formData
            // Content-Type 헤더는 자동으로 설정됨 (FormData 사용 시)
        });

        if (!response.ok) {
            throw new Error(`서버 오류: ${response.status}`);
        }

        return await response.json();
    } catch (error) {
        console.error("파일 업로드 실패:", error);
        throw error;
    }
}

/**
 * 에러 메시지를 화면에 표시합니다.
 * @param {string} message - 표시할 메시지
 * @param {string} elementId - 메시지를 표시할 요소의 ID (기본값: "error-container")
 */
function showError(message, elementId = "error-container") {
    const container = document.getElementById(elementId);
    if (container) {
        container.innerHTML = `<div class="alert alert-error">${message}</div>`;
    } else {
        console.error(message);
    }
}

/**
 * 성공 메시지를 화면에 표시합니다.
 * @param {string} message - 표시할 메시지
 * @param {string} elementId - 메시지를 표시할 요소의 ID (기본값: "success-container")
 */
function showSuccess(message, elementId = "success-container") {
    const container = document.getElementById(elementId);
    if (container) {
        container.innerHTML = `<div class="alert alert-success">${message}</div>`;
    } else {
        console.log(message);
    }
}

/**
 * 로딩 스피너를 표시합니다.
 * @param {string} message - 표시할 메시지 (기본값: "로딩 중...")
 * @param {string} containerId - 스피너를 표시할 요소의 ID
 */
function showLoading(message = "로딩 중...", containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = `
            <div style="text-align: center;">
                <div class="spinner"></div>
                <p>${message}</p>
            </div>
        `;
    }
}

/**
 * 로딩 스피너를 숨깁니다.
 * @param {string} containerId - 스피너를 표시한 요소의 ID
 */
function hideLoading(containerId) {
    const container = document.getElementById(containerId);
    if (container) {
        container.innerHTML = "";
    }
}

// ── 페이지 로드 완료 시 실행 ────────────────────────
document.addEventListener("DOMContentLoaded", function () {
    console.log("🧶 뜨개 인형 도안 생성 서비스 로드됨");

    // 서버 헬스체크 (개발 중 확인용)
    getRequest("/health")
        .then(data => console.log("✅ 서버 정상:", data))
        .catch(error => console.error("❌ 서버 오류:", error));
});
