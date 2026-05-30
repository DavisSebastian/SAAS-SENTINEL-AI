import csv
import io
import uuid
from datetime import datetime, timezone, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
import app.models  # ensure all models are registered before mapper config
from app.models.vendor import Vendor
from app.models.criticality import VendorCriticality
from app.schemas.vendor import (
    VendorCreate, VendorUpdate, VendorResponse, CriticalityResponse, ImportSummary
)
from app.services.heuristics import apply_heuristic, SOURCE_PRIORITY

router = APIRouter(prefix="/vendors", tags=["vendors"])

STALENESS_DAYS = 90


def _criticality_response(c: VendorCriticality | None) -> CriticalityResponse | None:
    if c is None:
        return None
    stale = (
        c.source == "manual_override"
        and c.updated_at.replace(tzinfo=timezone.utc) < datetime.now(timezone.utc) - timedelta(days=STALENESS_DAYS)
    )
    return CriticalityResponse(
        level=c.level,
        source=c.source,
        confidence=c.confidence,
        stale=stale,
        updated_at=c.updated_at,
    )


def _vendor_response(v: Vendor) -> VendorResponse:
    return VendorResponse(
        id=v.id,
        name=v.name,
        category=v.category,
        website=v.website,
        status_page_url=v.status_page_url,
        created_at=v.created_at,
        updated_at=v.updated_at,
        criticality=_criticality_response(v.criticality),
    )


async def _get_vendor_or_404(db: AsyncSession, vendor_id: uuid.UUID) -> Vendor:
    result = await db.execute(
        select(Vendor).where(Vendor.id == vendor_id).options(selectinload(Vendor.criticality))
    )
    vendor = result.scalar_one_or_none()
    if vendor is None:
        raise HTTPException(status_code=404, detail="Vendor not found")
    return vendor


@router.post("/import", response_model=ImportSummary, status_code=status.HTTP_200_OK)
async def import_vendors(
    file: Annotated[UploadFile, File()],
    db: AsyncSession = Depends(get_db),
):
    content = await file.read()
    reader = csv.DictReader(io.StringIO(content.decode("utf-8")))

    created = updated = skipped = 0
    skipped_rows: list[dict] = []

    result = await db.execute(select(Vendor).options(selectinload(Vendor.criticality)))
    existing = {v.name.lower().strip(): v for v in result.scalars().all()}

    for row in reader:
        raw_name = row.get("name", "").strip()
        if not raw_name:
            skipped += 1
            skipped_rows.append({"row": dict(row), "reason": "missing name"})
            continue

        normalized = raw_name.lower()
        category = row.get("category", "").strip() or None
        website = row.get("website", "").strip() or None
        status_page_url = row.get("status_page_url", "").strip() or None
        csv_criticality = row.get("criticality", "").strip().lower() or None

        valid_levels = {"critical", "high", "medium", "low"}

        if normalized in existing:
            vendor = existing[normalized]
            if category is not None:
                vendor.category = category
            if website is not None:
                vendor.website = website
            if status_page_url is not None:
                vendor.status_page_url = status_page_url
            updated += 1
        else:
            vendor = Vendor(name=raw_name, category=category, website=website, status_page_url=status_page_url)
            db.add(vendor)
            await db.flush()
            await apply_heuristic(db, vendor.id, vendor.category)
            existing[normalized] = vendor
            created += 1

        if csv_criticality and csv_criticality in valid_levels:
            crit_result = await db.execute(
                select(VendorCriticality).where(VendorCriticality.vendor_id == vendor.id)
            )
            crit = crit_result.scalar_one_or_none()
            if crit is None:
                crit = VendorCriticality(vendor_id=vendor.id, level=csv_criticality, source="manual_override", confidence=0.98)
                db.add(crit)
            else:
                crit.level = csv_criticality
                crit.source = "manual_override"
                crit.confidence = 0.98
            await db.flush()

    await db.commit()
    return ImportSummary(created=created, updated=updated, skipped=skipped, skipped_rows=skipped_rows)


@router.post("", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
async def create_vendor(body: VendorCreate, db: AsyncSession = Depends(get_db)):
    vendor = Vendor(**body.model_dump())
    db.add(vendor)
    await db.flush()
    await apply_heuristic(db, vendor.id, vendor.category)
    await db.commit()
    vendor = await _get_vendor_or_404(db, vendor.id)
    return _vendor_response(vendor)


@router.get("", response_model=list[VendorResponse])
async def list_vendors(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Vendor).options(selectinload(Vendor.criticality)))
    return [_vendor_response(v) for v in result.scalars().all()]


@router.get("/{vendor_id}", response_model=VendorResponse)
async def get_vendor(vendor_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    vendor = await _get_vendor_or_404(db, vendor_id)
    return _vendor_response(vendor)


@router.put("/{vendor_id}", response_model=VendorResponse)
async def update_vendor(vendor_id: uuid.UUID, body: VendorUpdate, db: AsyncSession = Depends(get_db)):
    vendor = await _get_vendor_or_404(db, vendor_id)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(vendor, field, value)
    await db.commit()
    vendor = await _get_vendor_or_404(db, vendor_id)
    return _vendor_response(vendor)


@router.delete("/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vendor(vendor_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    vendor = await _get_vendor_or_404(db, vendor_id)
    await db.delete(vendor)
    await db.commit()
