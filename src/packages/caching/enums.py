from enum import StrEnum


class CachingServices(StrEnum):
    REDIS = "redis"
    NULL = "null"
