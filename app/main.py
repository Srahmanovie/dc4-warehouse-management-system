from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import init_db
from app.api.v1 import (
    businesses,
    categories,
    sources,
    product_types,
    products,
    images,
    warehouses,
    inventory,
    search,
    import_export,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    pass


app = FastAPI(
    title="BOLOD WMS API",
    description="Warehouse/Product Database Management System for 6 Ecommerce Businesses",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploaded images
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")

# Include routers
app.include_router(businesses.router)
app.include_router(categories.router)
app.include_router(sources.router)
app.include_router(product_types.router)
app.include_router(products.router)
app.include_router(images.router)
app.include_router(warehouses.router)
app.include_router(inventory.router)
app.include_router(search.router)
app.include_router(import_export.router)


@app.get("/")
async def root():
    return {
        "name": "BOLOD WMS API",
        "version": "0.1.0",
        "description": "Warehouse/Product Database Management System",
        "docs": "/docs",
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}