# BOLOD WMS - Warehouse & Product Database Management System

A comprehensive product database management system for 6 ecommerce/retail businesses with visual similarity search, inventory management, and CSV/Excel import/export capabilities.

## Features

- **Multi-Business Support**: Manage 6 separate businesses with isolated data
- **Product Catalog**: Products with SKUs, variations (size, color, etc.), categories, sources, types
- **Visual Search**: Upload product images to find visually similar products using CLIP embeddings
- **Full-Text Search**: Search by SKU, name, description, barcode with PostgreSQL full-text search
- **Inventory Management**: Multi-warehouse inventory with location tracking, reservations, low-stock alerts
- **Import/Export**: CSV/Excel import with validation, column mapping, and template generation
- **Modern UI**: Streamlit-based frontend with dashboard, product browser, and management pages

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL + pgvector
- **Frontend**: Streamlit
- **Image Search**: CLIP embeddings via sentence-transformers
- **Deployment**: Docker Compose

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Git

### 1. Clone and Configure

```bash
cd dc4-warehouse-management-system
cp .env.example .env
# Edit .env with your settings
```

### 2. Start Services

```bash
docker-compose up -d
```

This starts:
- PostgreSQL with pgvector on port 5432
- FastAPI backend on port 8000
- Streamlit frontend on port 8501

### 3. Initialize Database

```bash
docker-compose exec api python scripts/init_db.py
docker-compose exec api python scripts/seed_data.py
```

### 4. Access the Application

- **Frontend**: http://localhost:8501
- **API Docs**: http://localhost:8000/docs
- **API Health**: http://localhost:8000/health

## Project Structure

```
dc4-warehouse-management-system/
├── app/                    # FastAPI backend
│   ├── api/v1/            # API endpoints
│   ├── models/            # SQLAlchemy models
│   ├── schemas/           # Pydantic schemas
│   ├── services/          # Business logic
│   ├── utils/             # Utilities
│   ├── config.py          # Configuration
│   ├── database.py        # Database setup
│   └── main.py            # FastAPI app
├── frontend/              # Streamlit frontend
│   ├── streamlit_app.py   # Main app
│   └── pages/             # Page components
├── alembic/               # Database migrations
├── scripts/               # Utility scripts
├── tests/                 # Tests
├── docker-compose.yml     # Docker services
├── Dockerfile             # Backend image
├── Dockerfile.frontend    # Frontend image
├── pyproject.toml         # Python dependencies
└── .env.example           # Environment template
```

## API Endpoints

### Businesses
- `POST /businesses` - Create business
- `GET /businesses` - List businesses
- `GET /businesses/{id}` - Get business
- `PATCH /businesses/{id}` - Update business
- `DELETE /businesses/{id}` - Delete business

### Categories
- `POST /categories` - Create category
- `GET /categories` - List categories
- `GET /categories/tree` - Get category tree
- `PATCH /categories/{id}` - Update category
- `DELETE /categories/{id}` - Delete category

### Products
- `POST /products` - Create product
- `GET /products` - Search/list products
- `GET /products/{id}` - Get product with details
- `PATCH /products/{id}` - Update product
- `DELETE /products/{id}` - Delete product

### Product Variations
- `POST /products/{product_id}/variations` - Create variation
- `GET /products/{product_id}/variations` - List variations
- `PATCH /products/variations/{id}` - Update variation
- `DELETE /products/variations/{id}` - Delete variation

### Images
- `POST /images/upload` - Upload product image (generates embedding)
- `GET /images/product/{product_id}` - List product images
- `PATCH /images/{id}` - Update image (primary, sort order)
- `DELETE /images/{id}` - Delete image

### Search
- `POST /search/products` - Full-text product search
- `POST /search/image` - Visual similarity search (upload image)
- `POST /search/image/base64` - Visual similarity search (base64)

### Inventory
- `POST /inventory` - Create inventory record
- `GET /inventory` - List inventory
- `GET /inventory/summary` - Inventory summary metrics
- `POST /inventory/adjust` - Adjust stock quantity
- `PATCH /inventory/{id}` - Update inventory
- `DELETE /inventory/{id}` - Delete inventory

### Import/Export
- `POST /import-export/import` - Import data from CSV/Excel
- `POST /import-export/export` - Export data to CSV/Excel
- `GET /import-export/template/{entity_type}` - Download import template

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | `postgresql+asyncpg://dc4:dc4123@localhost:5432/dc4_wms` |
| `SECRET_KEY` | JWT secret key | Required for production |
| `DEBUG` | Enable debug mode | `true` |
| `UPLOAD_DIR` | Image upload directory | `./uploads/images` |
| `EMBEDDING_MODEL` | CLIP model name | `clip-ViT-B-32` |
| `MAX_FILE_SIZE` | Max upload size (bytes) | `10485760` (10MB) |

## Import Templates

The system provides Excel templates for each entity type:
- Categories
- Sources
- Product Types
- Products
- Variations
- Warehouses
- Inventory

Templates include sample data and all required/optional columns.

## Visual Search

The image search uses CLIP (Contrastive Language-Image Pre-training) embeddings:
1. Upload a product image
2. System generates 512-dimension vector embedding
3. PostgreSQL pgvector finds cosine-similar products
4. Returns ranked results with similarity scores

## Development

### Running Locally (without Docker)

```bash
# Install dependencies
pip install -e ".[dev]"

# Start PostgreSQL (ensure pgvector extension is installed)
# Run migrations
alembic upgrade head

# Seed data
python scripts/seed_data.py

# Start API
uvicorn app.main:app --reload

# Start Frontend (separate terminal)
streamlit run frontend/streamlit_app.py
```

### Running Tests

```bash
pytest tests/ -v
```

### Creating Migrations

```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Production Deployment

1. Set `DEBUG=false` in environment
2. Use strong `SECRET_KEY` (32+ characters)
3. Configure proper CORS origins in `main.py`
4. Use PostgreSQL with SSL
5. Set up reverse proxy (nginx) for API and frontend
6. Configure backup strategy for database
7. Use managed PostgreSQL (RDS, Cloud SQL) for production

## License

MIT License - feel free to use for your business needs.