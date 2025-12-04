import pandas as pd
import openpyxl
from openpyxl.styles import PatternFill, Font
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.comments import Comment
import os

def export_budget_analysis(category_monthly_df, output_directory):
    """
    Export category analysis to Excel with budget comparison features.
    Adds a new sheet to the existing budget file.
    
    Args:
        category_monthly_df: DataFrame containing category monthly data
        output_directory: Directory where the Excel file should be saved
    """
    # Use the existing budget file
    excel_path = os.path.join(output_directory, "Dylan's Budget1.xlsx")
    
    # Load the existing workbook
    workbook = openpyxl.load_workbook(excel_path)
    
    # Set hardcoded budget values
    budget_values = {
        'Food/Dining':150,
        'Grocery': 225,
        'Automotive': 80,
        'Transportation': 20,
        'Entertainment': 120,
        'Personal Care': 30,
        'Clothes': 0,
        'Other': 25
    }
    
    # Set total budget
    total_budget = 650  # Sum of all category budgets
    
    # Create new sheets for our analysis
    if 'Category Analysis' in workbook.sheetnames:
        del workbook['Category Analysis']
    if 'Budget Comparison' in workbook.sheetnames:
        del workbook['Budget Comparison']
    
    category_sheet = workbook.create_sheet('Category Analysis')
    budget_sheet = workbook.create_sheet('Budget Comparison')
    
    # Export category monthly data
    for r_idx, row in enumerate(category_monthly_df.values, 1):
        for c_idx, value in enumerate(row, 1):
            category_sheet.cell(row=r_idx, column=c_idx, value=value)
    
    # Add headers to category sheet
    for c_idx, col in enumerate(category_monthly_df.columns, 1):
        category_sheet.cell(row=1, column=c_idx, value=col)
    
    # Set total months to 12 (one year)
    total_months = 12
    
    # Create budget comparison sheet with adjusted monthly averages
    category_data = category_monthly_df.groupby('category')
    monthly_averages = []
    
    for category in category_monthly_df['category'].unique():
        category_sum = category_data.get_group(category)['amount'].sum()
        months_with_data = len(category_data.get_group(category))
        
        # Only divide by total_months if we have fewer than 10 months of data
        if months_with_data < 10:
            monthly_avg = category_sum / total_months
        else:
            monthly_avg = category_sum / months_with_data
            
        monthly_averages.append(monthly_avg)
    
    budget_comparison = pd.DataFrame({
        'Category': category_monthly_df['category'].unique(),
        'Monthly Average': [round(avg, 2) for avg in monthly_averages],
        'Budget': [budget_values.get(cat, 0) for cat in category_monthly_df['category'].unique()],  # Use hardcoded budget values
        'Months with Data': category_monthly_df.groupby('category').size(),  # Number of months with transactions
        'Total Months': total_months  # Total number of months in dataset
    })
    
    # Add conditional formatting helper columns
    budget_comparison['Over Budget'] = budget_comparison['Monthly Average'] > budget_comparison['Budget']
    budget_comparison['Over Budget Amount'] = (budget_comparison['Monthly Average'] - budget_comparison['Budget']).round(2)
    budget_comparison['% of Budget'] = (budget_comparison['Monthly Average'] / budget_comparison['Budget'] * 100).round(1)
    
    # Export budget comparison to sheet
    for r_idx, row in enumerate(budget_comparison.values, 1):
        for c_idx, value in enumerate(row, 1):
            budget_sheet.cell(row=r_idx, column=c_idx, value=value)
    
    # Add headers to budget sheet
    for c_idx, col in enumerate(budget_comparison.columns, 1):
        budget_sheet.cell(row=1, column=c_idx, value=col)
    
    # Add conditional formatting
    # Muted red (salmon)
    red_fill = PatternFill(start_color='FFE6B8B7', end_color='FFE6B8B7', fill_type='solid')
    # Muted yellow (light yellow)
    yellow_fill = PatternFill(start_color='FFFFF2CC', end_color='FFFFF2CC', fill_type='solid')
    # Muted green (sage)
    green_fill = PatternFill(start_color='FFC6E0B4', end_color='FFC6E0B4', fill_type='solid')
    
    # Apply conditional formatting
    for row in range(2, len(budget_comparison) + 2):  # Start from 2 to skip header
        monthly_avg = budget_comparison.iloc[row-2]['Monthly Average']
        budget = budget_comparison.iloc[row-2]['Budget']
        
        # Calculate percentage of budget (handle division by zero)
        if budget > 0:
            pct_of_budget = (monthly_avg / budget) * 100
        else:
            pct_of_budget = 0 if monthly_avg == 0 else float('inf')
        
        # Update the % of Budget column with the calculated value
        budget_sheet.cell(row=row, column=8, value=pct_of_budget)  # Store as number, not string
        
        for col in range(1, 9):  # Format all columns including % of Budget
            cell = budget_sheet.cell(row=row, column=col)
            
            if budget == 0:
                # Handle categories with no budget
                if monthly_avg > 0:
                    cell.fill = red_fill
                    cell.font = Font(color='000000')  # Black text for better readability
            else:
                if monthly_avg > budget:  # Over budget
                    cell.fill = red_fill
                    cell.font = Font(color='000000')  # Black text for better readability
                elif monthly_avg >= (budget * 0.9):  # Between 90% and 100% of budget
                    cell.fill = yellow_fill
                    cell.font = Font(color='000000')  # Black text
                else:  # Under 90% of budget
                    cell.fill = green_fill
                    cell.font = Font(color='000000')  # Black text
            
            # Format the percentage column
            if col == 8:  # % of Budget column
                cell.number_format = '0.0"%"'  # Format as percentage with 1 decimal place
    
    # Add data validation for budget column
    dv = DataValidation(type="decimal", operator="greaterThanOrEqual", formula1=0)
    budget_sheet.add_data_validation(dv)
    dv.add(f'C2:C{len(budget_comparison) + 1}')
    
    # Add comments for over-budget categories
    for row in range(2, len(budget_comparison) + 2):
        monthly_avg = budget_comparison.iloc[row-2]['Monthly Average']
        budget = budget_comparison.iloc[row-2]['Budget']
        
        if budget > 0 and monthly_avg > budget:
            over_amount = monthly_avg - budget
            pct_of_budget = (monthly_avg / budget) * 100
            months_with_data = budget_comparison.iloc[row-2]['Months with Data']
            total_months = budget_comparison.iloc[row-2]['Total Months']
            cell = budget_sheet.cell(row=row, column=1)
            cell.comment = Comment(
                f"Over budget by ${over_amount:.2f}\n({pct_of_budget:.1f}% of budget)\n"
                f"Based on {months_with_data} months of data out of {total_months} total months",
                "Budget Tracker"
            )
    
    # Add summary section at the top
    budget_sheet.insert_rows(1, 3)  # Insert 3 rows at the top
    
    # Add summary headers
    budget_sheet.cell(row=1, column=1, value="Budget Summary")
    budget_sheet.cell(row=1, column=2, value="Amount")
    budget_sheet.cell(row=1, column=3, value="% of Total")
    
    # Calculate totals
    total_actual = budget_comparison['Monthly Average'].sum()
    total_over = total_actual - total_budget
    
    print(f"Debug: Writing total budget value {total_budget} to cell B2")
    
    # Add summary data using total_budget from B26
    budget_sheet.cell(row=2, column=1, value="Total Budget")
    budget_sheet.cell(row=2, column=2, value=total_budget)  # Use the value from B26
    budget_sheet.cell(row=2, column=3, value="100%")
    
    budget_sheet.cell(row=3, column=1, value="Total Actual Spending")
    budget_sheet.cell(row=3, column=2, value=total_actual)
    budget_sheet.cell(row=3, column=3, value=f"{(total_actual/total_budget*100):.1f}%")
    
    # Format summary section
    for row in range(1, 4):
        for col in range(1, 4):
            cell = budget_sheet.cell(row=row, column=col)
            cell.font = Font(bold=True)
            if row == 1:  # Header row
                cell.fill = PatternFill(start_color='CCCCCC', end_color='CCCCCC', fill_type='solid')
    
    # Auto-adjust column widths
    for sheet in [category_sheet, budget_sheet]:
        for column in sheet.columns:
            max_length = 0
            column = [cell for cell in column]
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            sheet.column_dimensions[column[0].column_letter].width = adjusted_width
    
    # Add borders to summary section
    from openpyxl.styles import Border, Side
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    for row in range(1, 4):
        for col in range(1, 4):
            budget_sheet.cell(row=row, column=col).border = thin_border
    
    # Save the workbook
    workbook.save(excel_path)

    print(f"\nBudget analysis added to: {excel_path}")
    print("Please check the new 'Category Analysis' and 'Budget Comparison' sheets.")
    print("Categories in red indicate you're over budget. Hover over them to see by how much.")
    print("Categories in yellow indicate you're close to your budget (90%+).")
    print("The summary section at the top shows your overall budget status.")
    print(f"Monthly averages are calculated based on {total_months} total months in the dataset.")
    
    return excel_path

if __name__ == "__main__":
    # This file should be imported and used by CreditCard.py
    print("This module should be imported and used by CreditCard.py") 