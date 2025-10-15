from pydantic_settings import BaseSettings
from functools import lru_cache
from urllib.parse import quote_plus
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""

    # OpenAI settings
    openai_api_key: str
    openai_model: str = "gpt-4-turbo-preview"
    openai_embedding_model: str = "text-embedding-3-small"

    # MySQL Database settings (JDBC-style)
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str
    mysql_database: str = "sql_generator_db"

    # JDBC connection options
    mysql_charset: str = "utf8mb4"
    mysql_use_unicode: bool = True
    mysql_autocommit: bool = False

    # JDBC Driver settings (for JayDeBeApi)
    jdbc_driver_class: str = "com.mysql.cj.jdbc.Driver"
    jdbc_driver_path: Optional[str] = "D:\\learning\\new-sql-generator\\drivers\\mysql-connector-j-8.0.33.jar"  # Path to JDBC driver JAR file (e.g., ./drivers/mysql-connector-j-8.0.33.jar)

    # Schema file settings
    default_schema_file: str = "./schemas/database_schema.json"
    use_schema_file_by_default: bool = True

    # Smart schema selection settings
    use_smart_schema_selection: bool = True  # Intelligently select relevant tables based on question
    max_tables_in_context: int = 5  # Maximum number of tables to include in context

    # FAISS Vector Database settings
    faiss_persist_directory: str = "./faiss_db"

    # Redis/ElastiCache settings
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: Optional[str] = None
    redis_db: int = 0
    redis_ttl: int = 86400  # Cache TTL in seconds (24 hours)
    use_redis_cache: bool = True  # Enable/disable Redis caching

    # API settings
    api_title: str = "Text-to-SQL Generator"
    api_version: str = "1.0.0"
    api_description: str = "Context-aware text-to-SQL generator with Redis caching"

    class Config:
        env_file = ".env"
        case_sensitive = False

    @property
    def database_url(self) -> str:
        """Construct MySQL database URL in JDBC-style format for SQLAlchemy"""
        # URL encode the password to handle special characters
        encoded_password = quote_plus(self.mysql_password)

        # JDBC-style URL: mysql+mysqlconnector://user:password@host:port/database?charset=utf8mb4
        return (
            f"mysql+mysqlconnector://{self.mysql_user}:{encoded_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?charset={self.mysql_charset}"
        )

    @property
    def jdbc_url(self) -> str:
        """Return JDBC-style connection string with proper parameters"""
        return (
            f"jdbc:mysql://{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            f"?useSSL=false&allowPublicKeyRetrieval=true&characterEncoding=UTF-8"
        )

    @property
    def connection_params(self) -> dict:
        """Return connection parameters as dictionary"""
        return {
            "host": self.mysql_host,
            "port": self.mysql_port,
            "user": self.mysql_user,
            "password": self.mysql_password,
            "database": self.mysql_database,
            "charset": self.mysql_charset,
            "use_unicode": self.mysql_use_unicode,
            "autocommit": self.mysql_autocommit
        }


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
