from statement_processor import StatementProcessor
from pathlib import Path
import pandas as pd
from collections import defaultdict

def process_year_statements(processor, year):
    """Process PayPal statements for a specific year"""
    total_invested = 0
    transactions_by_month = defaultdict(list)  # Store all transactions by month
    seen_transactions = set()  # Track unique transactions
    
    paypal_dir = Path(f"paypalstatement{year}")
    if paypal_dir.exists():
        print(f"\nProcessing {year} PayPal statements:")
        
        for file in sorted(paypal_dir.glob("*.pdf")) + sorted(paypal_dir.glob("*.PDF")):
            print(f"\nProcessing {file.name}:")
            df = processor.process_paypal_statement(str(file))
            
            if not df.empty:
                # Convert dates and sort transactions
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date')
                
                # Group transactions by month, avoiding duplicates
                for _, row in df.iterrows():
                    date_str = row['date'].strftime('%m/%d/%Y')
                    amount = row['amount']
                    
                    # Create unique transaction identifier
                    trans_key = (date_str, amount)
                    
                    # Skip if we've seen this transaction before
                    if trans_key in seen_transactions:
                        continue
                    
                    seen_transactions.add(trans_key)
                    month_key = row['date'].strftime('%Y-%m')
                    transactions_by_month[month_key].append({
                        'date': date_str,
                        'amount': amount
                    })
    
    # Calculate monthly totals and overall total
    monthly_totals = {}
    for month in sorted(transactions_by_month.keys()):
        transactions = transactions_by_month[month]
        month_total = sum(t['amount'] for t in transactions)
        monthly_totals[month] = month_total
        total_invested += month_total
    
    return total_invested, monthly_totals, transactions_by_month

def test_paypal_coinbase_transactions():
    """Test PayPal statement processing for outgoing Coinbase transactions"""
    processor = StatementProcessor()
    
    # Process both years
    total_2024, monthly_2024, transactions_2024 = process_year_statements(processor, 2024)
    total_2025, monthly_2025, transactions_2025 = process_year_statements(processor, 2025)
    
    # Print detailed breakdown for each year
    for year, transactions_by_month in [('2024', transactions_2024), ('2025', transactions_2025)]:
        print(f"\n=== {year} Monthly Breakdown ===")
        year_total = 0
        
        for month in sorted(transactions_by_month.keys()):
            transactions = transactions_by_month[month]
            month_total = sum(t['amount'] for t in transactions)
            year_total += month_total
            
            print(f"\n{month} Transactions:")
            for t in sorted(transactions, key=lambda x: x['date']):
                print(f"  {t['date']}: ${t['amount']:.2f}")
            print(f"{month} Total: ${month_total:.2f}")
        
        print(f"\n{year} Total Investment: ${year_total:.2f}")
    
    # Calculate and print grand total
    grand_total = total_2024 + total_2025
    
    print("\n=== Overall Summary ===")
    print(f"2024 Total: ${total_2024:.2f}")
    print(f"2025 Total: ${total_2025:.2f}")
    print(f"Combined Total: ${grand_total:.2f}")
    
    # Calculate and print average monthly investment
    all_months = set(transactions_2024.keys()) | set(transactions_2025.keys())
    if all_months:
        avg_monthly = grand_total / len(all_months)
        print(f"Average Monthly Investment: ${avg_monthly:.2f}")

if __name__ == "__main__":
    test_paypal_coinbase_transactions() 