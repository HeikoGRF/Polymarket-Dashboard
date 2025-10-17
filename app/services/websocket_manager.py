import asyncio
import json
import websockets
from typing import Dict, List, Any, Optional
from datetime import datetime
from ..config import SETTINGS


class OrderTracker:
    """Track orders and their states from WebSocket messages"""
    
    def __init__(self):
        self.open_orders: Dict[str, Dict[str, Any]] = {}
        self.filled_orders: List[Dict[str, Any]] = []
        self.cancelled_orders: List[Dict[str, Any]] = []
        self.trades: List[Dict[str, Any]] = []
        self.last_update: Optional[datetime] = None
    
    def process_message(self, message: Dict[str, Any]):
        """Process incoming WebSocket message"""
        msg_type = message.get("type")
        
        self.last_update = datetime.now()
        
        # Handle different message structures
        if "asset_id" in message or "id" in message:
            data = message
        else:
            data = message.get("data", message)
        
        # Map message types
        if msg_type in ["order", "PLACEMENT", "ORDER_PLACED", "ORDER_UPDATED"]:
            self._handle_order(data)
        elif msg_type in ["trade", "TRADE", "FILL"]:
            self._handle_trade(data)
    
    def _handle_order(self, order: Dict[str, Any]):
        """Handle order messages (new, updated, cancelled)"""
        order_id = order.get("id") or order.get("order_id")
        if not order_id:
            return
        
        status = order.get("status", "").upper()
        
        if status in ("LIVE", "OPEN"):
            # Order is open - add it
            self.open_orders[order_id] = {
                **order,
                "received_at": datetime.now().isoformat()
            }
        elif status in ("MATCHED", "FILLED"):
            # Order is filled
            filled_order = self.open_orders.pop(order_id, order)
            filled_order["filled_at"] = datetime.now().isoformat()
            filled_order["status"] = status
            self.filled_orders.append(filled_order)
        elif status == "CANCELLED":
            # Order is cancelled
            cancelled_order = self.open_orders.pop(order_id, order)
            cancelled_order["cancelled_at"] = datetime.now().isoformat()
            self.cancelled_orders.append(cancelled_order)
    
    def _handle_trade(self, trade: Dict[str, Any]):
        """Handle trade/fill messages"""
        self.trades.append({
            **trade,
            "received_at": datetime.now().isoformat()
        })
    
    def get_summary(self) -> Dict[str, Any]:
        """Get current state summary"""
        return {
            "open_orders": list(self.open_orders.values()),
            "filled_orders": self.filled_orders[-50:],  # Last 50
            "cancelled_orders": self.cancelled_orders[-50:],  # Last 50
            "trades": self.trades[-100:],  # Last 100
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "stats": {
                "open_count": len(self.open_orders),
                "filled_count": len(self.filled_orders),
                "cancelled_count": len(self.cancelled_orders),
                "trade_count": len(self.trades),
            }
        }


class PolymarketWebSocketManager:
    """Manage WebSocket connection to Polymarket user channel"""
    
    def __init__(self):
        self.ws_url = "wss://ws-subscriptions-clob.polymarket.com/ws/user"
        self.tracker = OrderTracker()
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.running = False
        self.task: Optional[asyncio.Task] = None
        self.initial_fetch_done = False
    
    def _create_auth_message(self) -> Dict[str, Any]:
        """Create authentication/subscription message"""
        return {
            "auth": {
                "apiKey": SETTINGS.api_key,
                "secret": SETTINGS.api_secret,
                "passphrase": SETTINGS.api_passphrase,
            },
            "markets": []  # Empty = subscribe to all markets for this user
        }
    
    async def fetch_existing_orders(self):
        """Fetch existing open orders using ClobClient to populate tracker"""
        try:
            # Import here to avoid circular dependency
            from ..clients.polymarket import client as poly_client
            from concurrent.futures import ThreadPoolExecutor
            
            # Run the blocking client call in a thread pool
            executor = ThreadPoolExecutor(max_workers=1)
            loop = asyncio.get_event_loop()
            
            orders = await loop.run_in_executor(
                executor,
                poly_client.get_open_orders
            )
            
            # Use REST API as single source of truth
            self.tracker.open_orders.clear()
            now = datetime.now()
            
            for order in orders:
                order_id = order.get("id")
                status = order.get("status", "").upper()
                
                if status in ("LIVE", "OPEN"):
                    self.tracker.open_orders[order_id] = {
                        **order,
                        "received_at": now.isoformat()
                    }
            
            self.initial_fetch_done = True
            
        except Exception as e:
            print(f"[ERROR] Error fetching existing orders: {e}")
            import traceback
            traceback.print_exc()
    
    async def connect(self):
        """Connect to WebSocket and start listening"""
        try:
            
            async with websockets.connect(self.ws_url) as websocket:
                self.websocket = websocket
                
                # Send authentication message
                auth_msg = self._create_auth_message()
                await websocket.send(json.dumps(auth_msg))
                
                # Listen for messages
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        # Process the message
                        self.tracker.process_message(data)
                        
                    except json.JSONDecodeError as e:
                        print(f"[ERROR] JSON decode error: {e}")
                    except Exception as e:
                        print(f"[ERROR] Error processing message: {e}")
                        import traceback
                        traceback.print_exc()
                        
        except websockets.exceptions.WebSocketException as e:
            print(f"[ERROR] WebSocket error: {e}")
        except Exception as e:
            print(f"[ERROR] Connection error: {e}")
        finally:
            self.websocket = None
    
    async def start(self):
        """Start the WebSocket connection in background"""
        if self.running:
            return
        
        # Fetch existing orders first
        await self.fetch_existing_orders()
        
        self.running = True
        self.task = asyncio.create_task(self._run_with_reconnect())
    
    async def _run_with_reconnect(self):
        """Run with automatic reconnection"""
        while self.running:
            try:
                await self.connect()
            except Exception as e:
                print(f"[ERROR] WebSocket crashed: {e}")
            
            if self.running:
                await asyncio.sleep(5)
    
    async def stop(self):
        """Stop the WebSocket connection"""
        self.running = False
        if self.websocket:
            await self.websocket.close()
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
    
    def get_data(self) -> Dict[str, Any]:
        """Get current tracked data"""
        return self.tracker.get_summary()


# Global instance
ws_manager = PolymarketWebSocketManager()

