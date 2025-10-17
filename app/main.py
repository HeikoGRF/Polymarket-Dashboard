from fastapi import FastAPI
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
    """Fetch positions every 5 seconds for faster updates"""
    while True:
        try:
            await positions_service.fetch_positions()
        except Exception as e:
            print(f"[ERROR] Error in positions fetch loop: {e}")
        await asyncio.sleep(5)


async def refresh_orders_periodically():
    """Refresh open orders from REST API every 1 second to keep them in sync"""
    await asyncio.sleep(1)
    while True:
        try:
            await ws_manager.fetch_existing_orders()
        except Exception as e:
            print(f"[ERROR] Error in orders refresh loop: {e}")
        await asyncio.sleep(1)


@app.on_event("startup")
async def startup_event():
    """Run on app startup"""
    await ws_manager.start()
    await positions_service.fetch_positions()
    asyncio.create_task(fetch_positions_periodically())
    asyncio.create_task(refresh_orders_periodically())


@app.on_event("shutdown")
async def shutdown_event():
    """Run on app shutdown"""
    await ws_manager.stop()

