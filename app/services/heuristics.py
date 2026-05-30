import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.criticality import VendorCriticality

SOURCE_PRIORITY = {
    "heuristic": 1,
    "observed_usage": 2,
    "manual_override": 3,
}

CATEGORY_CRITICALITY_DEFAULTS: dict[str, tuple[str, float]] = {
    "authentication": ("critical", 0.70),
    "auth": ("critical", 0.70),
    "payments": ("critical", 0.70),
    "payment": ("critical", 0.70),
    "cloud": ("critical", 0.70),
    "infrastructure": ("critical", 0.70),
    "monitoring": ("high", 0.65),
    "observability": ("high", 0.65),
    "crm": ("high", 0.60),
    "communication": ("high", 0.60),
    "support": ("medium", 0.55),
    "analytics": ("medium", 0.55),
    "productivity": ("medium", 0.55),
    "design": ("low", 0.60),
    "documentation": ("low", 0.55),
}

DEFAULT_CRITICALITY = ("medium", 0.50)


async def apply_heuristic(db: AsyncSession, vendor_id: uuid.UUID, category: str | None) -> VendorCriticality:
    result = await db.execute(
        select(VendorCriticality).where(VendorCriticality.vendor_id == vendor_id)
    )
    existing = result.scalar_one_or_none()

    if existing and SOURCE_PRIORITY.get(existing.source, 0) > SOURCE_PRIORITY["heuristic"]:
        return existing

    category_key = (category or "").lower().strip()
    level, confidence = CATEGORY_CRITICALITY_DEFAULTS.get(category_key, DEFAULT_CRITICALITY)

    if existing:
        existing.level = level
        existing.source = "heuristic"
        existing.confidence = confidence
        await db.flush()
        return existing

    criticality = VendorCriticality(
        vendor_id=vendor_id,
        level=level,
        source="heuristic",
        confidence=confidence,
    )
    db.add(criticality)
    await db.flush()
    return criticality
