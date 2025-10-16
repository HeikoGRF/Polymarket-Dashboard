import os
from pydantic import BaseModel, Field
from typing import Optional

class Settings(BaseModel):
    private_key: str
    public_key: str
    api_key: str
    api_secret: str
    api_passphrase: str
    host: str
    chain_id: str
    rpc_url: Optional[str] = Field(default=None)

    class Config:
        arbitrary_types_allowed = True

SETTINGS = Settings(
    private_key=os.getenv("PRIVATE_KEY", ""),
    public_key=os.getenv("PUBLIC_KEY", ""),
    api_key=os.getenv("API_KEY", ""),
    api_secret=os.getenv("API_SECRET", ""),
    api_passphrase=os.getenv("API_PASSPHRASE", ""),
    host=os.getenv("HOST", "https://clob.polymarket.com"),
    chain_id=os.getenv("CHAIN_ID", "137"),
    rpc_url=os.getenv("RPC_URL"),
)

