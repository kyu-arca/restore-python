from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class BusinessPayload(BaseModel):
    businessId: int
    businessName: str | None = None
    businessType: str | None = None
    businessCategory: str | None = None
    address: str | None = None
    legalDongCode: str | None = None
    adminDongCode: str | None = None


class DiagnosisRequestPayload(BaseModel):
    diagnosisId: int
    periodType: str
    startDate: date
    endDate: date
    purpose: str
    concern: str | None = None


class PythonDiagnosisRequest(BaseModel):
    business: BusinessPayload
    diagnosisRequest: DiagnosisRequestPayload
    sales: list[dict[str, Any]] = Field(default_factory=list)
    expenses: list[dict[str, Any]] = Field(default_factory=list)
    losses: list[dict[str, Any]] = Field(default_factory=list)
    products: list[dict[str, Any]] = Field(default_factory=list)


class GeminiTestResponse(BaseModel):
    status: str
    message: str