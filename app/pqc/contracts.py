from pydantic import BaseModel, Field


class CryptoAsset(BaseModel):
    asset_id: str
    algorithm: str
    usage: str
    protocol: str | None = None
    key_strength: str | None = None
    certificate_id: str | None = None
    dependency_ids: list[str] = Field(default_factory=list)
    data_sensitivity: str | None = None


class PQCReadiness(BaseModel):
    score: float
    classical_assets: int
    hybrid_assets: int
    pqc_ready_assets: int
    high_priority_migrations: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
