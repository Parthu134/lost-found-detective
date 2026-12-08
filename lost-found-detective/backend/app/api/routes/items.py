from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from app.api.dependencies import (
    get_current_actor,
    get_item_service,
    require_authenticated_actor,
)
from app.schemas.item_schema import CreateItemResponse, ItemResponse
from app.services.item_service import ItemService

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=list[ItemResponse])
def list_items(
    item_type: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    scope: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    actor: dict = Depends(get_current_actor),
    service: ItemService = Depends(get_item_service),
):
    only_mine = scope == "mine" and actor["role"] == "student"
    return service.list_public_items(
        item_type=item_type,
        status=status,
        category=category,
        q=q,
        limit=limit,
        actor=actor,
        only_mine=only_mine,
    )


@router.get("/my", response_model=list[ItemResponse])
def list_my_items(
    item_type: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    actor: dict = Depends(require_authenticated_actor),
    service: ItemService = Depends(get_item_service),
):
    return service.list_public_items(
        item_type=item_type,
        status=status,
        category=category,
        q=q,
        limit=100,
        actor=actor,
        only_mine=True,
    )


@router.get("/{item_id}", response_model=ItemResponse)
def get_item(
    item_id: str,
    actor: dict = Depends(get_current_actor),
    service: ItemService = Depends(get_item_service),
):
    return service.get_public_item(item_id, actor=actor)


@router.post("", response_model=CreateItemResponse, response_model_exclude_none=True)
async def create_item(
    item_type: str = Form(...),
    title: str = Form(...),
    category: str = Form(...),
    description: str = Form(...),
    location: str = Form(...),
    reported_at: str = Form(...),
    private_clue: str = Form(""),
    reporter_name: str = Form(""),
    reporter_email: str = Form(""),
    reporter_phone: str = Form(""),
    preferred_channel: str = Form("email"),
    contact_consent: bool = Form(True),
    image: UploadFile = File(...),
    actor: dict = Depends(get_current_actor),
    service: ItemService = Depends(get_item_service),
):
    raw = await image.read()
    return service.create_item(
        item_type=item_type,
        title=title,
        category=category,
        description=description,
        location=location,
        reported_at=reported_at,
        private_clue=private_clue,
        image_bytes=raw,
        image_filename=image.filename or "item.jpg",
        image_content_type=image.content_type or "image/jpeg",
        actor=actor,
        reporter_name=reporter_name,
        reporter_email=reporter_email,
        reporter_phone=reporter_phone,
        preferred_channel=preferred_channel,
        contact_consent=contact_consent,
    )
