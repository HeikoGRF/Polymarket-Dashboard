import asyncio
import json
import websockets
import aiohttp
from typing import Dict, List, Any, Optional
from datetime import datetime
from py_clob_client.clob_types import ApiCreds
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
        # Some messages have data at root, others nested
        if "asset_id" in message or "id" in message:
            # Message data is at root level
            data = message
        else:
            # Message data is nested
            data = message.get("data", message)
        
        print(f"🔍 Processing message type: {msg_type}, has id: {'id' in data}, status: {data.get('status', 'N/A')}")
        
        # Map message types
        if msg_type in ["order", "PLACEMENT", "ORDER_PLACED", "ORDER_UPDATED"]:
            self._handle_order(data)
        elif msg_type in ["trade", "TRADE", "FILL"]:
            self._handle_trade(data)
        elif msg_type in ["match", "MATCH"]:
            self._handle_match(data)
        else:
            print(f"⚠️ Unknown message type: {msg_type}")
    
    def _handle_order(self, order: Dict[str, Any]):
        """Handle order messages (new, updated, cancelled)"""
        order_id = order.get("id") or order.get("order_id")
        if not order_id:
            print(f"⚠️ Order message missing ID: {order}")
            return
        
        status = order.get("status", "").upper()
        print(f"📋 Order {order_id[:8]}... status: {status}")
        
        if status == "LIVE" or status == "OPEN":
            # Order is open
            self.open_orders[order_id] = {
                **order,
                "received_at": datetime.now().isoformat()
            }
            print(f"✅ Added open order {order_id[:8]}... (total: {len(self.open_orders)})")
        elif status == "MATCHED" or status == "FILLED":
            # Order is filled
            if order_id in self.open_orders:
                filled_order = self.open_orders.pop(order_id)
                filled_order["filled_at"] = datetime.now().isoformat()
                filled_order["status"] = status
                self.filled_orders.append(filled_order)
                print(f"✅ Moved order to filled")
            else:
                # Add directly to filled if not in open orders
                self.filled_orders.append({
                    **order,
                    "filled_at": datetime.now().isoformat()
                })
        elif status == "CANCELLED":
            # Order is cancelled
            if order_id in self.open_orders:
                cancelled_order = self.open_orders.pop(order_id)
                cancelled_order["cancelled_at"] = datetime.now().isoformat()
                self.cancelled_orders.append(cancelled_order)
                print(f"✅ Moved order to cancelled")
            else:
                # Add directly to cancelled if not in open orders
                self.cancelled_orders.append({
                    **order,
                    "cancelled_at": datetime.now().isoformat()
                })
    
    def _handle_trade(self, trade: Dict[str, Any]):
        """Handle trade/fill messages"""
        self.trades.append({
            **trade,
            "received_at": datetime.now().isoformat()
        })
    
    def _handle_match(self, match: Dict[str, Any]):
        """Handle match messages (when orders are matched)"""
        # Matches indicate partial or full fills
        order_id = match.get("order_id")
        if order_id and order_id in self.open_orders:
            # Update the order with match info
            self.open_orders[order_id]["last_match"] = match
    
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
            import asyncio
            from concurrent.futures import ThreadPoolExecutor
            
            # Run the blocking client call in a thread pool
            executor = ThreadPoolExecutor(max_workers=1)
            loop = asyncio.get_event_loop()
            
            orders = await loop.run_in_executor(
                executor,
                poly_client.get_open_orders
            )
            
            print(f"📥 Fetched {len(orders)} existing orders using ClobClient")
            
            # Clear old orders and repopulate with current ones
            current_order_ids = set()
            
            for order in orders:
                order_id = order.get("id")
                status = order.get("status", "").upper()
                
                if status == "LIVE" or status == "OPEN":
                    current_order_ids.add(order_id)
                    self.tracker.open_orders[order_id] = {
                        **order,
                        "received_at": datetime.now().isoformat()
                    }
            
            # Remove orders that are no longer in the API response
            # (only if this isn't the first fetch)
            if self.initial_fetch_done:
                stale_order_ids = set(self.tracker.open_orders.keys()) - current_order_ids
                for stale_id in stale_order_ids:
                    print(f"🗑️ Removing stale order {stale_id[:8]}...")
                    self.tracker.open_orders.pop(stale_id, None)
            
            print(f"✅ Loaded {len(self.tracker.open_orders)} open orders into tracker")
            self.initial_fetch_done = True
            
        except Exception as e:
            print(f"⚠️ Error fetching existing orders: {e}")
            import traceback
            traceback.print_exc()
    
    async def connect(self):
        """Connect to WebSocket and start listening"""
        try:
            print(f"🔌 Connecting to Polymarket WebSocket: {self.ws_url}")
            
            async with websockets.connect(self.ws_url) as websocket:
                self.websocket = websocket
                
                # Send authentication message
                auth_msg = self._create_auth_message()
                await websocket.send(json.dumps(auth_msg))
                print("🔐 Authentication message sent")
                
                # Listen for messages
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        msg_type = data.get('type', 'unknown')
                        print(f"📨 Received: {msg_type}")
                        
                        # Show full message for debugging (first time only)
                        if not hasattr(self, '_debug_shown'):
                            print(f"🐛 Full message sample: {json.dumps(data, indent=2)[:500]}")
                            self._debug_shown = True
                        
                        # Process the message
                        self.tracker.process_message(data)
                        
                    except json.JSONDecodeError as e:
                        print(f"⚠️ JSON decode error: {e}")
                    except Exception as e:
                        print(f"⚠️ Error processing message: {e}")
                        import traceback
                        traceback.print_exc()
                        
        except websockets.exceptions.WebSocketException as e:
            print(f"❌ WebSocket error: {e}")
        except Exception as e:
            print(f"❌ Connection error: {e}")
        finally:
            self.websocket = None
            print("🔌 WebSocket disconnected")
    
    async def start(self):
        """Start the WebSocket connection in background"""
        if self.running:
            print("⚠️ WebSocket already running")
            return
        
        # Fetch existing orders first
        await self.fetch_existing_orders()
        
        self.running = True
        self.task = asyncio.create_task(self._run_with_reconnect())
        print("✅ WebSocket manager started")
    
    async def _run_with_reconnect(self):
        """Run with automatic reconnection"""
        while self.running:
            try:
                await self.connect()
            except Exception as e:
                print(f"❌ WebSocket crashed: {e}")
            
            if self.running:
                print("🔄 Reconnecting in 5 seconds...")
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
        print("🛑 WebSocket manager stopped")
    
    def get_data(self) -> Dict[str, Any]:
        """Get current tracked data"""
        return self.tracker.get_summary()


# Global instance
ws_manager = PolymarketWebSocketManager()

