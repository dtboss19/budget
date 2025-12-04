import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os
from pathlib import Path
from statement_processor import StatementProcessor

# Constants
RENT_COST = 650
WIFI_COST = 12.50

class FinancialDashboard:
    def __init__(self):
        self.income_data = pd.DataFrame()
        self.expense_data = pd.DataFrame()
        self.investment_data = pd.DataFrame()
        self.processor = StatementProcessor()
        
    def load_bank_statements(self, year):
        """Load and process bank statements for income calculation"""
        bank_dir = Path(f"bankstatements{year}")
        if not bank_dir.exists():
            return pd.DataFrame()
            
        all_transactions = []
        for file in bank_dir.glob("*.pdf"):
            df = self.processor.process_bank_statement(str(file))
            if not df.empty:
                all_transactions.append(df)
                
        if all_transactions:
            return pd.concat(all_transactions, ignore_index=True)
        return pd.DataFrame()
        
    def load_venmo_statements(self, year):
        """Load and process Venmo statements"""
        venmo_dir = Path(f"VenmoStatements{year}")
        if not venmo_dir.exists():
            return pd.DataFrame()
            
        all_transactions = []
        for file in venmo_dir.glob("*.csv"):
            df = self.processor.process_venmo_statement(str(file))
            if not df.empty:
                # Filter out rent and wifi payments
                df = df[~((df['amount'] == RENT_COST) | (df['amount'] == WIFI_COST))]
                all_transactions.append(df)
                
        if all_transactions:
            return pd.concat(all_transactions, ignore_index=True)
        return pd.DataFrame()
        
    def load_paypal_statements(self, year):
        """Load and process PayPal statements for investment tracking"""
        paypal_dir = Path(f"paypalstatement{year}")
        if not paypal_dir.exists():
            return pd.DataFrame()
            
        all_transactions = []
        for file in paypal_dir.glob("*.pdf"):
            df = self.processor.process_paypal_statement(str(file))
            if not df.empty:
                all_transactions.append(df)
                
        if all_transactions:
            return pd.concat(all_transactions, ignore_index=True)
        return pd.DataFrame()
        
    def load_credit_card_statements(self, year):
        """Load and process credit card statements"""
        cc_dir = Path(f"statements{year}")
        if not cc_dir.exists():
            return pd.DataFrame()
            
        all_transactions = []
        for file in cc_dir.glob("*.pdf"):
            df = self.processor.process_credit_card_statement(str(file))
            if not df.empty:
                all_transactions.append(df)
                
        if all_transactions:
            return pd.concat(all_transactions, ignore_index=True)
        return pd.DataFrame()
        
    def load_xcel_statements(self):
        """Load and process Xcel utility statements"""
        xcel_dir = Path("XcelUtilitystatements")
        if not xcel_dir.exists():
            return pd.DataFrame()
            
        all_transactions = []
        for file in xcel_dir.glob("*.pdf"):
            df = self.processor.process_xcel_statement(str(file))
            if not df.empty:
                all_transactions.append(df)
                
        if all_transactions:
            return pd.concat(all_transactions, ignore_index=True)
        return pd.DataFrame()

    def load_paystubs(self, year):
        """Load and process paystubs"""
        paystub_dir = Path(f"paystubs{year}")
        if not paystub_dir.exists():
            return pd.DataFrame()
            
        all_transactions = []
        for file in paystub_dir.glob("*.mhtml"):
            df = self.processor.process_paystub(str(file))
            if not df.empty:
                all_transactions.append(df)
                
        if all_transactions:
            return pd.concat(all_transactions, ignore_index=True)
        return pd.DataFrame()

    def load_all_data(self, year):
        """Load all financial data for the selected year"""
        # Load income data
        bank_income = self.load_bank_statements(year)
        paystub_income = self.load_paystubs(year)
        self.income_data = pd.concat([bank_income, paystub_income], ignore_index=True) if not (bank_income.empty and paystub_income.empty) else pd.DataFrame()

        # Load expense data
        venmo_data = self.load_venmo_statements(year)
        cc_data = self.load_credit_card_statements(year)
        xcel_data = self.load_xcel_statements()
        self.expense_data = pd.concat([venmo_data[venmo_data['type'] == 'expense'], cc_data, xcel_data], ignore_index=True) if not (venmo_data.empty and cc_data.empty and xcel_data.empty) else pd.DataFrame()

        # Load investment data
        paypal_data = self.load_paypal_statements(year)
        self.investment_data = paypal_data if not paypal_data.empty else pd.DataFrame()

def main():
    st.set_page_config(page_title="Financial Dashboard", layout="wide")
    st.title("Personal Financial Dashboard")
    
    # Initialize dashboard
    dashboard = FinancialDashboard()
    
    # Sidebar for year selection
    st.sidebar.title("Dashboard Controls")
    selected_year = st.sidebar.selectbox(
        "Select Year",
        ["2024", "2025"],
        index=0
    )
    
    # Load data for selected year
    dashboard.load_all_data(selected_year)
    
    # Calculate metrics
    monthly_income = dashboard.income_data['amount'].sum() if not dashboard.income_data.empty else 0
    monthly_expenses = dashboard.expense_data['amount'].sum() if not dashboard.expense_data.empty else 0
    net_monthly = monthly_income - monthly_expenses
    
    total_invested = dashboard.investment_data['amount'].sum() if not dashboard.investment_data.empty else 0
    # Assuming current value is the same as invested amount for now
    current_investment = total_invested
    investment_return = ((current_investment - total_invested) / total_invested * 100) if total_invested > 0 else 0
    
    fixed_expenses = RENT_COST + WIFI_COST
    variable_expenses = monthly_expenses - fixed_expenses
    total_expenses = fixed_expenses + variable_expenses
    
    # Main content area
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Monthly Income", f"${monthly_income:,.2f}")
        st.metric("Monthly Expenses", f"${monthly_expenses:,.2f}")
        st.metric("Net Monthly", f"${net_monthly:,.2f}")
    
    with col2:
        st.metric("Total Invested", f"${total_invested:,.2f}")
        st.metric("Current Investment Value", f"${current_investment:,.2f}")
        st.metric("Investment Return", f"{investment_return:.1f}%")
    
    with col3:
        st.metric("Fixed Expenses", f"${fixed_expenses:,.2f}")
        st.metric("Variable Expenses", f"${variable_expenses:,.2f}")
        st.metric("Total Expenses", f"${total_expenses:,.2f}")
    
    # Charts section
    st.subheader("Monthly Overview")
    col1, col2 = st.columns(2)
    
    with col1:
        # Income vs Expenses chart
        if not dashboard.income_data.empty or not dashboard.expense_data.empty:
            income_by_month = dashboard.income_data.groupby(pd.to_datetime(dashboard.income_data['date']).dt.strftime('%Y-%m'))['amount'].sum()
            expenses_by_month = dashboard.expense_data.groupby(pd.to_datetime(dashboard.expense_data['date']).dt.strftime('%Y-%m'))['amount'].sum()
            
            fig = go.Figure()
            fig.add_trace(go.Bar(x=income_by_month.index, y=income_by_month.values, name='Income'))
            fig.add_trace(go.Bar(x=expenses_by_month.index, y=expenses_by_month.values, name='Expenses'))
            fig.update_layout(title='Monthly Income vs Expenses', barmode='group')
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Investment tracking chart
        if not dashboard.investment_data.empty:
            investments_by_month = dashboard.investment_data.groupby(pd.to_datetime(dashboard.investment_data['date']).dt.strftime('%Y-%m'))['amount'].sum().cumsum()
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=investments_by_month.index, y=investments_by_month.values, mode='lines+markers', name='Cumulative Investment'))
            fig.update_layout(title='Investment Growth')
            st.plotly_chart(fig, use_container_width=True)
    
    # Detailed breakdowns
    st.subheader("Detailed Breakdown")
    tab1, tab2, tab3 = st.tabs(["Income", "Expenses", "Investments"])
    
    with tab1:
        if not dashboard.income_data.empty:
            st.dataframe(dashboard.income_data)
    
    with tab2:
        if not dashboard.expense_data.empty:
            # Group expenses by category
            expense_by_category = dashboard.expense_data.groupby('category')['amount'].sum().reset_index()
            fig = px.pie(expense_by_category, values='amount', names='category', title='Expenses by Category')
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(dashboard.expense_data)
    
    with tab3:
        if not dashboard.investment_data.empty:
            st.dataframe(dashboard.investment_data)

if __name__ == "__main__":
    main() 