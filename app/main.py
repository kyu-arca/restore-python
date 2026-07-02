from fastapi import FastAPI

from app.schemas import PythonDiagnosisRequest
from app.services.diagnosis_service import analyze_diagnosis_service
from app.clients.gemini_client import get_gemini_model, has_gemini_api_key

app = FastAPI(
    title="re:store AI Python Server",
    version="0.1.0",
)


@app.get("/config/check")
def check_config():
    return {
        "mode": "gemini",
        "model": get_gemini_model(),
        "hasApiKey": has_gemini_api_key(),
    }


@app.post("/diagnoses/analyze")
def analyze_diagnosis(request: PythonDiagnosisRequest):
    return analyze_diagnosis_service(request)