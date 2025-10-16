# Polymarket Activity Dashboard (WebSocket Edition)

A real-time FastAPI dashboard that tracks your Polymarket account activity using WebSocket connections to the Polymarket user channel. No more REST API rate limits!

## 🚀 Features

- 📡 **Real-time WebSocket connection** to Polymarket user channel
- 📊 **Live tracking** of all order states:
  - Open orders
  - Filled orders
  - Cancelled orders
  - Trade history
- 🔄 **Auto-reconnection** with exponential backoff
- 🎨 **Beautiful, modern UI** with live status indicators
- 📈 **Real-time statistics** dashboard
- ⚡ **No REST API rate limits** - pure WebSocket streaming

## 📋 How It Works

The dashboard connects to Polymarket's WebSocket user channel and:

1. **Authenticates** using your API credentials
2. **Subscribes** to all user events (orders, trades, matches)
3. **Tracks state** in memory:
   - When an order is `LIVE` → added to open orders
   - When an order is `FILLED/MATCHED` → moved to filled orders
   - When an order is `CANCELLED` → moved to cancelled orders
   - All trades are logged
4. **Updates UI** automatically every 10 seconds

## 🛠️ Setup

### 1. Create and activate virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Make sure your `.env` file contains:

```env
PRIVATE_KEY=your_private_key_here
PUBLIC_KEY=your_public_key_here
API_KEY=your_api_key_here
API_SECRET=your_api_secret_here
API_PASSPHRASE=your_api_passphrase_here
HOST=https://clob.polymarket.com
CHAIN_ID=137
```

**Important:** All fields are required for WebSocket authentication!

### 4. Run the application

```bash
uvicorn app.main:app --reload
```

The dashboard will be available at: **http://localhost:8000**

## 🔌 WebSocket Connection

The app automatically:
- Connects to `wss://ws-subscriptions-clob.polymarket.com/ws/user`
- Authenticates with your API credentials
- Subscribes to all user events
- Reconnects automatically if disconnected

Check the terminal for connection logs:
- `🔌 Connecting to Polymarket WebSocket...`
- `🔐 Authentication message sent`
- `📨 Received: order` (or `trade`, `match`)
- `✅ WebSocket manager started`

## 📊 API Endpoints

- `GET /` - Main dashboard page (HTML)
- `GET /health` - Health check with WebSocket status (JSON)
- `GET /api/data` - All tracked data (JSON)
- `GET /api/orders/open` - Open orders only (JSON)
- `GET /api/orders/filled` - Filled orders only (JSON)
- `GET /api/orders/cancelled` - Cancelled orders only (JSON)
- `GET /api/trades` - Trade history (JSON)

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│         FastAPI Application             │
│  (app/main.py)                          │
│  - Starts WebSocket manager on startup  │
│  - Stops it gracefully on shutdown      │
└──────────────┬──────────────────────────┘
               │
               ├─────────────────────────────┐
               │                             │
      ┌────────▼────────┐          ┌─────────▼────────┐
      │  Routes         │          │  WebSocket       │
      │  (dashboard.py) │◄─────────┤  Manager         │
      │                 │          │  (websocket_     │
      │ - Renders UI    │          │   manager.py)    │
      │ - API endpoints │          │                  │
      └─────────────────┘          │ - WS connection  │
                                   │ - Message handler│
                                   │ - Order tracker  │
                                   │ - Auto-reconnect │
                                   └──────────────────┘
                                            │
                                            │
                                            ▼
                              Polymarket WebSocket API
                        wss://ws-subscriptions-clob...
```

## 🔍 Message Types

The dashboard processes these WebSocket message types:

### Order Messages
```json
{
  "type": "order",
  "data": {
    "id": "order_id",
    "status": "LIVE|FILLED|MATCHED|CANCELLED",
    "side": "BUY|SELL",
    "price": "0.50",
    "size": "100",
    ...
  }
}
```

### Trade Messages
```json
{
  "type": "trade",
  "data": {
    "id": "trade_id",
    "side": "BUY|SELL",
    "price": "0.50",
    "size": "100",
    ...
  }
}
```

### Match Messages
```json
{
  "type": "match",
  "data": {
    "order_id": "...",
    "matched_size": "50",
    ...
  }
}
```

## 🧪 Development

### Run with auto-reload
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### View logs
The terminal will show:
- WebSocket connection status
- Incoming message types
- Order state transitions
- Any errors or reconnection attempts

## 🐛 Troubleshooting

### WebSocket won't connect
- ✅ Check API credentials in `.env`
- ✅ Ensure all credentials are correct (key, secret, passphrase)
- ✅ Check terminal for error messages

### No data showing
- ✅ Make sure you have active orders/trades
- ✅ Check `/health` endpoint for WebSocket status
- ✅ Place a test order on Polymarket to trigger events

### Connection keeps dropping
- ✅ Check your internet connection
- ✅ The manager auto-reconnects every 5 seconds
- ✅ Check Polymarket API status

## 📦 Technology Stack

- **FastAPI** - Modern Python web framework
- **WebSockets** - Real-time bidirectional communication
- **py-clob-client** - Polymarket CLOB utilities
- **Jinja2** - Template engine for HTML rendering
- **Uvicorn** - ASGI server

## 🔒 Security Notes

- Keep your `PRIVATE_KEY` and API credentials secure
- Never share your `.env` file
- The WebSocket connection is authenticated with your API credentials
- All connections use secure WSS (WebSocket Secure)

## 📝 License

MIT

## 🎯 Future Enhancements

- [ ] Persistent storage (SQLite/PostgreSQL)
- [ ] Historical data charts
- [ ] Push notifications for fills/cancellations
- [ ] Export to CSV
- [ ] Mobile-responsive design improvements
- [ ] Dark mode toggle

---

Built with ❤️ using Polymarket CLOB API
