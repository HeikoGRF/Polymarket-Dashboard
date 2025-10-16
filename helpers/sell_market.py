import os
import sys
from pathlib import Path

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds, MarketOrderArgs, OrderType
from dotenv import load_dotenv
from py_clob_client.constants import POLYGON
from py_clob_client.order_builder.constants import SELL
import requests
from dataclasses import dataclass

sys.path.append(str(Path(__file__).parent.parent))

from config.config import Config

def main():
    host = Config.HOST
    key = Config.PRIVATE_KEY

    creds = ApiCreds(
        api_key=Config.API_KEY,
        api_secret=Config.API_SECRET,
        api_passphrase=Config.API_PASSPHRASE,
    )
    chain_id = POLYGON
    client = ClobClient(host, key=key, chain_id=chain_id, creds=creds)

    # create a market sell order
    order_args = MarketOrderArgs(
        token_id="60595691811962782003189773990893878312364400230249108856783849782051233462048",
        amount=12.213364,  # SHARES
        side=SELL,
    )
    signed_order = client.create_market_order(order_args)
    resp = client.post_order(signed_order, orderType=OrderType.FOK)
    print(resp)
    print("Done!")


if __name__ == "__main__":
    main()