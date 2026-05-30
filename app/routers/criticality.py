import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.vendor import Vendor
from app.models.criticality import VendorCriticality
from app.routers.vendors import _criticality_response, _get_vendor_or_404
from app.schemas.vendor import CriticalitySet, CriticalityResponse
from app.services.heuristics import SOURCE_PRIORITY, apply_heuristic

router = APIRouter(prefix="/vendors", tags=["criticality"])


@router.put("/{vendor_id}/criticality", response_model=CriticalityResponse)
async def set_criticality(
    vendor_id: uuid.UUID,
    body: CriticalitySet,
    db: AsyncSession = Depends(get_db),
):
    vendor = await _get_vendor_or_404(db, vendor_id)

    if vendor.criticality:
        vendor.criticality.level = body.level
        vendor.criticality.source = "manual_override"
        vendor.criticality.confidence = 0.98
    else:
        crit = VendorCriticality(
            vendor_id=vendor.id,
            level=body.level,
            source="manual_override",
            confidence=0.98,
        )
        db.add(crit)
        await db.flush()
        vendor.criticality = crit

    await db.commit()
    await db.refresh(vendor.criticality)
    return _criticality_response(vendor.criticality)


@router.delete("/{vendor_id}/criticality", response_model=CriticalityResponse)
async def remove_criticality_override(
    vendor_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    vendor = await _get_vendor_or_404(db, vendor_id)

    if vendor.criticality is None or vendor.criticality.source != "manual_override":
        raise HTTPException(status_code=404, detail="No manual override to remove")

    await db.delete(vendor.criticality)
    await db.flush()
    vendor.criticality = None

    criticality = await apply_heuristic(db, vendor.id, vendor.category)
    await db.commit()
    await db.refresh(criticality)
    return _criticality_response(criticality)
