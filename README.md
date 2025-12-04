# Personal Financial Dashboard

A comprehensive financial dashboard that tracks income, expenses, and investments by processing various financial statements.

## Features

- Income tracking from bank statements and Venmo
- Investment tracking from PayPal/Coinbase transactions
- Expense tracking from credit cards and utility bills
- Monthly overview with income vs expenses
- Investment performance tracking
- Fixed expense tracking (rent, WiFi)

## Setup

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

2. Organize your financial statements in the following directory structure:
```
Expense Tracker/
├── bankstatements2024/
├── bankstatements2025/
├── paypalstatement2024/
├── paypalstatement2025/
├── paystubs2024/
├── paystubs2025/
├── statements2023/
├── statements2024/
├── statements2025/
├── VenmoStatements2024/
├── VenmoStatements2025/
└── XcelUtilitystatements/
```

3. Run the dashboard:
```bash
streamlit run main_dashboard.py
```

## Statement Processing

The dashboard processes the following types of statements:
- Bank statements (PDF) - Income from University of St Thomas
- Venmo statements (CSV) - Income/Expenses (excluding $650 and $12.50 transactions)
- PayPal statements (PDF) - Coinbase investment transactions
- Credit card statements (PDF) - Expense tracking
- Xcel utility statements (PDF) - Utility bill tracking

## Customization

You can customize the statement processing by modifying the `statement_processor.py` file to match your specific statement formats.

## Constants

The following constants are defined in `main_dashboard.py`:
- RENT_COST: $650 (monthly)
- WIFI_COST: $12.50 (monthly) 