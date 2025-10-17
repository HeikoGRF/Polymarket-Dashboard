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


@router.get('/api/market/token/{token_id}')
async def api_market_by_token(token_id: str):
    """API endpoint to get market info by token ID"""
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            # Use Polymarket data API to get market info
            url = f"https://gamma-api.polymarket.com/markets"
            params = {"clob_token_ids": token_id}
            
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data and len(data) > 0:
                        market = data[0]
                        return JSONResponse({
                            'success': True,
                            'market_name': market.get('question', 'Unknown Market'),
                            'market_slug': market.get('slug', ''),
                            'tokens': market.get('tokens', [])
                        })
                
                return JSONResponse({'success': False, 'error': 'Market not found'})
    except Exception as e:
        print(f"[ERROR] Error fetching market info for token {token_id}: {e}")
        return JSONResponse({'success': False, 'error': str(e)})


@router.get('/api/orderbook/{token_id}')
async def api_orderbook(token_id: str):
    """API endpoint for orderbook of a specific token"""
    try:
        from ..clients.polymarket import client as poly_client
        orderbook = poly_client.client.get_order_book(token_id)
        
        orderbook_data = {'bids': [], 'asks': []}
        
        if orderbook:
            if orderbook.bids:
                for bid in orderbook.bids:
                    orderbook_data['bids'].append({
                        'price': float(bid.price),
                        'size': float(bid.size)
                    })
            if orderbook.asks:
                for ask in orderbook.asks:
                    orderbook_data['asks'].append({
                        'price': float(ask.price),
                        'size': float(ask.size)
                    })
            # Sort bids descending, asks ascending
            orderbook_data['bids'].sort(key=lambda x: x['price'], reverse=True)
            orderbook_data['asks'].sort(key=lambda x: x['price'])
        
        return JSONResponse(orderbook_data)
    except Exception as e:
        print(f"[ERROR] Error fetching orderbook for token {token_id}: {e}")
        return JSONResponse({'bids': [], 'asks': [], 'error': str(e)})

