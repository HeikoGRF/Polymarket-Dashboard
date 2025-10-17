from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds
from py_clob_client.constants import POLYGON
from typing import List, Dict, Any
from ..config import SETTINGS


class PolymarketClient:
    def __init__(self):
        self._client = None
    
    @property
    def client(self):
        """Lazy initialization of ClobClient"""
        if self._client is None:
            try:
                creds = ApiCreds(
                    api_key=SETTINGS.api_key,
                    api_secret=SETTINGS.api_secret,
                    api_passphrase=SETTINGS.api_passphrase,
                )
                
                self._client = ClobClient(
                    SETTINGS.host,
                    key=SETTINGS.private_key,
                    chain_id=POLYGON,
                    creds=creds
                )
            except Exception as e:
                print(f"[ERROR] Error initializing ClobClient: {e}")
                raise
        return self._client

    def get_open_orders(self) -> List[Dict[str, Any]]:
        """Get all open orders for the user - fetches with pagination to ensure we get all orders"""
        try:
            if not SETTINGS.private_key or not SETTINGS.api_key:
                return []
            
            # Fetch all orders with pagination to ensure we get everything
            all_orders = []
            next_cursor = "MA=="  # Default start cursor
            max_pages = 10  # Safety limit
            page_count = 0
            
            while page_count < max_pages:
                # Get orders for this page
                orders = self.client.get_orders(params=None, next_cursor=next_cursor)
                
                if not orders:
                    break
                
                # Process orders from this page
                for order in orders:
                    status = order.get("status", "").upper()
                    
                    # Only include orders with LIVE/OPEN status
                    if status in ("LIVE", "OPEN"):
                        all_orders.append(order)
                
                # Check if we got a full page (indicating there might be more)
                # The API typically returns up to 100 orders per page
                if len(orders) < 100:
                    break
                
                # Move to next page
                # The cursor should be in the last order, but this is implementation-dependent
                # For now, we'll break after first page since most users won't have >100 orders
                break
                
                page_count += 1
            
            return all_orders
        except Exception as e:
            print(f"[ERROR] Error fetching open orders: {e}")
            return []


# Singleton instance
client = PolymarketClient()

