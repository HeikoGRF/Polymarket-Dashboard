from dataclasses import dataclass
import os
from dotenv import load_dotenv
from web3 import Web3
import json

# Load environment variables from .env file
load_dotenv()

NegRiskAdapterABI = """[{"inputs":[{"internalType":"bytes32","name":"_conditionId","type":"bytes32"},{"internalType":"uint256","name":"_amount","type":"uint256"}],"name":"splitPosition","outputs":[],"stateMutability":"nonpayable","type":"function"},{"inputs":[{"internalType":"bytes32","name":"_conditionId","type":"bytes32"},{"internalType":"uint256","name":"_amount","type":"uint256"}],"name":"mergePositions","outputs":[],"stateMutability":"nonpayable","type":"function"}]"""
ConditionalTokenABI = """[{"constant":"false","inputs":[{"name":"collateralToken","type":"address"},{"name":"parentCollectionId","type":"bytes32"},{"name":"CONDITION_ID","type":"bytes32"},{"name":"partition","type":"uint256[]"},{"name":"amount","type":"uint256"}],"name":"splitPosition","outputs":[],"payable":"false","stateMutability":"nonpayable","type":"function"},{"constant":"false","inputs":[{"name":"collateralToken","type":"address"},{"name":"parentCollectionId","type":"bytes32"},{"name":"CONDITION_ID","type":"bytes32"},{"name":"partition","type":"uint256[]"},{"name":"amount","type":"uint256"}],"name":"mergePositions","outputs":[],"payable":"false","stateMutability":"nonpayable","type":"function"}]"""
ERC20ABI = """[{"constant":true,"inputs":[{"name":"_owner","type":"address"}],"name":"balanceOf","outputs":[{"name":"balance","type":"uint256"}],"payable":false,"stateMutability":"view","type":"function"},{"constant":false,"inputs":[{"name":"_spender","type":"address"},{"name":"_value","type":"uint256"}],"name":"approve","outputs":[{"name":"success","type":"bool"}],"payable":false,"stateMutability":"nonpayable","type":"function"},{"constant":true,"inputs":[{"name":"_owner","type":"address"},{"name":"_spender","type":"address"}],"name":"allowance","outputs":[{"name":"remaining","type":"uint256"}],"payable":false,"stateMutability":"view","type":"function"}]"""


@dataclass
class ContractConfig:
    neg_risk_adapter: str
    conditional_tokens: str
    collateral: str


def get_contract_config(chainID: int) -> ContractConfig:
    """
    Get the contract configuration for the chain
    """

    CONFIG = {
        137: ContractConfig(
            neg_risk_adapter="0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296",
            collateral="0x2791Bca1f2de4661ED88A30C99A7a9449Aa84174",
            conditional_tokens="0x4D97DCd97eC945f40cF65F87097ACe5EA0476045",
        ),
        80002: ContractConfig(
            neg_risk_adapter="",
            collateral="0x9c4e1703476e875070ee25b56a58b008cfb8fa78",
            conditional_tokens="0x69308FB512518e39F9b16112fA8d994F4e2Bf8bB",
        ),
    }

    return CONFIG.get(chainID)

### Configuration -> Load from .env
ADDRESS = os.getenv("PUBLIC_KEY")
PK = os.getenv("PRIVATE_KEY")
RPC_URL = os.getenv("RPC_URL", "https://polygon-rpc.com")
CHAIN_ID = int(os.getenv("CHAIN_ID", "137"))
CONTRACTS = get_contract_config(CHAIN_ID)
CONDITION_ID = "0x929855116dad00041bc12abd97820f4a2477c8424aeae13b81f326c0df1d92ba"
IS_NEG_RISK_MARKET = False

# other
AMOUNT = 50000000
GAS_FEE_LIMIT = 3000000


w3 = Web3(Web3.HTTPProvider(RPC_URL))

# For Polygon (POA chain), we need to handle extra data
try:
    # web3.py v6+
    from web3.middleware import ExtraDataToPOAMiddleware
    w3.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0)
except ImportError:
    # web3.py v5
    from web3.middleware import geth_poa_middleware
    w3.middleware_onion.inject(geth_poa_middleware, layer=0)


def main():
    neg_risk_adapter = w3.eth.contract(
        address=CONTRACTS.neg_risk_adapter, abi=json.loads(NegRiskAdapterABI)
    )
    conditional_tokens = w3.eth.contract(
        address=CONTRACTS.conditional_tokens, abi=json.loads(ConditionalTokenABI)
    )
    
    # Set allowance before splitting if needed
    set_allowance(
        spender=CONTRACTS.conditional_tokens if not IS_NEG_RISK_MARKET else CONTRACTS.neg_risk_adapter,
        amount=AMOUNT
    )
    
    #split_position(neg_risk_adapter, conditional_tokens)
    merge_positions(neg_risk_adapter, conditional_tokens)


def set_allowance(spender, amount):
    """Set token allowance for the contract to spend collateral"""
    collateral_contract = w3.eth.contract(
        address=CONTRACTS.collateral, abi=json.loads(ERC20ABI)
    )
    
    # Check current allowance
    current_allowance = collateral_contract.functions.allowance(
        ADDRESS, spender
    ).call()
    
    if current_allowance < amount:
        print(f"Setting allowance for {spender} to spend {amount} USDC")
        nonce = w3.eth.get_transaction_count(ADDRESS)
        
        # Build and send the approve transaction
        transaction = collateral_contract.functions.approve(
            spender, amount
        ).build_transaction(
            {
                "chainId": CHAIN_ID,
                "gas": 100000,  # Lower gas for simple approve tx
                "from": ADDRESS,
                "nonce": nonce,
            }
        )
        
        signed_txn = w3.eth.account.sign_transaction(transaction, private_key=PK)
        tx_hash = w3.to_hex(w3.keccak(signed_txn.raw_transaction))
        tx = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
        receipt = w3.eth.wait_for_transaction_receipt(tx, 600)
        print(f"Allowance set: {tx_hash}")
        return receipt
    else:
        print(f"Allowance already sufficient: {current_allowance}")
        return None


def split_position(neg_risk_adapter, conditional_tokens):
    nonce = w3.eth.get_transaction_count(ADDRESS)

    if IS_NEG_RISK_MARKET:
        transaction = neg_risk_adapter.functions.splitPosition(
            CONDITION_ID, AMOUNT # amount in USDC?
        ).build_transaction(
            {
                "chainId": CHAIN_ID,
                "gas": GAS_FEE_LIMIT,
                "from": ADDRESS,
                "nonce": nonce,
            }
        )
    else:
        transaction = conditional_tokens.functions.splitPosition(
            CONTRACTS.collateral,
            Web3.to_bytes(hexstr="0x0000000000000000000000000000000000000000000000000000000000000000"),
            Web3.to_bytes(hexstr=CONDITION_ID),
            [1, 2],
            AMOUNT, # amount in USDC?
        ).build_transaction(
            {
                "chainId": CHAIN_ID,
                "gas": GAS_FEE_LIMIT,
                "from": ADDRESS,
                "nonce": nonce,
            }
        )

    signed_txn = w3.eth.account.sign_transaction(transaction, private_key=PK)
    tx_hash = w3.to_hex(w3.keccak(signed_txn.raw_transaction))
    tx = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx, 600)
    print("Split position " + tx_hash)
    return receipt


def merge_positions(neg_risk_adapter, conditional_tokens):
    nonce = w3.eth.get_transaction_count(ADDRESS)

    if IS_NEG_RISK_MARKET:
        transaction = neg_risk_adapter.functions.mergePositions(
            CONDITION_ID, AMOUNT
        ).build_transaction(
            {
                "chainId": CHAIN_ID,
                "gas": GAS_FEE_LIMIT,
                "from": ADDRESS,
                "nonce": nonce,
            }
        )
    else:
        transaction = conditional_tokens.functions.mergePositions(
            CONTRACTS.collateral,
            Web3.to_bytes(hexstr="0x0000000000000000000000000000000000000000000000000000000000000000"),
            Web3.to_bytes(hexstr=CONDITION_ID),
            [1, 2],
            AMOUNT,
        ).build_transaction(
            {
                "chainId": CHAIN_ID,
                "gas": GAS_FEE_LIMIT,
                "from": ADDRESS,
                "nonce": nonce,
            }
        )

    signed_txn = w3.eth.account.sign_transaction(transaction, private_key=PK)
    tx_hash = w3.to_hex(w3.keccak(signed_txn.raw_transaction))
    tx = w3.eth.send_raw_transaction(signed_txn.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx, 600)
    print("Merge positions " + tx_hash)
    return receipt


main()