"""
Redis Cache Service - Caches LLM responses in Redis/ElastiCache
"""

import redis
import json
import hashlib
from typing import Optional, Dict, Any
from datetime import datetime


class RedisCacheService:
    """Service for caching LLM responses in Redis/ElastiCache"""

    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        db: int = 0,
        ttl: int = 86400  # 24 hours default
    ):
        """
        Initialize Redis connection

        Args:
            host: Redis host (can be ElastiCache endpoint)
            port: Redis port
            password: Redis password (if required)
            db: Redis database number
            ttl: Time-to-live for cache entries in seconds
        """
        self.ttl = ttl
        self.redis_client = None

        try:
            # Connect to Redis
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                password=password,
                db=db,
                decode_responses=True,  # Automatically decode responses to strings
                socket_timeout=5,
                socket_connect_timeout=5
            )

            # Test connection
            self.redis_client.ping()
            print(f"[OK] Connected to Redis at {host}:{port}")

        except redis.ConnectionError as e:
            print(f"[WARNING] Could not connect to Redis: {e}")
            print("  LLM responses will not be cached.")
            self.redis_client = None
        except Exception as e:
            print(f"[WARNING] Redis initialization error: {e}")
            self.redis_client = None

    def _generate_cache_key(self, question: str, schema_context: str) -> str:
        """
        Generate a unique cache key based on question and schema

        Args:
            question: Natural language question
            schema_context: Database schema context

        Returns:
            Unique cache key (hash)
        """
        # Combine question and schema context
        cache_input = f"{question.lower().strip()}:{schema_context}"

        # Generate SHA256 hash
        cache_key = hashlib.sha256(cache_input.encode()).hexdigest()

        # Prefix with namespace
        return f"llm_response:{cache_key}"

    def get_cached_response(
        self,
        question: str,
        schema_context: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get cached LLM response if available

        Args:
            question: Natural language question
            schema_context: Database schema context

        Returns:
            Cached response dict or None if not found
        """
        if not self.redis_client:
            return None

        try:
            cache_key = self._generate_cache_key(question, schema_context)

            # Get from cache
            cached_data = self.redis_client.get(cache_key)

            if cached_data:
                response = json.loads(cached_data)
                response["from_cache"] = True
                print(f"[CACHE HIT] {question[:50]}...")
                return response

            print(f"[CACHE MISS] {question[:50]}...")
            return None

        except Exception as e:
            print(f"[WARNING] Cache get error: {e}")
            return None

    def cache_response(
        self,
        question: str,
        schema_context: str,
        sql_query: str,
        llm_response: str,
        execution_time: float,
        similar_queries: Optional[list] = None,
        vega_lite_spec: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Cache LLM response in Redis

        Args:
            question: Natural language question
            schema_context: Database schema context
            sql_query: Generated SQL query
            llm_response: Full LLM response
            execution_time: Time taken to generate
            similar_queries: Similar queries used in context
            vega_lite_spec: Vega-Lite visualization specification

        Returns:
            True if successfully cached, False otherwise
        """
        if not self.redis_client:
            return False

        try:
            cache_key = self._generate_cache_key(question, schema_context)

            # Prepare cache data
            cache_data = {
                "question": question,
                "sql_query": sql_query,
                "llm_response": llm_response,
                "execution_time": execution_time,
                "similar_queries": similar_queries or [],
                "schema_context": schema_context,
                "vega_lite_spec": vega_lite_spec,
                "cached_at": datetime.utcnow().isoformat(),
                "from_cache": False
            }

            # Store in Redis with TTL
            self.redis_client.setex(
                cache_key,
                self.ttl,
                json.dumps(cache_data)
            )

            print(f"[OK] Cached LLM response for: {question[:50]}...")
            return True

        except Exception as e:
            print(f"[WARNING] Cache set error: {e}")
            return False

    def invalidate_cache(self, question: str, schema_context: str) -> bool:
        """
        Invalidate (delete) cached response

        Args:
            question: Natural language question
            schema_context: Database schema context

        Returns:
            True if successfully invalidated
        """
        if not self.redis_client:
            return False

        try:
            cache_key = self._generate_cache_key(question, schema_context)
            deleted = self.redis_client.delete(cache_key)

            if deleted:
                print(f"[OK] Invalidated cache for: {question[:50]}...")
                return True

            return False

        except Exception as e:
            print(f"[WARNING] Cache invalidation error: {e}")
            return False

    def clear_all_cache(self) -> bool:
        """
        Clear all LLM response cache entries

        Returns:
            True if successful
        """
        if not self.redis_client:
            return False

        try:
            # Find all keys with our prefix
            keys = self.redis_client.keys("llm_response:*")

            if keys:
                deleted = self.redis_client.delete(*keys)
                print(f"[OK] Cleared {deleted} cache entries")
                return True

            print("[OK] No cache entries to clear")
            return True

        except Exception as e:
            print(f"[WARNING] Cache clear error: {e}")
            return False

    def get_cache_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics

        Returns:
            Dict with cache stats
        """
        if not self.redis_client:
            return {
                "enabled": False,
                "error": "Redis not connected"
            }

        try:
            info = self.redis_client.info()
            keys_count = len(self.redis_client.keys("llm_response:*"))

            return {
                "enabled": True,
                "connected": True,
                "total_keys": keys_count,
                "memory_used": info.get("used_memory_human", "N/A"),
                "connected_clients": info.get("connected_clients", 0),
                "uptime_days": info.get("uptime_in_days", 0),
                "ttl_seconds": self.ttl
            }

        except Exception as e:
            return {
                "enabled": True,
                "connected": False,
                "error": str(e)
            }

    def is_connected(self) -> bool:
        """Check if Redis connection is active"""
        if not self.redis_client:
            return False

        try:
            self.redis_client.ping()
            return True
        except:
            return False

    def close(self):
        """Close Redis connection"""
        if self.redis_client:
            self.redis_client.close()
            print("[OK] Redis connection closed")
