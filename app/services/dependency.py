import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dependency import VendorDependency


async def would_create_cycle(db: AsyncSession, from_id: uuid.UUID, to_id: uuid.UUID) -> bool:
    """Return True if adding from_id → to_id would create a cycle.

    Traverses the existing graph from to_id using DFS to check if from_id is reachable.
    """
    visited: set[uuid.UUID] = set()
    stack = [to_id]

    while stack:
        current = stack.pop()
        if current == from_id:
            return True
        if current in visited:
            continue
        visited.add(current)

        result = await db.execute(
            select(VendorDependency.depends_on_id).where(VendorDependency.vendor_id == current)
        )
        for row in result.scalars().all():
            if row not in visited:
                stack.append(row)

    return False
