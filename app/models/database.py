from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()


class SQLQuery(Base):
    """Model for storing SQL queries and their metadata"""

    __tablename__ = "sql_queries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    question = Column(Text, nullable=False)
    sql_query = Column(Text, nullable=False)
    database_schema = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    execution_time = Column(Float, nullable=True)
    success = Column(Integer, default=1)  # 1 for success, 0 for failure
    error_message = Column(Text, nullable=True)

    def __repr__(self):
        return f"<SQLQuery(id={self.id}, question='{self.question[:50]}...')>"


class DatabaseConnection:
    """Database connection manager using JDBC-style MySQL connector"""

    def __init__(self, database_url: str):
        """
        Initialize database connection with JDBC-style MySQL connector

        Args:
            database_url: SQLAlchemy connection URL (mysql+mysqlconnector://...)
        """
        try:
            # Create engine with MySQL connector (JDBC-style)
            # Connection URL format: mysql+mysqlconnector://user:password@host:port/database?charset=utf8mb4
            self.engine = create_engine(
                database_url,
                # Connection pool settings (similar to JDBC connection pooling)
                pool_pre_ping=True,      # Verify connections before using (like JDBC validationQuery)
                pool_recycle=3600,       # Recycle connections after 1 hour
                pool_size=10,            # Minimum pool size (like JDBC minPoolSize)
                max_overflow=20,         # Maximum overflow connections (like JDBC maxPoolSize)
                pool_timeout=30,         # Connection timeout in seconds

                # MySQL-specific settings
                echo=False,              # Set to True for SQL query logging
                echo_pool=False,         # Set to True for connection pool logging

                # Connection arguments (JDBC-style properties)
                connect_args={
                    'use_pure': True,    # Use pure Python implementation
                    'autocommit': False,
                    'raise_on_warnings': False,
                    'charset': 'utf8mb4',
                    'collation': 'utf8mb4_unicode_ci'
                }
            )

            # Test connection
            with self.engine.connect() as connection:
                logger.info("Database connection established successfully using MySQL Connector")

            self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

        except Exception as e:
            logger.error(f"Failed to establish database connection: {str(e)}")
            raise

    def create_tables(self):
        """Create all tables in the database"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create tables: {str(e)}")
            raise

    def get_db(self):
        """Get database session (generator for dependency injection)"""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()

    def test_connection(self) -> bool:
        """Test if database connection is working"""
        try:
            with self.engine.connect() as connection:
                result = connection.execute("SELECT 1")
                return True
        except Exception as e:
            logger.error(f"Connection test failed: {str(e)}")
            return False
