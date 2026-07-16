from pathlib import Path
from typing import TypedDict


class PromptProfileConfig(TypedDict):
    industry_group: str
    industry_prompt: str
    profile_prompt: str


# Backend BusinessCategory enum 25개와 1:1로 비교하기 위한 기준 목록이다.
# CHICKEN만 Python prompt profile 이름인 CHICKEN_PIZZA로 변환한다.
BACKEND_CATEGORY_CODES: dict[str, str] = {
    "CAFE": "I21201",
    "BAKERY": "I21001",
    "KOREAN_RESTAURANT": "I201",
    "SNACK_FAST_FOOD": "I21007",
    "CHICKEN": "I21006",
    "CONVENIENCE_STORE": "G20405",
    "SUPERMARKET": "G20404",
    "FASHION_STORE": "G209",
    "FLOWER_SHOP": "G21901",
    "COSMETICS_STORE": "G21503",
    "BEAUTY_SALON": "S20701",
    "SKIN_CARE_SHOP": "S20702",
    "NAIL_SHOP": "S20703",
    "MASSAGE_SHOP": "S20802",
    "LAUNDRY": "S20901",
    "ACADEMY": "P10501",
    "LANGUAGE_ACADEMY": "P10615",
    "MUSIC_ACADEMY": "P10609",
    "ART_ACADEMY": "P10611",
    "COMPUTER_ACADEMY": "P10627",
    "FITNESS_CENTER": "R10307",
    "YOGA_PILATES": "P10603",
    "MARTIAL_ARTS": "P10601",
    "GOLF_PRACTICE": "R10311",
    "BODY_CARE": "S20803",
}


PROFILE_CONFIGS: dict[str, PromptProfileConfig] = {
    # 음식/외식
    "CAFE": {
        "industry_group": "FOOD",
        "industry_prompt": "diagnosis/industries/food.txt",
        "profile_prompt": "diagnosis/profiles/food/cafe.txt",
    },
    "BAKERY": {
        "industry_group": "FOOD",
        "industry_prompt": "diagnosis/industries/food.txt",
        "profile_prompt": "diagnosis/profiles/food/bakery.txt",
    },
    "KOREAN_RESTAURANT": {
        "industry_group": "FOOD",
        "industry_prompt": "diagnosis/industries/food.txt",
        "profile_prompt": "diagnosis/profiles/food/korean_restaurant.txt",
    },
    "SNACK_FAST_FOOD": {
        "industry_group": "FOOD",
        "industry_prompt": "diagnosis/industries/food.txt",
        "profile_prompt": "diagnosis/profiles/food/snack_fast_food.txt",
    },
    "CHICKEN_PIZZA": {
        "industry_group": "FOOD",
        "industry_prompt": "diagnosis/industries/food.txt",
        "profile_prompt": "diagnosis/profiles/food/chicken_pizza.txt",
    },
    # 소매/상품판매
    "CONVENIENCE_STORE": {
        "industry_group": "RETAIL",
        "industry_prompt": "diagnosis/industries/retail.txt",
        "profile_prompt": "diagnosis/profiles/retail/convenience_store.txt",
    },
    "SUPERMARKET": {
        "industry_group": "RETAIL",
        "industry_prompt": "diagnosis/industries/retail.txt",
        "profile_prompt": "diagnosis/profiles/retail/supermarket.txt",
    },
    "FASHION_STORE": {
        "industry_group": "RETAIL",
        "industry_prompt": "diagnosis/industries/retail.txt",
        "profile_prompt": "diagnosis/profiles/retail/fashion_store.txt",
    },
    "FLOWER_SHOP": {
        "industry_group": "RETAIL",
        "industry_prompt": "diagnosis/industries/retail.txt",
        "profile_prompt": "diagnosis/profiles/retail/flower_shop.txt",
    },
    "COSMETICS_STORE": {
        "industry_group": "RETAIL",
        "industry_prompt": "diagnosis/industries/retail.txt",
        "profile_prompt": "diagnosis/profiles/retail/cosmetics_store.txt",
    },
    # 미용/개인서비스
    "BEAUTY_SALON": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/beauty_salon.txt",
    },
    "SKIN_CARE_SHOP": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/skin_care_shop.txt",
    },
    "NAIL_SHOP": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/nail_shop.txt",
    },
    "MASSAGE_SHOP": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/massage_shop.txt",
    },
    "LAUNDRY": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/laundry.txt",
    },
    # 교육/학원
    "ACADEMY": {
        "industry_group": "EDUCATION",
        "industry_prompt": "diagnosis/industries/education.txt",
        "profile_prompt": "diagnosis/profiles/education/academy.txt",
    },
    "LANGUAGE_ACADEMY": {
        "industry_group": "EDUCATION",
        "industry_prompt": "diagnosis/industries/education.txt",
        "profile_prompt": "diagnosis/profiles/education/language_academy.txt",
    },
    "MUSIC_ACADEMY": {
        "industry_group": "EDUCATION",
        "industry_prompt": "diagnosis/industries/education.txt",
        "profile_prompt": "diagnosis/profiles/education/music_academy.txt",
    },
    "ART_ACADEMY": {
        "industry_group": "EDUCATION",
        "industry_prompt": "diagnosis/industries/education.txt",
        "profile_prompt": "diagnosis/profiles/education/art_academy.txt",
    },
    "COMPUTER_ACADEMY": {
        "industry_group": "EDUCATION",
        "industry_prompt": "diagnosis/industries/education.txt",
        "profile_prompt": "diagnosis/profiles/education/computer_academy.txt",
    },
    # 운동/건강관리
    "FITNESS_CENTER": {
        "industry_group": "FITNESS",
        "industry_prompt": "diagnosis/industries/fitness.txt",
        "profile_prompt": "diagnosis/profiles/fitness/fitness_center.txt",
    },
    "YOGA_PILATES": {
        "industry_group": "FITNESS",
        "industry_prompt": "diagnosis/industries/fitness.txt",
        "profile_prompt": "diagnosis/profiles/fitness/yoga_pilates.txt",
    },
    "MARTIAL_ARTS": {
        "industry_group": "FITNESS",
        "industry_prompt": "diagnosis/industries/fitness.txt",
        "profile_prompt": "diagnosis/profiles/fitness/martial_arts.txt",
    },
    "GOLF_PRACTICE": {
        "industry_group": "FITNESS",
        "industry_prompt": "diagnosis/industries/fitness.txt",
        "profile_prompt": "diagnosis/profiles/fitness/golf_practice.txt",
    },
    "BODY_CARE": {
        "industry_group": "FITNESS",
        "industry_prompt": "diagnosis/industries/fitness.txt",
        "profile_prompt": "diagnosis/profiles/fitness/body_care.txt",
    },
}


CATEGORY_ALIASES: dict[str, str] = {
    # Backend enum name -> Python prompt profile
    "CHICKEN": "CHICKEN_PIZZA",
    # BusinessCategory의 @JsonValue code가 직접 들어오는 경우도 같은 profile로 연결한다.
    **{
        code: ("CHICKEN_PIZZA" if name == "CHICKEN" else name)
        for name, code in BACKEND_CATEGORY_CODES.items()
    },
}


def resolve_category_prompt_config(category: str) -> tuple[str, PromptProfileConfig]:
    normalized = str(category).strip().upper()
    profile_key = CATEGORY_ALIASES.get(normalized, normalized)
    config = PROFILE_CONFIGS.get(profile_key)

    if config is None:
        raise ValueError(f"지원하지 않는 사업장 업종입니다: {category}")

    return profile_key, config


def validate_prompt_catalog(prompt_dir: Path) -> list[str]:
    """Backend 25개 enum과 prompt 파일 구성을 정적으로 검증한다."""
    errors: list[str] = []

    if len(BACKEND_CATEGORY_CODES) != 25:
        errors.append(f"Backend category count must be 25, but was {len(BACKEND_CATEGORY_CODES)}")

    resolved_profiles: set[str] = set()
    for backend_name, code in BACKEND_CATEGORY_CODES.items():
        for incoming_value in (backend_name, code):
            try:
                profile_key, config = resolve_category_prompt_config(incoming_value)
            except ValueError as error:
                errors.append(str(error))
                continue

            resolved_profiles.add(profile_key)
            for field_name in ("industry_prompt", "profile_prompt"):
                relative_path = config[field_name]
                if not (prompt_dir / relative_path).is_file():
                    errors.append(
                        f"{backend_name} {field_name} file is missing: {relative_path}"
                    )

    if len(resolved_profiles) != 25:
        errors.append(
            f"Resolved prompt profile count must be 25, but was {len(resolved_profiles)}"
        )

    return errors
