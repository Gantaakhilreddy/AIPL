import uuid
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.pdf_service import PDFService
from app.api.v1.deps import get_current_user

router = APIRouter(prefix="/export", tags=["PDF Export"])


def get_pdf_service(
    db: Annotated[AsyncSession, Depends(get_db)],
) -> PDFService:
    return PDFService(db)


@router.get("/roadmap/{roadmap_id}/pdf")
async def export_roadmap_pdf(
    roadmap_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[PDFService, Depends(get_pdf_service)] = None,
):
    pdf_bytes = await service.export_roadmap(current_user.id, roadmap_id)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=roadmap_{roadmap_id}.pdf",
        },
    )


@router.get("/progress/{roadmap_id}/pdf")
async def export_progress_pdf(
    roadmap_id: uuid.UUID,
    current_user=Depends(get_current_user),
    service: Annotated[PDFService, Depends(get_pdf_service)] = None,
):
    pdf_bytes = await service.export_progress_report(
        current_user.id, roadmap_id,
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=progress_{roadmap_id}.pdf",
        },
    )
