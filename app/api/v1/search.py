from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import base64
import io
from PIL import Image
import uuid
from pathlib import Path

from app.api.deps import get_current_business, get_db, get_optional_business
from app.models.business import Business
from app.schemas.search import SearchRequest, SearchResponse, ImageSearchRequest
from app.schemas.image import ProductImageResponse
from app.services.search_service import SearchService
from app.services.embedding_service import EmbeddingService
from app.config import settings

router = APIRouter(prefix="/search", tags=["Search"])


@router.post("/products", response_model=SearchResponse)
async def search_products(
    request: SearchRequest,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    search_service: SearchService = Depends(),
):
    # Override business_id from authenticated business
    request.business_id = business.id
    return await search_service.search_products(db, request)


@router.post("/image", response_model=SearchResponse)
async def search_by_image(
    image: UploadFile = File(...),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    threshold: float = Form(0.7),
    limit: int = Form(10),
    search_service: SearchService = Depends(),
    embedding_service: EmbeddingService = Depends(),
):
    # Validate file
    ext = Path(image.filename).suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed: {', '.join(settings.allowed_extensions)}",
        )

    content = await image.read()
    if len(content) > settings.max_file_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.max_file_size} bytes",
        )

    # Save temp file
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = settings.upload_dir / "temp" / filename
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "wb") as f:
        f.write(content)

    try:
        # Verify image
        with Image.open(file_path) as img:
            img.verify()

        # Generate embedding
        embedding = await embedding_service.generate_embedding(file_path)

        # Search
        results = await search_service.search_by_image(
            db, embedding, business.id, threshold, limit
        )

        return SearchResponse(
            items=results,
            total=len(results),
            page=1,
            page_size=limit,
            total_pages=1,
            query_time_ms=0,
        )
    finally:
        # Clean up temp file
        file_path.unlink(missing_ok=True)


@router.post("/image/base64", response_model=SearchResponse)
async def search_by_image_base64(
    request: ImageSearchRequest,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    search_service: SearchService = Depends(),
    embedding_service: EmbeddingService = Depends(),
):
    # Decode base64 image
    try:
        image_data = base64.b64decode(request.image_path)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid base64 image data",
        )

    # Save temp file
    filename = f"{uuid.uuid4().hex}.jpg"
    file_path = settings.upload_dir / "temp" / filename
    file_path.parent.mkdir(parents=True, exist_ok=True)

    with open(file_path, "wb") as f:
        f.write(image_data)

    try:
        # Verify image
        with Image.open(file_path) as img:
            img.verify()

        # Generate embedding
        embedding = await embedding_service.generate_embedding(file_path)

        # Search
        results = await search_service.search_by_image(
            db, embedding, business.id, request.threshold, request.limit
        )

        return SearchResponse(
            items=results,
            total=len(results),
            page=1,
            page_size=request.limit,
            total_pages=1,
            query_time_ms=0,
        )
    finally:
        file_path.unlink(missing_ok=True)