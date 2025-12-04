import pandas as pd
import os
from datetime import datetime

class BankDataProcessor:
    def __init__(self):
        self.data_dir = 'bank_exports'
        self.MONTHLY_RENT = 650.0
        
    def process_usbank_csv(self, filepath):
        """Process US Bank CSV export"""
        df = pd.read_csv(filepath)
        # Adjust column names based on US Bank export format
        df['Date'] = pd.to_datetime(df['Date'])
        df['Amount'] = df['Amount'].astype(float)
        return df
    
    def process_capital_one_csv(self, filepath):
        """Process Capital One CSV export"""
        df = pd.read_csv(filepath)
        # Adjust column names based on Capital One export format
        df['Date'] = pd.to_datetime(df['Transaction Date'])
        df['Amount'] = df['Amount'].astype(float)
        return df
    
    def process_venmo_csv(self, filepath):
        """Process Venmo CSV export"""
        df = pd.read_csv(filepath)
        # Adjust based on Venmo export format
        df['Date'] = pd.to_datetime(df['Datetime'])
        df['Amount'] = df['Amount'].astype(float)
        return df
    
    def combine_data(self):
        """Combine all financial data"""
        all_transactions = []
        
        # Process each type of export
        for filename in os.listdir(self.data_dir):
            filepath = os.path.join(self.data_dir, filename)
            
            if 'usbank' in filename.lower():
                df = self.process_usbank_csv(filepath)
                df['Source'] = 'US Bank'
                all_transactions.append(df)
            
            elif 'capitalone' in filename.lower():
                df = self.process_capital_one_csv(filepath)
                df['Source'] = 'Capital One'
                all_transactions.append(df)
            
            elif 'venmo' in filename.lower():
                df = self.process_venmo_csv(filepath)
                df['Source'] = 'Venmo'
                all_transactions.append(df)
        
        # Combine all transactions
        if all_transactions:
            combined_df = pd.concat(all_transactions, ignore_index=True)
            combined_df = combined_df.sort_values('Date')
            return combined_df
        return None

    def generate_reports(self):
        """Generate financial reports"""
        df = self.combine_data()
        if df is None:
            return
        
        # Monthly summaries
        monthly = df.groupby([
            df['Date'].dt.strftime('%Y-%m'),
            'Source'
        ])['Amount'].sum()
        
        # Add monthly rent
        date_range = pd.date_range(
            start=df['Date'].min(),
            end=df['Date'].max(),
            freq='M'
        )
        rent_series = pd.Series(
            -self.MONTHLY_RENT,
            index=pd.MultiIndex.from_product([
                [d.strftime('%Y-%m') for d in date_range],
                ['Rent']
            ])
        )
        monthly = pd.concat([monthly, rent_series])
        
        return {
            'transactions': df,
            'monthly_summary': monthly
        }

def main():
    processor = BankDataProcessor()
    reports = processor.generate_reports()
    
    if reports:
        # Print monthly summaries
        print("\nMonthly Summary:")
        print(reports['monthly_summary'])
        
        # Save to CSV
        reports['transactions'].to_csv('all_transactions.csv', index=False)
        reports['monthly_summary'].to_csv('monthly_summary.csv')

if __name__ == "__main__":
    main() 