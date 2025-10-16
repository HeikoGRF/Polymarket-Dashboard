from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import asyncio
from .routes import dashboard
from .services.websocket_manager import ws_manager
from .services.positions_service import positions_service

app = FastAPI(
    title="Polymarket Activity Dashboard",
    description="Track your Polymarket account activity, orders, trades, and positions in real-time",
    version="2.0.0"
)

# Include routers
app.include_router(dashboard.router)


@app.get("/health")
def health():
    """Health check endpoint"""
    data = ws_manager.get_data()
    position_stats = positions_service.get_position_stats()
    return {
        "status": "ok",
        "websocket_connected": ws_manager.running,
        "last_update": data.get("last_update"),
        "stats": data.get("stats", {}),
        "positions": position_stats
    }


async def fetch_positions_periodically():
    """Fetch positions every 30 seconds"""
    while True:
        try:
            await positions_service.fetch_positions()
        except Exception as e:
            print(f"❌ Error in positions fetch loop: {e}")
        await asyncio.sleep(30)  # Fetch every 30 seconds


async def refresh_orders_periodically():
    """Refresh open orders from REST API every 3 seconds to keep them in sync"""
    await asyncio.sleep(3)  # Wait for initial fetch
    while True:
        try:
            await ws_manager.fetch_existing_orders()
        except Exception as e:
            print(f"❌ Error in orders refresh loop: {e}")
        await asyncio.sleep(3)  # Refresh every 3 seconds for fast updates


@app.on_event("startup")
async def startup_event():
    """Run on app startup"""
    print("🚀 Polymarket Dashboard started successfully")
    # Start WebSocket connection
    await ws_manager.start()
    # Initial positions fetch
    await positions_service.fetch_positions()
    # Start periodic positions fetching
    asyncio.create_task(fetch_positions_periodically())
    # Start periodic orders refresh to keep them in sync
    asyncio.create_task(refresh_orders_periodically())


@app.on_event("shutdown")
async def shutdown_event():
    """Run on app shutdown"""
    print("🛑 Polymarket Dashboard shutting down")
    await ws_manager.stop()

