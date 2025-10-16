from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from ..services.websocket_manager import ws_manager
from ..services.positions_service import positions_service
from ..config import SETTINGS

router = APIRouter()
templates = Jinja2Templates(directory='app/templates')


@router.get('/', response_class=HTMLResponse)
async def dashboard(request: Request):
    """Main dashboard page with WebSocket data and positions"""
    user = SETTINGS.public_key
    
    # Get current data from WebSocket manager
    data = ws_manager.get_data()
    
    # Get positions data
    positions = positions_service.get_positions()
    position_stats = positions_service.get_position_stats()
    
    return templates.TemplateResponse('dashboard.html', {
        "request": request,
        "user": user,
        "open_orders": data.get("open_orders", []),
        "filled_orders": data.get("filled_orders", []),
        "cancelled_orders": data.get("cancelled_orders", []),
        "trades": data.get("trades", []),
        "positions": positions,
        "stats": data.get("stats", {}),
        "position_stats": position_stats,
        "last_update": data.get("last_update"),
        "ws_connected": ws_manager.running
    })


@router.get('/api/data')
async def api_data():
    """API endpoint for all WebSocket data"""
    return JSONResponse(ws_manager.get_data())


@router.get('/api/orders/open')
async def api_open_orders():
    """API endpoint for open orders"""
    data = ws_manager.get_data()
    return JSONResponse(data.get("open_orders", []))


@router.get('/api/orders/filled')
async def api_filled_orders():
    """API endpoint for filled orders"""
    data = ws_manager.get_data()
    return JSONResponse(data.get("filled_orders", []))


@router.get('/api/orders/cancelled')
async def api_cancelled_orders():
    """API endpoint for cancelled orders"""
    data = ws_manager.get_data()
    return JSONResponse(data.get("cancelled_orders", []))


@router.get('/api/trades')
async def api_trades():
    """API endpoint for trade history"""
    data = ws_manager.get_data()
    return JSONResponse(data.get("trades", []))


@router.get('/api/positions')
async def api_positions():
    """API endpoint for current positions"""
    return JSONResponse(positions_service.get_positions())


@router.get('/api/positions/refresh')
async def api_positions_refresh():
    """Force refresh positions data"""
    await positions_service.fetch_positions()
    return JSONResponse({
        "positions": positions_service.get_positions(),
        "stats": positions_service.get_position_stats()
    })

