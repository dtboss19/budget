import requests
from typing import Dict, List, Optional
import json
from dataclasses import dataclass
from datetime import datetime
import time

@dataclass
class TokenBalance:
    token_address: str
    amount: float
    symbol: str = ""
    price_usd: float = 0.0
    value_usd: float = 0.0
    decimals: int = 0

@dataclass
class WalletBalance:
    address: str
    balances: List[TokenBalance]
    total_value_usd: float = 0.0
    last_updated: datetime = datetime.now()

class CryptoTracker:
    def __init__(self):
        # Jupiter Portfolio API
        self.JUPITER_PORTFOLIO_API = "https://station.jup.ag/api/portfolio"
        self.SOLANA_RPC = "https://rpc.helius.xyz/?api-key=15319266-f761-4f9e-b2d9-e1103b842864"
        
        # Initialize wallet addresses
        self.wallet_addresses = [
            "9HdTq94vWxSv69dNfTwUrxfrrMsxwpEHmHnBS8CiAaeC",
            "6Qaf8uCcYWkWb12FZYUhuqkae3np2WiaZCv7ic4PMf72",
            "CemYfvEaLJxGRGMUXZiqVXuqLYYnAJH589bSFZG8v6Ex",
            "BeYBZwxoUUWazCKn1wvuHjDYCw3xd3a76SSgRDMa7CKt",
            "ADSmqpe7xCZESKC3PzW2RbfGCzCkdyN9r87FL4jviN2k"
        ]
        
        # Token metadata with decimals (keeping this for reference)
        self.token_list = {
            "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN": {
                "symbol": "JUP",
                "name": "Jupiter",
                "decimals": 6
            },
            "So11111111111111111111111111111111111111112": {
                "symbol": "SOL",
                "name": "Solana",
                "decimals": 9
            },
            "zBTCug3er3tLyffELcvDNrKkCymbPWysGcWihESYfLg": {
                "symbol": "zBTC",
                "name": "Wrapped BTC (Zeta)",
                "decimals": 6
            },
            "Grass7B4RdKfBCjTKgSqnXkqjwiGvQyFbuSCUJr3XXjs": {
                "symbol": "GRASS",
                "name": "Grass",
                "decimals": 6
            },
            "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263": {
                "symbol": "BONK",
                "name": "Bonk",
                "decimals": 5
            },
            "MEFNBXixkEbait3xn9bkm8WsJzXtVsaJEn4c8Sam21u": {
                "symbol": "MEFS",
                "name": "MEFS Token",
                "decimals": 6
            },
            "oreoU2P8bN6jkk3jbaiVxYnG1dCXcYxwhwyK9jSybcp": {
                "symbol": "OREO",
                "name": "OREO",
                "decimals": 6
            }
        }

    def get_jupiter_portfolio(self, wallet_address: str) -> List[TokenBalance]:
        """Get portfolio data from Jupiter API"""
        try:
            url = f"{self.JUPITER_PORTFOLIO_API}/{wallet_address}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                balances = []
                
                # Process tokens from Jupiter portfolio
                if "tokens" in data:
                    print(f"\nFound {len(data['tokens'])} tokens in Jupiter portfolio for {wallet_address}")
                    
                    for token in data["tokens"]:
                        if token.get("uiAmount", 0) > 0:
                            mint = token.get("mint")
                            amount = float(token.get("uiAmount", 0))
                            price = float(token.get("price", 0))
                            value = float(token.get("value", 0))
                            symbol = token.get("symbol", mint[:8] + "...")
                            
                            print(f"Found {amount} {symbol} worth ${value:.2f}")
                            
                            balances.append(TokenBalance(
                                token_address=mint,
                                amount=amount,
                                symbol=symbol,
                                price_usd=price,
                                value_usd=value,
                                decimals=token.get("decimals", 0)
                            ))
                
                return balances
            else:
                print(f"Error response from Jupiter for {wallet_address}: {response.text}")
                return []
        except Exception as e:
            print(f"Error fetching Jupiter portfolio for wallet {wallet_address}: {str(e)}")
            return []

    def get_staked_sol_balance(self, wallet_address: str) -> Optional[TokenBalance]:
        """Get staked SOL balance using RPC"""
        try:
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0"
            }
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "getStakeAccounts",
                "params": [wallet_address]
            }
            
            response = requests.post(self.SOLANA_RPC, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "result" in data and "value" in data["result"]:
                    total_staked = 0.0
                    
                    for stake_account in data["result"]["value"]:
                        if stake_account.get("status") == "active":
                            lamports = float(stake_account.get("lamports", 0))
                            total_staked += lamports / 1e9  # Convert to SOL
                    
                    if total_staked > 0:
                        print(f"Found {total_staked:.4f} staked SOL in {wallet_address}")
                        return TokenBalance(
                            token_address="staked_sol",
                            amount=total_staked,
                            symbol="Staked SOL",
                            price_usd=0.0,  # Will be updated later
                            value_usd=0.0,
                            decimals=9
                        )
            return None
        except Exception as e:
            print(f"Error fetching staked balance for wallet {wallet_address}: {str(e)}")
            return None

    def update_wallet_balances(self) -> List[WalletBalance]:
        """Update balances for all tracked wallets"""
        wallet_balances = []
        
        for address in self.wallet_addresses:
            print(f"\nProcessing wallet: {address}")
            
            # Get Jupiter portfolio data
            token_balances = self.get_jupiter_portfolio(address)
            
            # Get staked SOL balance
            staked_balance = self.get_staked_sol_balance(address)
            if staked_balance:
                # Get SOL price from existing Jupiter data
                sol_price = next(
                    (token.price_usd for token in token_balances 
                     if token.symbol.upper() == "SOL"),
                    0.0
                )
                staked_balance.price_usd = sol_price
                staked_balance.value_usd = staked_balance.amount * sol_price
                token_balances.append(staked_balance)
            
            # Calculate total value
            total_value = sum(balance.value_usd for balance in token_balances)
            
            wallet_balances.append(WalletBalance(
                address=address,
                balances=token_balances,
                total_value_usd=total_value,
                last_updated=datetime.now()
            ))
        
        return wallet_balances

    def get_total_investment_value(self) -> float:
        """Get total value across all wallets"""
        try:
            balances = self.update_wallet_balances()
            total = sum(wallet.total_value_usd for wallet in balances)
            print(f"\nCalculated total value: ${total:,.2f}")
            return total
        except Exception as e:
            print(f"Error calculating total investment value: {str(e)}")
            return 0.0

    def get_detailed_balances(self) -> List[WalletBalance]:
        """Get detailed balance information for all wallets"""
        try:
            return self.update_wallet_balances()
        except Exception as e:
            print(f"Error getting detailed balances: {str(e)}")
            return []

# Example usage:
if __name__ == "__main__":
    tracker = CryptoTracker()
    
    print("\nFetching wallet balances and token prices...")
    balances = tracker.get_detailed_balances()
    
    print("\n=== Detailed Balance Report ===")
    for wallet in balances:
        print(f"\nWallet: {wallet.address}")
        print(f"Total Value: ${wallet.total_value_usd:,.2f}")
        if wallet.balances:
            print("Token Balances:")
            for token in wallet.balances:
                print(f"  {token.symbol}: {token.amount:,.4f} @ ${token.price_usd:,.4f} = ${token.value_usd:,.2f}")
        else:
            print("No token balances found") 