import aiohttp
from typing import List, Dict, Any, Optional
from web3 import Web3
from ..config import SETTINGS


class PositionsService:
    """Service to fetch current positions from Polymarket Data API"""
    
    def __init__(self):
        self.base_url = "https://data-api.polymarket.com"
        self.positions: List[Dict[str, Any]] = []
        self.wallet_balance: float = 0.0  # USDC balance in wallet
        self.last_fetch_error: Optional[str] = None
    
    async def fetch_wallet_balance(self) -> float:
        """Fetch USDC balance from wallet using Web3"""
        if not SETTINGS.public_key or not SETTINGS.rpc_url:
            return 0.0
        
        try:
            # USDC contract on Polygon
            USDC_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"
            USDC_DECIMALS = 6
            
            # Minimal ERC20 ABI for balanceOf
            ERC20_ABI = [
                {
                    "constant": True,
                    "inputs": [{"name": "_owner", "type": "address"}],
                    "name": "balanceOf",
                    "outputs": [{"name": "balance", "type": "uint256"}],
                    "type": "function"
                }
            ]
            
            w3 = Web3(Web3.HTTPProvider(SETTINGS.rpc_url))
            usdc_contract = w3.eth.contract(
                address=Web3.to_checksum_address(USDC_ADDRESS),
                abi=ERC20_ABI
            )
            
            balance_raw = usdc_contract.functions.balanceOf(
                Web3.to_checksum_address(SETTINGS.public_key)
            ).call()
            
            # Convert from smallest unit to USDC (6 decimals)
            balance_usdc = balance_raw / (10 ** USDC_DECIMALS)
            self.wallet_balance = balance_usdc
            print(f"💰 Wallet USDC balance: ${balance_usdc:.2f}")
            return balance_usdc
            
        except Exception as e:
            print(f"⚠️ Error fetching wallet balance: {e}")
            self.wallet_balance = 0.0
            return 0.0
    
    async def fetch_positions(self) -> List[Dict[str, Any]]:
        """
        Fetch current positions for the user
        Docs: https://docs.polymarket.com/api-reference/core/get-current-positions-for-a-user
        """
        if not SETTINGS.public_key:
            self.last_fetch_error = "No PUBLIC_KEY configured"
            return []
        
        try:
            url = f"{self.base_url}/positions"
            params = {
                "user": SETTINGS.public_key,
                "limit": 100,
                "sortBy": "CURRENT",
                "sortDirection": "DESC",
                "sizeThreshold": 0  # Show all positions including small ones
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        self.positions = data if isinstance(data, list) else []
                        self.last_fetch_error = None
                        print(f"✅ Fetched {len(self.positions)} positions from Data API")
                        
                        # Also fetch wallet balance
                        await self.fetch_wallet_balance()
                        
                        return self.positions
                    else:
                        error_text = await response.text()
                        self.last_fetch_error = f"HTTP {response.status}: {error_text}"
                        print(f"❌ Error fetching positions: {self.last_fetch_error}")
                        return []
        
        except Exception as e:
            self.last_fetch_error = str(e)
            print(f"❌ Exception fetching positions: {e}")
            return []
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """Get cached positions"""
        return self.positions
    
    def get_position_stats(self) -> Dict[str, Any]:
        """Calculate position statistics including wallet balance"""
        positions_value = sum(p.get("currentValue", 0) for p in self.positions) if self.positions else 0.0
        total_pnl = sum(p.get("cashPnl", 0) for p in self.positions) if self.positions else 0.0
        redeemable_count = sum(1 for p in self.positions if p.get("redeemable", False)) if self.positions else 0
        mergeable_count = sum(1 for p in self.positions if p.get("mergeable", False)) if self.positions else 0
        
        # Calculate weighted average percent PnL
        total_initial = sum(p.get("initialValue", 0) for p in self.positions) if self.positions else 0
        avg_percent_pnl = (total_pnl / total_initial * 100) if total_initial > 0 else 0
        
        # Total portfolio value = wallet + positions
        total_portfolio_value = self.wallet_balance + positions_value
        
        return {
            "total_positions": len(self.positions) if self.positions else 0,
            "wallet_balance": round(self.wallet_balance, 2),
            "positions_value": round(positions_value, 2),
            "total_portfolio_value": round(total_portfolio_value, 2),
            "total_pnl": round(total_pnl, 2),
            "total_percent_pnl": round(avg_percent_pnl, 2),
            "redeemable_count": redeemable_count,
            "mergeable_count": mergeable_count
        }


# Global instance
positions_service = PositionsService()

