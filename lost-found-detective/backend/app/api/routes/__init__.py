from .admin import router as admin_router
from .auth import router as auth_router
from .health import router as health_router
from .investigator import router as investigator_router
from .items import router as items_router
from .matches import router as matches_router
from .recovery import router as recovery_router
from .student import router as student_router
from .verification import router as verification_router

__all__ = [
    "admin_router",
    "auth_router",
    "health_router",
    "investigator_router",
    "items_router",
    "matches_router",
    "recovery_router",
    "student_router",
    "verification_router",
]
