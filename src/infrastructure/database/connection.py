"""Conexão e gestão de sessões assíncronas com PostgreSQL via SQLAlchemy 2.0 e asyncpg."""

from collections.abc import AsyncGenerator

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class DatabaseSettings(BaseSettings):
    """Configurações da base de dados com carregamento automático de variáveis de ambiente."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="POSTGRES_",
        extra="ignore",
    )

    host: str = "localhost"
    port: int = 5433  # Porta configurada no docker-compose para evitar conflitos locais
    user: str = "axioma_user"
    password: str = "axioma_secret"
    db: str = "axioma_db"
    echo: bool = False
    pool_size: int = 10
    max_overflow: int = 20

    @property
    def async_url(self) -> str:
        """Monta a string de conexão canónica para o driver assíncrono asyncpg."""
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db}"


class Base(DeclarativeBase):
    """Classe base declarativa para mapeamento objeto-relacional (ORM)."""


db_settings = DatabaseSettings()

engine: AsyncEngine = create_async_engine(
    db_settings.async_url,
    echo=db_settings.echo,
    pool_size=db_settings.pool_size,
    max_overflow=db_settings.max_overflow,
)

async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Gerador de contexto assíncrono para injeção de dependência em endpoints e casos de uso."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
