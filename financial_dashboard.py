import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os
from pathlib import Path
from statement_processor import StatementProcessor
import urllib.parse

# Set page config - must be the first Streamlit command
st.set_page_config(
    page_title="Financial Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Constants
RENT_COST = 650
WIFI_COST = 12.50

# Jupiter Portfolio bundle URL
JUPITER_BUNDLE_URL = "https://portfolio.jup.ag/portfolio/9HdTq94vWxSv69dNfTwUrxfrrMsxwpEHmHnBS8CiAaeC_6Qaf8uCcYWkWb12FZYUhuqkae3np2WiaZCv7ic4PMf72_CemYfvEaLJxGRGMUXZiqVXuqLYYnAJH589bSFZG8v6Ex_BeYBZwxoUUWazCKn1wvuHjDYCw3xd3a76SSgRDMa7CKt_ADSmgpe7xCZESKC3PzW2RbfGCzCkdyN9r87FL4jyiN2k_FJvhzq3Eu9mf59e6A4qC4bTq6PNptz59zohkNeDUeQ64_28pt5oMhcQTBWBnqSq3XNUuajtehHMFX31wT3NvhnQBU_4ouGvetkZrU7qLoCSavCzcVfqxu14oiszDzPhtMgpmCs_2PQv1xW6VAHDpxAEayVoZUKjpJmD1rsa9Mb4WhNsWHBi_4xdm7SXuPSBgsbQcS3bmrmAxKjiFSA7XeG78oLY28k29_ENKfwxNngDYnqjDP4vczQ3FDuLvgSn3TfWJHNDJbiHqc_FHk1SGeCynN8Tqifj36RYLCnxvqF56R2azTfpX5uGWsm"  # Replace with your bundle URL

def create_monthly_overview(income_data, expense_data):
    """Create monthly overview charts"""
    # Convert dates to datetime and extract year-month
    income_data['date'] = pd.to_datetime(income_data['date'], format='%m/%d/%Y', errors='coerce')
    expense_data['date'] = pd.to_datetime(expense_data['date'], format='%m/%d/%Y', errors='coerce')
    
    # Group by month
    income_by_month = income_data.groupby(income_data['date'].dt.strftime('%Y-%m'))['amount'].sum()
    expenses_by_month = expense_data.groupby(expense_data['date'].dt.strftime('%Y-%m'))['amount'].sum()
    
    # Create figure
    fig = go.Figure()
    fig.add_trace(go.Bar(x=income_by_month.index, y=income_by_month.values, name='Income'))
    fig.add_trace(go.Bar(x=expenses_by_month.index, y=expenses_by_month.values, name='Expenses'))
    fig.update_layout(title='Monthly Income vs Expenses', barmode='group')
    return fig

def create_expense_breakdown(expense_data):
    """Create expense breakdown charts"""
    # Group expenses by category
    expense_by_category = expense_data.groupby('category')['amount'].sum().reset_index()
    
    # Create pie chart
    fig = px.pie(expense_by_category, values='amount', names='category', title='Expenses by Category')
    return fig

def create_investment_chart(investment_data):
    """Create investment tracking chart"""
    if investment_data.empty:
        return None
        
    # Convert dates to datetime
    investment_data['date'] = pd.to_datetime(investment_data['date'], format='%m/%d/%Y', errors='coerce')
    
    # Calculate cumulative investment
    investments_by_month = investment_data.groupby(investment_data['date'].dt.strftime('%Y-%m'))['amount'].sum().cumsum()
    
    # Create figure
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=investments_by_month.index, y=investments_by_month.values, 
                            mode='lines+markers', name='Cumulative Investment'))
    fig.update_layout(title='Investment Growth')
    return fig

def get_monthly_metrics(income_data, expense_data, investment_data, selected_month):
    """Calculate metrics for a specific month"""
    # Convert dates to datetime
    income_data['date'] = pd.to_datetime(income_data['date'], format='%m/%d/%Y', errors='coerce')
    expense_data['date'] = pd.to_datetime(expense_data['date'], format='%m/%d/%Y', errors='coerce')
    investment_data['date'] = pd.to_datetime(investment_data['date'], format='%m/%d/%Y', errors='coerce')
    
    # Filter data for selected month
    month_income = income_data[income_data['date'].dt.strftime('%Y-%m') == selected_month]['amount'].sum()
    
    # Get actual utility cost for this month
    month_utility = expense_data[
        (expense_data['date'].dt.strftime('%Y-%m') == selected_month) &
        (expense_data['description'].str.contains('Xcel Energy Bill', case=False, na=False))
    ]['amount'].abs().sum()
    
    # Filter out fixed expenses and large tuition payments
    month_expenses_df = expense_data[
        (expense_data['date'].dt.strftime('%Y-%m') == selected_month) &
        ~(
            (expense_data['description'].str.contains('Josh Kerner', case=False, na=False)) |
            (expense_data['description'].str.contains('Alex Szyendry', case=False, na=False)) |
            (expense_data['description'].str.contains(' u of st thomas', case=False, na=False) & 
             expense_data['amount'].abs() > 500) |
            (expense_data['description'].str.contains('Xcel Energy Bill', case=False, na=False))  # Exclude utility from variable expenses
        )
    ]
    
    month_expenses = month_expenses_df['amount'].abs().sum()  # Variable expenses only
    
    month_investment = investment_data[investment_data['date'].dt.strftime('%Y-%m') == selected_month]['amount'].sum()
    
    # Calculate fixed and variable expenses
    # Only include fixed expenses from June 2024 onwards
    selected_date = pd.to_datetime(selected_month + '-01')
    if selected_date >= pd.to_datetime('2024-06-01'):
        fixed_expenses = RENT_COST + WIFI_COST + month_utility  # Use actual utility cost
    else:
        fixed_expenses = 0
    
    variable_expenses = month_expenses  # Variable expenses are all monthly expenses except fixed costs
    total_expenses = fixed_expenses + variable_expenses  # Add fixed expenses to get total
    
    # Calculate net amounts
    net_monthly = month_income - total_expenses
    net_monthly_with_investments = month_income - total_expenses - month_investment
    
    return {
        'income': month_income,
        'expenses': variable_expenses,  # Changed to show only variable expenses
        'net': net_monthly,
        'net_with_investments': net_monthly_with_investments,
        'fixed': fixed_expenses,
        'variable': variable_expenses,
        'total': total_expenses,
        'investment': month_investment,
        'utility': month_utility  # Add actual utility cost to metrics
    }

def get_investment_metrics(investment_data, selected_year):
    """Calculate investment metrics for the selected year and cumulative"""
    if investment_data.empty:
        return {
            'yearly_2024': 0,
            'yearly_2025': 0,
            'monthly': 0
        }
    
    # Convert dates to datetime if not already
    if not pd.api.types.is_datetime64_any_dtype(investment_data['date']):
        investment_data['date'] = pd.to_datetime(investment_data['date'], format='%m/%d/%Y', errors='coerce')
    
    # Calculate yearly investments
    yearly_2024 = investment_data[investment_data['date'].dt.year == 2024]['amount'].sum()
    yearly_2025 = investment_data[investment_data['date'].dt.year == 2025]['amount'].sum()
    
    # Calculate monthly investment for selected year
    monthly = investment_data[
        (investment_data['date'].dt.year == int(selected_year))
    ]['amount'].sum()
    
    return {
        'yearly_2024': yearly_2024,
        'yearly_2025': yearly_2025,  # Fixed: Use yearly_2025 instead of yearly_2024 + yearly_2025
        'monthly': monthly
    }

def categorize_transaction(description, amount):
    """Categorize a transaction based on its description and amount"""
    description = description.lower()
    
    # Skip large University of St Thomas transactions (likely tuition)
    if " u of st thomas" in description and abs(amount) > 100:
        return None
        
    # Food/Dining
    if any(keyword.lower() in description for keyword in [
        'RESTAURANT', 'DOORDASH', 'UBER EATS', 'GRUBHUB', 'MCDONALD',
        'CHIPOTLE', 'STARBUCKS', 'SUBWAY', 'PANERA', 'DUNKIN',
        'SHAKE SHACK', 'WINGSTOP', 'TACO BELL', 'POPEYES', 'SUSHI',
        'PIZZA', 'CAFE', 'DELI', 'BAKERY', 'COFFEE', 'DAIRY QUEEN',
        'WENDY\'S', 'BURGER', 'IHOP', 'DOMINO\'S', 'CULVER', 'COOKIE',
        'SWEET MARTHA', 'U OF ST. THOMAS RETAIL', 'CARIBOU',
        'JIMMY JOHN', 'NOODLES', 'PANDA EXPRESS', 'CHICK-FIL-A',
        'BUFFALO WILD', 'FIVE GUYS', 'QDOBA', 'ARBY', 'KFC', 'CHILIS',
        'JERSEY MIKES', 'DAVANNIS', 'OWLS-N-THINGS', 'KRISPY KREME',
        'PANCEHROS', 'SAKANASAINT', 'FARMERS FRIDGE', 'LOWCOUNTRY',
        'MITSUWA MRKTPLACE', 'PASTRY HOUSE', 'DAVES HOT CHICKEN', 'CHERRYBERRY',
        'SPO*LOSOCAMPO', 'LIONS TAPEDEN', 'UEP*OKIDOKI', 'PAPA MURPHY\'S',
        'SONIC DRIVE IN'
    ]):
        return 'Food/Dining'
        
    # Grocery
    if any(keyword.lower() in description for keyword in [
        'GROCERY', 'MARKET', 'WHOLE FOODS', 'TRADER', 'ALDI',
        'COSTCO', 'SAM\'S CLUB', 'COOP', 'HY-VEE', 'CUB FOODS',
        'LUNDS', 'BYERLYS', 'FRESH THYME', 'INSTACART',
        'CERMAK', 'FESTIVAL FOODS', 'FRESH MARKET',
        'JERRY\'S FOODS', 'KOWALSKI\'S', 'WALMART', 'TARGET',
        'DOLLAR TREE', 'FIVE BELOW', 'WALGREENS', 'CVS', 'SUPER ONE'
    ]):
        return 'Grocery'
        
    # Automotive
    if any(keyword.lower() in description for keyword in [
        'SHELL', 'EXXON', 'MOBIL', 'SPEEDWAY', 'CHEVRON', 'BP',
        'KWIK TRIP', 'HOLIDAY', 'GAS', 'FLEET FARM FUEL', 'AUTOZONE',
        'DISCOUNT TIRE', 'JIFFY LUBE', 'VALVOLINE', 'MIDAS', 'AUTO',
        'TGK AUTO', 'O\'REILLY', 'ADVANCE AUTO', 'CAR WASH', 'NAPA',
        'MARATHON', 'CASEY\'S', 'FLEET FARM CWASH', 'FLEET FARM'
    ]):
        return 'Automotive'
        
    # Transportation
    if any(keyword.lower() in description for keyword in [
        'UBER TRIP', 'LYFT', 'DELTA', 'AMERICAN AIRLINES', 'UNITED',
        'AMTRAK', 'METRO', 'TRANSIT', 'PARKING', 'TOLLWAY',
        'TAXI', 'CAB', 'RENTAL', 'SPIRIT AIR', 'FRONTIER',
        'SOUTHWEST', 'AIRPORT', 'RAIL', 'BUS', 'FERRY', 'AMOCO',
        'MPLSMINNEAPOLISMN', 'CHASKA LICENSE', 'SUNCNTRY', 'MN COURT',
        'ST PAUL IMPOUND', 'CSC SERVICEWORKSAINT PAULMN', '60059 - CITY CENTER RAMINNEAPOLISMN'
    ]) and 'uber eats' not in description:  # Exclude food delivery
        return 'Transportation'
        
    # Entertainment
    if any(keyword.lower() in description for keyword in [
        'NETFLIX', 'SPOTIFY', 'HULU', 'DISNEY+', 'HBO MAX',
        'PARAMOUNT+', 'AMC', 'CINEMA', 'THEATRE', 'THEATER',
        'STEAM GAMES', 'PLAYSTATION', 'XBOX', 'NINTENDO',
        'APPLE TV', 'PRIME VIDEO', 'PEACOCK', 'SHOWTIME',
        'FANDANGO', 'MOVIE', 'BOWL', 'ARCADE', 'ZOO',
        'DISNEY', 'UNIVERSAL', 'CONCERT', 'TICKET',
        'AMAZON', 'AMZN MKTP', 'BEST BUY', 'EBAY', 'ETSY',
        'WAYFAIR', 'IKEA', 'HOME DEPOT', 'LOWES', 'MICHAELS',
        'BED BATH', 'APPLE.COM', 'MICROSOFT', 'OFFICE DEPOT',
        'STAPLES', 'AT&T', 'VERIZON', 'T-MOBILE', 'XFINITY',
        'INSURANCE', 'GOOGLE', 'PAYPAL', 'VENMO', 'GOLF ZONE',
        'INNOVATIVE FOTO BOOTH', 'LIQOUR', 'SALLYS', 'BLARNEY',
        'PATINA', 'MARSHALL LIQOUR', 'MINNESOTA WLDST', 'KINGSISLE',
        'OAKBROOK', 'MALL', 'IL', 'SP TC RUNNING', 'TLF*A JOHNSON FLORIST',
        'AE RETAIL', 'U OF M-ARB', 'GESMN ROSE CR', 'KENDRA SCOTT', 'MN STATE FAIR',
        'BEAUTY LABEDEN', 'PANDORA', 'MARSHALL', 'SCOTTS LIQUORSAINT PAULMN', 'WWW.', 'QUICKNODE',
        'MINNESOTA STATE FAIR', 'Can Can Wonderland', 'AIRBNB', 'TJMAXX', 'PARK LIQUORSAINT PAULMN',
        'Scheels', 'MENARDS', 'ASIAN MARTEDEN PRAIRIEMN', 'Sea Life Center', 'TRUCLINH BUI', 'DEXTOOLS API',
        'X CORP', 'CRUNCHYROLL'
    ]):
        return 'Entertainment'
        
    # Personal Care
    if any(keyword.lower() in description for keyword in [
        'MASSAGE', 'FITNESS', 'GYM', 'SALON', 'BARBER',
        'GREAT CLIPS', 'SUPERCUTS', 'PLANET FITNESS',
        'LA FITNESS', 'LIFETIME', 'ANYTIME FITNESS',
        'VITAMIN', 'SUPPLEMENTS', 'CLINIC', 'DENTAL',
        'PHARMACY', 'WELLNESS', 'HEALTH', 'SEPHORA', 'ULTA', 'INTUIT', 'MEDTRONIC TWIN'
    ]):
        return 'Personal Care'
        
    # Clothes
    if any(keyword.lower() in description for keyword in [
        'NIKE', 'ADIDAS', 'GAP', 'OLD NAVY', 'ZARA', 'H&M',
        'FOREVER 21', 'LULULEMON', 'REI', 'NORTH FACE',
        'PATAGONIA', 'UNDER ARMOUR', 'FOOT LOCKER',
        'MARSHALLS', 'TJ MAXX', 'ROSS', 'KOHL\'S', 'MACY\'S',
        'NORDSTROM', 'ATHLETA', 'JCPENNEY', 'UNIQLO',
        'AMERICAN EAGLE', 'AERIE', 'VICTORIA\'S SECRET'
    ]):
        return 'Clothes'
    
    # Return Other for anything else that's not explicitly excluded
    return 'Other'

def process_transaction_for_budget(row):
    """Process a single transaction for budget analysis"""
    # Skip rent and utilities which are handled separately
    if any(name.lower() in str(row['description']).lower() for name in ['Josh Kerner', 'Alex Szyendry']):
        return None
        
    # Skip large St. Thomas tuition payments (only for expenses)
    if row['type'] == 'expense' and " u of st thomas" in str(row['description']).lower() and abs(row['amount']) > 500:
        return None
        
    # Get the category
    category = categorize_transaction(str(row['description']), row['amount'])
    if category:
        return {
            'date': row['date'],
            'description': row['description'],
            'amount': abs(row['amount']),  # Use absolute value for consistency
            'category': category,
            'source': row.get('source', 'unknown')
        }
    return None

@st.cache_data
def load_yearly_data(year):
    """Load and cache all data for a specific year"""
    processor = StatementProcessor()
    income_data = pd.DataFrame()
    expense_data = pd.DataFrame()
    investment_data = pd.DataFrame()
    
    # Process bank statements for the year
    bank_dir = Path(f"bankstatements{year}")
    if bank_dir.exists():
        for file in bank_dir.glob("*.pdf"):
            df = processor.process_bank_statement(str(file))
            if not df.empty:
                # Convert date format for bank transactions
                df['date'] = df['date'] + f", {year}"
                df['date'] = pd.to_datetime(df['date'], format='%b %d, %Y').dt.strftime('%m/%d/%Y')
                
                # Split bank transactions into income and expenses
                bank_income = df[df['type'] == 'income'].copy()
                bank_expenses = df[df['type'] == 'expense'].copy()
                
                # Process bank expenses for budget categorization
                categorized_expenses = []
                for _, row in bank_expenses.iterrows():
                    processed = process_transaction_for_budget(row)
                    if processed:
                        processed['source'] = 'bank'
                        categorized_expenses.append(processed)
                
                if categorized_expenses:
                    expense_data = pd.concat([
                        expense_data, 
                        pd.DataFrame(categorized_expenses)
                    ], ignore_index=True)
                
                if not bank_income.empty:
                    income_data = pd.concat([income_data, bank_income], ignore_index=True)
    
    # Process Venmo statements for the year
    venmo_dir = Path(f"VenmoStatements{year}")
    if venmo_dir.exists():
        for file in venmo_dir.glob("*.csv"):
            try:
                df = processor.process_venmo_statement(str(file))
                if not df.empty:
                    # Split Venmo transactions into income and expenses
                    venmo_income = df[df['type'] == 'income'].copy()
                    venmo_expenses = df[df['type'] == 'expense'].copy()
                    
                    # Process Venmo expenses for budget categorization
                    categorized_venmo = []
                    for _, row in venmo_expenses.iterrows():
                        processed = {
                            'date': row['date'],
                            'description': row['description'],
                            'amount': abs(row['amount']),
                            'category': 'Other',  # Always categorize Venmo as Other
                            'source': 'venmo',
                            'type': 'expense'
                        }
                        categorized_venmo.append(processed)
                    
                    if categorized_venmo:
                        expense_data = pd.concat([
                            expense_data, 
                            pd.DataFrame(categorized_venmo)
                        ], ignore_index=True)
                    
                    if not venmo_income.empty:
                        income_data = pd.concat([income_data, venmo_income], ignore_index=True)
            except Exception as e:
                st.warning(f"Error processing Venmo file {file.name}: {str(e)}")
    
    # Process credit card statements for the year
    cc_dir = Path(f"statements{year}")
    if cc_dir.exists():
        for file in cc_dir.glob("*.pdf"):
            df = processor.process_credit_card_statement(str(file))
            if not df.empty:
                try:
                    df['date'] = pd.to_datetime(df['date'], format='%m/%d/%Y', errors='coerce')
                    df = df.dropna(subset=['date'])
                    df['date'] = df['date'].dt.strftime('%m/%d/%Y')
                    expense_data = pd.concat([expense_data, df], ignore_index=True)
                except Exception as e:
                    st.warning(f"Error processing dates in credit card file {file.name}: {str(e)}")
    
    # Process Xcel statements
    xcel_dir = Path("XcelUtilitystatements")
    if xcel_dir.exists():
        for file in xcel_dir.glob("*.pdf"):
            df = processor.process_xcel_statement(str(file))
            if not df.empty:
                expense_data = pd.concat([expense_data, df], ignore_index=True)
    
    # Process investment data
    bank_coinbase_data = processor.process_bank_coinbase_transactions()
    investment_data = pd.DataFrame()  # Initialize empty DataFrame
    
    # Add bank statement Coinbase transactions first
    if not bank_coinbase_data.empty:
        investment_data = pd.concat([investment_data, bank_coinbase_data], ignore_index=True)
    
    def process_paypal_year(year_to_load):
        """Process PayPal statements for a specific year using new logic"""
        transactions_by_month = {}
        total_invested = 0
        seen_transactions = set()
        
        paypal_dir = Path(f"paypalstatement{year_to_load}")
        if paypal_dir.exists():
            for file in sorted(paypal_dir.glob("*.pdf")) + sorted(paypal_dir.glob("*.PDF")):
                df = processor.process_paypal_statement(str(file))
                
                if not df.empty:
                    # Convert dates and sort transactions
                    df['date'] = pd.to_datetime(df['date'])
                    df = df.sort_values('date')
                    
                    # Process transactions, avoiding duplicates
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
                        
                        if month_key not in transactions_by_month:
                            transactions_by_month[month_key] = []
                            
                        transactions_by_month[month_key].append({
                            'date': date_str,
                            'amount': amount,
                            'description': 'Coinbase Investment',
                            'type': 'investment',
                            'source': 'coinbase'
                        })
                        total_invested += amount
        
        # Convert transactions to DataFrame
        all_transactions = []
        for month_transactions in transactions_by_month.values():
            all_transactions.extend(month_transactions)
            
        if all_transactions:
            return pd.DataFrame(all_transactions)
        return pd.DataFrame()
    
    # Process both years
    for year_to_load in ["2024", "2025"]:
        df = process_paypal_year(year_to_load)
        if not df.empty:
            investment_data = pd.concat([investment_data, df], ignore_index=True)
    
    # Convert all dates to datetime
    income_data['date'] = pd.to_datetime(income_data['date'], format='%m/%d/%Y', errors='coerce')
    expense_data['date'] = pd.to_datetime(expense_data['date'], format='%m/%d/%Y', errors='coerce')
    investment_data['date'] = pd.to_datetime(investment_data['date'], format='%m/%d/%Y', errors='coerce')
    
    # Drop rows with invalid dates
    income_data = income_data.dropna(subset=['date'])
    expense_data = expense_data.dropna(subset=['date'])
    investment_data = investment_data.dropna(subset=['date'])
    
    # Filter for the selected year
    income_data = income_data[income_data['date'].dt.year == int(year)]
    expense_data = expense_data[expense_data['date'].dt.year == int(year)]
    # Note: We don't filter investment data by year since we want to show cumulative investments
    
    # Calculate yearly totals
    yearly_totals = {
        'income': income_data['amount'].sum(),
        'expenses': expense_data['amount'].abs().sum(),
        'investments': investment_data['amount'].sum(),  # Add investments to yearly totals
        'net': income_data['amount'].sum() - expense_data['amount'].abs().sum()
    }
    
    return income_data, expense_data, investment_data, yearly_totals

@st.cache_data
def get_monthly_data(income_data, expense_data, investment_data, selected_month):
    """Get data for a specific month"""
    # Filter for selected month
    income_transactions = income_data[income_data['date'].dt.strftime('%Y-%m') == selected_month].copy()
    expense_transactions = expense_data[expense_data['date'].dt.strftime('%Y-%m') == selected_month].copy()
    investment_transactions = investment_data[investment_data['date'].dt.strftime('%Y-%m') == selected_month].copy()
    
    # Filter out fixed costs
    expense_transactions = expense_transactions[
        ~(
            (expense_transactions['description'].str.contains('Josh Kerner', case=False, na=False)) |
            (expense_transactions['description'].str.contains('Alex Szyendry', case=False, na=False))
        )
    ]
    
    return income_transactions, expense_transactions, investment_transactions

def calculate_utility_budget(expense_data):
    """Calculate average utility cost from Xcel statements"""
    utility_bills = expense_data[
        expense_data['description'].str.contains('Xcel Energy Bill', case=False, na=False)
    ]['amount'].abs()
    
    if not utility_bills.empty:
        return utility_bills.mean()
    return 0

def process_venmo_transactions(venmo_data, selected_month):
    """Process Venmo transactions to only count as expenses when outgoing > incoming"""
    # Filter for selected month
    month_data = venmo_data[venmo_data['date'].dt.strftime('%Y-%m') == selected_month]
    
    # Split into income and expenses
    income = month_data[month_data['type'] == 'income']
    expenses = month_data[month_data['type'] == 'expense']
    
    # Calculate totals (excluding rent and WiFi)
    total_income = income['amount'].sum()
    total_expenses = expenses[
        ~(
            (expenses['amount'].abs() == 650) |  # Exclude rent
            (expenses['amount'].abs() == 12.50)  # Exclude WiFi
        )
    ]['amount'].sum()
    
    # Debug output
    st.write(f"Venmo for {selected_month}:")
    st.write(f"Incoming: ${total_income:.2f}")
    st.write(f"Outgoing: ${total_expenses:.2f}")
    
    # Only process if outgoing > incoming
    if total_expenses > total_income:
        # Sort expenses by date to process them in order
        expenses = expenses[
            ~(
                (expenses['amount'].abs() == 650) |  # Exclude rent
                (expenses['amount'].abs() == 12.50)  # Exclude WiFi
            )
        ].sort_values('date')
        
        # Calculate running total and find transactions that exceed income
        running_total = 0
        transactions_to_include = []
        
        for _, row in expenses.iterrows():
            running_total += row['amount']
            # Only include this transaction if it puts us over the income threshold
            if running_total > total_income:
                transactions_to_include.append(row)
                break  # Stop after finding the transaction that puts us over
        
        # Create DataFrame with selected transactions
        if transactions_to_include:
            return pd.DataFrame(transactions_to_include)
    
    return pd.DataFrame()

def main():
    st.title("Personal Financial Dashboard")
    
    # Sidebar for year and month selection
    st.sidebar.title("Dashboard Controls")
    selected_year = st.sidebar.selectbox(
        "Select Year",
        ["2024", "2025"],
        index=0
    )
    
    # Load yearly data (cached)
    income_data, expense_data, investment_data, yearly_totals = load_yearly_data(selected_year)
    
    # Get available months
    if not income_data.empty:
        available_months = sorted(income_data['date'].dt.strftime('%Y-%m').unique())
        if available_months:
            selected_month = st.sidebar.selectbox(
                "Select Month",
                available_months,
                index=len(available_months)-1
            )
        else:
            st.warning(f"No income data available for {selected_year}")
            return
    else:
        st.warning(f"No income data available for {selected_year}")
        return
    
    # Get monthly data (cached)
    income_transactions, expense_transactions, investment_transactions = get_monthly_data(
        income_data, expense_data, investment_data, selected_month
    )
    
    # Calculate monthly metrics
    monthly_metrics = get_monthly_metrics(income_transactions, expense_transactions, investment_transactions, selected_month)
    investment_metrics = get_investment_metrics(investment_data, selected_year)
    
    # Calculate utility budget
    utility_budget = calculate_utility_budget(expense_data)
    
    # Main content area
    tab1, tab2, tab3 = st.tabs(["Overview", "Budget Analysis", "Investment Portfolio"])
    
    with tab1:
        st.subheader(f"Monthly Overview - {selected_month}")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Monthly Income", f"${monthly_metrics['income']:,.2f}")
            st.metric("Monthly Expenses", f"${monthly_metrics['expenses']:,.2f}")
            st.metric("Net Monthly", f"${monthly_metrics['net']:,.2f}")
            st.metric("Net Monthly W/Investments", f"${monthly_metrics['net_with_investments']:,.2f}")
        
        with col2:
            st.metric("Monthly Investment", f"${monthly_metrics['investment']:,.2f}")
            st.metric("Total Investment 2024", f"${investment_metrics['yearly_2024']:,.2f}")
            st.metric("Total Investment 2025", f"${investment_metrics['yearly_2025']:,.2f}")
        
        with col3:
            st.metric("Fixed Expenses", f"${monthly_metrics['fixed']:,.2f}")
            st.metric("Variable Expenses", f"${monthly_metrics['variable']:,.2f}")
            st.metric("Total Expenses", f"${monthly_metrics['total']:,.2f}")
        
        # Charts section
        st.subheader("Monthly Overview")
        col1, col2 = st.columns(2)
        
        with col1:
            if not income_data.empty or not expense_data.empty:
                fig = create_monthly_overview(income_data, expense_data)
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            if not investment_data.empty:
                fig = create_investment_chart(investment_data)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.subheader("Budget Analysis")
        
        # Calculate average utility cost for budget
        utility_budget = calculate_utility_budget(expense_data)
        
        # Get actual utility cost for this month
        month_utility = monthly_metrics['utility']
        
        # Define fixed budget values and colors
        budget_values = {
            'Food/Dining': 150,
            'Grocery': 225,
            'Automotive': 80,
            'Transportation': 20,
            'Entertainment': 120,
            'Personal Care': 30,
            'Clothes': 0,
            'Other': 25,
            'Fixed Costs': RENT_COST + WIFI_COST + utility_budget  # Use average utility for budget
        }
        total_budget = sum(budget_values.values())  # Total budget including fixed costs
        
        # Professional colors
        COLORS = {
            'over_budget': '#dc3545',   # Professional red
            'under_budget': '#28a745',  # Professional green
            'neutral': '#6c757d'        # Professional gray
        }
        
        # Filter transactions for selected month and exclude fixed expenses
        filtered_expense_data = expense_transactions[
            ~(
                (expense_transactions['description'].str.contains('Josh Kerner', case=False, na=False)) |
                (expense_transactions['description'].str.contains('Alex Szyendry', case=False, na=False)) |
                (expense_transactions['description'].str.contains('Xcel Energy Bill', case=False, na=False))  # Exclude utility from variable expenses
            )
        ].copy()
        
        # Process Venmo transactions
        venmo_data = expense_transactions[expense_transactions['source'] == 'venmo']
        venmo_expenses = process_venmo_transactions(venmo_data, selected_month)
        if not venmo_expenses.empty:
            filtered_expense_data = pd.concat([filtered_expense_data, venmo_expenses], ignore_index=True)
        
        # Group expenses by category and calculate totals for the selected month
        category_totals = filtered_expense_data.groupby('category')['amount'].sum().abs()
        
        # Add fixed costs to category totals using actual utility cost
        selected_date = pd.to_datetime(selected_month + '-01')
        if selected_date >= pd.to_datetime('2024-06-01'):
            category_totals['Fixed Costs'] = RENT_COST + WIFI_COST + month_utility  # Use actual utility cost
        
        # Create comparison DataFrame with all budget categories
        all_categories = list(budget_values.keys())
        comparison_df = pd.DataFrame({
            'Category': all_categories,
            'Monthly Spending': [category_totals.get(cat, 0) for cat in all_categories],
            'Budget': [budget_values[cat] for cat in all_categories],
        })
        
        # Calculate differences and percentages
        comparison_df['Difference'] = comparison_df['Monthly Spending'] - comparison_df['Budget']
        comparison_df['% of Budget'] = (comparison_df['Monthly Spending'] / comparison_df['Budget'] * 100).round(1)
        
        # Add total row - use the same total as in Overview tab
        total_spending = monthly_metrics['total']  # Use the same total as Overview tab
        total_row = pd.DataFrame({
            'Category': ['Total'],
            'Monthly Spending': [total_spending],
            'Budget': [total_budget],
            'Difference': [total_spending - total_budget],
            '% of Budget': [(total_spending / total_budget * 100).round(1)]
        })
        comparison_df = pd.concat([comparison_df, total_row], ignore_index=True)
        
        # Display summary metrics with color coding
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Monthly Budget", f"${total_budget:,.2f}")
        with col2:
            st.metric("Monthly Spending", f"${total_spending:,.2f}")
        with col3:
            over_under = total_spending - total_budget
            st.metric("Over/Under Budget", 
                     f"${over_under:,.2f}",
                     f"{(over_under/total_budget*100):.1f}%",
                     delta_color="inverse")
        
        # Create side-by-side comparison
        st.subheader("Budget vs Actual Spending")
        col1, col2 = st.columns(2)
        
        with col1:
            # Create bar chart comparing budget vs actual spending with hover details
            viz_df = comparison_df[comparison_df['Category'] != 'Total'].copy()
            
            # Get transaction details for hover
            category_transactions = {}
            for category in viz_df['Category']:
                if category == 'Fixed Costs':
                    details = [
                        f"Rent: ${RENT_COST:.2f}",
                        f"WiFi: ${WIFI_COST:.2f}",
                        f"Utilities: ${utility_budget:.2f}"
                    ]
                    category_transactions[category] = "<br>".join(details)
                else:
                    cat_trans = filtered_expense_data[filtered_expense_data['category'] == category]
                    if not cat_trans.empty:
                        details = [
                            f"{row['date'].strftime('%m/%d')}: {row['description'].split(' - ')[0] if ' - ' in row['description'] else row['description'].split()[0]} (${abs(row['amount']):.2f})"
                            for _, row in cat_trans.iterrows()
                        ]
                        category_transactions[category] = "<br>".join(details)
                    else:
                        category_transactions[category] = "No transactions"
            
            fig_bar = go.Figure()
            
            # Add budget bars
            fig_bar.add_trace(go.Bar(
                name='Budget',
                x=viz_df['Category'],
                y=viz_df['Budget'],
                marker_color=COLORS['neutral'],
                hovertemplate='Budget: $%{y:.2f}<extra></extra>'
            ))
            
            # Add actual spending bars with transaction details in hover
            fig_bar.add_trace(go.Bar(
                name='Actual',
                x=viz_df['Category'],
                y=viz_df['Monthly Spending'],
                marker_color=[
                    COLORS['over_budget'] if row['Monthly Spending'] > row['Budget']
                    else COLORS['under_budget'] if row['Monthly Spending'] < row['Budget']
                    else COLORS['neutral']
                    for _, row in viz_df.iterrows()
                ],
                hovertemplate='Actual: $%{y:.2f}<br><br>Transactions:<br>%{customdata}<extra></extra>',
                customdata=[category_transactions[cat] for cat in viz_df['Category']]
            ))
            
            fig_bar.update_layout(
                title=f'Budget vs Actual by Category - {selected_month}',
                barmode='group',
                height=400
            )
            st.plotly_chart(fig_bar, use_container_width=True)
        
        with col2:
            # Display detailed transactions for "Other" category
            st.write("**'Other' Category Transactions**")
            other_transactions = filtered_expense_data[
                filtered_expense_data['category'] == 'Other'
            ].sort_values('date', ascending=False)
            
            if not other_transactions.empty:
                other_df = pd.DataFrame({
                    'Date': other_transactions['date'].dt.strftime('%Y-%m-%d'),
                    'Description': other_transactions['description'],
                    'Amount': other_transactions['amount'].abs()
                })
                other_df['Amount'] = other_df['Amount'].apply(lambda x: f"${x:,.2f}")
                st.dataframe(other_df, use_container_width=True)
            else:
                st.write("No transactions categorized as 'Other'")
        
        # Display category breakdown with averages and hover details
        st.subheader("Category Analysis")
        col1, col2 = st.columns(2)
        
        with col1:
            # Display category totals with budget comparison
            st.write("**Category Breakdown**")
            display_df = comparison_df[['Category', 'Monthly Spending', 'Budget', 'Difference', '% of Budget']].copy()
            
            # Format currency
            display_df['Monthly Spending'] = display_df['Monthly Spending'].apply(lambda x: f"${x:,.2f}")
            display_df['Budget'] = display_df['Budget'].apply(lambda x: f"${x:,.2f}")
            display_df['Difference'] = display_df.apply(
                lambda row: f"${row['Difference']:,.2f}",
                axis=1
            )
            display_df['% of Budget'] = display_df['% of Budget'].apply(lambda x: f"{x}%")
            
            # Create styled dataframe
            st.dataframe(
                data=display_df,
                column_config={
                    "Category": st.column_config.TextColumn(
                        "Category",
                        width="medium"
                    ),
                    "Monthly Spending": st.column_config.TextColumn(
                        "Monthly Spending",
                        width="medium"
                    ),
                    "Budget": st.column_config.TextColumn(
                        "Budget",
                        width="medium"
                    ),
                    "Difference": st.column_config.TextColumn(
                        "Difference",
                        width="medium"
                    ),
                    "% of Budget": st.column_config.TextColumn(
                        "% of Budget",
                        width="small"
                    )
                },
                hide_index=True,
                use_container_width=True,
                column_order=["Category", "Monthly Spending", "Budget", "Difference", "% of Budget"]
            )

            # Add expandable transaction details for each category
            st.write("")  # Add some spacing
            st.write("**Transaction Details (Click to Expand)**")
            
            for category in all_categories:
                if category == 'Fixed Costs':
                    with st.expander(f"Fixed Costs (Total: ${budget_values['Fixed Costs']:,.2f})"):
                        st.write(f"Rent: ${RENT_COST:,.2f}")
                        st.write(f"WiFi: ${WIFI_COST:,.2f}")
                        st.write(f"Utilities (Budget): ${utility_budget:,.2f}")
                        st.write(f"Utilities (Actual): ${month_utility:,.2f}")
                        st.write(f"Total Fixed Costs: ${RENT_COST + WIFI_COST + month_utility:,.2f}")
                else:
                    # Get transactions for this category
                    cat_trans = filtered_expense_data[filtered_expense_data['category'] == category]
                    
                    if not cat_trans.empty:
                        # Calculate total for this category
                        cat_total = cat_trans['amount'].abs().sum()
                        
                        # Create expander with category name and total
                        with st.expander(f"{category} (Total: ${cat_total:,.2f})"):
                            # Create DataFrame for transactions
                            trans_df = pd.DataFrame({
                                'Date': cat_trans['date'].dt.strftime('%Y-%m-%d'),
                                'Description': cat_trans['description'],
                                'Amount': cat_trans['amount'].abs().apply(lambda x: f"${x:,.2f}")
                            })
                            
                            # Display transactions
                            st.dataframe(
                                trans_df,
                                hide_index=True,
                                use_container_width=True
                            )

            # Apply color styling using CSS
            st.markdown("""
                <style>
                /* Style for the entire table */
                .stDataFrame table {
                    font-family: -apple-system, BlinkMacSystemFont, sans-serif;
                }
                
                /* Style for cells containing dollar amounts */
                .stDataFrame [data-testid="stDataFrameCell"] {
                    font-family: monospace;
                }
                
                /* Style for Monthly Spending cells */
                .stDataFrame [data-testid="stDataFrameCell"]:nth-child(2) {
                    color: var(--neutral-color);
                }
                
                /* Style for Monthly Spending over budget */
                .stDataFrame tr:not(:last-child) [data-testid="stDataFrameCell"]:nth-child(2) {
                    color: var(--neutral-color) !important;
                }
                
                /* Style for rows where spending > budget */
                .stDataFrame tr:has([data-testid="stDataFrameCell"]:nth-child(4):contains("$")) {
                    background-color: rgba(220, 53, 69, 0.5) !important;
                }
                
                /* Style for rows where spending < budget */
                .stDataFrame tr:has([data-testid="stDataFrameCell"]:nth-child(4):contains("$-")) {
                    background-color: rgba(40, 167, 69, 0.5) !important;
                }
                
                /* Style for negative differences (under budget) */
                .stDataFrame [data-testid="stDataFrameCell"]:has([data-testid="stMarkdownContainer"]:contains("$-")) {
                    color: #28a745 !important;
                    font-weight: 500;
                }
                
                /* Style for positive differences (over budget) */
                .stDataFrame [data-testid="stDataFrameCell"]:has([data-testid="stMarkdownContainer"]:contains("$")):not(:has([data-testid="stMarkdownContainer"]:contains("$-"))) {
                    color: #dc3545 !important;
                    font-weight: 500;
                }
                
                /* Style for percentage cells */
                .stDataFrame [data-testid="stDataFrameCell"]:has([data-testid="stMarkdownContainer"]:contains("%")) {
                    color: inherit;
                }
                
                /* Style for cells over 100% */
                .stDataFrame [data-testid="stDataFrameCell"]:has([data-testid="stMarkdownContainer"]:contains("%")) {
                    color: #dc3545 !important;
                    font-weight: 500;
                }
                
                /* Style for cells under 100% */
                .stDataFrame [data-testid="stDataFrameCell"]:has([data-testid="stMarkdownContainer"]:contains("%")):not(:has([data-testid="stMarkdownContainer"]:contains("100%"))) {
                    color: #28a745 !important;
                    font-weight: 500;
                }
                </style>
            """, unsafe_allow_html=True)
        
        with col2:
            # Display monthly averages
            st.write("**Monthly Averages (Year to Date)**")
            ytd_expense_data = expense_data[
                expense_data['date'].dt.strftime('%Y') == selected_year
            ]
            
            num_months = len(ytd_expense_data['date'].dt.strftime('%Y-%m').unique())
            if num_months > 0:  # Avoid division by zero
                ytd_totals = ytd_expense_data.groupby('category')['amount'].sum().abs()
                monthly_avg = pd.DataFrame({
                    'Category': all_categories,
                    'Monthly Average': [ytd_totals.get(cat, 0) / num_months for cat in all_categories],
                    'Budget': [budget_values[cat] for cat in all_categories],
                })
                monthly_avg['Difference'] = monthly_avg['Monthly Average'] - monthly_avg['Budget']
                monthly_avg['% of Budget'] = (monthly_avg['Monthly Average'] / monthly_avg['Budget'] * 100).round(1)
                
                # Add total row
                total_avg = monthly_avg['Monthly Average'].sum()
                avg_total_row = pd.DataFrame({
                    'Category': ['Total'],
                    'Monthly Average': [total_avg],
                    'Budget': [total_budget],
                    'Difference': [total_avg - total_budget],
                    '% of Budget': [(total_avg / total_budget * 100).round(1)]
                })
                monthly_avg = pd.concat([monthly_avg, avg_total_row], ignore_index=True)
                
                # Format currency
                monthly_avg['Monthly Average'] = monthly_avg['Monthly Average'].apply(lambda x: f"${x:,.2f}")
                monthly_avg['Budget'] = monthly_avg['Budget'].apply(lambda x: f"${x:,.2f}")
                monthly_avg['Difference'] = monthly_avg['Difference'].apply(lambda x: f"${x:,.2f}")
                monthly_avg['% of Budget'] = monthly_avg['% of Budget'].apply(lambda x: f"{x}%")
                
                st.dataframe(monthly_avg, use_container_width=True)
            else:
                st.write("No data available for calculating monthly averages")
    
    with tab3:
        st.subheader("Investment Portfolio")
        # Allow user to input/update bundle URL
        saved_bundle_url = st.text_input(
            "Jupiter Portfolio Bundle URL",
            value=JUPITER_BUNDLE_URL,
            help="Enter your Jupiter Portfolio bundle URL from portfolio.jup.ag",
            key="bundle_url"  # Add unique key to prevent conflicts
        )
        
        if saved_bundle_url:
            # Display the Jupiter Portfolio in an iframe with reduced height
            st.components.v1.iframe(
                saved_bundle_url,
                height=600,  # Increased height for better visibility
                scrolling=True
            )
            
            # Add a direct link to open in new tab
            st.markdown(f"[Open Jupiter Portfolio in new tab]({saved_bundle_url})")

if __name__ == "__main__":
    main() 