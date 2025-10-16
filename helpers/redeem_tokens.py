"""
Redeem all redeemable tokens from resolved markets
Docs: https://docs.polymarket.com/developers/CTF/redeem
"""
import os
import requests
from dotenv import load_dotenv
from web3 import Web3
from eth_account import Account

# Load environment variables
load_dotenv()

# Configuration
PRIVATE_KEY = os.getenv("PRIVATE_KEY")
PUBLIC_KEY = os.getenv("PUBLIC_KEY")
RPC_URL = os.getenv("RPC_URL", "https://polygon-rpc.com")

# Polymarket CTF Contract (on Polygon)
CTF_CONTRACT_ADDRESS = "0x4D97DCd97eC945f40cF65F87097ACe5EA0476045"
USDC_ADDRESS = "0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174"  # USDC on Polygon

# CTF Contract ABI (minimal - only redeemPositions function)
CTF_ABI = [
    {
        "inputs": [
            {"internalType": "contract IERC20", "name": "collateralToken", "type": "address"},
            {"internalType": "bytes32", "name": "parentCollectionId", "type": "bytes32"},
            {"internalType": "bytes32", "name": "conditionId", "type": "bytes32"},
            {"internalType": "uint256[]", "name": "indexSets", "type": "uint256[]"}
        ],
        "name": "redeemPositions",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    }
]

def get_redeemable_positions():
    """Fetch redeemable positions from Data API"""
    url = "https://data-api.polymarket.com/positions"
    params = {
        "user": PUBLIC_KEY,
        "limit": 500,  # Maximum allowed by API
        "sortBy": "CURRENT",
        "sortDirection": "DESC",
        "sizeThreshold": 0  # Show all positions including small ones
    }
    
    try:
        print(f"   Requesting: {url}")
        print(f"   Params: {params}")
        response = requests.get(url, params=params)
        print(f"   Status: {response.status_code}")
        response.raise_for_status()
        all_positions = response.json()
        print(f"✅ Found {len(all_positions)} total position(s)")
        
        # Filter for redeemable positions with value > 0
        redeemable_positions = [
            p for p in all_positions 
            if p.get('redeemable', False) and p.get('currentValue', 0) >= 0
        ]
        print(f"   {len(redeemable_positions)} positions are redeemable with value > $0")
        
        return redeemable_positions
    except Exception as e:
        print(f"❌ Error fetching positions: {e}")
        import traceback
        traceback.print_exc()
        return []


def redeem_position(w3, ctf_contract, account, position):
    """Redeem a single position"""
    condition_id = position.get("conditionId")
    title = position.get("title", "Unknown")
    size = position.get("size", 0)
    
    print(f"\n🔄 Redeeming: {title}")
    print(f"   Condition ID: {condition_id}")
    print(f"   Size: {size}")
    
    try:
        # Convert condition ID to bytes32
        condition_id_bytes = Web3.to_bytes(hexstr=condition_id)
        
        # Parent collection ID is null (0x0) for Polymarket
        parent_collection_id = b'\x00' * 32
        
        # Index sets: [1, 2] represents both outcomes (Yes|No)
        # This redeems all positions in the condition
        index_sets = [1, 2]
        
        # Build transaction
        tx_function = ctf_contract.functions.redeemPositions(
            USDC_ADDRESS,
            parent_collection_id,
            condition_id_bytes,
            index_sets
        )
        
        # Estimate gas
        try:
            gas_estimate = tx_function.estimate_gas({'from': account.address})
            gas_limit = int(gas_estimate * 1.2)  # Add 20% buffer
        except Exception as e:
            print(f"   ⚠️  Could not estimate gas: {e}")
            gas_limit = 300000  # Fallback
        
        tx = tx_function.build_transaction({
            'from': account.address,
            'nonce': w3.eth.get_transaction_count(account.address),
            'gas': gas_limit,
            'gasPrice': w3.eth.gas_price,
        })
        
        # Sign transaction
        signed_tx = account.sign_transaction(tx)
        
        # Send transaction
        tx_hash = w3.eth.send_raw_transaction(signed_tx.raw_transaction)
        print(f"   📤 Transaction sent: {tx_hash.hex()}")
        
        # Wait for confirmation
        print(f"   ⏳ Waiting for confirmation...")
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)
        
        if receipt['status'] == 1:
            print(f"   ✅ Redeemed successfully!")
            print(f"   🔗 https://polygonscan.com/tx/{tx_hash.hex()}")
            return True
        else:
            print(f"   ❌ Transaction failed")
            return False
            
    except Exception as e:
        print(f"   ❌ Error redeeming position: {e}")
        return False


def main():
    """Main function to redeem all redeemable tokens"""
    print("🎲 Polymarket Token Redemption Tool")
    print("=" * 50)
    
    # Validate environment variables
    if not PRIVATE_KEY or not PUBLIC_KEY:
        print("❌ Error: PRIVATE_KEY and PUBLIC_KEY must be set in .env")
        return
    
    # Initialize Web3
    print(f"\n🔌 Connecting to Polygon RPC: {RPC_URL}")
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    
    if not w3.is_connected():
        print("❌ Error: Could not connect to Polygon network")
        return
    
    print(f"✅ Connected to Polygon (Chain ID: {w3.eth.chain_id})")
    
    # Initialize account
    account = Account.from_key(PRIVATE_KEY)
    print(f"👛 Wallet: {account.address}")
    
    # Get USDC balance
    balance = w3.eth.get_balance(account.address)
    balance_eth = w3.from_wei(balance, 'ether')
    print(f"💰 MATIC Balance: {balance_eth:.4f} MATIC")
    
    if balance == 0:
        print("⚠️  Warning: No MATIC for gas fees!")
    
    # Initialize CTF contract
    ctf_contract = w3.eth.contract(
        address=Web3.to_checksum_address(CTF_CONTRACT_ADDRESS),
        abi=CTF_ABI
    )
    
    # Fetch redeemable positions
    print(f"\n📊 Fetching redeemable positions for {PUBLIC_KEY}...")
    positions = get_redeemable_positions()
    
    if not positions:
        print("\n✨ No redeemable positions found!")
        return
    
    # Display positions
    print(f"\n{'=' * 50}")
    print("Redeemable Positions:")
    for i, pos in enumerate(positions, 1):
        print(f"{i}. {pos.get('title', 'Unknown')}")
        print(f"   Outcome: {pos.get('outcome', 'N/A')}")
        print(f"   Size: {pos.get('size', 0)}")
        print(f"   Current Value: ${pos.get('currentValue', 0):.2f}")
    
    print(f"\n{'=' * 50}")
    
    # Ask for confirmation
    confirm = input(f"\n🔔 Redeem all {len(positions)} position(s)? (yes/no): ").lower()
    
    if confirm != 'yes':
        print("❌ Redemption cancelled")
        return
    
    # Redeem each position
    print(f"\n🚀 Starting redemption process...")
    success_count = 0
    
    for position in positions:
        if redeem_position(w3, ctf_contract, account, position):
            success_count += 1
    
    # Summary
    print(f"\n{'=' * 50}")
    print(f"✅ Redemption complete!")
    print(f"   Success: {success_count}/{len(positions)}")
    print(f"   Failed: {len(positions) - success_count}/{len(positions)}")
    print(f"{'=' * 50}")


if __name__ == "__main__":
    main()

