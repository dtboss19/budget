import pandas as pd
from pathlib import Path
from statement_processor import StatementProcessor
import streamlit as st

def test_venmo_processing():
    """Test Venmo statement processing"""
    st.header("Venmo Processing Test")
    
    # Initialize processor
    processor = StatementProcessor()
    
    # Test Venmo processing
    venmo_dir = Path("VenmoStatements2024")
    if venmo_dir.exists():
        venmo_files = list(venmo_dir.glob("*.csv"))
        if venmo_files:
            for file in venmo_files:
                st.subheader(f"Testing file: {file.name}")
                
                # Read raw CSV first to check structure
                try:
                    raw_df = pd.read_csv(file)
                    st.write("Raw CSV Columns:", raw_df.columns.tolist())
                    st.write("Raw CSV Sample:", raw_df.head())
                except Exception as e:
                    st.error(f"Error reading raw CSV: {str(e)}")
                
                # Try processing the file
                try:
                    df = processor.process_venmo_statement(str(file))
                    if not df.empty:
                        st.write("Processed Transactions:", len(df))
                        st.write("Transaction Types:", df['type'].value_counts())
                        st.write("Sample Transactions:", df.head())
                    else:
                        st.warning("No transactions found")
                except Exception as e:
                    st.error(f"Error processing Venmo file: {str(e)}")
        else:
            st.warning("No Venmo CSV files found")
    else:
        st.warning("VenmoStatements2024 directory not found")

def test_credit_card_processing():
    """Test credit card statement processing"""
    st.header("Credit Card Processing Test")
    
    # Initialize processor
    processor = StatementProcessor()
    
    # Test credit card processing
    cc_dir = Path("statements2024")
    if cc_dir.exists():
        cc_files = list(cc_dir.glob("*.pdf"))
        if cc_files:
            for file in cc_files:
                st.subheader(f"Testing file: {file.name}")
                
                try:
                    df = processor.process_credit_card_statement(str(file))
                    if not df.empty:
                        st.write("Processed Transactions:", len(df))
                        st.write("Categories:", df['category'].unique().tolist())
                        st.write("Sample Transactions:", df.head())
                        
                        # Test display format
                        st.subheader("Display Format Test")
                        for source in df['source'].unique():
                            source_transactions = df[df['source'] == source]
                            st.write(f"**{source.title()}**")
                            
                            if source == 'credit_card':
                                for category in source_transactions['category'].unique():
                                    category_transactions = source_transactions[source_transactions['category'] == category]
                                    total = category_transactions['amount'].sum()
                                    st.write(f"*{category.title()}* (Total: ${total:.2f})")
                                    for _, row in category_transactions.iterrows():
                                        st.write(f"  {row['date'].strftime('%m/%d/%Y')} - {row['description']}: ${row['amount']:.2f}")
                            else:
                                for _, row in source_transactions.iterrows():
                                    st.write(f"{row['date'].strftime('%m/%d/%Y')} - {row['description']}: ${row['amount']:.2f}")
                    else:
                        st.warning("No transactions found")
                except Exception as e:
                    st.error(f"Error processing credit card file: {str(e)}")
        else:
            st.warning("No credit card PDF files found")
    else:
        st.warning("statements2024 directory not found")

def main():
    st.title("Transaction Processing Test")
    
    # Add tabs for different tests
    tab1, tab2 = st.tabs(["Venmo Test", "Credit Card Test"])
    
    with tab1:
        test_venmo_processing()
    
    with tab2:
        test_credit_card_processing()

if __name__ == "__main__":
    main() 