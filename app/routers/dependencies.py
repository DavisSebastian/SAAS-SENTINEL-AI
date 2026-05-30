import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.dependency import VendorDependency
from app.models.vendor import Vendor
from app.routers.vendors import _get_vendor_or_404, _vendor_response
from app.schemas.vendor import DependencyAdd, VendorResponse
from app.services.dependency import would_create_cycle

router = APIRouter(prefix="/vendors", tags=["dependencies"])


@router.post("/{vendor_id}/dependencies", response_model=VendorResponse, status_code=status.HTTP_201_CREATED)
async def add_dependency(
    vendor_id: uuid.UUID,
    body: DependencyAdd,
    db: AsyncSession = Depends(get_db),
):
    if vendor_id == body.depends_on_id:
        raise HTTPException(status_code=422, detail="A vendor cannot depend on itself")

    vendor = await _get_vendor_or_404(db, vendor_id)

    dep_result = await db.execute(
        select(Vendor).where(Vendor.id == body.depends_on_id).options(selectinload(Vendor.criticality))
    )
    dep_vendor = dep_result.scalar_one_or_none()
    if dep_vendor is None:
        raise HTTPException(status_code=404, detail="Dependency target vendor not found")

    existing = await db.execute(
        select(VendorDependency).where(
            VendorDependency.vendor_id == vendor_id,
            VendorDependency.depends_on_id == body.depends_on_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Dependency already exists")

    if await would_create_cycle(db, vendor_id, body.depends_on_id):
        raise HTTPException(status_code=422, detail="Adding this dependency would create a cycle")

    dep = VendorDependency(vendor_id=vendor_id, depends_on_id=body.depends_on_id)
    db.add(dep)
    await db.commit()
    return _vendor_response(dep_vendor)


@router.delete("/{vendor_id}/dependencies/{dep_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_dependency(
    vendor_id: uuid.UUID,
    dep_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(VendorDependency).where(
            VendorDependency.vendor_id == vendor_id,
            VendorDependency.depends_on_id == dep_id,
        )
    )
    dep = result.scalar_one_or_none()
    if dep is None:
        raise HTTPException(status_code=404, detail="Dependency not found")
    await db.delete(dep)
    await db.commit()


@router.get("/{vendor_id}/dependencies", response_model=list[VendorResponse])
async def list_dependencies(
    vendor_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    await _get_vendor_or_404(db, vendor_id)

    result = await db.execute(
        select(Vendor)
        .join(VendorDependency, VendorDependency.depends_on_id == Vendor.id)
        .where(VendorDependency.vendor_id == vendor_id)
        .options(selectinload(Vendor.criticality))
    )
    return [_vendor_response(v) for v in result.scalars().all()]
