import pandas as pd
from datetime import datetime
from pathlib import Path
from statement_processor import StatementProcessor
import numpy as np
from functools import lru_cache

class FinancialProcessor:
    def __init__(self):
        self.processor = StatementProcessor()
        self.RENT_COST = 650
        self.WIFI_COST = 12.50
        self._cached_data = {}  # Cache for yearly data
        self._monthly_cache = {}  # Cache for monthly data
        
        # Load both years' data at startup
        print("Loading 2024 data...")
        self.load_yearly_data("2024")
        print("Loading 2025 data...")
        self.load_yearly_data("2025")
        
    @staticmethod
    @lru_cache(maxsize=None)
    def _load_bank_data(year):
        """Load and cache bank statement data"""
        processor = StatementProcessor()
        bank_dir = Path(f"bankstatements{year}")
        income_data = pd.DataFrame()
        expense_data = pd.DataFrame()
        
        print(f"\nLoading bank data for {year}...")
        if bank_dir.exists():
            for file in bank_dir.glob("*.pdf"):
                print(f"\nProcessing file: {file.name}")
                df = processor.process_bank_statement(str(file))
                if not df.empty:
                    # Convert date format for bank transactions
                    df['date'] = df['date'] + f", {year}"
                    df['date'] = pd.to_datetime(df['date'], format='%b %d, %Y')
                    
                    # Add source field to all transactions
                    df['source'] = 'bank'
                    
                    # Split bank transactions into income and expenses
                    bank_income = df[df['type'] == 'income'].copy()
                    bank_expenses = df[df['type'] == 'expense'].copy()
                    
                    print(f"Found {len(bank_income)} income transactions:")
                    for _, row in bank_income.iterrows():
                        print(f"  ${row['amount']:.2f} - {row['description']} ({row['date'].strftime('%Y-%m-%d')})")
                    
                    if not bank_income.empty:
                        income_data = pd.concat([income_data, bank_income], ignore_index=True)
                    if not bank_expenses.empty:
                        expense_data = pd.concat([expense_data, bank_expenses], ignore_index=True)
        else:
            print(f"Bank directory not found: {bank_dir}")
        
        return income_data, expense_data
    
    @staticmethod
    @lru_cache(maxsize=None)
    def _load_venmo_data(year):
        """Load and cache Venmo statement data"""
        processor = StatementProcessor()
        venmo_dir = Path(f"VenmoStatements{year}")
        income_data = pd.DataFrame()
        expense_data = pd.DataFrame()
        
        if venmo_dir.exists():
            for file in venmo_dir.glob("*.csv"):
                try:
                    df = processor.process_venmo_statement(str(file))
                    if not df.empty:
                        # Split Venmo transactions into income and expenses
                        venmo_income = df[df['type'] == 'income'].copy()
                        venmo_expenses = df[df['type'] == 'expense'].copy()
                        
                        if not venmo_income.empty:
                            income_data = pd.concat([income_data, venmo_income], ignore_index=True)
                        if not venmo_expenses.empty:
                            expense_data = pd.concat([expense_data, venmo_expenses], ignore_index=True)
                except Exception as e:
                    print(f"Error processing Venmo file {file.name}: {str(e)}")
        
        return income_data, expense_data
    
    @staticmethod
    @lru_cache(maxsize=None)
    def _load_credit_card_data(year):
        """Load and cache credit card statement data"""
        processor = StatementProcessor()
        cc_dir = Path(f"statements{year}")
        expense_data = pd.DataFrame()
        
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
                        print(f"Error processing dates in credit card file {file.name}: {str(e)}")
        
        return expense_data
    
    @staticmethod
    @lru_cache(maxsize=None)
    def _load_xcel_data():
        """Load and cache Xcel statement data"""
        processor = StatementProcessor()
        xcel_dir = Path("XcelUtilitystatements")
        expense_data = pd.DataFrame()
        
        if xcel_dir.exists():
            for file in xcel_dir.glob("*.pdf"):
                df = processor.process_xcel_statement(str(file))
                if not df.empty:
                    expense_data = pd.concat([expense_data, df], ignore_index=True)
        
        return expense_data
    
    @staticmethod
    @lru_cache(maxsize=None)
    def _load_investment_data():
        """Load and cache investment data"""
        processor = StatementProcessor()
        investment_data = pd.DataFrame()
        
        # Add bank statement Coinbase transactions
        bank_coinbase_data = processor.process_bank_coinbase_transactions()
        if not bank_coinbase_data.empty:
            investment_data = pd.concat([investment_data, bank_coinbase_data], ignore_index=True)
        
        # Process PayPal statements for both years
        for year_to_load in ["2024", "2025"]:
            paypal_dir = Path(f"paypalstatement{year_to_load}")
            if paypal_dir.exists():
                for file in sorted(paypal_dir.glob("*.pdf")) + sorted(paypal_dir.glob("*.PDF")):
                    df = processor.process_paypal_statement(str(file))
                    if not df.empty:
                        # Add year information to the DataFrame
                        df['year'] = year_to_load
                        investment_data = pd.concat([investment_data, df], ignore_index=True)
        
        # Ensure date is datetime and remove duplicates
        if not investment_data.empty:
            investment_data['date'] = pd.to_datetime(investment_data['date'])
            # Remove duplicates based on date and amount
            investment_data = investment_data.drop_duplicates(subset=['date', 'amount'], keep='first')
            investment_data = investment_data.sort_values('date')
        
        return investment_data
    
    @staticmethod
    @lru_cache(maxsize=None)
    def _load_paystub_data(year):
        """Load and cache paystub data"""
        processor = StatementProcessor()
        paystub_dir = Path(f"paystubs{year}")
        income_data = pd.DataFrame()
        
        print(f"\nLoading paystub data for {year}...")
        if paystub_dir.exists():
            print(f"Found paystub directory: {paystub_dir}")
            for file in paystub_dir.glob("*.mhtml"):
                print(f"\nProcessing file: {file.name}")
                df = processor.process_paystub(str(file))
                if not df.empty:
                    # Convert date format for paystub transactions
                    df['date'] = pd.to_datetime(df['date'], format='%m/%d/%Y')
                    print(f"Converted dates to datetime. Sample:\n{df['date'].head()}")
                    
                    # Add source field to all transactions
                    df['source'] = 'paystub'
                    
                    print(f"Found {len(df)} paystub transactions:")
                    for _, row in df.iterrows():
                        print(f"  ${row['amount']:.2f} - {row['description']} ({row['date'].strftime('%Y-%m-%d')})")
                    
                    income_data = pd.concat([income_data, df], ignore_index=True)
                    print(f"Total transactions after concat: {len(income_data)}")
        else:
            print(f"Paystub directory not found: {paystub_dir}")
        
        if not income_data.empty:
            print("\nFinal paystub data:")
            print(income_data[['date', 'description', 'amount', 'type', 'source']])
        
        return income_data
    
    def process_transaction_for_budget(self, row):
        """Process a single transaction for budget analysis"""
        # Skip rent and utilities which are handled separately
        if any(name.lower() in str(row['description']).lower() for name in ['Josh Kerner', 'Alex Szyendry']):
            return None
            
        # Skip large St. Thomas tuition payments (only for expenses)
        if row['type'] == 'expense' and " u of st thomas" in str(row['description']).lower() and abs(row['amount']) > 500:
            return None
            
        # Get the category
        category = self.categorize_transaction(str(row['description']), row['amount'])
        if category:
            return {
                'date': row['date'],
                'description': row['description'],
                'amount': abs(row['amount']),  # Use absolute value for consistency
                'category': category,
                'source': row.get('source', 'unknown')
            }
        return None

    def get_available_months(self, year):
        """Get list of available months for the given year"""
        # Data should already be loaded in cache
        if year not in self._cached_data:
            return []
            
        income_data = self._cached_data[year]['income']
        expense_data = self._cached_data[year]['expense']
        
        # Get unique months from both income and expense data
        months = set()
        
        if not income_data.empty:
            months.update(income_data['date'].dt.strftime('%Y-%m').unique())
        
        if not expense_data.empty:
            months.update(expense_data['date'].dt.strftime('%Y-%m').unique())
        
        # Return sorted list of months
        return sorted(list(months))
        
    def load_yearly_data(self, year):
        """Load and process all data for a specific year using cached data"""
        # Check cache first
        if year in self._cached_data:
            return (
                self._cached_data[year]['income'].copy(),
                self._cached_data[year]['expense'].copy(),
                self._cached_data[year]['investment'].copy(),
                self._cached_data[year]['totals'].copy()
            )
        
        # Load all data using cached methods
        bank_income, bank_expenses = self._load_bank_data(year)
        paystub_income = self._load_paystub_data(year)
        venmo_income, venmo_expenses = self._load_venmo_data(year)
        cc_expenses = self._load_credit_card_data(year)
        xcel_expenses = self._load_xcel_data()
        investment_data = self._load_investment_data()
        
        # Convert all dates to datetime before any processing
        for df in [bank_income, bank_expenses, paystub_income, venmo_income, venmo_expenses, cc_expenses, xcel_expenses, investment_data]:
            if not df.empty and 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
                df = df.dropna(subset=['date'])
        
        # Filter for the selected year before combining
        year_int = int(year)
        bank_income = bank_income[bank_income['date'].dt.year == year_int] if not bank_income.empty else bank_income
        bank_expenses = bank_expenses[bank_expenses['date'].dt.year == year_int] if not bank_expenses.empty else bank_expenses
        paystub_income = paystub_income[paystub_income['date'].dt.year == year_int] if not paystub_income.empty else paystub_income
        venmo_income = venmo_income[venmo_income['date'].dt.year == year_int] if not venmo_income.empty else venmo_income
        venmo_expenses = venmo_expenses[venmo_expenses['date'].dt.year == year_int] if not venmo_expenses.empty else venmo_expenses
        cc_expenses = cc_expenses[cc_expenses['date'].dt.year == year_int] if not cc_expenses.empty else cc_expenses
        xcel_expenses = xcel_expenses[xcel_expenses['date'].dt.year == year_int] if not xcel_expenses.empty else xcel_expenses
        investment_data = investment_data[investment_data['date'].dt.year == year_int] if not investment_data.empty else investment_data
        
        # Combine all income data, keeping all sources
        all_income = []
        if not paystub_income.empty:
            all_income.append(paystub_income)
        if not bank_income.empty:
            all_income.append(bank_income)
        if not venmo_income.empty:
            # Filter out rent and wifi payments from Venmo income
            venmo_income = venmo_income[
                ~(
                    (venmo_income['amount'].round(2).abs() == self.RENT_COST) |
                    (venmo_income['amount'].round(2).abs() == self.WIFI_COST)
                )
            ]
            all_income.append(venmo_income)
        
        income_data = pd.concat(all_income, ignore_index=True) if all_income else pd.DataFrame()
        
        # Process expenses for budget categorization
        expense_data = pd.DataFrame()
        
        # Process bank expenses
        for _, row in bank_expenses.iterrows():
            processed = self.process_transaction_for_budget(row)
            if processed:
                processed['source'] = 'bank'
                expense_data = pd.concat([expense_data, pd.DataFrame([processed])], ignore_index=True)
        
        # Process Venmo expenses
        for _, row in venmo_expenses.iterrows():
            processed = {
                'date': row['date'],
                'description': row['description'],
                'amount': abs(row['amount']),
                'category': 'Other',
                'source': 'venmo',
                'type': 'expense'
            }
            expense_data = pd.concat([expense_data, pd.DataFrame([processed])], ignore_index=True)
        
        # Add credit card and Xcel expenses
        expense_data = pd.concat([expense_data, cc_expenses, xcel_expenses], ignore_index=True)
        
        # Ensure all dates are datetime
        if not income_data.empty:
            income_data['date'] = pd.to_datetime(income_data['date'], errors='coerce')
        if not expense_data.empty:
            expense_data['date'] = pd.to_datetime(expense_data['date'], errors='coerce')
        if not investment_data.empty:
            investment_data['date'] = pd.to_datetime(investment_data['date'], errors='coerce')
        
        # Drop rows with invalid dates
        income_data = income_data.dropna(subset=['date']) if not income_data.empty else income_data
        expense_data = expense_data.dropna(subset=['date']) if not expense_data.empty else expense_data
        investment_data = investment_data.dropna(subset=['date']) if not investment_data.empty else investment_data
        
        # Calculate yearly totals
        yearly_totals = {
            'income': income_data['amount'].sum() if not income_data.empty else 0,
            'expenses': expense_data['amount'].abs().sum() if not expense_data.empty else 0,
            'investments': investment_data['amount'].sum() if not investment_data.empty else 0,
            'net': (income_data['amount'].sum() if not income_data.empty else 0) - 
                  (expense_data['amount'].abs().sum() if not expense_data.empty else 0)
        }
        
        # Cache the data
        self._cached_data[year] = {
            'income': income_data,
            'expense': expense_data,
            'investment': investment_data,
            'totals': yearly_totals
        }
        
        return income_data, expense_data, investment_data, yearly_totals
    
    def process_monthly_data(self, year, month):
        """Process all financial data for a specific month"""
        # Check monthly cache first
        cache_key = f"{year}-{month}"
        if cache_key in self._monthly_cache:
            return self._monthly_cache[cache_key]
        
        # Get cached yearly data
        if year not in self._cached_data:
            return None
        
        yearly_data = self._cached_data[year]
        
        # Filter cached data for selected month
        month_mask = yearly_data['income']['date'].dt.strftime('%Y-%m') == month
        month_data = {
            'income': yearly_data['income'][month_mask].copy(),
            'expense': yearly_data['expense'][yearly_data['expense']['date'].dt.strftime('%Y-%m') == month].copy(),
            'investment': yearly_data['investment'][yearly_data['investment']['date'].dt.strftime('%Y-%m') == month].copy()
        }
        
        # Calculate base income (paystubs and bank deposits)
        paystub_income = month_data['income'][month_data['income']['source'] == 'paystub']['amount'].sum()
        bank_income = month_data['income'][month_data['income']['source'] == 'bank']['amount'].sum()
        
        # Calculate Venmo income (excluding rent and wifi)
        venmo_income_data = month_data['income'][
            (month_data['income']['source'] == 'venmo') &
            ~(
                (month_data['income']['amount'].round(2).abs() == self.RENT_COST) |
                (month_data['income']['amount'].round(2).abs() == self.WIFI_COST)
            )
        ]
        venmo_income = venmo_income_data['amount'].sum()
        
        # Calculate total income
        total_income = paystub_income + bank_income + venmo_income
        
        # Store income breakdown with detailed calculations
        income_breakdown = {
            'paystub_income': paystub_income,
            'bank_income': bank_income,
            'venmo_income': venmo_income,
            'total_income': total_income,
            'details': {
                'paystub_transactions': month_data['income'][month_data['income']['source'] == 'paystub'][['date', 'description', 'amount']].to_dict('records'),
                'bank_transactions': month_data['income'][month_data['income']['source'] == 'bank'][['date', 'description', 'amount']].to_dict('records'),
                'venmo_transactions': venmo_income_data[['date', 'description', 'amount']].to_dict('records')
            }
        }
        
        # Process Venmo expenses
        venmo_expenses = month_data['expense'][month_data['expense']['source'] == 'venmo']
        # Pass both Venmo income data and expense data
        venmo_metrics = self.process_venmo_metrics(pd.concat([venmo_income_data, venmo_expenses], ignore_index=True))
        
        # Calculate monthly metrics with corrected income
        metrics = self.calculate_monthly_metrics(month_data, venmo_metrics, total_income, 0)  # Pass 0 for venmo_income since it's already included in total_income
        
        # Add income breakdown to metrics
        metrics['income_breakdown'] = income_breakdown
        
        # Process budget analysis
        budget_analysis = self.analyze_budget(month_data, metrics)
        
        result = {
            'metrics': metrics,
            'budget_analysis': budget_analysis,
            'raw_data': month_data
        }
        
        # Cache the monthly result
        self._monthly_cache[cache_key] = result
        return result
    
    def process_venmo_metrics(self, venmo_data):
        """Process Venmo transactions and return metrics"""
        if venmo_data.empty:
            return {'income': 0, 'expenses': 0, 'net': 0, 'transactions': pd.DataFrame()}
            
        # Split into income and expenses
        income = venmo_data[venmo_data['type'] == 'income'].copy()
        expenses = venmo_data[venmo_data['type'] == 'expense'].copy()
        
        # Filter out rent and WiFi from both income and expenses
        income = income[
            ~(
                (income['amount'].round(2).abs() == self.RENT_COST) |  # Exclude rent
                (income['amount'].round(2).abs() == self.WIFI_COST)  # Exclude WiFi
            )
        ]
        
        expenses = expenses[
            ~(
                (expenses['amount'].round(2).abs() == self.RENT_COST) |  # Exclude rent
                (expenses['amount'].round(2).abs() == self.WIFI_COST)  # Exclude WiFi
            )
        ]
        
        # Calculate totals
        total_income = income['amount'].sum()
        total_expenses = abs(expenses['amount'].sum())  # Make sure expenses are positive
        
        print(f"\nVenmo Metrics:")
        print(f"Total Venmo Income: ${total_income:.2f}")
        print(f"Total Venmo Expenses: ${total_expenses:.2f}")
        
        # Only include expenses that exceed income
        if total_expenses > total_income:
            print(f"Total expenses exceed income by: ${total_expenses - total_income:.2f}")
            
            # Sort expenses by date
            expenses = expenses.sort_values('date')
            
            # Find transactions that occur after running total exceeds income
            running_total = 0
            transactions_to_include = []
            
            for _, row in expenses.iterrows():
                expense_amount = abs(row['amount'])
                running_total += expense_amount
                print(f"Transaction: {row['description']} - ${expense_amount:.2f} (Running Total: ${running_total:.2f})")
                
                if running_total > total_income:
                    if not transactions_to_include:
                        # This is the first transaction that pushes us over
                        # Only include the portion that exceeds income
                        overage_amount = running_total - total_income
                        print(f"First exceeding transaction - including ${overage_amount:.2f} of ${expense_amount:.2f}")
                        # Modify the transaction amount to only include the overage
                        row = row.copy()
                        row['amount'] = -overage_amount  # Keep the negative sign for expenses
                        transactions_to_include.append(row)
                    else:
                        # Include entire transaction since we're already over income
                        print(f"Including entire transaction as we're already over income")
                        transactions_to_include.append(row)
            
            # Calculate the actual expense amount to include (sum of included transactions)
            included_expenses = sum(abs(row['amount']) for row in transactions_to_include)
            print(f"Total expenses to include in budget: ${included_expenses:.2f}")
            
            return {
                'income': 0,  # Don't include income here since it's handled in process_monthly_data
                'expenses': included_expenses,
                'net': -included_expenses,  # This represents the net expense (amount over income)
                'transactions': pd.DataFrame(transactions_to_include) if transactions_to_include else pd.DataFrame()
            }
        else:
            print("Expenses do not exceed income - not including in budget")
            return {
                'income': 0,  # Don't include income here since it's handled in process_monthly_data
                'expenses': 0,  # Don't count expenses if they don't exceed income
                'net': 0,
                'transactions': pd.DataFrame()
            }
    
    def calculate_monthly_metrics(self, month_data, venmo_metrics, base_income, venmo_income):
        """Calculate all monthly financial metrics"""
        # Use base_income directly since it already includes all income sources
        total_income = base_income  # venmo_income is already included in base_income
        
        # Get utility cost for the month
        utility_cost = month_data['expense'][
            month_data['expense']['description'].str.contains('Xcel Energy Bill', case=False, na=False)
        ]['amount'].abs().sum()
        
        # Calculate fixed expenses
        fixed_expenses = self.RENT_COST + self.WIFI_COST + utility_cost
        
        # Calculate variable expenses (excluding fixed costs and large St. Thomas payments)
        variable_expenses = month_data['expense'][
            ~(
                month_data['expense']['description'].str.contains('Josh Kerner', case=False, na=False) |
                month_data['expense']['description'].str.contains('Alex Szyendry', case=False, na=False) |
                month_data['expense']['description'].str.contains('Xcel Energy Bill', case=False, na=False) |
                (month_data['expense']['description'].str.contains(' u of st thomas', case=False, na=False) & 
                 month_data['expense']['amount'].abs() > 500)
            )
        ]['amount'].abs().sum()
        
        # Calculate Venmo expenses (excluding rent and WiFi)
        venmo_expenses = month_data['expense'][
            (month_data['expense']['source'] == 'venmo') &
            ~(
                (month_data['expense']['amount'].round(2).abs() == self.RENT_COST) |
                (month_data['expense']['amount'].round(2).abs() == self.WIFI_COST)
            )
        ]['amount'].abs().sum()
        
        # Add Venmo expenses to variable expenses
        variable_expenses += venmo_expenses
        
        # Calculate investment metrics
        total_investment = month_data['investment']['amount'].sum()
        
        # Calculate yearly investment totals
        yearly_2024 = month_data['investment'][
            month_data['investment']['date'].dt.year == 2024
        ]['amount'].sum()
        
        yearly_2025 = month_data['investment'][
            month_data['investment']['date'].dt.year == 2025
        ]['amount'].sum()
        
        return {
            'income': total_income,
            'fixed_expenses': fixed_expenses,
            'variable_expenses': variable_expenses,
            'total_expenses': fixed_expenses + variable_expenses,
            'investment': total_investment,
            'net': total_income - (fixed_expenses + variable_expenses),
            'net_with_investments': total_income - (fixed_expenses + variable_expenses) - total_investment,
            'utility': utility_cost,
            'yearly_2024': yearly_2024,
            'yearly_2025': yearly_2025
        }
    
    def analyze_budget(self, month_data, metrics):
        """Analyze budget vs actual spending"""
        # Calculate average utility cost from all available data
        all_expenses = self._cached_data.get('2024', {}).get('expense', pd.DataFrame())
        all_expenses = pd.concat([
            all_expenses,
            self._cached_data.get('2025', {}).get('expense', pd.DataFrame())
        ])
        
        utility_bills = all_expenses[
            all_expenses['description'].str.contains('Xcel Energy Bill', case=False, na=False)
        ]['amount'].abs()
        
        utility_budget = utility_bills.mean() if not utility_bills.empty else 50  # Use average or fallback to 50
        
        # Define budget categories and limits
        budget_values = {
            'Food/Dining': 150,
            'Grocery': 225,
            'Automotive': 80,
            'Transportation': 20,
            'Entertainment': 120,
            'Personal Care': 30,
            'Clothes': 0,
            'Other': 25,
            'Fixed Costs': self.RENT_COST + self.WIFI_COST + utility_budget  # Use average utility cost
        }
        
        # Process expenses for budget analysis
        expenses = month_data['expense'].copy()
        
        # Filter out fixed expenses, large tuition payments, and any St. Thomas payments over $500
        expenses = expenses[
            ~(
                expenses['description'].str.contains('Josh Kerner', case=False, na=False) |
                expenses['description'].str.contains('Alex Szyendry', case=False, na=False) |
                expenses['description'].str.contains('Xcel Energy Bill', case=False, na=False) |
                (
                    expenses['description'].str.contains(' u of st thomas', case=False, na=False) & 
                    expenses['amount'].abs() > 500
                )
            )
        ]
        
        # Handle Venmo transactions - only include non-Venmo expenses since Venmo is handled in process_venmo_metrics
        expenses = expenses[expenses['source'] != 'venmo'].copy()
        
        # Categorize expenses
        expenses['category'] = expenses.apply(
            lambda row: self.categorize_transaction(row['description'], row['amount']),
            axis=1
        )
        
        # Calculate category totals
        category_totals = expenses.groupby('category')['amount'].sum().abs()
        
        # Add fixed costs to category totals using actual utility cost for comparison
        category_totals['Fixed Costs'] = metrics['fixed_expenses']
        
        # Create budget comparison
        comparison = pd.DataFrame({
            'Category': list(budget_values.keys()),
            'Budget': [budget_values[cat] for cat in budget_values],
            'Actual': [category_totals.get(cat, 0) for cat in budget_values]
        })
        
        # Calculate differences and percentages
        comparison['Difference'] = comparison['Actual'] - comparison['Budget']
        comparison['% of Budget'] = (comparison['Actual'] / comparison['Budget'] * 100).round(1)
        
        # Add total row
        total_row = pd.DataFrame({
            'Category': ['Total'],
            'Budget': [sum(budget_values.values())],
            'Actual': [metrics['total_expenses']],
            'Difference': [metrics['total_expenses'] - sum(budget_values.values())],
            '% of Budget': [(metrics['total_expenses'] / sum(budget_values.values()) * 100).round(1)]
        })
        
        comparison = pd.concat([comparison, total_row], ignore_index=True)
        
        return {
            'comparison': comparison,
            'category_totals': category_totals,
            'budget_values': budget_values
        }
    
    def categorize_transaction(self, description, amount):
        """Categorize a transaction based on its description and amount"""
        description = description.lower()
        
        # Skip large University of St Thomas transactions (only for expenses)
        if amount < 0 and " u of st thomas" in description and abs(amount) > 500:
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
        ]) and 'uber eats' not in description:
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
        
        return 'Other'

    def get_monthly_investments(self):
        """Get all investment transactions across all months"""
        # Get investment data from the cached data
        investment_data = self._load_investment_data()
        
        if not investment_data.empty:
            # Return the sorted investment data
            return investment_data
        
        return pd.DataFrame() 