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

class PythonPerformanceRequest(BaseModel):
    performanceTrackingId: int
    business: dict[str, Any]
    plan: dict[str, Any]
    periodComparison: dict[str, Any]
    taskExecution: dict[str, Any]
    financialSummary: dict[str, Any]
    metricResults: list[dict[str, Any]] = Field(default_factory=list)
    chartJson: dict[str, Any] = Field(default_factory=dict)
    dataLimitations: list[str] = Field(default_factory=list)


class PerformanceMetricInsight(BaseModel):
    metricKey: str
    summary: str
    evidence: list[str] = Field(default_factory=list)
    caution: str | None = None


class PythonPerformanceResponse(BaseModel):
    promptVersion: str = "performance-v1"
    aiJudgement: str
    aiSummary: str
    improvementFactors: list[str] = Field(default_factory=list)
    riskFactors: list[str] = Field(default_factory=list)
    metricInsights: list[PerformanceMetricInsight] = Field(default_factory=list)
