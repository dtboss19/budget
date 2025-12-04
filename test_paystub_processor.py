from statement_processor import StatementProcessor
from pathlib import Path
import pandas as pd

def main():
    processor = StatementProcessor()
    
    # Process 2024 paystubs
    print("\nProcessing 2024 paystubs...")
    paystub_dir_2024 = Path("paystubs2024")
    if paystub_dir_2024.exists():
        for file in paystub_dir_2024.glob("*.mhtml"):
            print(f"\nProcessing file: {file.name}")
            df = processor.process_paystub(str(file))
            if not df.empty:
                print("\nPaystub transactions found:")
                for _, row in df.iterrows():
                    print(f"Date: {row['date']}")
                    print(f"Description: {row['description']}")
                    print(f"Amount: ${row['amount']:.2f}")
                    print(f"Type: {row['type']}")
                    print(f"Source: {row['source']}")
                    print(f"Month-Year: {row['month_year']}")
                    print("-" * 50)
                
                # Calculate monthly totals
                monthly_totals = df.groupby('month_year')['amount'].sum()
                print("\nMonthly Income Totals:")
                for month, total in monthly_totals.items():
                    print(f"{month}: ${total:.2f}")
            else:
                print("No transactions found in file")
    else:
        print(f"Directory not found: {paystub_dir_2024}")
    
    # Process 2025 paystubs
    print("\nProcessing 2025 paystubs...")
    paystub_dir_2025 = Path("paystubs2025")
    if paystub_dir_2025.exists():
        for file in paystub_dir_2025.glob("*.mhtml"):
            print(f"\nProcessing file: {file.name}")
            df = processor.process_paystub(str(file))
            if not df.empty:
                print("\nPaystub transactions found:")
                for _, row in df.iterrows():
                    print(f"Date: {row['date']}")
                    print(f"Description: {row['description']}")
                    print(f"Amount: ${row['amount']:.2f}")
                    print(f"Type: {row['type']}")
                    print(f"Source: {row['source']}")
                    print(f"Month-Year: {row['month_year']}")
                    print("-" * 50)
                
                # Calculate monthly totals
                monthly_totals = df.groupby('month_year')['amount'].sum()
                print("\nMonthly Income Totals:")
                for month, total in monthly_totals.items():
                    print(f"{month}: ${total:.2f}")
            else:
                print("No transactions found in file")
    else:
        print(f"Directory not found: {paystub_dir_2025}")

if __name__ == "__main__":
    main() 