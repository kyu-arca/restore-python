from typing import TypedDict


class PromptProfileConfig(TypedDict):
    industry_group: str
    industry_prompt: str
    profile_prompt: str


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
    "NAIL_SHOP": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/nail_shop.txt",
    },
    "SKIN_CARE_SHOP": {
        "industry_group": "BEAUTY",
        "industry_prompt": "diagnosis/industries/beauty.txt",
        "profile_prompt": "diagnosis/profiles/beauty/skin_care_shop.txt",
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
    # 기존 데이터 호환용
    "RESTAURANT": {
        "industry_group": "FOOD",
        "industry_prompt": "diagnosis/industries/food.txt",
        "profile_prompt": "diagnosis/profiles/food/restaurant.txt",
    },
    "GUESTHOUSE": {
        "industry_group": "LODGING",
        "industry_prompt": "diagnosis/industries/lodging.txt",
        "profile_prompt": "diagnosis/profiles/lodging/guesthouse.txt",
    },
}

CATEGORY_ALIASES = {
    "HAIR_SALON": "BEAUTY_SALON",
    "CHICKEN": "CHICKEN_PIZZA",
}


def resolve_category_prompt_config(category: str) -> tuple[str, PromptProfileConfig]:
    profile_key = CATEGORY_ALIASES.get(category, category)
    config = PROFILE_CONFIGS.get(profile_key)

    if config is None:
        raise ValueError(f"지원하지 않는 사업장 업종입니다: {category}")

    return profile_key, config
