import pandas as pd
from pathlib import Path
from statement_processor import StatementProcessor
import re
import pdfplumber
from collections import defaultdict

def test_bank_statement_processing(pdf_path):
    """Test function to process bank statements and display detailed output"""
    print(f"\nProcessing: {pdf_path}")
    print("-" * 80)
    
    try:
        processor = StatementProcessor()
        df = processor.process_bank_statement(pdf_path)
        
        if not df.empty:
            print(f"\nFound {len(df)} transactions:")
            for _, row in df.iterrows():
                print(f"{row['date']} - {row['type'].upper()} ({row['section']}): {row['description']} (${row['amount']:.2f})")
            
            # Print summary statistics
            income_transactions = df[df['type'] == 'income']
            expense_transactions = df[df['type'] == 'expense']
            
            print(f"\nSummary for {pdf_path}:")
            print(f"Total transactions: {len(df)}")
            print(f"Income transactions: {len(income_transactions)}")
            print(f"Expense transactions: {len(expense_transactions)}")
            print(f"Total income: ${income_transactions['amount'].sum():.2f}")
            print(f"Total expenses: ${expense_transactions['amount'].abs().sum():.2f}")
            
            # Debug: Print all potential income transactions that weren't caught
            print("\nPotential missed income transactions:")
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages[1:]:  # Skip first page
                    text = page.extract_text()
                    lines = text.split('\n')
                    for line in lines:
                        # Look for lines that start with a date
                        date_match = re.match(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})', line)
                        if date_match:
                            # Look for potential income patterns
                            if any(pattern in line for pattern in [
                                'Electronic Deposit From UNIVERSITY OF ST',
                                'Electronic Deposit From ST THOMAS',
                                'Electronic Deposit From ST. THOMAS',
                                'Electronic Deposit From U OF ST',
                                'Electronic Deposit From U OF ST THOMAS',
                                'Electronic Deposit From UST'
                            ]):
                                print(f"Potential St. Thomas income line: {line}")
                                # Try to extract amount
                                amount_match = re.search(r'\$?\s*(\d{1,3}(?:,\d{3})*\.\d{2})', line)
                                if amount_match:
                                    amount = float(amount_match.group(1).replace(',', ''))
                                    print(f"Extracted amount: ${amount:.2f}")
        else:
            print("\nNo transactions found")
            
        return df
            
    except Exception as e:
        print(f"Error processing file: {str(e)}")
        import traceback
        print(traceback.format_exc())
        return pd.DataFrame()

def main():
    # Track unique transactions across all statements
    unique_transactions = set()
    monthly_totals = defaultdict(lambda: {'income': 0, 'expenses': 0, 'st_thomas_income': 0, 'st_thomas_deposits': []})
    
    # Process 2024 statements
    print("\nProcessing 2024 Statements:")
    print("=" * 80)
    bank_dir_2024 = Path("bankstatements2024")
    if bank_dir_2024.exists():
        for file in bank_dir_2024.glob("*.pdf"):
            df = test_bank_statement_processing(str(file))
            if not df.empty:
                # Convert each transaction to a tuple for hashing
                for _, row in df.iterrows():
                    trans_key = (
                        row['date'],
                        row['description'],
                        row['amount'],
                        row['type'],
                        row['source'],
                        row['section']
                    )
                    unique_transactions.add(trans_key)
                    
                    # Track monthly totals
                    month = row['date'].split()[0] + " " + row['date'].split()[1]  # Get month and day
                    if row['type'] == 'income':
                        monthly_totals[month]['income'] += row['amount']
                        if any(pattern in row['description'] for pattern in [
                            'UNIVERSITY OF ST', 'ST THOMAS', 'ST. THOMAS', 'U OF ST', 'U OF ST THOMAS', 'UST'
                        ]):
                            monthly_totals[month]['st_thomas_income'] += row['amount']
                            monthly_totals[month]['st_thomas_deposits'].append(row['amount'])
                    else:
                        monthly_totals[month]['expenses'] += abs(row['amount'])
    
    # Process 2025 statements
    print("\nProcessing 2025 Statements:")
    print("=" * 80)
    bank_dir_2025 = Path("bankstatements2025")
    if bank_dir_2025.exists():
        for file in bank_dir_2025.glob("*.pdf"):
            df = test_bank_statement_processing(str(file))
            if not df.empty:
                # Convert each transaction to a tuple for hashing
                for _, row in df.iterrows():
                    trans_key = (
                        row['date'],
                        row['description'],
                        row['amount'],
                        row['type'],
                        row['source'],
                        row['section']
                    )
                    unique_transactions.add(trans_key)
                    
                    # Track monthly totals
                    month = row['date'].split()[0] + " " + row['date'].split()[1]  # Get month and day
                    if row['type'] == 'income':
                        monthly_totals[month]['income'] += row['amount']
                        if any(pattern in row['description'] for pattern in [
                            'UNIVERSITY OF ST', 'ST THOMAS', 'ST. THOMAS', 'U OF ST', 'U OF ST THOMAS', 'UST'
                        ]):
                            monthly_totals[month]['st_thomas_income'] += row['amount']
                            monthly_totals[month]['st_thomas_deposits'].append(row['amount'])
                    else:
                        monthly_totals[month]['expenses'] += abs(row['amount'])
    
    # Print monthly summary
    print("\nMonthly Summary:")
    print("=" * 80)
    for month in sorted(monthly_totals.keys()):
        totals = monthly_totals[month]
        print(f"\n{month}:")
        print(f"Total Income: ${totals['income']:.2f}")
        print(f"Total Expenses: ${totals['expenses']:.2f}")
        print(f"St. Thomas Income: ${totals['st_thomas_income']:.2f}")
        if totals['st_thomas_deposits']:
            print(f"St. Thomas Deposits: {len(totals['st_thomas_deposits'])}")
            for i, amount in enumerate(totals['st_thomas_deposits'], 1):
                print(f"  Deposit {i}: ${amount:.2f}")
        else:
            print("No St. Thomas deposits found")
    
    # Print final summary with unique transactions
    print("\nFinal Summary (Unique Transactions):")
    print("=" * 80)
    
    # Convert unique transactions back to DataFrame
    unique_df = pd.DataFrame([
        {
            'date': trans[0],
            'description': trans[1],
            'amount': trans[2],
            'type': trans[3],
            'source': trans[4],
            'section': trans[5]
        }
        for trans in unique_transactions
    ])
    
    if not unique_df.empty:
        print(f"\nTotal unique transactions: {len(unique_df)}")
        print(f"Unique income transactions: {len(unique_df[unique_df['type'] == 'income'])}")
        print(f"Unique expense transactions: {len(unique_df[unique_df['type'] == 'expense'])}")
        
        print("\nUnique transactions by date:")
        for _, row in unique_df.sort_values('date').iterrows():
            print(f"{row['date']} - {row['type'].upper()} ({row['section']}): {row['description']} (${row['amount']:.2f})")
    else:
        print("\nNo unique transactions found")

if __name__ == "__main__":
    main() 