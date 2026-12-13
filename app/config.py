from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://bolod:bolod123@localhost:5432/bolod_wms",
        validation_alias="DATABASE_URL",
    )

    # API
    secret_key: str = Field(
        default="your-super-secret-key-change-in-production-min-32-chars",
        validation_alias="SECRET_KEY",
    )
    debug: bool = Field(default=True, validation_alias="DEBUG")
    api_host: str = Field(default="0.0.0.0", validation_alias="API_HOST")
    api_port: int = Field(default=8000, validation_alias="API_PORT")

    # Frontend
    streamlit_server_port: int = Field(default=8501, validation_alias="STREAMLIT_SERVER_PORT")
    streamlit_server_address: str = Field(default="0.0.0.0", validation_alias="STREAMLIT_SERVER_ADDRESS")

    # Image Storage
    upload_dir: Path = Field(default=Path("./uploads/images"), validation_alias="UPLOAD_DIR")
    max_file_size: int = Field(default=10485760, validation_alias="MAX_FILE_SIZE")
    allowed_extensions: set[str] = Field(
        default={"jpg", "jpeg", "png", "webp"},
        validation_alias="ALLOWED_EXTENSIONS",
    )

    # Embedding Model
    embedding_model: str = Field(default="clip-ViT-B-32", validation_alias="EMBEDDING_MODEL")
    embedding_dimension: int = Field(default=512, validation_alias="EMBEDDING_DIMENSION")

    # Pagination
    default_page_size: int = Field(default=20, validation_alias="DEFAULT_PAGE_SIZE")
    max_page_size: int = Field(default=100, validation_alias="MAX_PAGE_SIZE")

    # JWT
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30 * 24 * 60  # 30 days

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.upload_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()