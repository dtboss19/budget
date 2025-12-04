import os
from statement_processor import StatementProcessor
from pathlib import Path
import PyPDF2

def extract_pdf_text(pdf_path):
    """Extract text from PDF for debugging"""
    try:
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
            return text
    except Exception as e:
        return f"Error reading PDF: {str(e)}"

def test_venmo_processor():
    """Test Venmo statement processor"""
    print("\nTesting Venmo Processor:")
    print("-" * 50)
    
    # Get the first Venmo statement file
    venmo_dir = Path("VenmoStatements2024")
    if venmo_dir.exists():
        venmo_files = list(venmo_dir.glob("*.csv"))
        if venmo_files:
            test_file = venmo_files[0]
            print(f"Testing with file: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_venmo_statement(test_file)
            
            # Print results
            print("\nResults:")
            print(f"Number of transactions: {len(df)}")
            
            # Print transaction types excluding the net calculation
            regular_transactions = df[df['description'] != 'Monthly Net Venmo']
            print("\nTransaction types:")
            print(regular_transactions['type'].value_counts())
            
            # Print monthly net calculation
            net_transaction = df[df['description'] == 'Monthly Net Venmo'].iloc[0]
            print(f"\nMonthly Net Calculation:")
            print(f"Amount: ${abs(net_transaction['amount']):.2f}")
            print(f"Type: {net_transaction['type']}")
            
            print("\nSample transactions:")
            print(regular_transactions.head())
        else:
            print("No Venmo CSV files found")
    else:
        print("VenmoStatements2024 directory not found")

def test_bank_processor():
    """Test Bank statement processor"""
    print("\nTesting Bank Processor:")
    print("-" * 50)
    
    # Track total income from all sources
    total_income = 0
    
    # Process bank statements
    bank_dir = Path("bankstatements2024")
    if bank_dir.exists():
        bank_files = list(bank_dir.glob("*.pdf"))
        if bank_files:
            test_file = bank_files[0]
            print(f"\nTesting bank statement: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_bank_statement(test_file)
            if not df.empty:
                total_income += df['amount'].sum()
            
            # Print results
            print("\nBank Statement Results:")
            print(f"Number of transactions: {len(df)}")
    
    # Process paystubs 2024
    paystubs_dir = Path("paystubs2024")
    if paystubs_dir.exists():
        paystub_files = list(paystubs_dir.glob("*.mhtml"))
        if paystub_files:
            test_file = paystub_files[0]
            print(f"\nTesting paystub 2024: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_paystub(test_file)
            if not df.empty:
                total_income += df['amount'].sum()
                # Print monthly income totals
                print("\nMonthly Income for 2024:")
                monthly_totals = df.groupby('month_year')['monthly_total'].first().sort_index()
                for month, total in monthly_totals.items():
                    print(f"{month}: ${total:.2f}")
            
            print(f"\nNumber of paychecks processed: {len(df['pay_date'].unique())}")
    
    # Process paystubs 2025
    paystubs_dir = Path("paystubs2025")
    if paystubs_dir.exists():
        paystub_files = list(paystubs_dir.glob("*.mhtml"))
        if paystub_files:
            test_file = paystub_files[0]
            print(f"\nTesting paystub 2025: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_paystub(test_file)
            if not df.empty:
                total_income += df['amount'].sum()
                # Print monthly income totals
                print("\nMonthly Income for 2025:")
                monthly_totals = df.groupby('month_year')['monthly_total'].first().sort_index()
                for month, total in monthly_totals.items():
                    print(f"{month}: ${total:.2f}")
            
            print(f"\nNumber of paychecks processed: {len(df['pay_date'].unique())}")
    
    print(f"\nTotal Income from All Sources: ${total_income:.2f}")

def test_paypal_processor():
    """Test PayPal statement processor"""
    print("\nTesting PayPal Processor:")
    print("-" * 50)
    
    # Track investment totals
    total_invested = 0
    total_currently = 0  # This would need to be updated with current value data
    
    # Get the first PayPal statement file
    paypal_dir = Path("paypalstatement2024")
    if paypal_dir.exists():
        paypal_files = list(paypal_dir.glob("*.pdf"))
        if paypal_files:
            test_file = paypal_files[0]
            print(f"Testing with file: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_paypal_statement(test_file)
            
            # Calculate total invested
            if not df.empty:
                total_invested = df['amount'].sum()
            
            # Print results
            print("\nResults:")
            print(f"Number of transactions: {len(df)}")
            print(f"\nInvestment Summary:")
            print(f"Total Invested: ${total_invested:.2f}")
            print(f"Total Currently: ${total_currently:.2f}")  # Placeholder for current value
            
            print("\nSample transactions:")
            print(df.head())
        else:
            print("No PayPal PDF files found")
    else:
        print("paypalstatement2024 directory not found")

def test_xcel_processor():
    """Test Xcel statement processor"""
    print("\nTesting Xcel Processor:")
    print("-" * 50)
    
    # Get the first Xcel statement file
    xcel_dir = Path("XcelUtilitystatements")
    if xcel_dir.exists():
        xcel_files = list(xcel_dir.glob("*.pdf"))
        if xcel_files:
            test_file = xcel_files[0]
            print(f"Testing with file: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_xcel_statement(test_file)
            
            # Print results
            print("\nResults:")
            print(f"Number of transactions: {len(df)}")
            print("\nSample transactions:")
            print(df.head())
        else:
            print("No Xcel PDF files found")
    else:
        print("XcelUtilitystatements directory not found")

def test_credit_card_processor():
    """Test Credit Card statement processor"""
    print("\nTesting Credit Card Processor:")
    print("-" * 50)
    
    # Get the first credit card statement file
    cc_dir = Path("statements2024")
    if cc_dir.exists():
        cc_files = list(cc_dir.glob("*.pdf"))
        if cc_files:
            test_file = cc_files[0]
            print(f"Testing with file: {test_file}")
            
            # Process the file
            df = StatementProcessor.process_credit_card_statement(test_file)
            
            # Print results
            print("\nResults:")
            print(f"Number of transactions: {len(df)}")
            print("\nSample transactions:")
            print(df.head())
        else:
            print("No credit card PDF files found")
    else:
        print("statements2024 directory not found")

if __name__ == "__main__":
    # Test each processor
    test_venmo_processor()
    test_bank_processor()
    test_paypal_processor()
    test_xcel_processor()
    test_credit_card_processor() 