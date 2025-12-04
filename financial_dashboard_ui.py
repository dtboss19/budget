import streamlit as st
import plotly.express as px
import pandas as pd
import plotly.graph_objects as go
import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime, timedelta
from financial_processor import FinancialProcessor
import json
from pathlib import Path

# Constants
JUPITER_BUNDLE_URL = "https://portfolio.jup.ag/portfolio/9HdTq94vWxSv69dNfTwUrxfrrMsxwpEHmHnBS8CiAaeC_6Qaf8uCcYWkWb12FZYUhuqkae3np2WiaZCv7ic4PMf72_CemYfvEaLJxGRGMUXZiqVXuqLYYnAJH589bSFZG8v6Ex_BeYBZwxoUUWazCKn1wvuHjDYCw3xd3a76SSgRDMa7CKt_ADSmgpe7xCZESKC3PzW2RbfGCzCkdyN9r87FL4jyiN2k_FJvhzq3Eu9mf59e6A4qC4bTq6PNptz59zohkNeDUeQ64_28pt5oMhcQTBWBnqSq3XNUuajtehHMFX31wT3NvhnQBU_4ouGvetkZrU7qLoCSavCzcVfqxu14oiszDzPhtMgpmCs_2PQv1xW6VAHDpxAEayVoZUKjpJmD1rsa9Mb4WhNsWHBi_4xdm7SXuPSBgsbQcS3bmrmAxKjiFSA7XeG78oLY28k29_ENKfwxNngDYnqjDP4vczQ3FDuLvgSn3TfWJHNDJbiHqc_FHk1SGeCynN8Tqifj36RYLCnxvqF56R2azTfpX5uGWsm"

# Set modern page configuration
st.set_page_config(
    page_title="Modern Financial Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

class FinancialDashboardUI:
    def __init__(self):
        self.processor = FinancialProcessor()  # This will load both years' data at startup
        self.colors = {
            'primary': '#6366F1',  # Modern indigo
            'secondary': '#A5B4FC',  # Lighter indigo
            'success': '#22C55E',  # Green
            'warning': '#F59E0B',  # Amber
            'danger': '#EF4444',  # Red
            'background': '#F9FAFB',  # Light gray
            'text': '#111827',  # Dark gray
            'muted': '#6B7280',  # Medium gray
        }
        self.portfolio_file = 'portfolio_values.json'
        self.apply_custom_css()
    
    def apply_custom_css(self):
        """Apply modern styling"""
        st.markdown("""
            <style>
                .stApp {
                    background-color: #F9FAFB;
                }
                
                div[data-testid="stMetric"] {
                    background-color: white;
                    padding: 1rem;
                    border-radius: 0.5rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    margin-bottom: 1rem;
                }
                
                div[data-testid="stMetricValue"] {
                    font-size: 1.8rem !important;
                    font-weight: 600 !important;
                    color: #111827 !important;
                }
                
                div[data-testid="stMetricLabel"] {
                    font-size: 0.9rem !important;
                    color: #6B7280 !important;
                }
                
                .recommendation-card {
                    background-color: white;
                    padding: 1rem;
                    border-radius: 0.5rem;
                    margin-bottom: 1rem;
                    border-left: 4px solid #6366F1;
                }
                
                .prediction-card {
                    background-color: white;
                    padding: 1rem;
                    border-radius: 0.5rem;
                    margin-bottom: 1rem;
                    border-left: 4px solid #22C55E;
                }
            </style>
        """, unsafe_allow_html=True)
    
    def predict_future_spending(self, historical_data, months_ahead=3):
        """Predict future spending based on historical data"""
        # Prepare data for prediction
        monthly_spending = historical_data.groupby(
            historical_data['date'].dt.strftime('%Y-%m')
        )['amount'].sum().abs()
        
        X = np.arange(len(monthly_spending)).reshape(-1, 1)
        y = monthly_spending.values
        
        # Train model
        model = LinearRegression()
        model.fit(X, y)
        
        # Predict future months
        future_months = np.arange(len(monthly_spending), len(monthly_spending) + months_ahead).reshape(-1, 1)
        predictions = model.predict(future_months)
        
        return predictions

    def generate_spending_recommendations(self, data):
        """Generate personalized spending recommendations"""
        metrics = data['metrics']
        budget_analysis = data['budget_analysis']
        recommendations = []
        
        # Check overall budget
        total_budget = sum(budget_analysis['budget_values'].values())
        if total_budget > 0 and metrics['total_expenses'] > total_budget:
            recommendations.append({
                'type': 'warning',
                'title': 'Over Budget Alert',
                'description': f'You are ${metrics["total_expenses"] - total_budget:,.2f} over your monthly budget.'
            })
        
        # Check category spending
        for _, row in budget_analysis['comparison'].iterrows():
            if row['Budget'] > 0 and row['Actual'] > row['Budget'] * 1.1:  # 10% over budget
                recommendations.append({
                    'type': 'alert',
                    'title': f'High {row["Category"]} Spending',
                    'description': f'Your {row["Category"].lower()} spending is {((row["Actual"]/row["Budget"])-1)*100:.0f}% over budget.'
                })
        
        # Investment recommendations
        if metrics['income'] > 0 and metrics['investment'] < metrics['income'] * 0.2:  # Less than 20% of income
            recommendations.append({
                'type': 'suggestion',
                'title': 'Increase Investments',
                'description': f'Consider increasing your monthly investment (currently ${metrics["investment"]:,.2f}) to at least ${metrics["income"]*0.2:,.2f} (20% of income).'
            })
        
        return recommendations

    def create_monthly_overview(self, income_data, expense_data):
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
    
    def create_investment_chart(self, investment_data):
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
    
    def load_portfolio_values(self):
        """Load portfolio values from file"""
        try:
            if Path(self.portfolio_file).exists():
                with open(self.portfolio_file, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            st.error(f"Error loading portfolio values: {str(e)}")
            return {}
    
    def save_portfolio_values(self, values):
        """Save portfolio values to file"""
        try:
            with open(self.portfolio_file, 'w') as f:
                json.dump(values, f)
        except Exception as e:
            st.error(f"Error saving portfolio values: {str(e)}")
    
    def display_overview_tab(self, data):
        """Display enhanced Overview tab"""
        metrics = data['metrics']
        income_breakdown = metrics.get('income_breakdown', {})
        
        st.subheader("Monthly Overview")
        
        # Modern metrics display
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Monthly Income</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>
                        ${:,.2f}
                    </div>
                </div>
            """.format(metrics['income']), unsafe_allow_html=True)
            
            # Income Breakdown
            with st.expander("Income Breakdown"):
                st.write(f"Paystub Income: ${income_breakdown.get('paystub_income', 0):,.2f}")
                st.write(f"Bank Income: ${income_breakdown.get('bank_income', 0):,.2f}")
                st.write(f"Venmo Income: ${income_breakdown.get('venmo_income', 0):,.2f}")
        
        with col2:
            st.markdown("""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Monthly Expenses</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>
                        ${:,.2f}
                    </div>
                </div>
            """.format(metrics['total_expenses']), unsafe_allow_html=True)
        
        with col3:
            net_savings = metrics['income'] - metrics['total_expenses']
            savings_rate = (net_savings / metrics['income']) * 100 if metrics['income'] > 0 else 0
            
            st.markdown("""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Savings Rate</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>
                        {:.1f}%
                    </div>
                </div>
            """.format(savings_rate), unsafe_allow_html=True)
        
        # Spending Trends
        st.subheader("Spending Trends")
        col1, col2 = st.columns(2)
        
        with col1:
            # Create cumulative spending chart
            expense_data = data['raw_data']['expense'].copy()
            expense_data['date'] = pd.to_datetime(expense_data['date'])
            daily_spending = expense_data.groupby('date')['amount'].sum().abs().cumsum()
            
            fig_cumulative = go.Figure()
            fig_cumulative.add_trace(go.Scatter(
                x=daily_spending.index,
                y=daily_spending.values,
                fill='tozeroy',
                name='Cumulative Spending',
                line=dict(color=self.colors['primary'])
            ))
            fig_cumulative.update_layout(
                title='Cumulative Spending This Month',
                height=300,
                margin=dict(t=30, r=10, b=30, l=10)
            )
            st.plotly_chart(fig_cumulative, use_container_width=True)
        
        with col2:
            # Spending by Category Donut Chart
            categories = expense_data.groupby('category')['amount'].sum().abs()
            fig_donut = go.Figure(data=[go.Pie(
                labels=categories.index,
                values=categories.values,
                hole=.7,
                textinfo='percent',
                marker=dict(colors=px.colors.qualitative.Set3)
            )])
            fig_donut.update_layout(
                title='Spending by Category',
                height=300,
                margin=dict(t=30, r=10, b=30, l=10)
            )
            st.plotly_chart(fig_donut, use_container_width=True)
        
        # AI Predictions
        st.subheader("Spending Predictions")
        predictions = self.predict_future_spending(data['raw_data']['expense'])
        
        col1, col2, col3 = st.columns(3)
        for i, pred in enumerate(predictions):
            with col1 if i == 0 else col2 if i == 1 else col3:
                month = (datetime.now() + timedelta(days=30 * (i+1))).strftime('%B %Y')
                st.markdown(f"""
                    <div class='prediction-card'>
                        <div style='color: #6B7280; font-size: 0.9rem;'>{month}</div>
                        <div style='font-size: 1.5rem; font-weight: 600; color: #111827;'>
                            ${pred:,.2f}
                        </div>
                        <div style='color: #6B7280; font-size: 0.8rem;'>Predicted Spending</div>
                    </div>
                """, unsafe_allow_html=True)
        
        # Spending Recommendations
        st.subheader("Smart Recommendations")
        recommendations = self.generate_spending_recommendations(data)
        
        for rec in recommendations:
            color = self.colors['danger'] if rec['type'] == 'warning' else self.colors['warning'] if rec['type'] == 'alert' else self.colors['success']
            st.markdown(f"""
                <div class='recommendation-card' style='border-left-color: {color};'>
                    <div style='font-weight: 600; color: {color};'>{rec['title']}</div>
                    <div style='color: #6B7280;'>{rec['description']}</div>
                </div>
            """, unsafe_allow_html=True)
    
    def display_budget_tab(self, data):
        """Display enhanced Budget Analysis tab"""
        budget_analysis = data['budget_analysis']
        metrics = data['metrics']
        
        st.subheader("Budget Analysis")
        
        # Budget Overview Cards
        col1, col2, col3 = st.columns(3)
        with col1:
            total_budget = sum(budget_analysis['budget_values'].values())
            st.markdown(f"""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Total Budget</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>
                        ${total_budget:,.2f}
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown(f"""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Actual Spending</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>
                        ${metrics['total_expenses']:,.2f}
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        with col3:
            variance = metrics['total_expenses'] - total_budget
            variance_color = self.colors['danger'] if variance > 0 else self.colors['success']
            st.markdown(f"""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Budget Variance</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: {variance_color};'>
                        ${abs(variance):,.2f} {'Over' if variance > 0 else 'Under'}
                    </div>
                </div>
            """, unsafe_allow_html=True)
        
        # Budget vs Actual Chart
        st.subheader("Budget vs Actual by Category")
        viz_df = budget_analysis['comparison'][budget_analysis['comparison']['Category'] != 'Total'].copy()
        
        fig_budget = go.Figure()
        fig_budget.add_trace(go.Bar(
            name='Budget',
            x=viz_df['Category'],
            y=viz_df['Budget'],
            marker_color=self.colors['muted']
        ))
        fig_budget.add_trace(go.Bar(
            name='Actual',
            x=viz_df['Category'],
            y=viz_df['Actual'],
            marker_color=[
                self.colors['danger'] if row['Actual'] > row['Budget']
                else self.colors['success']
                for _, row in viz_df.iterrows()
            ]
        ))
        
        fig_budget.update_layout(
            barmode='group',
            height=400,
            margin=dict(t=30, r=10, b=30, l=10)
        )
        st.plotly_chart(fig_budget, use_container_width=True)
        
        # Category Analysis with Recommendations
        st.subheader("Category Analysis")
        for _, row in viz_df.iterrows():
            variance_pct = ((row['Actual'] - row['Budget']) / row['Budget'] * 100) if row['Budget'] > 0 else float('inf')
            status_color = self.colors['danger'] if variance_pct > 10 else self.colors['warning'] if variance_pct > 0 else self.colors['success']
            
            st.markdown(f"""
                <div style='background-color: white; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem; border-left: 4px solid {status_color};'>
                    <div style='display: flex; justify-content: space-between; align-items: center;'>
                        <div>
                            <div style='font-weight: 600; font-size: 1.1rem;'>{row['Category']}</div>
                            <div style='color: #6B7280;'>Budget: ${row['Budget']:,.2f} | Actual: ${row['Actual']:,.2f}</div>
                        </div>
                        <div style='color: {status_color}; font-weight: 600;'>
                            {f"{abs(variance_pct):.1f}% {'Over' if variance_pct > 0 else 'Under'}" if row['Budget'] > 0 else 'No Budget Set'}
                        </div>
                    </div>
                    {f"<div style='color: #6B7280; margin-top: 0.5rem;'>⚠️ Consider reducing {row['Category'].lower()} expenses next month.</div>" if variance_pct > 10 else ''}
                </div>
            """, unsafe_allow_html=True)
    
    def display_investment_tab(self):
        """Display the Investment Portfolio tab"""
        st.subheader("Investment Portfolio")
        
        # Monthly Investment Tracking
        monthly_investments = self.processor.get_monthly_investments()
        
        if not monthly_investments.empty:
            # Calculate cumulative invested amount
            monthly_investments['date'] = pd.to_datetime(monthly_investments['date'])
            monthly_total = monthly_investments.groupby(monthly_investments['date'].dt.strftime('%Y-%m'))['amount'].sum()
            cumulative_invested = monthly_total.cumsum()
            
            # Portfolio Value Tracking
            if 'portfolio_values' not in st.session_state:
                st.session_state.portfolio_values = self.load_portfolio_values()
            
            # Input for new portfolio value in a container with a light background
            with st.container():
                st.markdown("""
                    <div style='background-color: #F3F4F6; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 2rem;'>
                        <h3 style='margin-top: 0; color: #111827;'>Add Portfolio Value</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                col_date, col_value, col_button = st.columns([1, 2, 1])
                with col_date:
                    value_date = st.date_input("Date", datetime.now())
                with col_value:
                    portfolio_value = st.number_input("Portfolio Value ($)", min_value=0.0, format="%.2f")
                with col_button:
                    st.write("")  # Add some spacing
                    st.write("")  # Add some spacing
                    if st.button("Add Portfolio Value", use_container_width=True):
                        date_key = value_date.strftime('%Y-%m-%d')
                        st.session_state.portfolio_values[date_key] = portfolio_value
                        self.save_portfolio_values(st.session_state.portfolio_values)
                        st.success(f"Added portfolio value: ${portfolio_value:,.2f} for {date_key}")
            
            # Display metrics in a modern card layout
            st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)  # Add spacing
            metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
            
            with metrics_col1:
                total_invested = cumulative_invested.iloc[-1] if len(cumulative_invested) > 0 else 0
                st.markdown(f"""
                    <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <div style='color: #6B7280; font-size: 0.9rem;'>Total Invested</div>
                        <div style='font-size: 1.8rem; font-weight: 600; color: #111827;'>${total_invested:,.2f}</div>
                    </div>
                """, unsafe_allow_html=True)
            
            # Initialize portfolio_df as empty DataFrame
            portfolio_df = pd.DataFrame()
            
            # Add portfolio values if available
            if st.session_state.portfolio_values:
                portfolio_df = pd.DataFrame([
                    {'date': pd.to_datetime(date), 'value': value}
                    for date, value in st.session_state.portfolio_values.items()
                ]).sort_values('date')
                
                with metrics_col2:
                    latest_value = portfolio_df['value'].iloc[-1] if not portfolio_df.empty else 0
                    st.markdown(f"""
                        <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                            <div style='color: #6B7280; font-size: 0.9rem;'>Current Value</div>
                            <div style='font-size: 1.8rem; font-weight: 600; color: #111827;'>${latest_value:,.2f}</div>
                        </div>
                    """, unsafe_allow_html=True)
                
                with metrics_col3:
                    if not portfolio_df.empty and total_invested > 0:
                        roi = ((latest_value - total_invested) / total_invested) * 100
                        roi_color = '#22C55E' if roi >= 0 else '#EF4444'
                        st.markdown(f"""
                            <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                                <div style='color: #6B7280; font-size: 0.9rem;'>Return on Investment</div>
                                <div style='font-size: 1.8rem; font-weight: 600; color: {roi_color};'>{roi:.2f}%</div>
                            </div>
                        """, unsafe_allow_html=True)
            
            # Add spacing before the chart
            st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)
            
            # Create investment comparison chart
            chart_container = st.container()
            with chart_container:
                st.markdown("""
                    <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <h3 style='margin-top: 0; color: #111827;'>Investment Growth Comparison</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                fig = go.Figure()
                
                # Add cumulative invested amount line
                fig.add_trace(go.Scatter(
                    x=cumulative_invested.index,
                    y=cumulative_invested.values,
                    mode='lines+markers',
                    name='Total Invested',
                    line=dict(color=self.colors['primary'])
                ))
                
                if not portfolio_df.empty:
                    fig.add_trace(go.Scatter(
                        x=portfolio_df['date'].dt.strftime('%Y-%m'),
                        y=portfolio_df['value'],
                        mode='lines+markers',
                        name='Portfolio Value',
                        line=dict(color=self.colors['success'])
                    ))
                
                fig.update_layout(
                    xaxis_title='Month',
                    yaxis_title='Amount ($)',
                    height=400,
                    margin=dict(t=30, r=10, b=30, l=10),
                    hovermode='x unified',
                    plot_bgcolor='white'
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Add spacing before the tables
            st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)
            
            # Create two columns for the tables
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("""
                    <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <h3 style='margin-top: 0; color: #111827;'>Portfolio Value History</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                if st.session_state.portfolio_values:
                    history_df = portfolio_df.copy()
                    history_df['date'] = history_df['date'].dt.strftime('%Y-%m-%d')
                    history_df.columns = ['Date', 'Value']
                    history_df['Value'] = history_df['Value'].apply(lambda x: f"${x:,.2f}")
                    
                    # Add delete button for each row with improved styling
                    st.markdown("""
                        <div style='background-color: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-top: 1rem;'>
                    """, unsafe_allow_html=True)
                    
                    for i, row in history_df.iterrows():
                        st.markdown(f"""
                            <div style='display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid #F3F4F6;'>
                                <div style='flex: 2; color: #111827;'>{row['Date']}</div>
                                <div style='flex: 2; color: #111827; font-weight: 500;'>{row['Value']}</div>
                                <div style='flex: 1; text-align: right;'>
                                    <button style='background: none; border: none; color: #EF4444; cursor: pointer;' 
                                            onclick='document.querySelector("#delete_{i}").click()'>🗑️</button>
                                </div>
                            </div>
                        """, unsafe_allow_html=True)
                        # Hidden button for deletion
                        if st.button("Delete", key=f"delete_{i}", help="Delete this entry", type="primary"):
                            date_to_delete = row['Date']
                            del st.session_state.portfolio_values[date_to_delete]
                            self.save_portfolio_values(st.session_state.portfolio_values)
                            st.rerun()
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                else:
                    st.markdown("""
                        <div style='background-color: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-top: 1rem;'>
                            <div style='color: #6B7280; text-align: center;'>No portfolio values recorded yet. Add your first portfolio value to start tracking!</div>
                        </div>
                    """, unsafe_allow_html=True)
            
            with col2:
                if not monthly_investments.empty:
                    st.markdown("""
                        <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                            <h3 style='margin-top: 0; color: #111827;'>Monthly Investment Breakdown</h3>
                        </div>
                    """, unsafe_allow_html=True)
                    
                    monthly_df = monthly_investments.copy()
                    monthly_df['month'] = monthly_df['date'].dt.strftime('%Y-%m')
                    monthly_df['amount'] = monthly_df['amount'].abs()
                    
                    # Group by month and description
                    investment_breakdown = monthly_df.groupby(['month', 'description'])['amount'].sum().reset_index()
                    investment_breakdown = investment_breakdown.sort_values(['month', 'amount'], ascending=[False, False])
                    
                    # Format for display with improved styling
                    st.markdown("""
                        <div style='background-color: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-top: 1rem;'>
                    """, unsafe_allow_html=True)
                    
                    # Header row
                    st.markdown("""
                        <div style='display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 2px solid #E5E7EB; font-weight: 600;'>
                            <div style='flex: 2;'>Month</div>
                            <div style='flex: 2;'>Description</div>
                            <div style='flex: 1; text-align: right;'>Amount</div>
                        </div>
                    """, unsafe_allow_html=True)
                    
                    # Data rows
                    for _, row in investment_breakdown.iterrows():
                        st.markdown(f"""
                            <div style='display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0; border-bottom: 1px solid #F3F4F6;'>
                                <div style='flex: 2; color: #111827;'>{row['month']}</div>
                                <div style='flex: 2; color: #111827;'>{row['description']}</div>
                                <div style='flex: 1; text-align: right; color: #111827; font-weight: 500;'>${row['amount']:,.2f}</div>
                            </div>
                        """, unsafe_allow_html=True)
                    
                    st.markdown("</div>", unsafe_allow_html=True)
                
                # Jupiter Portfolio Integration
                st.markdown("<div style='height: 2rem;'></div>", unsafe_allow_html=True)  # Add spacing
                st.markdown("""
                    <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1);'>
                        <h3 style='margin-top: 0; color: #111827;'>Jupiter Portfolio</h3>
                    </div>
                """, unsafe_allow_html=True)
                
                st.markdown("""
                    <div style='background-color: white; padding: 1rem; border-radius: 0.5rem; box-shadow: 0 1px 3px rgba(0,0,0,0.1); margin-top: 1rem;'>
                """, unsafe_allow_html=True)
                
                saved_bundle_url = st.text_input(
                    "Jupiter Portfolio Bundle URL",
                    value=JUPITER_BUNDLE_URL,
                    help="Enter your Jupiter Portfolio bundle URL from portfolio.jup.ag"
                )
                
                if saved_bundle_url:
                    try:
                        st.components.v1.iframe(
                            saved_bundle_url,
                            height=400,
                            scrolling=True
                        )
                        st.markdown(f"""
                            <div style='margin-top: 1rem;'>
                                <a href='{saved_bundle_url}' target='_blank' style='color: #6366F1; text-decoration: none;'>
                                    Open Jupiter Portfolio in new tab ↗
                                </a>
                            </div>
                        """, unsafe_allow_html=True)
                    except Exception as e:
                        st.error(f"Error loading Jupiter Portfolio: {str(e)}")
                
                st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.info("No investment transactions found. Start tracking your investments to see them here!")
    
    def run(self):
        """Run the dashboard"""
        st.title("Personal Financial Dashboard")
        
        # Sidebar for year and month selection
        st.sidebar.title("Dashboard Controls")
        selected_year = st.sidebar.selectbox(
            "Select Year",
            ["2024", "2025"],
            index=0,
            key="year_selector"
        )
        
        # Get available months
        available_months = self.processor.get_available_months(selected_year)
        if available_months:
            selected_month = st.sidebar.selectbox(
                "Select Month",
                available_months,
                index=len(available_months)-1,
                key="month_selector"
            )
        else:
            st.warning(f"No data available for {selected_year}")
            return
        
        # Process data for selected month
        data = self.processor.process_monthly_data(selected_year, selected_month)
        data['selected_month'] = selected_month
        
        # Main content area
        tab1, tab2, tab3 = st.tabs(["Overview", "Budget Analysis", "Investment Portfolio"])
        
        with tab1:
            self.display_overview_tab(data)
        
        with tab2:
            self.display_budget_tab(data)
        
        with tab3:
            self.display_investment_tab()

if __name__ == "__main__":
    dashboard = FinancialDashboardUI()
    dashboard.run() 