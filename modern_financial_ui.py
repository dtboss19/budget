import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import datetime, timedelta
from financial_processor import FinancialProcessor

# Set page config as the first Streamlit command
st.set_page_config(
    page_title="Modern Financial Dashboard",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded"
)

class ModernFinancialUI:
    def __init__(self):
        self.processor = FinancialProcessor()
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
        
        # Apply custom CSS
        self.apply_custom_css()

    def apply_custom_css(self):
        """Apply custom CSS for modern styling"""
        st.markdown("""
            <style>
                /* Modern styling */
                .stApp {
                    background-color: #F9FAFB;
                }
                
                /* Card styling */
                div[data-testid="stMetric"] {
                    background-color: white;
                    padding: 1rem;
                    border-radius: 0.5rem;
                    box-shadow: 0 1px 3px rgba(0,0,0,0.1);
                    margin-bottom: 1rem;
                }
                
                /* Metric value styling */
                div[data-testid="stMetricValue"] {
                    font-size: 1.8rem !important;
                    font-weight: 600 !important;
                    color: #111827 !important;
                }
                
                /* Metric label styling */
                div[data-testid="stMetricLabel"] {
                    font-size: 0.9rem !important;
                    color: #6B7280 !important;
                }
                
                /* Tab styling */
                .stTabs [data-baseweb="tab-list"] {
                    gap: 2rem;
                    padding: 0.5rem 1rem;
                }
                
                .stTabs [data-baseweb="tab"] {
                    padding: 0.5rem 0;
                    color: #6B7280;
                    font-weight: 500;
                }
                
                .stTabs [data-baseweb="tab-highlight"] {
                    background-color: #6366F1;
                }
            </style>
        """, unsafe_allow_html=True)

    def create_spending_chart(self, month_data, selected_month):
        """Create a cumulative spending chart similar to Origin's"""
        # Get daily expenses
        expenses = month_data['expense'].copy()
        expenses['date'] = pd.to_datetime(expenses['date'])
        
        # Create date range for the month
        month_start = pd.to_datetime(selected_month + '-01')
        month_end = month_start + pd.offsets.MonthEnd(1)
        date_range = pd.date_range(month_start, month_end, freq='D')
        
        # Calculate cumulative spending
        daily_expenses = expenses.groupby('date')['amount'].sum().abs()
        cumulative = daily_expenses.cumsum()
        
        # Fill in missing dates with last known value
        cumulative = cumulative.reindex(date_range).fillna(method='ffill').fillna(0)
        
        # Create the line chart
        fig = go.Figure()
        
        # Add the main spending line
        fig.add_trace(go.Scatter(
            x=cumulative.index,
            y=cumulative.values,
            name='Actual Spending',
            line=dict(color=self.colors['primary'], width=3),
            fill='tozeroy',
            fillcolor=f"rgba(99, 102, 241, 0.1)"
        ))
        
        # Customize the layout
        fig.update_layout(
            plot_bgcolor='white',
            paper_bgcolor='white',
            margin=dict(t=0, r=0, l=0, b=0),
            height=300,
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                tickformat='%d',
                tickmode='array',
                ticktext=['01', '07', '14', '21', '28'],
                tickvals=date_range[::6]
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor='rgba(0,0,0,0.1)',
                zeroline=False,
                tickprefix='$',
                tickformat=',.'
            ),
            showlegend=False
        )
        
        return fig

    def create_category_chart(self, budget_analysis):
        """Create a modern donut chart for category breakdown"""
        comparison = budget_analysis['comparison']
        
        # Filter out the Total row and Fixed Costs
        category_data = comparison[
            ~comparison['Category'].isin(['Total', 'Fixed Costs'])
        ].copy()
        
        # Calculate percentages
        total_spending = category_data['Actual'].sum()
        category_data['Percentage'] = (category_data['Actual'] / total_spending * 100).round(1)
        
        # Create the donut chart
        fig = go.Figure()
        fig.add_trace(go.Pie(
            labels=category_data['Category'],
            values=category_data['Actual'],
            hole=0.7,
            textinfo='percent',
            marker=dict(colors=px.colors.qualitative.Set3),
            textfont=dict(size=14),
            hovertemplate="<b>%{label}</b><br>" +
                         "$%{value:,.2f}<br>" +
                         "%{percent:.1%}<extra></extra>"
        ))
        
        fig.update_layout(
            showlegend=True,
            legend=dict(
                orientation="v",
                yanchor="middle",
                y=0.5,
                xanchor="right",
                x=1.2
            ),
            margin=dict(t=0, r=120, l=0, b=0),
            height=400,
            paper_bgcolor='white',
            plot_bgcolor='white'
        )
        
        return fig

    def display_spending_overview(self, data):
        """Display the main spending overview section"""
        metrics = data['metrics']
        income_breakdown = metrics['income_breakdown']
        
        # Create columns for the overview section
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("SPEND THIS MONTH")
            
            # Display total expenses
            st.markdown(f"""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem; margin-bottom: 0.5rem;'>Expenses</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>${metrics['total_expenses']:,.0f}</div>
                    <div style='color: #6B7280; font-size: 0.9rem;'>{data['selected_month']}</div>
                </div>
            """, unsafe_allow_html=True)
            
            # Display spending chart
            spending_chart = self.create_spending_chart(data['raw_data'], data['selected_month'])
            st.plotly_chart(spending_chart, use_container_width=True)
            
            # Latest Transactions
            st.markdown("### LATEST TRANSACTIONS")
            recent_expenses = data['raw_data']['expense'].sort_values('date', ascending=False).head(5)
            for _, transaction in recent_expenses.iterrows():
                st.markdown(f"""
                    <div style='display: flex; justify-content: space-between; padding: 0.75rem; background-color: white; margin-bottom: 0.5rem; border-radius: 0.5rem;'>
                        <div>
                            <div style='font-weight: 500;'>{transaction['description']}</div>
                            <div style='color: #6B7280; font-size: 0.9rem;'>{transaction['date'].strftime('%B %d')}</div>
                        </div>
                        <div style='font-weight: 500;'>${abs(transaction['amount']):,.2f}</div>
                    </div>
                """, unsafe_allow_html=True)
        
        with col2:
            st.subheader("INCOME THIS MONTH")
            
            # Display expected income
            st.markdown(f"""
                <div style='background-color: white; padding: 1.5rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='color: #6B7280; font-size: 0.9rem; margin-bottom: 0.5rem;'>May income</div>
                    <div style='font-size: 2.5rem; font-weight: 600; color: #111827;'>${metrics['income']:,.0f}</div>
                    <div style='color: #6B7280; font-size: 0.9rem;'>Your total income</div>
                </div>
            """, unsafe_allow_html=True)
            
            # Next paycheck info
            next_payday = datetime.now() + timedelta(days=14)  # Example: assuming bi-weekly pay
            st.markdown(f"""
                <div style='background-color: white; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem;'>
                    <div style='display: flex; justify-content: space-between; align-items: center;'>
                        <div style='text-align: center; padding: 0.5rem; background-color: {self.colors['secondary']}; border-radius: 0.25rem;'>
                            <div style='font-weight: 600;'>{next_payday.strftime('%d')}</div>
                            <div style='font-size: 0.8rem;'>{next_payday.strftime('%b')}</div>
                        </div>
                        <div style='flex-grow: 1; margin-left: 1rem;'>
                            <div style='font-size: 1.25rem; font-weight: 500;'>${income_breakdown['paystub_income']/2:,.0f}</div>
                            <div style='color: #6B7280; font-size: 0.9rem;'>In {(next_payday - datetime.now()).days} days</div>
                        </div>
                    </div>
                </div>
            """, unsafe_allow_html=True)
            
            # Category breakdown
            st.subheader("CATEGORY BREAKDOWN")
            category_chart = self.create_category_chart(data['budget_analysis'])
            st.plotly_chart(category_chart, use_container_width=True)

    def run(self):
        """Run the dashboard"""
        # Sidebar
        with st.sidebar:
            st.title("💰 Finance")
            
            # Navigation
            selected_nav = st.radio(
                "",
                ["Home", "Spending", "Portfolio", "Invest", "Advice"],
                label_visibility="collapsed"
            )
            
            # Year and Month selection
            selected_year = st.selectbox(
                "Select Year",
                ["2024", "2025"],
                label_visibility="collapsed"
            )
            
            available_months = self.processor.get_available_months(selected_year)
            if available_months:
                selected_month = st.selectbox(
                    "Select Month",
                    available_months,
                    index=len(available_months)-1,
                    label_visibility="collapsed"
                )
            else:
                st.warning(f"No data available for {selected_year}")
                return
        
        # Main content
        if selected_nav == "Spending":
            # Top navigation
            st.markdown("""
                <div style='display: flex; gap: 2rem; margin-bottom: 2rem;'>
                    <div style='color: #6366F1; border-bottom: 2px solid #6366F1; padding-bottom: 0.5rem;'>Overview</div>
                    <div style='color: #6B7280;'>Breakdown</div>
                    <div style='color: #6B7280;'>Recurring</div>
                    <div style='color: #6B7280;'>Transactions</div>
                </div>
            """, unsafe_allow_html=True)
            
            # Process data
            data = self.processor.process_monthly_data(selected_year, selected_month)
            data['selected_month'] = selected_month
            
            # Display spending overview
            self.display_spending_overview(data)

if __name__ == "__main__":
    dashboard = ModernFinancialUI()
    dashboard.run() 