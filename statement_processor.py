import pandas as pd
import PyPDF2
from pathlib import Path
import csv
from datetime import datetime, timedelta
import re
from CreditCard import extract_transactions_from_text, categorize_transaction, get_category_rules
from bs4 import BeautifulSoup
import pdfplumber
import html

class StatementProcessor:
    @staticmethod
    def process_bank_statement(pdf_path):
        """Process bank statement PDF to extract transactions"""
        try:
            transactions = []
            current_section = None
            
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages[1:]:  # Skip first page
                    text = page.extract_text()
                    if not text:
                        continue
                    
                    lines = text.split('\n')
                    
                    for line in lines:
                        # Track which section we're in
                        if 'Card Withdrawals' in line:
                            current_section = 'card'
                            continue
                        elif 'Other Withdrawals' in line:
                            current_section = 'other'
                            continue
                        
                        # Look for lines that start with a date (Jan/Feb/etc + number)
                        date_match = re.match(r'(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(\d{1,2})', line)
                        if date_match:
                            # Try to extract amount from the end of the line
                            # Look for amounts with optional negative sign and optional dash at the end
                            amount_match = re.search(r'(\$?)(\d{1,3}(?:,\d{3})*\.\d{2})-?$', line)
                            if amount_match:
                                month = date_match.group(1)
                                day = date_match.group(2)
                                date = f"{month} {day}"
                                
                                # Extract amount, removing commas and dollar sign
                                amount_str = amount_match.group(2).replace(',', '')
                                amount = float(amount_str)
                                
                                # Extract description - it's between the date and amount
                                description = line[len(date):].strip()
                                if amount_match:
                                    description = description[:-len(amount_match.group(0))].strip()
                                    if description.endswith('-'):
                                        description = description[:-1].strip()
                                
                                trans_type = None
                                
                                # Income patterns
                                if ('From IRS' in description) or \
                                   ('From MN DEPT OF REVEN' in description) or \
                                   ('Electronic Deposit' in description and 'ZELLE' in description) or \
                                   ('From AMERICAN FUNDS' in description) or \
                                   ('Electronic Deposit From AMERICAN FUNDS' in description):
                                    trans_type = 'income'
                                
                                # Card Withdrawals section - only match Debit Purchase without VISA
                                elif current_section == 'card' and \
                                     'Debit Purchase' in description and \
                                     'VISA' not in description:
                                    trans_type = 'expense'
                                    # Make sure expense amounts are negative
                                    amount = -abs(amount)
                                
                                # Other Withdrawals section - only match specific withdrawals
                                elif current_section == 'other' and \
                                     'Electronic Withdrawal' in description and \
                                     'To UNI OF ST THOMA' in description and \
                                     abs(amount) <= 500:  # Only include small St. Thomas payments
                                    trans_type = 'expense'
                                    # Make sure expense amounts are negative
                                    amount = -abs(amount)
                                
                                if trans_type:
                                    transactions.append({
                                        'date': date,
                                        'description': description,
                                        'amount': amount,
                                        'type': trans_type,
                                        'source': 'bank',
                                        'section': current_section,
                                        'category': 'Bank Transaction'  # Add category for proper grouping
                                    })

            return pd.DataFrame(transactions)
            
        except Exception as e:
            return pd.DataFrame()

    @staticmethod
    def process_venmo_statement(csv_path):
        """Process Venmo CSV statement to extract transactions"""
        try:
            # First read a few rows to find where the actual data starts
            with open(csv_path, 'r', encoding='utf-8') as file:
                lines = [line.strip() for line in file.readlines()[:10]]  # Read first 10 lines
            
            # Find the row index that contains the headers
            header_row = None
            for i, line in enumerate(lines):
                if 'ID,' in line or 'Datetime,' in line or 'Date,' in line:
                    header_row = i
                    break
            
            if header_row is None:
                return pd.DataFrame()
            
            # Read the CSV file starting from the header row
            df = pd.read_csv(csv_path, skiprows=header_row)
            
            # Clean up column names
            df.columns = [col.strip().lower() for col in df.columns]
            
            # Find required columns
            to_col = next((col for col in df.columns if 'to' in col.lower()), None)
            from_col = next((col for col in df.columns if 'from' in col.lower()), None)
            date_col = next((col for col in df.columns if any(x in col.lower() for x in ['datetime', 'date', 'timestamp'])), None)
            amount_col = next((col for col in df.columns if any(x in col.lower() for x in ['amount', 'total'])), None)
            status_col = next((col for col in df.columns if any(x in col.lower() for x in ['status', 'type'])), None)
            
            if not all([to_col, from_col, date_col, amount_col, status_col]):
                return pd.DataFrame()
            
            # Clean amount values
            def clean_amount(amount_str):
                if not isinstance(amount_str, str):
                    return 0.0
                amount_str = str(amount_str).replace('$', '').replace(',', '').strip()
                if amount_str.startswith('+ '):
                    amount_str = amount_str[2:]
                elif amount_str.startswith('- '):
                    amount_str = '-' + amount_str[2:]
                try:
                    return float(amount_str)
                except:
                    return 0.0
            
            # Convert datetime to date
            def parse_date(date_str):
                try:
                    # Try different date formats
                    for fmt in ['%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M:%S', '%m/%d/%Y %H:%M:%S', '%m/%d/%Y']:
                        try:
                            return pd.to_datetime(date_str, format=fmt).strftime('%m/%d/%Y')
                        except:
                            continue
                    return pd.to_datetime(date_str).strftime('%m/%d/%Y')
                except:
                    return None
            
            transactions = []
            
            # Process each transaction
            for _, row in df.iterrows():
                date = parse_date(row[date_col])
                if not date:
                    continue
                
                amount = clean_amount(row[amount_col])
                if amount == 0:
                    continue
                
                # Skip wifi charges from Alex Szendry
                if ('alex sz' in str(row[from_col]).lower() and abs(amount) == 12.50):
                    continue
                
                status = str(row[status_col]).lower()
                
                # Case 1: You're receiving money (TO Dylan Thomas and not a charge)
                if 'dylan thomas' in str(row[to_col]).lower() and 'charge' not in status:
                    transactions.append({
                        'date': date,
                        'description': f"Venmo from {row[from_col]}",
                        'amount': abs(amount),
                        'type': 'income',
                        'source': 'venmo',
                        'category': 'other'
                    })
                # Case 2: You're paying (FROM Dylan Thomas and not charged)
                elif 'dylan thomas' in str(row[from_col]).lower() and 'charge' not in status:
                    transactions.append({
                        'date': date,
                        'description': f"Venmo to {row[to_col]}",
                        'amount': abs(amount),
                        'type': 'expense',
                        'source': 'venmo',
                        'category': 'other'
                    })
                # Case 3: You're receiving money via charge (FROM Dylan Thomas and charged)
                elif 'dylan thomas' in str(row[from_col]).lower() and 'charge' in status:
                    transactions.append({
                        'date': date,
                        'description': f"Venmo charge from {row[to_col]}",
                        'amount': abs(amount),
                        'type': 'income',
                        'source': 'venmo',
                        'category': 'other'
                    })
                # Case 4: You're being charged (TO Dylan Thomas and charged)
                elif 'dylan thomas' in str(row[to_col]).lower() and 'charge' in status:
                    transactions.append({
                        'date': date,
                        'description': f"Venmo charge to {row[from_col]}",
                        'amount': abs(amount),
                        'type': 'expense',
                        'source': 'venmo',
                        'category': 'other'
                    })
            
            return pd.DataFrame(transactions)
            
        except Exception as e:
            return pd.DataFrame()

    @staticmethod
    def process_paypal_statement(pdf_path):
        """Process PayPal statement PDF to extract outgoing Coinbase transactions"""
        try:
            transactions = []
            text = ""
            
            # Extract text using pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    try:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                    except:
                        continue
            
            if not text:
                return pd.DataFrame()

            # Pattern to match Coinbase transactions split across lines
            pattern = r'PreApproved Payment Bill User Payment: Coinbase\s*(?:\n|\r\n?)(\d{2}/\d{2}/\d{4})\s+Inc\.\s+Completed\s+USD\s+(-\d+\.\d{2})'
            
            matches = list(re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE))
            
            for match in matches:
                try:
                    date = match.group(1)
                    amount_str = match.group(2)
                    amount = float(amount_str)
                    
                    transactions.append({
                        'date': date,
                        'description': 'Coinbase Investment',
                        'amount': abs(amount),  # Store as positive since it's an investment
                        'type': 'investment',
                        'source': 'coinbase'
                    })
                except:
                    continue

            if transactions:
                df = pd.DataFrame(transactions)
                
                # Sort by date
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date')
                
                return df[['date', 'description', 'amount', 'type', 'source']]
            else:
                return pd.DataFrame()
            
        except Exception as e:
            return pd.DataFrame()

    @staticmethod
    def process_bank_coinbase_transactions():
        """Process manual Coinbase transactions from bank statements"""
        transactions = [
            {
                'date': '02/24/2024',
                'description': 'Coinbase Investment',
                'amount': 10.00,
                'type': 'investment',
                'source': 'coinbase'
            },
            {
                'date': '03/24/2024',
                'description': 'Coinbase Investment',
                'amount': 255.00,
                'type': 'investment',
                'source': 'coinbase'
            }
        ]
        return pd.DataFrame(transactions)

    @staticmethod
    def process_xcel_statement(pdf_path):
        """Process Xcel utility statement"""
        utility_data = []
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
                
                # First try to find the statement date and amount
                pattern1 = r'STATEMENT\s+(?:NUMBER|DATE)\s+(\d{2}/\d{2}/\d{4})\s+AMOUNT\s+DUE\s*\$?(\d+\.\d{2})'
                matches = re.finditer(pattern1, text, re.IGNORECASE)
                for match in matches:
                    date = match.group(1)
                    amount = float(match.group(2))
                    utility_data.append({
                        'date': date,
                        'description': 'Xcel Energy Bill',
                        'amount': amount,
                        'type': 'expense',
                        'category': 'utility',
                        'source': 'xcel'
                    })
                
                # If no matches found, try looking for the account number line which also has date and amount
                if not utility_data:
                    pattern2 = r'ACCOUNT\s+NUMBER\s+DUE\s+DATE\s+AMOUNT\s+DUE.*?(\d{2}/\d{2}/\d{4})\s*\$?(\d+\.\d{2})'
                    matches = re.finditer(pattern2, text, re.IGNORECASE | re.DOTALL)
                    for match in matches:
                        date = match.group(1)
                        amount = float(match.group(2))
                        utility_data.append({
                            'date': date,
                            'description': 'Xcel Energy Bill',
                            'amount': amount,
                            'type': 'expense',
                            'category': 'utility',
                            'source': 'xcel'
                        })
                
                # Remove duplicates based on date and amount
                if utility_data:
                    df = pd.DataFrame(utility_data)
                    df = df.drop_duplicates(subset=['date', 'amount'])
                    return df
                else:
                    return pd.DataFrame()
                    
        except Exception as e:
            print(f"Error processing Xcel statement {pdf_path}: {str(e)}")
            return pd.DataFrame()

    @staticmethod
    def process_credit_card_statement(pdf_path):
        """Process Credit Card statement PDF using CreditCard.py categorization"""
        try:
            # Extract text from PDF
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text()
            
            # Use the transaction extraction from CreditCard.py
            transactions = extract_transactions_from_text(text)
            if not transactions:
                return pd.DataFrame()
            
            # Create DataFrame
            df = pd.DataFrame(transactions)
            
            # Get category rules from CreditCard.py
            category_rules = get_category_rules()
            
            # Apply categorization
            categorization_results = [categorize_transaction(desc, category_rules) for desc in df['description']]
            df['category'] = [result[0] for result in categorization_results]
            
            # Format DataFrame to match expected structure
            df['type'] = 'expense'  # All credit card transactions are expenses
            df['source'] = 'credit_card'
            df['amount'] = df['amount'].abs()  # Ensure amounts are positive
            
            # Extract year from the file path
            year = None
            for dir_name in ['statements2023', 'statements2024', 'statements2025']:
                if dir_name in pdf_path:
                    year = dir_name.replace('statements', '')
                    break
            if not year:
                year = '2024'  # Default if no year found
            
            # Convert date to datetime with proper year
            try:
                # First convert to datetime without year
                df['date'] = pd.to_datetime(df['date'], format='%m/%d', errors='coerce')
                
                # Add the year
                df['date'] = df.apply(
                    lambda row: row['date'].replace(year=int(year)) if pd.notnull(row['date']) else pd.NaT,
                    axis=1
                )
                
                # Convert back to string format
                df['date'] = df['date'].dt.strftime('%m/%d/%Y')
                
                # Drop any rows where date conversion failed
                df = df.dropna(subset=['date'])
                
            except Exception as e:
                print(f"Error converting dates: {str(e)}")
                return pd.DataFrame()
            
            # Select and reorder columns
            return df[['date', 'description', 'amount', 'type', 'source', 'category']]
            
        except Exception as e:
            print(f"Error processing credit card statement: {str(e)}")
            return pd.DataFrame()

    @staticmethod
    def process_paystub(file_path):
        """Process a paystub file and extract pay information"""
        print(f"\nProcessing paystub file: {file_path}")
        
        # Initialize set to track processed pay periods
        processed_periods = set()
        
        try:
            # Try different encodings
            for encoding in ['utf-8', 'latin-1', 'cp1252']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        content = f.read()
                    print(f"Successfully read file with encoding: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            
            # Extract HTML content if it's an MHTML file
            if file_path.lower().endswith('.mhtml'):
                print("Extracting text content from MHTML")
                # Find the HTML part
                html_start = content.find('<html')
                if html_start != -1:
                    content = content[html_start:]
                
                # Parse HTML with BeautifulSoup
                soup = BeautifulSoup(content, 'html.parser')
                content = soup.get_text()
                
                # Decode HTML entities
                content = html.unescape(content)
                
                # Clean up the content
                content = content.replace('=20', '')  # Remove MIME encoding artifacts
                content = content.replace('=\n', '')  # Remove line continuations
                content = re.sub(r'\s+', ' ', content)  # Normalize whitespace
                
                print(f"Content length after cleaning: {len(content)} characters")
                print(f"First 500 characters of cleaned content:\n{content[:500]}")
            
            transactions = []
            
            # Try to match pay information using different patterns
            print("\nTrying to match pay information...")
            
            # Try pattern 1 (most common format)
            print("\nTrying pattern 1...")
            pattern1 = r'Pay Date:?\s*(\d{2}/\d{2}/\d{4})\s*(?:Pay )?Period:?\s*(\d{2}/\d{2}/\d{4})\s*(?:to|-)\s*(\d{2}/\d{2}/\d{4})\s*Gross:?\s*\$?([\d,]+\.\d{2})\s*Net:?\s*\$?([\d,]+\.\d{2})'
            matches1 = re.findall(pattern1, content, re.IGNORECASE | re.DOTALL)
            print(f"Found {len(matches1)} matches with pattern 1")
            
            # Try pattern 2 (alternative format)
            print("\nTrying pattern 2...")
            pattern2 = r'Pay Date:?\s*(\d{2}/\d{2}/\d{4})\s*Pay Period:?\s*(\d{2}/\d{2}/\d{4})\s*-\s*(\d{2}/\d{2}/\d{4})\s*Gross Pay:?\s*\$?([\d,]+\.\d{2})\s*Net Pay:?\s*\$?([\d,]+\.\d{2})'
            matches2 = re.findall(pattern2, content, re.IGNORECASE | re.DOTALL)
            print(f"Found {len(matches2)} matches with pattern 2")
            
            # Try pattern 3 (another alternative format)
            print("\nTrying pattern 3...")
            pattern3 = r'Pay Date:?\s*(\d{2}/\d{2}/\d{4})\s*Pay Period Begin Date:?\s*(\d{2}/\d{2}/\d{4})\s*Pay Period End Date:?\s*(\d{2}/\d{2}/\d{4})\s*Gross:?\s*\$?([\d,]+\.\d{2})\s*Net:?\s*\$?([\d,]+\.\d{2})'
            matches3 = re.findall(pattern3, content, re.IGNORECASE | re.DOTALL)
            print(f"Found {len(matches3)} matches with pattern 3")
            
            # Try pattern 4 (yet another alternative format)
            print("\nTrying pattern 4...")
            pattern4 = r'Payment Date:?\s*(\d{2}/\d{2}/\d{4})\s*Period Start:?\s*(\d{2}/\d{2}/\d{4})\s*Period End:?\s*(\d{2}/\d{2}/\d{4})\s*Gross Amount:?\s*\$?([\d,]+\.\d{2})\s*Net Amount:?\s*\$?([\d,]+\.\d{2})'
            matches4 = re.findall(pattern4, content, re.IGNORECASE | re.DOTALL)
            print(f"Found {len(matches4)} matches with pattern 4")
            
            # Process all matches together
            all_matches = matches1 + matches2 + matches3 + matches4
            print(f"\nProcessing {len(all_matches)} total matches")
            
            for match in all_matches:
                pay_date, start_date, end_date, gross, net = match
                print(f"\nProcessing match:")
                print(f"Pay Date: {pay_date}")
                print(f"Period: {start_date} to {end_date}")
                print(f"Gross: ${gross}")
                print(f"Net: ${net}")
                
                # Convert dates to datetime objects
                pay_date = datetime.strptime(pay_date, '%m/%d/%Y')
                start_date = datetime.strptime(start_date, '%m/%d/%Y')
                end_date = datetime.strptime(end_date, '%m/%d/%Y')
                
                # Skip if we've already processed this pay period
                period_key = (start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d'))
                if period_key in processed_periods:
                    print(f"Skipping duplicate pay period: {period_key}")
                    continue
                processed_periods.add(period_key)
                
                print(f"Found paycheck: Date={pay_date.strftime('%m/%d/%Y')}, Period={start_date.strftime('%m/%d/%Y')} to {end_date.strftime('%m/%d/%Y')}, Net=${net}")
                
                # Calculate days worked in each month
                days_by_month = {}
                current_date = start_date
                while current_date <= end_date:
                    month_key = current_date.strftime('%Y-%m')
                    days_by_month[month_key] = days_by_month.get(month_key, 0) + 1
                    current_date += timedelta(days=1)
                
                print(f"Days worked in each month: {days_by_month}")
                
                # Create transactions for each month based on days worked
                net_amount = float(net.replace(',', ''))
                total_days = sum(days_by_month.values())
                
                for month, days in days_by_month.items():
                    # Calculate prorated amount for this month
                    month_amount = (net_amount * days) / total_days
                    print(f"Created transaction for {month}: ${month_amount:.2f}")
                    
                    transactions.append({
                        'date': pay_date.strftime('%m/%d/%Y'),
                        'description': f"Paycheck for period {start_date.strftime('%m/%d/%Y')} to {end_date.strftime('%m/%d/%Y')} ({days} days)",
                        'amount': month_amount,
                        'type': 'income',
                        'source': 'paystub',
                        'month_year': month
                    })
            
            if transactions:
                df = pd.DataFrame(transactions)
                print("\nCreated DataFrame with transactions:")
                print(df)
                return df
            
            return pd.DataFrame()
            
        except Exception as e:
            print(f"Error processing paystub file: {str(e)}")
            return pd.DataFrame()