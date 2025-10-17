# Polymarket Activity Dashboard

A real-time dashboard for tracking your Polymarket account activity, orders, trades, and positions. Built with FastAPI and WebSocket connections for instant updates.

## Features

- **Real-time Order Tracking**: Live updates of open, filled, and cancelled orders
- **Position Management**: View current positions with PnL calculations
- **Orderbook Visualization**: Interactive orderbook display for any market
- **Portfolio Overview**: Wallet balance, total portfolio value, and performance metrics
- **Market Lookup**: Search markets by token ID with live orderbook data
- **Professional UI**: Clean, modern interface with responsive design

## Prerequisites

- Python 3.8+
- Polymarket API credentials
- Polygon RPC URL (optional, for wallet balance)

## Installation

1. **Clone the repository:**
```bash
   git clone <your-repo-url>
   cd Dashboard
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Set up environment variables:**
   Create a `.env` file in the root directory with your Polymarket credentials:
```env
PRIVATE_KEY=your_private_key_here
PUBLIC_KEY=your_public_key_here
API_KEY=your_api_key_here
API_SECRET=your_api_secret_here
API_PASSPHRASE=your_api_passphrase_here
HOST=https://clob.polymarket.com
   RPC_URL=your_polygon_rpc_url_here
```

## Usage

### Starting the Dashboard

1. **Run the application:**
```bash
   python -m app.main
   ```

2. **Access the dashboard:**
   Open your browser and navigate to `http://localhost:8000`

### Dashboard Features

#### Portfolio Overview
- **Wallet Balance**: Your USDC balance
- **Positions Value**: Total value of all positions
- **Total Portfolio Value**: Wallet + positions
- **P&L**: Profit/loss with percentage

#### Order Management
- **Open Orders**: Currently active orders with real-time updates
- **Filled Orders**: Recently completed orders
- **Cancelled Orders**: Recently cancelled orders
- **Trades**: Recent trade activity

#### Position Tracking
- **Current Positions**: All your market positions
- **Expandable Orderbooks**: Click the expand button to view orderbook for any position
- **Position Details**: Size, value, PnL, and market information

#### Market Lookup
- **Token ID Search**: Enter any `clubTokenId` to view market information
- **Live Orderbook**: Real-time orderbook data for the searched market
- **Market Details**: Market name, slug, and token information

### Helper Scripts

The `helpers/` directory contains standalone scripts for common operations:

#### Order Management
```bash
# Place a limit order
python helpers/limit_order.py <asset_id> <side> <size> <price>
# Example: python helpers/limit_order.py 123456789 BUY 10.0 0.5

# Cancel an order
python helpers/cancel_order.py <order_id>
# Example: python helpers/cancel_order.py 0x485be5223be33859966a98ebf509dd13b9b40a122211025c0876282510f3e7af

# Get active orders
python helpers/get_active_orders.py
```

#### Market Operations
```bash
# Get market info by slug
python helpers/get_market_via_slug.py <slug>
# Example: python helpers/get_market_via_slug.py will-trump-win-2024

# Sell market position
python helpers/sell_market.py <asset_id> <size> [price]
# Example: python helpers/sell_market.py 123456789 10.0 0.5
```

#### Token Operations
```bash
# Redeem tokens
python helpers/redeem_tokens.py <token_id> <amount>
# Example: python helpers/redeem_tokens.py 123456789 10.0

# Split tokens
python helpers/split_merge.py split <token_id> <amount>
# Example: python helpers/split_merge.py split 123456789 10.0

# Merge tokens
python helpers/split_merge.py merge <token_id> <amount>
# Example: python helpers/split_merge.py merge 123456789 10.0
```

## API Endpoints

The dashboard provides several API endpoints:

- `GET /` - Main dashboard page
- `GET /health` - Health check endpoint
- `GET /api/data` - WebSocket data (orders, trades, stats)
- `GET /api/positions` - Current positions
- `GET /api/positions/refresh` - Force refresh positions
- `GET /api/orderbook/{token_id}` - Orderbook for specific token
- `GET /api/market/token/{token_id}` - Market info by token ID

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `PRIVATE_KEY` | Your wallet private key | Yes |
| `PUBLIC_KEY` | Your wallet public key | Yes |
| `API_KEY` | Polymarket API key | Yes |
| `API_SECRET` | Polymarket API secret | Yes |
| `API_PASSPHRASE` | Polymarket API passphrase | Yes |
| `HOST` | Polymarket CLOB host | No (default: https://clob.polymarket.com) |
| `RPC_URL` | Polygon RPC URL for wallet balance | No |

### Update Intervals

- **Positions**: Updated every 5 seconds
- **Orders**: Updated every 1 second
- **Orderbook Lookup**: Updated every 1 second
- **Dashboard Data**: Updated every 1 second

## Troubleshooting

### Common Issues

1. **WebSocket Connection Failed**
   - Check your API credentials
   - Ensure your API key has the necessary permissions
   - Verify your network connection

2. **Orders Not Updating**
   - Check if your API credentials are correct
   - Verify the order status in Polymarket
   - Check the browser console for errors

3. **Positions Not Loading**
   - Ensure your `PUBLIC_KEY` is correct
   - Check if you have any positions
   - Verify the Data API is accessible

4. **Wallet Balance Not Showing**
   - Provide a valid `RPC_URL` in your `.env` file
   - Ensure your wallet has USDC tokens

### Debug Mode

Enable debug logging by checking the browser console for detailed error messages and API responses.

## Development

### Project Structure

```
Dashboard/
├── app/
│   ├── clients/
│   │   └── polymarket.py      # Polymarket API client
│   ├── routes/
│   │   └── dashboard.py       # API routes
│   ├── services/
│   │   ├── positions_service.py    # Positions management
│   │   └── websocket_manager.py    # WebSocket handling
│   ├── templates/
│   │   └── dashboard.html     # Main dashboard template
│   ├── config.py              # Configuration
│   └── main.py               # FastAPI application
├── helpers/                   # Standalone helper scripts
├── requirements.txt          # Python dependencies
└── README.md                # This file
```

### Adding New Features

1. **New API Endpoints**: Add routes in `app/routes/dashboard.py`
2. **New Services**: Create services in `app/services/`
3. **New Helper Scripts**: Add scripts in `helpers/`
4. **UI Changes**: Modify `app/templates/dashboard.html`

## Security Notes

- Never commit your `.env` file to version control
- Keep your private keys secure
- Use environment variables for all sensitive data
- Regularly rotate your API credentials

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational and personal use. Please ensure compliance with Polymarket's terms of service.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the browser console for errors
3. Verify your API credentials
4. Check Polymarket's API documentation

## Changelog

### Version 2.0.0
- Real-time WebSocket integration
- Professional UI redesign
- Orderbook visualization
- Market lookup functionality
- Dynamic updates without page reloads
- Comprehensive helper scripts
- Improved error handling and logging