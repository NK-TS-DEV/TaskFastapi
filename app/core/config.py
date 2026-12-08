from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DEBUG: bool = False

    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    POSTGRES_DB: str
    # Значения по умолчанию — для запуска с хоста (БД проброшена наружу на 5440).
    # Внутри Docker-сети docker-compose переопределяет их: POSTGRES_HOST=db,
    # POSTGRES_PORT=5432 — внутренний порт Postgres, а не наружный проброс.
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5440

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()