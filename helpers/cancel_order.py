from py_clob_client.clob_types import OpenOrderParams
import os
import sys
from pathlib import Path

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds, OrderArgs, OrderType
from dotenv import load_dotenv
from py_clob_client.constants import POLYGON
from py_clob_client.order_builder.constants import SELL, BUY
import requests

# Load environment variables from .env file
load_dotenv()

# Get credentials from environment variables
HOST = os.getenv("HOST", "https://clob.polymarket.com")
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")
API_PASSPHRASE = os.getenv("API_PASSPHRASE")

# Create API credentials object
creds = ApiCreds(
    api_key=API_KEY,
    api_secret=API_SECRET,
    api_passphrase=API_PASSPHRASE,
)

# Initialize ClobClient
client = ClobClient(HOST, key=PRIVATE_KEY, chain_id=POLYGON, creds=creds)

resp = client.cancel(order_id="0x485be5223be33859966a98ebf509dd13b9b40a122211025c0876282510f3e7af")
print(resp)