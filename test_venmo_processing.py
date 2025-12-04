import pandas as pd
from statement_processor import StatementProcessor
from pathlib import Path
import streamlit as st

def test_venmo_processing():
    """Test Venmo transaction processing"""
    processor = StatementProcessor()
    
    # Process Venmo statements for 2024
    venmo_dir = Path("VenmoStatements2024")
    if venmo_dir.exists():
        for file in venmo_dir.glob("*.csv"):
            print(f"\nProcessing Venmo file: {file.name}")
            df = processor.process_venmo_statement(str(file))
            
            if not df.empty:
                print("\nVenmo Transactions:")
                print("===================")
                
                # Split into income and expenses
                income = df[df['type'] == 'income']
                expenses = df[df['type'] == 'expense']
                
                print("\nIncome Transactions:")
                print("--------------------")
                for _, row in income.iterrows():
                    print(f"Date: {row['date']}")
                    print(f"Description: {row['description']}")
                    print(f"Amount: ${row['amount']:.2f}")
                    print("---")
                
                print("\nExpense Transactions:")
                print("---------------------")
                for _, row in expenses.iterrows():
                    print(f"Date: {row['date']}")
                    print(f"Description: {row['description']}")
                    print(f"Amount: ${row['amount']:.2f}")
                    print("---")
                
                # Calculate totals (excluding rent and WiFi)
                total_income = income['amount'].sum()
                total_expenses = expenses[
                    ~(
                        (expenses['amount'].abs() == 650) |  # Exclude rent
                        (expenses['amount'].abs() == 12.50)  # Exclude WiFi
                    )
                ]['amount'].sum()
                
                print("\nTotals:")
                print(f"Total Income: ${total_income:.2f}")
                print(f"Total Expenses: ${total_expenses:.2f}")
                print(f"Net: ${total_income - total_expenses:.2f}")
                
                # Group by month
                df['date'] = pd.to_datetime(df['date'])
                
                # Calculate monthly income (all income transactions)
                monthly_income = df[df['type'] == 'income'].groupby(df['date'].dt.strftime('%Y-%m'))['amount'].sum()
                
                # Calculate monthly expenses (excluding rent and WiFi)
                monthly_expenses = df[
                    (df['type'] == 'expense') &
                    ~(
                        (df['amount'].abs() == 650) |  # Exclude rent
                        (df['amount'].abs() == 12.50)  # Exclude WiFi
                    )
                ].groupby(df['date'].dt.strftime('%Y-%m'))['amount'].sum()
                
                print("\nMonthly Breakdown:")
                print("------------------")
                for month in sorted(set(monthly_income.index) | set(monthly_expenses.index)):
                    income = monthly_income.get(month, 0)
                    expenses = monthly_expenses.get(month, 0)
                    print(f"\nMonth: {month}")
                    print(f"Income: ${income:.2f}")
                    print(f"Expenses: ${expenses:.2f}")
                    print(f"Net: ${income - expenses:.2f}")
            else:
                print(f"No transactions found in {file.name}")

if __name__ == "__main__":
    test_venmo_processing() 