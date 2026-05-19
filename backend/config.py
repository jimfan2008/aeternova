import json
import os
from dataclasses import dataclass, field, asdict
from typing import Optional

CONFIG_FILE = os.environ.get("AETEROVA_CONFIG_FILE", "/app/data/aeternova_config.json")


def _load_json_config() -> dict:
    try:
        if os.path.isfile(CONFIG_FILE):
            with open(CONFIG_FILE) as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _ensure_dir():
    d = os.path.dirname(CONFIG_FILE)
    if d:
        os.makedirs(d, exist_ok=True)


def _write_json_config(cfg: dict):
    _ensure_dir()
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def _nested_get(cfg: dict, dotted_key: str, default: str = "") -> str:
    parts = dotted_key.split(".")
    val = cfg
    for p in parts:
        if isinstance(val, dict):
            val = val.get(p)
        else:
            return default
    if val is None:
        return default
    return str(val)


def _nested_set(cfg: dict, dotted_key: str, value):
    parts = dotted_key.split(".")
    for p in parts[:-1]:
        if p not in cfg or not isinstance(cfg[p], dict):
            cfg[p] = {}
        cfg = cfg[p]
    cfg[parts[-1]] = value


def _env_or_file(key: str, default: str, config_key: str = "") -> str:
    env_val = os.getenv(key)
    if env_val:
        return env_val
    cfg = _load_json_config()
    return _nested_get(cfg, config_key or key.lower(), default)


def _env_or_file_float(key: str, default: float, config_key: str = "") -> float:
    env_val = os.getenv(key)
    if env_val:
        return float(env_val)
    cfg = _load_json_config()
    return float(_nested_get(cfg, config_key or key.lower(), str(default)))


def _env_or_file_int(key: str, default: int, config_key: str = "") -> int:
    env_val = os.getenv(key)
    if env_val:
        return int(env_val)
    cfg = _load_json_config()
    return int(_nested_get(cfg, config_key or key.lower(), str(default)))


def _env_or_file_bool(key: str, default: bool, config_key: str = "") -> bool:
    env_val = os.getenv(key)
    if env_val:
        return env_val.lower() in ("true", "1", "yes")
    cfg = _load_json_config()
    v = _nested_get(cfg, config_key or key.lower(), str(default))
    return v.lower() in ("true", "1", "yes")


# ═══════════════════════════════════════════════
# Config dataclasses
# ═══════════════════════════════════════════════

@dataclass
class LLMConfig:
    provider: str = field(default_factory=lambda: _env_or_file("LLM_PROVIDER", "openai", "llm.provider"))
    model: str = field(default_factory=lambda: _env_or_file("LLM_MODEL", "gpt-4o", "llm.model"))
    embedding_model: str = field(default_factory=lambda: _env_or_file("LLM_EMBEDDING_MODEL", "text-embedding-3-large", "llm.embedding_model"))
    temperature: float = field(default_factory=lambda: _env_or_file_float("LLM_TEMPERATURE", 0, "llm.temperature"))
    max_tokens: int = field(default_factory=lambda: _env_or_file_int("LLM_MAX_TOKENS", 4096, "llm.max_tokens"))
    api_key: str = field(default_factory=lambda: _env_or_file("LLM_API_KEY", "", "llm.api_key"))
    base_url: str = field(default_factory=lambda: _env_or_file("LLM_BASE_URL", "https://api.openai.com/v1", "llm.base_url"))


@dataclass
class DatabaseConfig:
    pg_dsn: str = field(default_factory=lambda: _env_or_file("PG_DSN", "postgresql://aeternova:aeternova@localhost:5432/aeternova", "database.pg_dsn"))
    pg_pool_size: int = field(default_factory=lambda: _env_or_file_int("PG_POOL_SIZE", 20, "database.pg_pool_size"))
    pg_max_overflow: int = field(default_factory=lambda: _env_or_file_int("PG_MAX_OVERFLOW", 10, "database.pg_max_overflow"))


@dataclass
class MilvusConfig:
    host: str = field(default_factory=lambda: _env_or_file("MILVUS_HOST", "localhost", "milvus.host"))
    port: int = field(default_factory=lambda: _env_or_file_int("MILVUS_PORT", 19530, "milvus.port"))
    collection: str = field(default_factory=lambda: _env_or_file("MILVUS_COLLECTION", "knowledge_vectors", "milvus.collection"))
    dim: int = field(default_factory=lambda: _env_or_file_int("MILVUS_DIM", 1024, "milvus.dim"))


@dataclass
class Neo4jConfig:
    uri: str = field(default_factory=lambda: _env_or_file("NEO4J_URI", "bolt://localhost:7687", "neo4j.uri"))
    user: str = field(default_factory=lambda: _env_or_file("NEO4J_USER", "neo4j", "neo4j.user"))
    password: str = field(default_factory=lambda: _env_or_file("NEO4J_PASSWORD", "aeternova", "neo4j.password"))


@dataclass
class RedisConfig:
    url: str = field(default_factory=lambda: _env_or_file("REDIS_URL", "redis://localhost:6379/0", "redis.url"))


@dataclass
class KafkaConfig:
    bootstrap_servers: str = field(default_factory=lambda: _env_or_file("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092", "kafka.bootstrap_servers"))
    group_id: str = field(default_factory=lambda: _env_or_file("KAFKA_GROUP_ID", "aeternova", "kafka.group_id"))


@dataclass
class MinIOConfig:
    endpoint: str = field(default_factory=lambda: _env_or_file("MINIO_ENDPOINT", "localhost:9000", "minio.endpoint"))
    access_key: str = field(default_factory=lambda: _env_or_file("MINIO_ACCESS_KEY", "minioadmin", "minio.access_key"))
    secret_key: str = field(default_factory=lambda: _env_or_file("MINIO_SECRET_KEY", "minioadmin", "minio.secret_key"))
    bucket: str = field(default_factory=lambda: _env_or_file("MINIO_BUCKET", "aeternova", "minio.bucket"))


@dataclass
class WeChatConfig:
    app_id: str = field(default_factory=lambda: _env_or_file("WECHAT_APP_ID", "", "wechat.app_id"))
    app_secret: str = field(default_factory=lambda: _env_or_file("WECHAT_APP_SECRET", "", "wechat.app_secret"))
    token: str = field(default_factory=lambda: _env_or_file("WECHAT_TOKEN", "", "wechat.token"))
    encoding_aes_key: str = field(default_factory=lambda: _env_or_file("WECHAT_ENCODING_AES_KEY", "", "wechat.encoding_aes_key"))


@dataclass
class Settings:
    app_name: str = field(default_factory=lambda: _env_or_file("APP_NAME", "Aeternova", "app_name"))
    debug: bool = field(default_factory=lambda: _env_or_file_bool("DEBUG", False, "debug"))
    secret_key: str = field(default_factory=lambda: _env_or_file("SECRET_KEY", "aeternova-dev-key-change-in-prod", "secret_key"))
    llm: LLMConfig = field(default_factory=LLMConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    milvus: MilvusConfig = field(default_factory=MilvusConfig)
    neo4j: Neo4jConfig = field(default_factory=Neo4jConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    kafka: KafkaConfig = field(default_factory=KafkaConfig)
    minio: MinIOConfig = field(default_factory=MinIOConfig)
    wechat: WeChatConfig = field(default_factory=WeChatConfig)


settings = Settings()


# ═══════════════════════════════════════════════
# Persistence API
# ═══════════════════════════════════════════════

SECTION_MAP = {
    "llm": LLMConfig,
    "database": DatabaseConfig,
    "milvus": MilvusConfig,
    "neo4j": Neo4jConfig,
    "redis": RedisConfig,
    "kafka": KafkaConfig,
    "minio": MinIOConfig,
    "wechat": WeChatConfig,
}


def get_all_config() -> dict:
    s = settings
    result = {}
    for section, cls in SECTION_MAP.items():
        instance = getattr(s, section, None)
        if instance:
            result[section] = asdict(instance)
    result["app_name"] = s.app_name
    result["debug"] = s.debug
    return result


def update_config(values: dict) -> dict:
    cfg = _load_json_config()
    for key, val in values.items():
        if val is None:
            continue
        if key in SECTION_MAP:
            cfg[key] = cfg.get(key, {})
            if isinstance(val, dict):
                for k2, v2 in val.items():
                    if v2 is not None:
                        cfg[key][k2] = v2
            else:
                cfg[key] = val
        else:
            _nested_set(cfg, key, val)
    _write_json_config(cfg)
    reload_settings()
    return cfg


def save_section(section: str, values: dict) -> dict:
    return update_config({section: values})


def save_llm_config(llm_dict: dict) -> dict:
    return save_section("llm", llm_dict)


def reload_settings():
    global settings
    settings = Settings()


# ═══════════════════════════════════════════════
# LLM / Embedding factories
# ═══════════════════════════════════════════════

def get_llm():
    from langchain_core.language_models.chat_models import BaseChatModel
    cfg = settings.llm
    if not cfg.api_key:
        return None
    if cfg.provider == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=cfg.model, temperature=cfg.temperature,
            max_tokens=cfg.max_tokens, api_key=cfg.api_key, base_url=cfg.base_url,
        )
    return None


def get_embedding_model():
    from langchain_core.embeddings import Embeddings
    cfg = settings.llm
    if not cfg.api_key:
        return None
    if cfg.provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        return OpenAIEmbeddings(
            model=cfg.embedding_model, api_key=cfg.api_key, base_url=cfg.base_url,
        )
    return None


if __name__ == "__main__":
    import json
    print(json.dumps(get_all_config(), indent=2, ensure_ascii=False))
