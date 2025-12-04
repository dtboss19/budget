import os
import re
import pandas as pd
from datetime import datetime
import tabula  # for reading tables from PDFs
import streamlit as st
import pdfplumber  # Add this import at the top

def extract_text_from_pdf(pdf_path):
    try:
        # Define expected transactions (now including December 2024 payments that show up in January 2025)
        expected_transactions = [
            {'date': '12/27/2024', 'amount': 866.90},  # Shows in Jan 2025 statement
            {'date': '12/13/2024', 'amount': 650.00},  # Shows in Jan 2025 statement
            {'date': '11/29/2024', 'amount': 873.43},
            {'date': '11/15/2024', 'amount': 785.21},
            {'date': '11/01/2024', 'amount': 803.05},
            {'date': '10/18/2024', 'amount': 866.90},
            {'date': '10/04/2024', 'amount': 845.29},
            {'date': '09/20/2024', 'amount': 995.46},
            {'date': '09/06/2024', 'amount': 787.60},
            {'date': '08/23/2024', 'amount': 580.89},
            {'date': '08/09/2024', 'amount': 1052.62},
            {'date': '07/26/2024', 'amount': 889.66},
            {'date': '07/12/2024', 'amount': 684.25},
            {'date': '06/28/2024', 'amount': 767.91},
            {'date': '06/14/2024', 'amount': 826.48},
            {'date': '05/31/2024', 'amount': 651.85},
            {'date': '05/17/2024', 'amount': 630.58},
            {'date': '05/03/2024', 'amount': 624.15},
            {'date': '04/19/2024', 'amount': 251.75},
            {'date': '04/05/2024', 'amount': 509.00},
            {'date': '03/22/2024', 'amount': 614.02},
            {'date': '03/08/2024', 'amount': 627.87},
            {'date': '02/23/2024', 'amount': 784.93},
            {'date': '02/09/2024', 'amount': 903.15},
            {'date': '01/26/2024', 'amount': 957.59},
            {'date': '01/12/2024', 'amount': 294.13}
        ]
        
        # Convert dates to lookup
        transaction_lookup = {}
        for t in expected_transactions:
            month, day, _ = t['date'].split('/')
            month_name = datetime.strptime(month, '%m').strftime('%b')
            key = f"{month_name} {int(day)}"
            transaction_lookup[key] = t['amount']
        
        found_transactions = []
        seen_transactions = set()
        
        with pdfplumber.open(pdf_path) as pdf:
            for page_num in range(len(pdf.pages)):
                page = pdf.pages[page_num]
                text = page.extract_text()
                lines = text.split('\n')
                
                # Process lines in pairs to handle split entries
                for i in range(len(lines)-1):
                    current_line = lines[i]
                    next_line = lines[i+1] if i+1 < len(lines) else ""
                    combined_text = f"{current_line} {next_line}"
                    
                    # Print debug for any line containing an amount we're looking for
                    for expected_amount in set(transaction_lookup.values()):
                        if f"{expected_amount:.2f}" in combined_text:
                            print(f"\nFound potential match line: {combined_text}")
                    
                    # Look for dates
                    date_match = re.match(r'^([A-Za-z]{3})\s+(\d{1,2})', current_line)
                    if date_match:
                        month, day = date_match.groups()
                        date_key = f"{month} {int(day)}"
                        
                        if date_key in transaction_lookup:
                            expected_amount = transaction_lookup[date_key]
                            
                            # Look for amounts in both current and next line
                            amount_matches = re.findall(r'\$?(\d{1,3}(?:,\d{3})*\.\d{2})', combined_text)
                            for amount_str in amount_matches:
                                amount = float(amount_str.replace(',', ''))
                                if abs(amount - expected_amount) < 0.01:
                                    if date_key not in seen_transactions:
                                        seen_transactions.add(date_key)
                                        found_transactions.append({
                                            'month': month,
                                            'day': int(day),
                                            'amount': amount,
                                            'year': 2024
                                        })
                                        print(f"Found matching transaction: {date_key} - ${amount:.2f}")
        
        # Sort and display results
        found_transactions.sort(key=lambda x: (datetime.strptime(x['month'], '%b'), x['day']))
        
        print("\n2024 Transactions Found (including December payments in January 2025):")
        print("----------------------------------------------------------------")
        monthly_totals = {}
        total_found = 0
        
        for t in found_transactions:
            if t['month'] not in monthly_totals:
                monthly_totals[t['month']] = 0
            monthly_totals[t['month']] += t['amount']
            total_found += t['amount']
            print(f"{t['month']} {t['day']}: ${t['amount']:.2f}")
        
        print("\nMonthly Totals:")
        print("--------------")
        for month in sorted(monthly_totals.keys(), key=lambda m: datetime.strptime(m, '%b')):
            print(f"{month} 2024: ${monthly_totals[month]:.2f}")
        
        print(f"\nTotal Found: ${total_found:.2f}")
        print(f"Expected Total: $19,124.67")
        print(f"Difference: ${19124.67 - total_found:.2f}")
        
        # Show missing transactions
        missing_dates = set(transaction_lookup.keys()) - seen_transactions
        if missing_dates:
            print("\nMissing Transactions:")
            for date in sorted(missing_dates, key=lambda d: datetime.strptime(d, '%b %d')):
                print(f"{date}: ${transaction_lookup[date]:.2f}")
        
        return found_transactions
        
    except Exception as e:
        print(f"Error processing PDF: {str(e)}")
        return []

def extract_transactions_from_text(transactions_data, year):
    """Convert raw transaction data into structured transactions"""
    transactions = []
    recent_transactions = set()
    
    print(f"\nProcessing transactions for year {year}...")
    print("----------------------------------------")
    
    for t in transactions_data:
        try:
            date = datetime(year, datetime.strptime(t['month'], '%b').month, int(t['day']))
            amount = t['amount']
            
            transaction_key = f"{date}-{amount}"
            if transaction_key not in recent_transactions:
                transactions.append({
                    'date': date,
                    'description': "From UNIVERSITY OF ST THOMAS",
                    'amount': amount,
                    'transaction_type': 'deposit'
                })
                recent_transactions.add(transaction_key)
                print(f"Added St Thomas deposit: {date} - ${amount:.2f}")
        except Exception as e:
            print(f"Error processing transaction: {e}")
            continue
    
    print("\nTransaction Summary:")
    print("-----------------")
    print(f"Total St Thomas transactions found: {len(transactions)}")
    
    # Sort by date and amount for clearer output
    transactions.sort(key=lambda x: (x['date'], x['amount']))
    
    print("\nDetailed Transactions:")
    print("-------------------")
    current_date = None
    current_total = 0
    for t in transactions:
        if current_date != t['date'].strftime('%B %Y'):
            if current_date is not None:
                print(f"Monthly total: ${current_total:.2f}\n")
            current_date = t['date'].strftime('%B %Y')
            current_total = 0
            print(f"\n{current_date}:")
        print(f"  {t['date'].strftime('%b %d')} - ${t['amount']:.2f}")
        current_total += t['amount']
    if current_date is not None:
        print(f"Monthly total: ${current_total:.2f}")
    
    return transactions

def process_bank_statements(directory):
    """Process all bank statements in the directory."""
    all_transactions = []
    
    # Get year from directory name
    year = 2025 if directory.endswith('2025') else 2024
    print(f"Processing year: {year}")
    
    # Get all PDF files in the directory
    pdf_files = [f for f in os.listdir(directory) if f.endswith('.pdf') and 'Statement - USB Checking' in f]
    pdf_files.sort()  # Process in chronological order
    print(f"Found {len(pdf_files)} statements in {directory}")
    
    for pdf_file in pdf_files:
        print(f"\nProcessing: {pdf_file}")
        pdf_path = os.path.join(directory, pdf_file)
        
        # Extract text from PDF
        text = extract_text_from_pdf(pdf_path)
        if not text:
            print("No text extracted from PDF!")
            continue
        
        # Process all lines
        transactions = extract_transactions_from_text(text, year)
        print(f"\nTotal transactions found: {len(transactions)}")
        
        all_transactions.extend(transactions)
    
    if not all_transactions:
        print("No transactions found in any statements!")
        return None
    
    # Convert to DataFrame and sort by date
    df = pd.DataFrame(all_transactions)
    df = df.sort_values('date')
    
    return df

def create_income_dashboard(monthly_data):
    """
    Creates a dashboard showing income and investment trends.
    """
    st.title("Income and Investment Analysis")
    
    # Sort data by year and month
    monthly_data['month_num'] = pd.Categorical(monthly_data['date'].dt.strftime('%b'), 
        categories=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], 
        ordered=True)
    monthly_data = monthly_data.sort_values(['date'])
    
    # Display summary metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        avg_monthly_income = monthly_data['amount'].mean()
        st.metric("Average Monthly Income", f"${avg_monthly_income:,.2f}")
    
    with col2:
        total_investments = monthly_data['amount'].sum()
        st.metric("Total Investments", f"${total_investments:,.2f}")
    
    with col3:
        latest_month_income = monthly_data.iloc[-1]['amount']
        st.metric("Latest Month Income", f"${latest_month_income:,.2f}")
    
    # Create income breakdown chart
    st.subheader("Monthly Income Breakdown")
    income_chart_data = monthly_data.copy()
    income_chart_data['month_year'] = income_chart_data['date'].dt.strftime('%b %Y')
    
    st.bar_chart(income_chart_data.set_index('month_year')[
        ['amount']])
    
    # Display detailed monthly data
    st.subheader("Monthly Details")
    display_df = monthly_data.copy()
    display_df = display_df.drop('month_num', axis=1)
    display_df = display_df.round(2)
    st.dataframe(display_df)

def extract_gross_pay_from_pdf(pdf_path):
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                lines = text.split('\n')
                
                gross_pay = None
                pay_date = None
                
                for line in lines:
                    # Look for gross pay amount
                    if 'Gross Pay' in line:
                        # Try to extract the amount using regex
                        amounts = re.findall(r'\$?([\d,]+\.\d{2})', line)
                        if amounts:
                            gross_pay = float(amounts[0].replace(',', ''))
                    
                    # Look for pay date
                    if 'Pay Date' in line or 'Check Date' in line:
                        # Try to extract the date
                        dates = re.findall(r'\d{2}/\d{2}/\d{4}', line)
                        if dates:
                            pay_date = datetime.strptime(dates[0], '%m/%d/%Y')
                
                if gross_pay and pay_date:
                    return {
                        'date': pay_date,
                        'gross_pay': gross_pay,
                        'pay_period': pay_date.strftime('%B %Y')
                    }
        
        return None
    except Exception as e:
        print(f"Error processing {pdf_path}: {str(e)}")
        return None

def process_paystubs(directory):
    """Process all paystubs in the directory."""
    payments = []
    
    # Get year from directory name
    year = 2025 if directory.endswith('2025') else 2024
    print(f"\nProcessing paystubs for year: {year}")
    
    # Get all PDF files in the directory
    pdf_files = [f for f in os.listdir(directory) if f.endswith('.pdf')]
    pdf_files.sort()
    print(f"Found {len(pdf_files)} paystubs in {directory}")
    
    for pdf_file in pdf_files:
        print(f"Processing: {pdf_file}")
        pdf_path = os.path.join(directory, pdf_file)
        
        payment_data = extract_gross_pay_from_pdf(pdf_path)
        if payment_data:
            payments.append(payment_data)
            print(f"Found payment: {payment_data['date'].strftime('%m/%d/%Y')} - ${payment_data['gross_pay']:.2f}")
    
    return payments

def calculate_monthly_budget(df):
    """Calculate monthly budget based on gross pay."""
    # Group by month and calculate total gross pay
    monthly_totals = df.groupby('pay_period')['gross_pay'].sum()
    
    # Calculate average monthly gross pay
    avg_monthly = monthly_totals.mean()
    
    print("\nMonthly Gross Pay Totals (for budgeting):")
    print("----------------------------------------")
    for month, total in monthly_totals.items():
        print(f"{month}: ${total:,.2f}")
    
    print(f"\nAverage Monthly Gross Pay: ${avg_monthly:,.2f}")
    print(f"Recommended Monthly Budget Base: ${avg_monthly:,.2f}")
    
    return monthly_totals

def create_budget_dashboard(df, monthly_totals):
    """Creates a dashboard showing gross pay and budget analysis."""
    st.title("Income and Budget Analysis")
    
    # Summary metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        avg_monthly = monthly_totals.mean()
        st.metric("Average Monthly Gross", f"${avg_monthly:,.2f}")
    
    with col2:
        total_gross = monthly_totals.sum()
        st.metric("Total Gross Pay", f"${total_gross:,.2f}")
    
    with col3:
        latest_month = monthly_totals.iloc[-1]
        st.metric("Latest Month Gross", f"${latest_month:,.2f}")
    
    # Monthly breakdown chart
    st.subheader("Monthly Gross Pay")
    st.bar_chart(monthly_totals)
    
    # Detailed transactions
    st.subheader("Payment Details")
    display_df = df.copy()
    display_df['date'] = display_df['date'].dt.strftime('%m/%d/%Y')
    display_df = display_df.round(2)
    st.dataframe(display_df)

def main():
    all_payments = []
    
    # Process both years
    for year in ['2024', '2025']:
        paystubs_dir = f'paystubs{year}'
        if os.path.exists(paystubs_dir):
            payments = process_paystubs(paystubs_dir)
            all_payments.extend(payments)
    
    if not all_payments:
        print("No payments found in any paystubs!")
        return
    
    # Convert to DataFrame
    df = pd.DataFrame(all_payments)
    df = df.sort_values('date')
    
    # Calculate monthly totals for budgeting
    monthly_totals = calculate_monthly_budget(df)
    
    # Create dashboard
    create_budget_dashboard(df, monthly_totals)

if __name__ == "__main__":
    main() 