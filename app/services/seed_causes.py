"""Database schema bootstrap helper and multilingual sample causes seeder (en, mr, hi)."""

from sqlalchemy import inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.cause import (
    Cause,
    CauseStatus,
    CauseTranslation,
    ContentLocale,
    ImpactExample,
    ImpactExampleStatus,
    UtilizationReport,
    UtilizationReportStatus,
)
from app.models.donation import DonationAllocation, DonationIntent, DonationIntentStatus
from app.models.ledger import LedgerEntry, LedgerEntryType
from app.models.user import User


def ensure_dev_sqlite_schema(engine: Engine) -> None:
    """Safely upgrade an existing SQLite dev DB with newly added columns/tables."""
    if engine.dialect.name != "sqlite":
        return

    with engine.begin() as conn:
        inspector = inspect(conn)
        tables = set(inspector.get_table_names())
        if "causes" in tables:
            cause_cols = {c["name"] for c in inspector.get_columns("causes")}
            if "image_url" not in cause_cols:
                conn.execute(text("ALTER TABLE causes ADD COLUMN image_url VARCHAR(1024)"))
            if "goal_paise" not in cause_cols:
                conn.execute(
                    text(
                        "ALTER TABLE causes ADD COLUMN goal_paise BIGINT NOT NULL DEFAULT 50000000"
                    )
                )
        if "kyc_submissions" in tables:
            kyc_cols = {c["name"] for c in inspector.get_columns("kyc_submissions")}
            if "submitted_data" not in kyc_cols:
                conn.execute(
                    text(
                        "ALTER TABLE kyc_submissions ADD COLUMN "
                        "submitted_data JSON NOT NULL DEFAULT '{}'"
                    )
                )


SAMPLE_CAUSES = [
    {
        "title": "Monastic Healthcare & Medicine Support",
        "description": (
            "Primary medical clinics, cataract surgeries, and essential medicines "
            "for elderly monks and rural elders."
        ),
        "category": "HEALTHCARE",
        "min_allocation_paise": 10000,
        "goal_paise": 50000000,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/44/Global_Vipassana_Pagoda.jpg/800px-Global_Vipassana_Pagoda.jpg",
        "seed_collected_paise": 28500000,
        "report_title": "Mobile Clinic & Essential Medicines Q4",
        "report_spent_paise": 18500000,
        "report_ref": "evidence-vault/2026-q4-med-invoices.pdf",
        "translations": {
            ContentLocale.MR: (
                "भिक्खू आरोग्य व औषध सहाय्य",
                (
                    "ज्येष्ठ भिक्खू आणि ग्रामीण वृद्धांसाठी प्राथमिक वैद्यकीय शिबिरे, "
                    "मोतीबिंदू शस्त्रक्रिया व जीवनावश्यक औषधे."
                ),
                "आरोग्य सेवा",
            ),
            ContentLocale.HI: (
                "भिक्षु स्वास्थ्य एवं औषधि सहायता",
                (
                    "वरिष्ठ भिक्षुओं और ग्रामीण बुजुर्गों के लिए प्राथमिक चिकित्सा शिविर, "
                    "मोतियाबिंद सर्जरी और आवश्यक दवाएं।"
                ),
                "स्वास्थ्य सेवा",
            ),
        },
        "impact": (
            "1 Monthly Medicine Kit",
            "Provides diabetes and blood-pressure care for 1 elder.",
            50000,
        ),
    },
    {
        "title": "Community Education & Nalanda Scholarship",
        "description": (
            "Textbooks, digital study kits, and residential school scholarships "
            "for first-generation rural students."
        ),
        "category": "EDUCATION",
        "min_allocation_paise": 5000,
        "goal_paise": 60000000,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3e/Nalanda_University_Ruins.jpg/800px-Nalanda_University_Ruins.jpg",
        "seed_collected_paise": 37400000,
        "report_title": "Winter Term Tuition & Book Kits",
        "report_spent_paise": 24100000,
        "report_ref": "evidence-vault/2026-nalanda-kits.pdf",
        "translations": {
            ContentLocale.MR: (
                "समुदाय शिक्षण व नालंदा शिष्यवृत्ती",
                (
                    "पहिल्या पिढीतील ग्रामीण विद्यार्थ्यांसाठी पाठ्यपुस्तके, "
                    "डिजिटल अभ्यास संच आणि निवासी शाळा शिष्यवृत्ती."
                ),
                "शिक्षण सहाय्य",
            ),
            ContentLocale.HI: (
                "समुदाय शिक्षा एवं नालंदा छात्रवृत्ति",
                (
                    "पहली पीढ़ी के ग्रामीण छात्रों के लिए पाठ्यपुस्तकें, "
                    "डिजिटल अध्ययन किट और आवासीय विद्यालय छात्रवृत्ति।"
                ),
                "शिक्षा सहायता",
            ),
        },
        "impact": (
            "1 Student Annual Kit",
            "Covers full-year notebooks, bag, and exam fees.",
            120000,
        ),
    },
    {
        "title": "Daily Annadaan & Vihara Nutrition Kitchen",
        "description": (
            "Nutritious warm meals served daily to senior citizens, travelling "
            "pilgrims, and community learners."
        ),
        "category": "FOOD_SEVA",
        "min_allocation_paise": 3000,
        "goal_paise": 40000000,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9f/Deekshabhoomi_Nagpur_Stupa.jpg/800px-Deekshabhoomi_Nagpur_Stupa.jpg",
        "seed_collected_paise": 21500000,
        "report_title": "Monthly Annadaan Grain & Kitchen Supply",
        "report_spent_paise": 12200000,
        "report_ref": "evidence-vault/2026-annadaan-ledger.pdf",
        "translations": {
            ContentLocale.MR: (
                "दैनिक अन्नदान व विहार पोषण स्वयंपाकघर",
                "ज्येष्ठ नागरिक, यात्रेकरू आणि विद्यार्थ्यांना दररोज सकस व गरम भोजन सेवा.",
                "अन्नदान सेवा",
            ),
            ContentLocale.HI: (
                "दैनिक अन्नदान एवं विहार पोषण रसोई",
                "वरिष्ठ नागरिकों, तीर्थयात्रियों और छात्रों को प्रतिदिन पौष्टिक गर्म भोजन सेवा।",
                "अन्नदान सेवा",
            ),
        },
        "impact": (
            "25 Warm Meals",
            "Serves fresh rice, dal, vegetables, and fruit at the vihara.",
            75000,
        ),
    },
    {
        "title": "Elder Vihara Shelter & Winter Care",
        "description": (
            "Solar water heating, bedding, and assisted living support for "
            "abandoned senior residents."
        ),
        "category": "ELDER_CARE",
        "min_allocation_paise": 10000,
        "goal_paise": 35000000,
        "image_url": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/be/Mahabodhi_Temple%2C_Bodh_Gaya.jpg/800px-Mahabodhi_Temple%2C_Bodh_Gaya.jpg",
        "seed_collected_paise": 14800000,
        "report_title": "Winter Blanket & Solar Heater Installation",
        "report_spent_paise": 8600000,
        "report_ref": "evidence-vault/2026-elder-winter-care.pdf",
        "translations": {
            ContentLocale.MR: (
                "ज्येष्ठ विहार निवारा व हिवाळी काळजी",
                "निराधार ज्येष्ठ नागरिकांसाठी सौर जलतापक, उबदार अंथरूण आणि दैनंदिन निवारा सहाय्य.",
                "ज्येष्ठ सेवा",
            ),
            ContentLocale.HI: (
                "वरिष्ठ विहार आश्रय एवं शीतकालीन देखभाल",
                "बेसहारा वरिष्ठ नागरिकों के लिए सोलर वाटर हीटर, बिस्तर और आवासीय देखभाल सहायता।",
                "वरिष्ठ सेवा",
            ),
        },
        "impact": (
            "1 Winter Care Pack",
            "Blanket, thermal wear, and insulated mat for one elder.",
            90000,
        ),
    },
]


def seed_sample_causes(db: Session, owner_user: User) -> int:
    """Idempotently seed localized sample causes with images, goals, and corpus."""
    created_count = 0
    existing_causes = {c.title: c for c in db.scalars(select(Cause)).all()}

    for spec in SAMPLE_CAUSES:
        title = str(spec["title"])
        cause = existing_causes.get(title)
        if cause is None:
            cause = Cause(
                organization_user_id=owner_user.id,
                title=title,
                description=str(spec["description"]),
                category=str(spec["category"]),
                image_url=str(spec["image_url"]),
                goal_paise=int(spec["goal_paise"]),
                status=CauseStatus.ACTIVE,
                min_allocation_paise=int(spec["min_allocation_paise"]),
            )
            db.add(cause)
            db.flush()
            created_count += 1
        else:
            # Backfill image_url & goal_paise for previously seeded DB rows if unset.
            if not cause.image_url:
                cause.image_url = str(spec["image_url"])
            if not cause.goal_paise or cause.goal_paise == 50000000:
                cause.goal_paise = int(spec["goal_paise"])

        # Seed translations idempotently
        existing_locales = set(
            db.scalars(
                select(CauseTranslation.locale).where(CauseTranslation.cause_id == cause.id)
            ).all()
        )
        if ContentLocale.EN not in existing_locales:
            db.add(
                CauseTranslation(
                    cause_id=cause.id,
                    locale=ContentLocale.EN,
                    title=cause.title,
                    description=cause.description,
                    category_label=cause.category,
                )
            )
        translations_map = spec["translations"]
        if isinstance(translations_map, dict):
            for loc, (tr_title, tr_desc, tr_cat) in translations_map.items():
                if loc not in existing_locales:
                    db.add(
                        CauseTranslation(
                            cause_id=cause.id,
                            locale=loc,
                            title=tr_title,
                            description=tr_desc,
                            category_label=tr_cat,
                        )
                    )

        # Seed initial audited corpus grant only if cause has zero allocations yet.
        existing_alloc = db.scalar(
            select(DonationAllocation.id).where(DonationAllocation.cause_id == cause.id).limit(1)
        )
        if existing_alloc is None:
            seed_amount = int(spec["seed_collected_paise"])
            grant_intent = DonationIntent(
                user_id=owner_user.id,
                idempotency_key=f"admin-seed-{cause.id.hex}",
                amount_paise=seed_amount,
                currency="INR",
                status=DonationIntentStatus.PAID,
            )
            db.add(grant_intent)
            db.flush()
            db.add(
                DonationAllocation(
                    donation_intent_id=grant_intent.id,
                    cause_id=cause.id,
                    amount_paise=seed_amount,
                )
            )
            db.add(
                LedgerEntry(
                    donation_intent_id=grant_intent.id,
                    entry_type=LedgerEntryType.ADJUSTMENT,
                    amount_paise=seed_amount,
                    reference=f"adj-seed-{cause.id.hex[:12]}",
                    adjustment_reason=f"Initial verified Sangha corpus for {title}",
                )
            )

        # Seed utilization report if none exists for cause
        existing_rep = db.scalar(
            select(UtilizationReport.id).where(UtilizationReport.cause_id == cause.id).limit(1)
        )
        if existing_rep is None and spec["report_title"]:
            now = utc_now()
            db.add(
                UtilizationReport(
                    cause_id=cause.id,
                    report_title=str(spec["report_title"]),
                    description=f"Verified expenditure for {title}.",
                    amount_spent_paise=int(spec["report_spent_paise"]),
                    evidence_reference=str(spec["report_ref"]),
                    submitted_at=now,
                    verified_at=now,
                    status=UtilizationReportStatus.VERIFIED,
                )
            )

        # Seed impact example if none exists
        existing_imp = db.scalar(
            select(ImpactExample.id).where(ImpactExample.cause_id == cause.id).limit(1)
        )
        if existing_imp is None:
            imp_title, imp_desc, imp_amount = spec["impact"]  # type: ignore[misc]
            db.add(
                ImpactExample(
                    cause_id=cause.id,
                    locale=ContentLocale.EN,
                    title=str(imp_title),
                    description=str(imp_desc),
                    amount_paise=int(imp_amount),
                    status=ImpactExampleStatus.APPROVED,
                    reviewed_by_user_id=owner_user.id,
                    reviewed_at=utc_now(),
                )
            )

    db.flush()
    return created_count
