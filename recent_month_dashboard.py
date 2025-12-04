import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime

# Define colors that work well in both light and dark modes
COLORS = {
    'over_budget': '#FF6B6B',  # Coral red - visible in both modes
    'near_budget': '#FFD93D',  # Soft yellow
    'under_budget': '#6BCB77',  # Soft green
    'text': '#2D3436',  # Dark gray for text
    'background': '#FFFFFF',  # White background
    'grid': '#E0E0E0'  # Light gray for grid lines
}

def get_transaction_recommendations(month_transactions, month_data, budget_values):
    """
    Analyze transactions and show which ones contributed to going over budget,
    sorted by amount.
    """
    # Get categories that are over budget
    over_budget_categories = []
    for category in month_data['category'].unique():
        try:
            actual_spending = month_data[month_data['category'] == category]['amount'].sum()
            budget = budget_values.get(category, 0)
            if actual_spending > budget:
                over_budget_categories.append({
                    'category': category,
                    'overage': actual_spending - budget,
                    'total_spent': actual_spending,
                    'budget': budget
                })
        except Exception as e:
            st.error(f"Error processing category {category}: {str(e)}")
            continue
    
    # Sort categories by overage amount
    over_budget_categories.sort(key=lambda x: x['overage'], reverse=True)
    
    # Get transactions for over-budget categories
    category_transactions = []
    for category_info in over_budget_categories:
        category = category_info['category']
        try:
            # Get transactions for this category
            cat_transactions = month_transactions[
                (month_transactions['category'] == category)
            ].copy()
            
            # Sort transactions by amount
            cat_transactions = cat_transactions.sort_values('amount', ascending=False)
            
            # Calculate running total and mark transactions that get us to budget
            running_total = 0
            transactions_with_total = []
            for _, trans in cat_transactions.iterrows():
                running_total += trans['amount']
                transactions_with_total.append({
                    'date': trans['date'],
                    'description': trans['description'],
                    'amount': trans['amount'],
                    'running_total': running_total,
                    'exceeds_budget': running_total > category_info['budget']
                })
            
            category_transactions.append({
                'category': category,
                'overage': category_info['overage'],
                'total_spent': category_info['total_spent'],
                'budget': category_info['budget'],
                'transactions': transactions_with_total
            })
        except Exception as e:
            st.error(f"Error processing transactions for {category}: {str(e)}")
            continue
    
    return category_transactions

def create_recent_month_dashboard(category_monthly_df, transactions_df=None):
    st.title("Monthly Budget Analysis")
    
    # Filter out future dates and current month
    current_date = datetime.now()
    category_monthly_df = category_monthly_df[
        ((category_monthly_df['year'].astype(int) < current_date.year) |
         ((category_monthly_df['year'].astype(int) == current_date.year) &
          (category_monthly_df['month_num'] < current_date.month)))
    ]
    
    if category_monthly_df.empty:
        st.error("No historical data available for analysis")
        return
    
    # Create a sorted list of available months
    available_months = (category_monthly_df
                       .sort_values(['year', 'month_num'], ascending=[False, False])
                       .drop_duplicates(['year', 'statement_month']))
    
    # Create month selection options
    month_options = [f"{row['statement_month']} {row['year']}" 
                    for _, row in available_months.iterrows()]
    selected_month = st.selectbox("Select Month", month_options)
    
    # Parse selected month
    selected_month_str, selected_year = selected_month.split()
    
    # Filter data for the selected month
    month_data = category_monthly_df[
        (category_monthly_df['year'] == selected_year) & 
        (category_monthly_df['statement_month'] == selected_month_str)
    ]
    
    # Hardcoded budget values
    budget_values = {
        'Food/Dining': 150,
        'Grocery': 225,
        'Automotive': 80,
        'Transportation': 20,
        'Entertainment': 120,
        'Personal Care': 30,
        'Clothes': 0,
        'Other': 25
    }
    total_budget = 650  # Fixed total budget
    
    # Calculate budget percentages
    budget_percentages = {cat: (amount / total_budget * 100) 
                         for cat, amount in budget_values.items()}
    
    # Create comparison DataFrame
    comparison_df = pd.DataFrame({
        'Category': month_data['category'],
        'Monthly Spending': month_data['amount'],
        'Budget': [budget_values.get(cat, 0) for cat in month_data['category']]
    })
    
    # Calculate actual spending percentages
    total_spending = comparison_df['Monthly Spending'].sum()
    comparison_df['Budget %'] = [budget_percentages.get(cat, 0) for cat in comparison_df['Category']]
    comparison_df['Actual %'] = (comparison_df['Monthly Spending'] / total_spending * 100).round(1)
    comparison_df['% Difference'] = (comparison_df['Actual %'] - comparison_df['Budget %']).round(1)
    
    # Add total row
    total_row = pd.DataFrame({
        'Category': ['Total'],
        'Monthly Spending': [total_spending],
        'Budget': [total_budget],
        'Budget %': [100.0],
        'Actual %': [100.0],
        '% Difference': [0.0]
    })
    comparison_df = pd.concat([comparison_df, total_row], ignore_index=True)
    
    # Display summary metrics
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
    
    # Create bar chart comparing budget vs actual spending
    st.subheader("Budget vs Actual Spending")
    fig = go.Figure()
    
    # Remove total row for visualization
    viz_df = comparison_df[comparison_df['Category'] != 'Total'].copy()
    
    fig.add_trace(go.Bar(
        name='Budget',
        x=viz_df['Category'],
        y=viz_df['Budget'],
        marker_color=COLORS['under_budget'],
        hovertemplate='$%{y:.1f}<extra></extra>'
    ))
    
    fig.add_trace(go.Bar(
        name='Monthly Spending',
        x=viz_df['Category'],
        y=viz_df['Monthly Spending'].round(1),
        marker_color=COLORS['over_budget'],
        hovertemplate='$%{y:.1f}<extra></extra>'
    ))
    
    fig.update_layout(
        barmode='group',
        title=f"Budget vs Actual Spending - {selected_month}",
        height=500,
        showlegend=True,
        plot_bgcolor=COLORS['background'],
        paper_bgcolor=COLORS['background'],
        font=dict(color=COLORS['text']),
        xaxis=dict(gridcolor=COLORS['grid']),
        yaxis=dict(gridcolor=COLORS['grid'])
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Create pie chart showing spending distribution
    st.subheader("Spending Distribution")
    fig2 = px.pie(viz_df,
                  values='Monthly Spending',
                  names='Category',
                  title=f'Spending Distribution - {selected_month}')
    
    fig2.update_layout(
        plot_bgcolor=COLORS['background'],
        paper_bgcolor=COLORS['background'],
        font=dict(color=COLORS['text'])
    )
    
    st.plotly_chart(fig2, use_container_width=True)
    
    # Display detailed analysis table
    st.subheader("Detailed Analysis")
    
    # Format the DataFrame for display
    display_df = comparison_df.copy()
    display_df['Monthly Spending'] = display_df['Monthly Spending'].map('${:,.2f}'.format)
    display_df['Budget'] = display_df['Budget'].map('${:,.2f}'.format)
    display_df['Budget %'] = display_df['Budget %'].map('{:.1f}%'.format)
    display_df['Actual %'] = display_df['Actual %'].map('{:.1f}%'.format)
    display_df['% Difference'] = display_df['% Difference'].map('{:+.1f}%'.format)
    
    # Color coding based on percentage difference
    def highlight_differences(row):
        colors = []
        for col in row.index:
            if col == '% Difference' and row['Category'] != 'Total':
                val = float(row[col].strip('%+'))
                if val > 5:
                    colors.append('background-color: #FFE6E6')  # Red for significant overspending
                elif val < -5:
                    colors.append('background-color: #E6FFE6')  # Green for significant underspending
                else:
                    colors.append('background-color: #FFF2CC')  # Yellow for close to target
            elif row['Category'] == 'Total':
                colors.append('background-color: #F0F0F0')  # Gray background for total row
            else:
                colors.append('')
        return colors
    
    styled_df = display_df.style.apply(highlight_differences, axis=1)
    st.dataframe(styled_df, use_container_width=True)
    
    # Add spending recommendations section
    if transactions_df is not None:
        st.subheader("📊 Transactions Contributing to Overspending")
        
        # Filter transactions for selected month
        month_transactions = transactions_df[
            (transactions_df['year'] == selected_year) &
            (transactions_df['statement_month'] == selected_month_str)
        ]
        
        # Get transactions for over-budget categories
        over_budget_data = get_transaction_recommendations(month_transactions, month_data, budget_values)
        
        for cat_data in over_budget_data:
            with st.expander(
                f"{cat_data['category']} (${cat_data['overage']:.2f} over budget)", 
                expanded=True
            ):
                st.write(f"**Category Summary:**")
                st.write(f"- Total Spent: ${cat_data['total_spent']:.2f}")
                st.write(f"- Budget: ${cat_data['budget']:.2f}")
                st.write(f"- Amount Over Budget: ${cat_data['overage']:.2f}")
                
                st.write("\n**Transactions by Amount (Running Total):**")
                for trans in cat_data['transactions']:
                    date = trans['date']
                    amount = trans['amount']
                    running_total = trans['running_total']
                    budget = cat_data['budget']
                    
                    # Format the display string
                    if running_total <= budget:
                        st.write(f"- {date}: ${amount:.2f} : {trans['description']} (Running Total: ${running_total:.2f})")
                    else:
                        # Use a different color or style for transactions that push us over budget
                        st.write(f"- 🚫 {date}: ${amount:.2f} : {trans['description']} (Running Total: ${running_total:.2f} - Exceeds Budget)")
                        
                    # Show when we first exceed budget
                    if running_total > budget and (running_total - amount) <= budget:
                        st.write(f"⚠️ **Budget Limit (${budget:.2f}) Exceeded Here**") 