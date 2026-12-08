from fastapi import APIRouter, Depends

from app.api.dependencies import get_student_service, require_verified_student
from app.services.student_service import StudentService

router = APIRouter(prefix="/student", tags=["student"])


@router.get("/dashboard")
def student_dashboard(
    actor: dict = Depends(require_verified_student),
    service: StudentService = Depends(get_student_service),
):
    return service.get_dashboard(actor)


@router.get("/matches")
def student_approved_matches(
    actor: dict = Depends(require_verified_student),
    service: StudentService = Depends(get_student_service),
):
    return service.list_approved_matches(actor)
