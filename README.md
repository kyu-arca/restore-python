# re:store AI Python Service

Spring Boot Backend에서 AI 진단 및 성과 확인 요청을 받아 Gemini 결과를 strict JSON으로 반환하는 FastAPI 서비스입니다.

## 1. 설치

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## 2. 환경변수

`.env.example`을 `.env`로 복사하고 실제 값을 입력합니다.

```env
DIAGNOSIS_LLM_MODE=gemini
PERFORMANCE_LLM_MODE=gemini
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-2.5-flash
```

이 서비스는 runtime mock/fallback 결과를 반환하지 않습니다. Gemini 호출이나 JSON 검증에 실패하면 HTTP 오류를 반환하며, Spring Boot가 작업 상태를 `FAILED`로 저장하고 Point 환불을 처리합니다.

## 3. 실행

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Spring Boot 설정:

```env
DIAGNOSIS_PYTHON_BASE_URL=http://localhost:8000
```

Docker 또는 별도 서버에서는 Spring Boot가 접근할 수 있는 Python 서비스 주소를 설정해야 합니다.

## 4. endpoint

- `GET /health`
- `GET /config/check`
- `GET /llm/test`
- `POST /diagnoses/analyze`
- `POST /performance-trackings/analyze`

## 5. 검증

```bash
python -m compileall app tests
python -m pytest
```
