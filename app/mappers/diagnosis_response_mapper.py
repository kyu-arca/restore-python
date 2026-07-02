import json
from datetime import timedelta
from typing import Any

from app.clients.gemini_client import get_gemini_model
from app.schemas import PythonDiagnosisRequest

def score_from_overall_status(overall_status: str | None) -> int:
    status = (overall_status or "").upper()

    if status == "GOOD":
        return 80
    if status == "NEEDS_ATTENTION":
        return 60
    if status == "CRITICAL":
        return 35

    return 55

def convert_daily_tasks_to_checklist(daily_tasks: list[dict[str, Any]]) -> str:
    checklist = []

    for daily in daily_tasks or []:
        checklist.append({
            "dayOfWeek": daily.get("day_of_week"),
            "content": daily.get("task_description") or daily.get("task_title"),
            "isCompleted": False,

            # 원본성 보존용
            "dayNo": daily.get("day_no"),
            "taskTitle": daily.get("task_title"),
            "taskDescription": daily.get("task_description"),
            "expectedOutput": daily.get("expected_output"),
            "relatedMetric": daily.get("related_metric"),
            "relatedMetricKeys": daily.get("related_metric_keys") or [],
        })

    return json.dumps(checklist, ensure_ascii=False)

def build_response_from_v6(
    request: PythonDiagnosisRequest,
    summary: dict[str, Any],
    normalized: dict[str, Any],
    raw_text: str,
    prompt_bundle: dict[str, Any],
) -> dict[str, Any]:
    diagnosis_request = request.diagnosisRequest

    diagnosis = normalized.get("diagnosis") or {}
    action_plan = normalized.get("action_plan") or {}
    plan_tasks = normalized.get("plan_tasks") or []
    tracking_metrics = normalized.get("tracking_metrics") or []
    data_limitations = normalized.get("data_limitations") or []

    plan_start_date = diagnosis_request.endDate
    plan_end_date = diagnosis_request.endDate + timedelta(days=28)

    overall_status = diagnosis.get("overall_status")
    score = score_from_overall_status(overall_status)

    plan_title = action_plan.get("plan_title") or "AI 실행계획"
    plan_goal = action_plan.get("plan_goal") or "진단 결과 기반 실행계획을 수행합니다."
    selected_problem = action_plan.get("selected_problem") or diagnosis.get("main_problem_type") or "핵심 문제를 점검합니다."

    tasks = []
    for index, task in enumerate(plan_tasks):
        daily_tasks = task.get("daily_tasks") or []

        tasks.append({
            "weekNo": int(task.get("week_no") or index + 1),
            "taskOrder": 1,
            "category": task.get("action_type") or "OPERATE",
            "taskTitle": task.get("task_title") or task.get("week_title") or f"{index + 1}주차 실행",
            "taskContent": task.get("task_description") or "",
            "expectedResult": task.get("week_goal") or task.get("expected_result") or "",
            "completionCriteria": task.get("check_method") or "",
            "metric": task.get("target_metric") or "",
            "checklistJson": convert_daily_tasks_to_checklist(daily_tasks),
        })

    tracking_seed = {
        "source": "gemini-v6",
        "diagnosisId": diagnosis_request.diagnosisId,
        "selectedProblemId": action_plan.get("selected_problem_id"),
        "selectedProblem": selected_problem,
        "reasonForSelection": action_plan.get("reason_for_selection"),
        "expectedEffect": action_plan.get("expected_effect"),
        "caution": action_plan.get("caution"),
        "dailyRoutines": action_plan.get("daily_routines") or [],
        "trackingMetrics": tracking_metrics,
        "dataLimitations": data_limitations,
    }

    detail_json = {
        "mainIssue": selected_problem,
        "keyFindings": diagnosis.get("key_findings") or [],
        "problemCandidates": diagnosis.get("problem_candidates") or [],
        "selectedProblem": {
            "selectedProblemId": action_plan.get("selected_problem_id"),
            "selectedProblem": selected_problem,
            "reasonForSelection": action_plan.get("reason_for_selection"),
        },
        "dataLimitations": diagnosis.get("data_limitations") or data_limitations,
        "evidence": [
            finding.get("description")
            for finding in diagnosis.get("key_findings", [])
            if isinstance(finding, dict) and finding.get("description")
        ],
    }

    metric_json = {
        "salesTrend": summary["salesTrend"],
        "expenseTrend": summary["expenseTrend"],
        "lossTrend": summary["lossTrend"],
        "salesMonthly": summary["salesMonthly"],
        "expensesMonthly": summary["expensesMonthly"],
        "lossesMonthly": summary["lossesMonthly"],
        "profitEstimate": summary["profitEstimate"],
        "trackingMetrics": tracking_metrics,
    }

    raw_json = {
        "source": "GEMINI_V6",
        "model": get_gemini_model(),
        "promptFiles": prompt_bundle.get("prompt_files"),
        "llmResponse": normalized,
        "rawText": raw_text,
    }

    return {
        "promptVersion": "gemini-v6",
        "inputJson": {
            "source": "GEMINI_V6",
            "promptFiles": prompt_bundle.get("prompt_files"),
            "javaLikeInput": prompt_bundle.get("user_data"),
            "summary": summary,
            "ledgerSummary": {
                "salesCount": summary["salesCount"],
                "expenseCount": summary["expenseCount"],
                "lossCount": summary["lossCount"],
                "productCount": summary["productCount"],
            },
        },
        "diagnosis": {
            "diagnosisName": plan_title,
            "score": score,
            "oneLine": selected_problem,
            "summary": diagnosis.get("summary") or "",
            "scoreNote": f"overall_status={overall_status or 'UNKNOWN'} 기준으로 산정한 점수입니다.",
            "checkNote": " / ".join(data_limitations[:2]) if data_limitations else "제공된 데이터 기준으로 생성된 진단입니다.",
        },
        "metricJson": metric_json,
        "detailJson": detail_json,
        "rawJson": raw_json,
        "actionPlans": [
            {
                "planName": plan_title,
                "planGoal": plan_goal,
                "startDate": str(plan_start_date),
                "endDate": str(plan_end_date),
                "trackingSeedJson": json.dumps(tracking_seed, ensure_ascii=False),
                "tasks": tasks,
            }
        ],
    }