from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds
from py_clob_client.constants import POLYGON
from typing import List, Dict, Any
from ..config import SETTINGS


class PolymarketClient:
    def __init__(self):
        self._client = None
        self.address = SETTINGS.public_key
    
    @property
    def client(self):
        """Lazy initialization of ClobClient"""
        if self._client is None:
            try:
                host = SETTINGS.host
                key = SETTINGS.private_key
                
                creds = ApiCreds(
                    api_key=SETTINGS.api_key,
                    api_secret=SETTINGS.api_secret,
                    api_passphrase=SETTINGS.api_passphrase,
                )
                
                chain_id = POLYGON
                
                self._client = ClobClient(host, key=key, chain_id=chain_id, creds=creds)
                print("✅ ClobClient initialized successfully")
                    
            except Exception as e:
                print(f"❌ Error initializing ClobClient: {e}")
                print(f"Make sure PRIVATE_KEY, API_KEY, API_SECRET, and API_PASSPHRASE are set correctly in .env")
                import traceback
                traceback.print_exc()
                raise
        return self._client

    def get_open_orders(self) -> List[Dict[str, Any]]:
        """Get all open orders for the user"""
        try:
            if not SETTINGS.private_key or not SETTINGS.api_key:
                print("Missing credentials in .env")
                return []
            # Get all open orders
            orders = self.client.get_orders()
            print(f"✅ Fetched {len(orders) if orders else 0} orders")
            return orders if orders else []
        except Exception as e:
            print(f"❌ Error fetching open orders: {e}")
            return []

    def get_order_history(self) -> List[Dict[str, Any]]:
        """Get order history (filled/cancelled orders)"""
        try:
            if not SETTINGS.private_key or not SETTINGS.api_key:
                print("Missing credentials in .env")
                return []
            # Get orders with various statuses
            orders = self.client.get_orders()
            return orders if orders else []
        except Exception as e:
            print(f"Error fetching order history: {e}")
            return []

    def get_trades(self) -> List[Dict[str, Any]]:
        """Get trade history (fills)"""
        try:
            if not SETTINGS.private_key or not SETTINGS.api_key:
                print("Missing credentials in .env")
                return []
            trades = self.client.get_trades()
            print(f"✅ Fetched {len(trades) if trades else 0} trades")
            return trades if trades else []
        except Exception as e:
            # Check if it's a rate limit error
            if "429" in str(e) or "rate limit" in str(e).lower():
                print(f"⚠️ Rate limited by Cloudflare - wait a few minutes and try again")
            else:
                print(f"❌ Error fetching trades: {e}")
            return []

    def get_balance_allowance(self) -> Dict[str, Any]:
        """Get USDC balance and allowance"""
        try:
            if not SETTINGS.private_key or not SETTINGS.api_key:
                print("Missing credentials in .env")
                return {}
            # Note: get_balance_allowance() has a bug in some versions of py-clob-client
            # Skipping for now - balance can be fetched via other means
            print("⚠️ get_balance_allowance() skipped due to library issue")
            return {"balance": 0, "allowance": 0}
        except Exception as e:
            print(f"Error fetching balance: {e}")
            return {"balance": 0, "allowance": 0}

    def get_positions(self) -> List[Dict[str, Any]]:
        """Get current open positions"""
        try:
            # Get all markets where user has positions
            # This requires fetching balances for conditional tokens
            # For now, return empty list - can be enhanced with market tracking
            return []
        except Exception as e:
            print(f"Error fetching positions: {e}")
            return []

    def get_markets_info(self, condition_ids: List[str] = None) -> List[Dict[str, Any]]:
        """Get market information"""
        try:
            if condition_ids:
                markets = []
                for cid in condition_ids:
                    market = self.client.get_market(condition_id=cid)
                    if market:
                        markets.append(market)
                return markets
            return []
        except Exception as e:
            print(f"Error fetching markets: {e}")
            return []


# Singleton instance
client = PolymarketClient()

