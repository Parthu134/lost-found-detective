from functools import lru_cache
from typing import Optional

from fastapi import Cookie, Depends, Header

from app.ai.clue_verifier import ClueVerifier
from app.ai.image_analyzer import ImageAnalyzer
from app.ai.match_scorer import MatchScorer
from app.ai.similarity_engine import SimilarityEngine
from app.ai.text_analyzer import TextAnalyzer
from app.core.auth import (
    resolve_actor_from_header,
    verify_admin_actor,
    verify_investigator_actor,
    verify_student_actor,
)
from app.core.config import Settings, get_settings
from app.core.supabase import SupabaseClient
from app.repositories.item_repository import ItemRepository
from app.repositories.local_aux_store import LocalAuxStore
from app.repositories.profile_repository import ProfileRepository
from app.repositories.storage_repository import StorageRepository
from app.repositories.workflow_repository import WorkflowRepository
from app.services.auth_service import AuthService
from app.services.communication_service import CommunicationService
from app.services.health_service import HealthService
from app.services.investigation_automation_service import InvestigationAutomationService
from app.services.investigator_service import InvestigatorService
from app.services.item_service import ItemService
from app.services.matching_service import MatchingService
from app.services.recovery_service import RecoveryService
from app.services.student_service import StudentService
from app.services.verification_service import VerificationService


@lru_cache(maxsize=1)
def _cached_image_analyzer() -> ImageAnalyzer:
    return ImageAnalyzer()


@lru_cache(maxsize=1)
def _cached_text_analyzer(enable_st: bool) -> TextAnalyzer:
    return TextAnalyzer(enable_sentence_transformers=enable_st)


@lru_cache(maxsize=1)
def _cached_similarity_engine() -> SimilarityEngine:
    return SimilarityEngine()


@lru_cache(maxsize=1)
def _cached_clue_verifier() -> ClueVerifier:
    return ClueVerifier()


@lru_cache(maxsize=1)
def _cached_aux_store() -> LocalAuxStore:
    return LocalAuxStore()


def get_supabase_client(settings: Settings = Depends(get_settings)) -> SupabaseClient:
    return SupabaseClient(settings)


def get_item_repository(
    client: SupabaseClient = Depends(get_supabase_client),
) -> ItemRepository:
    return ItemRepository(client, aux_store=_cached_aux_store())


def get_profile_repository(
    client: SupabaseClient = Depends(get_supabase_client),
) -> ProfileRepository:
    return ProfileRepository(client, aux_store=_cached_aux_store())


def get_workflow_repository(
    client: SupabaseClient = Depends(get_supabase_client),
) -> WorkflowRepository:
    return WorkflowRepository(client, aux_store=_cached_aux_store())


def get_storage_repository(
    client: SupabaseClient = Depends(get_supabase_client),
) -> StorageRepository:
    return StorageRepository(client)


def get_auth_service(
    settings: Settings = Depends(get_settings),
    client: SupabaseClient = Depends(get_supabase_client),
    profile_repo: ProfileRepository = Depends(get_profile_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> AuthService:
    return AuthService(
        settings=settings,
        client=client,
        profile_repo=profile_repo,
        workflow_repo=workflow_repo,
    )


ADMIN_SESSION_COOKIE = "findly_admin_session"


def get_current_actor(
    authorization: Optional[str] = Header(default=None),
    findly_admin_session: Optional[str] = Cookie(default=None),
    settings: Settings = Depends(get_settings),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    actor = resolve_actor_from_header(
        authorization,
        settings,
        cookie_token=findly_admin_session,
        strict=False,
    )
    if actor.get("authenticated") and actor.get("auth_provider") == "supabase":
        return auth_service.sync_actor_profile(actor)
    return actor


def require_authenticated_actor(
    authorization: Optional[str] = Header(default=None),
    findly_admin_session: Optional[str] = Cookie(default=None),
    settings: Settings = Depends(get_settings),
    auth_service: AuthService = Depends(get_auth_service),
) -> dict:
    actor = resolve_actor_from_header(
        authorization,
        settings,
        cookie_token=findly_admin_session,
        strict=True,
    )
    if actor.get("auth_provider") == "supabase":
        return auth_service.sync_actor_profile(actor)
    return actor


def get_current_role(actor: dict = Depends(get_current_actor)) -> str:
    return actor["role"]


def require_investigator(
    actor: dict = Depends(require_authenticated_actor),
) -> dict:
    return verify_investigator_actor(actor)


def require_admin(
    actor: dict = Depends(require_authenticated_actor),
) -> dict:
    return verify_admin_actor(actor)


def require_verified_student(
    actor: dict = Depends(require_authenticated_actor),
) -> dict:
    return verify_student_actor(actor)


def get_health_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
) -> HealthService:
    return HealthService(settings=settings, item_repo=item_repo)


def get_investigation_automation_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> InvestigationAutomationService:
    scorer = MatchScorer(
        similarity_engine=_cached_similarity_engine(),
        text_analyzer=_cached_text_analyzer(settings.enable_sentence_transformers),
    )
    comm = CommunicationService(
        settings=settings,
        item_repo=item_repo,
        workflow_repo=workflow_repo,
    )
    return InvestigationAutomationService(
        item_repo=item_repo,
        workflow_repo=workflow_repo,
        match_scorer=scorer,
        communication_service=comm,
    )


def get_item_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
    storage_repo: StorageRepository = Depends(get_storage_repository),
    profile_repo: ProfileRepository = Depends(get_profile_repository),
    automation_service: InvestigationAutomationService = Depends(
        get_investigation_automation_service
    ),
) -> ItemService:
    return ItemService(
        item_repo=item_repo,
        storage_repo=storage_repo,
        image_analyzer=_cached_image_analyzer(),
        settings=settings,
        profile_repo=profile_repo,
        automation_service=automation_service,
    )


def get_matching_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> MatchingService:
    scorer = MatchScorer(
        similarity_engine=_cached_similarity_engine(),
        text_analyzer=_cached_text_analyzer(settings.enable_sentence_transformers),
    )
    return MatchingService(
        item_repo=item_repo,
        match_scorer=scorer,
        clue_verifier=_cached_clue_verifier(),
        workflow_repo=workflow_repo,
    )


def get_student_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> StudentService:
    scorer = MatchScorer(
        similarity_engine=_cached_similarity_engine(),
        text_analyzer=_cached_text_analyzer(settings.enable_sentence_transformers),
    )
    return StudentService(
        item_repo=item_repo,
        workflow_repo=workflow_repo,
        match_scorer=scorer,
        clue_verifier=_cached_clue_verifier(),
    )


def get_verification_service(
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> VerificationService:
    return VerificationService(
        item_repo=item_repo,
        clue_verifier=_cached_clue_verifier(),
        workflow_repo=workflow_repo,
    )


def get_recovery_service(
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
    storage_repo: StorageRepository = Depends(get_storage_repository),
) -> RecoveryService:
    return RecoveryService(
        item_repo=item_repo,
        workflow_repo=workflow_repo,
        storage_repo=storage_repo,
    )


def get_investigator_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> InvestigatorService:
    scorer = MatchScorer(
        similarity_engine=_cached_similarity_engine(),
        text_analyzer=_cached_text_analyzer(settings.enable_sentence_transformers),
    )
    return InvestigatorService(
        item_repo=item_repo,
        workflow_repo=workflow_repo,
        match_scorer=scorer,
    )


def get_communication_service(
    settings: Settings = Depends(get_settings),
    item_repo: ItemRepository = Depends(get_item_repository),
    workflow_repo: WorkflowRepository = Depends(get_workflow_repository),
) -> CommunicationService:
    return CommunicationService(
        settings=settings,
        item_repo=item_repo,
        workflow_repo=workflow_repo,
    )
