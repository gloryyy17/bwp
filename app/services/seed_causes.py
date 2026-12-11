"""Idempotent seeder for 6 synthetic sample welfare causes in en, mr, and hi."""

import uuid
from datetime import UTC, datetime
from typing import TypedDict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.cause import (
    Cause,
    CauseStatus,
    CauseStatusHistory,
    CauseTranslation,
    ContentLocale,
    ImpactExample,
    ImpactExampleStatus,
)


class _TranslationSeed(TypedDict):
    title: str
    description: str
    category_label: str


class _ImpactSeed(TypedDict):
    locale: ContentLocale
    title: str
    description: str
    amount_paise: int


class _CauseSeed(TypedDict):
    id: uuid.UUID
    category: str
    min_allocation_paise: int
    translations: dict[ContentLocale, _TranslationSeed]
    impact_examples: list[_ImpactSeed]


SAMPLE_CAUSES: list[_CauseSeed] = [
    {
        "id": uuid.UUID("00000000-0000-4000-8000-000000000201"),
        "category": "Education",
        "min_allocation_paise": 10000,
        "translations": {
            ContentLocale.EN: {
                "title": "Vihara Study & Literacy Kits",
                "description": (
                    "Synthetic sample cause providing notebooks, solar study lamps, "
                    "and Marathi/Hindi primers for community learning centers."
                ),
                "category_label": "Education",
            },
            ContentLocale.MR: {
                "title": "विहार अभ्यास व साक्षरता संच",
                "description": (
                    "सामुदायिक शिक्षण केंद्रांसाठी वह्या, सौर दिवे आणि मराठी/हिंदी "
                    "पुस्तिका पुरवणारा नमुना उपक्रम."
                ),
                "category_label": "शिक्षण",
            },
            ContentLocale.HI: {
                "title": "विहार अध्ययन एवं साक्षरता किट",
                "description": (
                    "सामुदायिक शिक्षण केंद्रों के लिए कॉपियां, सौर लैंप और पुस्तकें प्रदान करने वाला नमूना अभियान।"
                ),
                "category_label": "शिक्षा",
            },
        },
        "impact_examples": [
            {
                "locale": ContentLocale.EN,
                "title": "One student literacy kit",
                "description": "Covers 6 notebooks, pencils, and a bilingual primer.",
                "amount_paise": 25000,
            },
            {
                "locale": ContentLocale.MR,
                "title": "एका विद्यार्थ्याचा अभ्यास संच",
                "description": "६ वह्या, पेन्सिल आणि द्विभाषिक पुस्तिका समाविष्ट.",
                "amount_paise": 25000,
            },
            {
                "locale": ContentLocale.HI,
                "title": "एक छात्र साक्षरता किट",
                "description": "6 कॉपियां, पेंसिल और द्विभाषी पुस्तिका शामिल।",
                "amount_paise": 25000,
            },
        ],
    },
    {
        "id": uuid.UUID("00000000-0000-4000-8000-000000000202"),
        "category": "Healthcare",
        "min_allocation_paise": 10000,
        "translations": {
            ContentLocale.EN: {
                "title": "Mobile Rural Health Camps",
                "description": (
                    "Synthetic sample cause supporting weekend preventive checkups "
                    "and essential medicine kits in rural clusters."
                ),
                "category_label": "Healthcare",
            },
            ContentLocale.MR: {
                "title": "ग्रामीण फिरते आरोग्य शिबिर",
                "description": (
                    "ग्रामीण भागात आठवड्याच्या शेवटी आरोग्य तपासणी व आवश्यक औषध संच पुरवणारा नमुना उपक्रम."
                ),
                "category_label": "आरोग्य",
            },
            ContentLocale.HI: {
                "title": "ग्रामीण मोबाइल स्वास्थ्य शिविर",
                "description": (
                    "ग्रामीण क्षेत्रों में निवारक स्वास्थ्य जांच और आवश्यक दवा किट प्रदान करने वाला नमूना अभियान।"
                ),
                "category_label": "स्वास्थ्य",
            },
        },
        "impact_examples": [
            {
                "locale": ContentLocale.EN,
                "title": "Primary screening for 5 elders",
                "description": "Includes blood pressure, glucose screening, and basic supplements.",
                "amount_paise": 50000,
            }
        ],
    },
    {
        "id": uuid.UUID("00000000-0000-4000-8000-000000000203"),
        "category": "Nutrition",
        "min_allocation_paise": 5000,
        "translations": {
            ContentLocale.EN: {
                "title": "Community Dana Kitchen Meals",
                "description": (
                    "Synthetic sample cause funding warm, nutritious midday meals "
                    "for elders and hostel students."
                ),
                "category_label": "Nutrition",
            },
            ContentLocale.MR: {
                "title": "सामुदायिक दान अन्नछत्र",
                "description": (
                    "ज्येष्ठ नागरिक आणि वसतिगृहातील विद्यार्थ्यांसाठी पौष्टिक दुपारचे भोजन पुरवणारा नमुना उपक्रम."
                ),
                "category_label": "पोषण",
            },
            ContentLocale.HI: {
                "title": "सामुदायिक दान रसोई भोजन",
                "description": (
                    "वरिष्ठ नागरिकों और छात्रावास के छात्रों के लिए पौष्टिक "
                    "मध्याह्न भोजन प्रदान करने वाला नमूना अभियान।"
                ),
                "category_label": "पोषण",
            },
        },
        "impact_examples": [
            {
                "locale": ContentLocale.EN,
                "title": "10 warm community meals",
                "description": "Provides 10 balanced vegetarian meals.",
                "amount_paise": 30000,
            }
        ],
    },
    {
        "id": uuid.UUID("00000000-0000-4000-8000-000000000204"),
        "category": "Water & Sanitation",
        "min_allocation_paise": 10000,
        "translations": {
            ContentLocale.EN: {
                "title": "Clean Drinking Water Filters",
                "description": (
                    "Synthetic sample cause installing gravity-fed water purifiers "
                    "in village community halls."
                ),
                "category_label": "Water & Sanitation",
            },
            ContentLocale.MR: {
                "title": "शुद्ध पिण्याचे पाणी गाळणी केंद्र",
                "description": ("गावातील सभागृहांमध्ये पिण्याच्या पाण्याचे फिल्टर बसवणारा नमुना उपक्रम."),
                "category_label": "पाणी व स्वच्छता",
            },
            ContentLocale.HI: {
                "title": "स्वच्छ पेयजल फिल्टर पहल",
                "description": (
                    "ग्राम सामुदायिक भवनों में स्वच्छ पेयजल फिल्टर स्थापित करने वाला नमूना अभियान।"
                ),
                "category_label": "जल एवं स्वच्छता",
            },
        },
        "impact_examples": [
            {
                "locale": ContentLocale.EN,
                "title": "Filter cartridge replacement",
                "description": "Maintains clean water supply for 100 families for one quarter.",
                "amount_paise": 100000,
            }
        ],
    },
    {
        "id": uuid.UUID("00000000-0000-4000-8000-000000000205"),
        "category": "Elder Care",
        "min_allocation_paise": 10000,
        "translations": {
            ContentLocale.EN: {
                "title": "Senior Care & Winter Blankets",
                "description": (
                    "Synthetic sample cause distributing thermal blankets "
                    "and mobility aids to senior citizens."
                ),
                "category_label": "Elder Care",
            },
            ContentLocale.MR: {
                "title": "ज्येष्ठ नागरिक सेवा व उबदार ब्लँकेट",
                "description": ("ज्येष्ठ नागरिकांना उबदार ब्लँकेट व चालण्याची साधने पुरवणारा नमुना उपक्रम."),
                "category_label": "ज्येष्ठ सेवा",
            },
            ContentLocale.HI: {
                "title": "वरिष्ठ देखभाल एवं शीतकालीन कंबल",
                "description": (
                    "वरिष्ठ नागरिकों को गर्म कंबल और सहायता उपकरण वितरित करने वाला नमूना अभियान।"
                ),
                "category_label": "वरिष्ठ सेवा",
            },
        },
        "impact_examples": [
            {
                "locale": ContentLocale.EN,
                "title": "Winter blanket for 2 elders",
                "description": "Provides two heavy-duty woolen blankets.",
                "amount_paise": 60000,
            }
        ],
    },
    {
        "id": uuid.UUID("00000000-0000-4000-8000-000000000206"),
        "category": "Livelihood",
        "min_allocation_paise": 10000,
        "translations": {
            ContentLocale.EN: {
                "title": "Women Tailoring & Craft Co-op",
                "description": (
                    "Synthetic sample cause equipping self-help groups with "
                    "sewing machines and eco-bag materials."
                ),
                "category_label": "Livelihood",
            },
            ContentLocale.MR: {
                "title": "महिला शिलाई व हस्तकला सहकारी",
                "description": ("बचत गटांना शिलाई मशीन व कापडी पिशव्यांचे साहित्य पुरवणारा नमुना उपक्रम."),
                "category_label": "उपजीविका",
            },
            ContentLocale.HI: {
                "title": "महिला सिलाई एवं शिल्प सहकारी",
                "description": (
                    "स्वयं सहायता समूहों को सिलाई मशीन और सामग्री प्रदान करने वाला नमूना अभियान।"
                ),
                "category_label": "आजीविका",
            },
        },
        "impact_examples": [
            {
                "locale": ContentLocale.EN,
                "title": "Starter tailoring toolkit",
                "description": "Supplies fabric, shears, and thread kits for one trainee.",
                "amount_paise": 75000,
            }
        ],
    },
]


def seed_sample_causes(db: Session, actor_user_id: uuid.UUID) -> int:
    """Idempotently seed 6 synthetic sample causes with en/mr/hi translations."""
    created_count = 0
    now = datetime.now(UTC)

    for item in SAMPLE_CAUSES:
        existing = db.scalar(select(Cause).where(Cause.id == item["id"]))
        if existing is not None:
            continue

        en = item["translations"][ContentLocale.EN]
        cause = Cause(
            id=item["id"],
            organization_user_id=actor_user_id,
            title=en["title"],
            description=en["description"],
            category=item["category"],
            status=CauseStatus.ACTIVE,
            min_allocation_paise=item["min_allocation_paise"],
        )
        db.add(cause)
        db.flush()

        db.add(
            CauseStatusHistory(
                cause_id=cause.id,
                previous_status=None,
                new_status=CauseStatus.ACTIVE,
                changed_by=actor_user_id,
                remarks="Seeded synthetic sample cause",
            )
        )

        for locale, tr in item["translations"].items():
            db.add(
                CauseTranslation(
                    cause_id=cause.id,
                    locale=locale,
                    title=tr["title"],
                    description=tr["description"],
                    category_label=tr["category_label"],
                )
            )

        for ex in item["impact_examples"]:
            db.add(
                ImpactExample(
                    cause_id=cause.id,
                    locale=ex["locale"],
                    title=ex["title"],
                    description=ex["description"],
                    amount_paise=ex["amount_paise"],
                    status=ImpactExampleStatus.APPROVED,
                    reviewed_by_user_id=actor_user_id,
                    reviewed_at=now,
                )
            )
        created_count += 1

    db.commit()
    return created_count
