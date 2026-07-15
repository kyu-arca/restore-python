# Prompt structure

Prompt 파일은 기능과 업종에 따라 분리한다.

```text
prompts/
├─ diagnosis/
│  ├─ common.txt
│  ├─ response_format.txt
│  ├─ industries/
│  │  ├─ food.txt
│  │  ├─ retail.txt
│  │  ├─ beauty.txt
│  │  ├─ education.txt
│  │  ├─ fitness.txt
│  │  └─ lodging.txt
│  └─ profiles/
│     ├─ food/
│     ├─ retail/
│     ├─ beauty/
│     ├─ education/
│     ├─ fitness/
│     └─ lodging/
└─ performance/
   ├─ instructions.txt
   └─ response_format.txt
```

## 수정 기준

- 전체 진단 공통 규칙은 `diagnosis/common.txt`에서 관리한다.
- 업종군 공통 규칙은 `diagnosis/industries/{업종군}.txt`에서 관리한다.
- 세부업종 규칙은 `diagnosis/profiles/{업종군}/{세부업종}.txt`에서 관리한다.
- 성과확인 Prompt는 `performance/`에서 별도로 관리한다.
- 업종 enum과 Prompt 경로 연결은 `app/prompt_catalog.py` 한 곳에서 관리한다.
- Prompt 파일을 추가할 때 `prompt_context.py`와 `prompt_loader.py`를 각각 수정하지 않는다.

## Runtime log

LLM raw response를 `logs/llm`에 파일로 저장하지 않는다. JSON 파싱 오류는 예외로 전달하며, 파일 log 디렉터리는 생성하지 않는다.
