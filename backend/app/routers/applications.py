import csv
import io

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from tortoise.exceptions import DoesNotExist

from app.models.schemas import ApplicationCreate, ApplicationUpdate, ApplicationResponse
from app.models.database import Application

router = APIRouter()


@router.get("/", response_model=list[ApplicationResponse])
async def list_applications(user_id: str = "default"):
    return await Application.filter(user_id=user_id).order_by("-updated_at")


@router.get("/stats")
async def application_stats(user_id: str = "default"):
    apps = await Application.filter(user_id=user_id)
    by_status: dict[str, int] = {}
    for a in apps:
        by_status[a.status] = by_status.get(a.status, 0) + 1
    scored = [a.ats_score for a in apps if a.ats_score > 0]
    return {
        "total": len(apps),
        "by_status": by_status,
        "avg_ats_score": round(sum(scored) / len(scored), 1) if scored else 0,
        "interviews": by_status.get("interview", 0) + by_status.get("offer", 0),
        "offers": by_status.get("offer", 0),
    }


@router.get("/export.csv")
async def export_applications_csv(user_id: str = "default"):
    apps = await Application.filter(user_id=user_id).order_by("-updated_at")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["job_title", "company", "location", "status", "ats_score", "job_url", "notes", "created_at", "updated_at"])
    for a in apps:
        writer.writerow([
            a.job_title, a.company, a.location, a.status, a.ats_score,
            a.job_url, a.notes or "",
            a.created_at.strftime("%Y-%m-%d"), a.updated_at.strftime("%Y-%m-%d"),
        ])
    return StreamingResponse(
        io.BytesIO(buf.getvalue().encode("utf-8-sig")),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="applications.csv"'},
    )


@router.post("/", response_model=ApplicationResponse)
async def create_application(data: ApplicationCreate):
    return await Application.create(**data.model_dump())


@router.patch("/{app_id}", response_model=ApplicationResponse)
async def update_application(app_id: int, data: ApplicationUpdate):
    try:
        app = await Application.get(id=app_id)
    except DoesNotExist:
        raise HTTPException(status_code=404, detail="Application not found")
    update_data = data.model_dump(exclude_unset=True)
    await app.update_from_dict(update_data).save()
    return app


@router.delete("/{app_id}", status_code=204)
async def delete_application(app_id: int):
    deleted = await Application.filter(id=app_id).delete()
    if not deleted:
        raise HTTPException(status_code=404, detail="Application not found")
