from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StrictPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BusinessPayload(StrictPayload):
    businessId: int
    businessName: str | None = None
    businessType: str | None = None
    businessCategory: str | None = None
    address: str | None = None
    legalDongCode: str | None = None
    adminDongCode: str | None = None


class DiagnosisRequestPayload(StrictPayload):
    diagnosisId: int
    periodType: str
    startDate: date
    endDate: date
    purpose: str
    concern: str | None = None


class SalePayload(StrictPayload):
    saleId: int | None = None
    saleOrderId: int | None = None
    sourceType: str | None = None
    sourceTransactionId: str | None = None
    orderPeriod: datetime | None = None
    salesChannel: str | None = None
    paymentMethod: str | None = None
    productPaidBy: str | None = None
    orderPaidAmount: int | None = None
    productId: int | None = None
    productName: str | None = None
    categoryName: str | None = None
    sort: str | None = None
    orderCount: int | None = None
    unitPrice: int | None = None
    amount: int | None = None
    lineAmount: int | None = None
    menuOptions: str | None = None
    canceledAt: datetime | None = None
    canceledReason: str | None = None
    deletedAt: datetime | None = None
    deletedReason: str | None = None
    memo: str | None = None


class ExpensePayload(StrictPayload):
    expenseId: int | None = None
    categoryId: int | None = None
    categoryName: str | None = None
    type: str | None = None
    amount: int | None = None
    createdDate: datetime | None = None
    memo: str | None = None


class LossPayload(StrictPayload):
    lossId: int | None = None
    categoryId: int | None = None
    categoryName: str | None = None
    productId: int | None = None
    productName: str | None = None
    quantity: int | None = None
    amount: int | None = None
    createdDate: datetime | None = None
    memo: str | None = None


class ProductPayload(StrictPayload):
    productId: int | None = None
    productName: str | None = None
    categoryName: str | None = None
    price: int | None = None
    cost: int | None = None
    marginAmount: int | None = None
    marginRate: str | None = None
    saleStatus: str | None = None


class PythonDiagnosisRequest(StrictPayload):
    business: BusinessPayload
    diagnosisRequest: DiagnosisRequestPayload
    sales: list[SalePayload] = Field(default_factory=list)
    expenses: list[ExpensePayload] = Field(default_factory=list)
    losses: list[LossPayload] = Field(default_factory=list)
    products: list[ProductPayload] = Field(default_factory=list)


class DiagnosisPayload(StrictPayload):
    diagnosisName: str | None = None
    score: int | None = None
    oneLine: str | None = None
    summary: str | None = None
    scoreNote: str | None = None
    checkNote: str | None = None


class TaskPayload(StrictPayload):
    weekNo: int
    taskOrder: int
    category: str | None = None
    taskTitle: str | None = None
    taskContent: str | None = None
    expectedResult: str | None = None
    completionCriteria: str | None = None
    metric: str | None = None
    checklistJson: str | None = None


class ActionPlanPayload(StrictPayload):
    planName: str | None = None
    planGoal: str | None = None
    startDate: date
    endDate: date
    trackingSeedJson: str | None = None
    tasks: list[TaskPayload] = Field(default_factory=list)


class PythonDiagnosisResponse(StrictPayload):
    promptVersion: str
    inputJson: dict[str, Any] = Field(default_factory=dict)
    diagnosis: DiagnosisPayload
    metricJson: dict[str, Any] = Field(default_factory=dict)
    detailJson: dict[str, Any] = Field(default_factory=dict)
    rawJson: dict[str, Any] = Field(default_factory=dict)
    actionPlans: list[ActionPlanPayload] = Field(default_factory=list)


class GeminiTestResponse(StrictPayload):
    status: str
    message: str


class PythonPerformanceRequest(StrictPayload):
    performanceTrackingId: int
    business: dict[str, Any]
    plan: dict[str, Any]
    periodComparison: dict[str, Any]
    taskExecution: dict[str, Any]
    financialSummary: dict[str, Any]
    metricResults: list[dict[str, Any]] = Field(default_factory=list)
    chartJson: dict[str, Any] = Field(default_factory=dict)
    dataLimitations: list[str] = Field(default_factory=list)


class PerformanceMetricInsight(StrictPayload):
    metricKey: str
    summary: str
    evidence: list[str] = Field(default_factory=list)
    caution: str | None = None


class PythonPerformanceResponse(StrictPayload):
    promptVersion: str = "performance-v1"
    aiJudgement: str
    aiSummary: str
    improvementFactors: list[str] = Field(default_factory=list)
    riskFactors: list[str] = Field(default_factory=list)
    metricInsights: list[PerformanceMetricInsight] = Field(default_factory=list)


# Gemini structured-output 전용 schema입니다.
#
# PythonPerformanceResponse는 외부 응답을 엄격히 검증하기 위해
# extra="forbid"를 사용합니다. 이 모델을 Gemini response_schema로 직접
# 전달하면 Pydantic JSON Schema에 additionalProperties가 포함되어 일부
# generateContent 조합에서 400 INVALID_ARGUMENT가 발생합니다.
#
# Gemini 요청에는 아래 호환 schema를 사용하고, 수신 후에는 기존
# PythonPerformanceResponse로 다시 검증해 strict contract를 유지합니다.
class GeminiPerformanceMetricInsight(BaseModel):
    metricKey: str
    summary: str
    evidence: list[str] = Field(default_factory=list)
    caution: str | None = None


class GeminiPerformanceResponseSchema(BaseModel):
    promptVersion: str = "performance-v1"
    aiJudgement: str
    aiSummary: str
    improvementFactors: list[str] = Field(default_factory=list)
    riskFactors: list[str] = Field(default_factory=list)
    metricInsights: list[GeminiPerformanceMetricInsight] = Field(default_factory=list)
