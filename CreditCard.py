import PyPDF2
import re
import pandas as pd
import os
import nltk
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import string
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from imblearn.over_sampling import SMOTE
from datetime import datetime
from CreditCardExport import export_budget_analysis

# Download required NLTK data
nltk.download('stopwords')
nltk.download('wordnet')
stop_words = stopwords.words('english')
lemmatizer = WordNetLemmatizer()

def extract_text_from_pdf(pdf_path, start_page=1, end_page=2):
    """
    Extracts text from specific pages of a PDF.
    """
    try:
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            # Extract text from all pages
            for page in pdf_reader.pages:
                text += page.extract_text()
            return text
    except Exception as e:
        print(f"Error processing {pdf_path}: {str(e)}")
        return ""

def extract_transactions_from_text(text):
    """
    Extracts transaction details from Capital One statements.
    """
    all_transactions = []
    
    # Split the text into lines for easier processing
    lines = text.split('\n')
    
    # Variables to track current card and transaction section
    current_card = None
    in_transaction_section = False
    transactions_total = None
    current_transactions = []
    statement_month = None
    
    # First pass - find the transactions total and statement month from Account Summary
    for i, line in enumerate(lines):
        if "Account Summary" in line:
            # Look ahead for the Transactions line
            for j in range(i, min(i + 10, len(lines))):
                if "Transactions" in lines[j] and "+" in lines[j]:
                    try:
                        # Extract the amount after the + sign
                        amount_str = lines[j].split("+")[-1].strip().replace("$", "").replace(",", "")
                        transactions_total = float(amount_str)
                        break
                    except:
                        continue
        # Look for statement date to get month
        if "Billing Cycle" in line:
            try:
                date_match = re.search(r'(\w{3})\s+\d{2},\s+\d{4}', line)
                if date_match:
                    statement_month = date_match.group(1)
            except:
                continue
    
    # Second pass - find and process transactions
    for i, line in enumerate(lines):
        # Look for the start of a transaction section
        if "Trans Date" in line and "Post Date" in line and "Description" in line:
            # Look back to find the card number
            for j in range(max(0, i-5), i):
                if "DYLAN F THOMAS #" in lines[j]:
                    card_match = re.search(r'#(\d{4})', lines[j])
                    if card_match:
                        current_card = f"#{card_match.group(1)}"
                        in_transaction_section = True
                        current_transactions = []
                        break
        
        # If we're in a transaction section, try to parse transactions
        elif in_transaction_section and current_card:
            # Check if we've reached the end of the transaction section
            if "Total Transactions" in line:
                # Validate the transactions we found
                section_total = sum(t["amount"] for t in current_transactions)
                
                if abs(section_total - transactions_total) <= 0.01:
                    print(f"✓ Card {current_card} - {statement_month} statement")
                    all_transactions.extend(current_transactions)
                else:
                    print(f"⚠ Card {current_card} - {statement_month} statement: Mismatch (Expected: ${transactions_total:.2f}, Found: ${section_total:.2f})")
                
                in_transaction_section = False
                current_card = None
                continue
            
            # Try to match transaction line
            trans_match = re.match(
                r'\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2})\s+'  # Trans Date
                r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2})\s+'      # Post Date
                r'([^$]+?)'                                                                  # Description
                r'\s+\$(\d+\.\d{2})\s*$',                                                   # Amount
                line
            )
            
            if trans_match:
                try:
                    trans_date, post_date, description, amount = trans_match.groups()
                    amount = float(amount)
                    
                    # Parse the date
                    month_str, day_str = trans_date.strip().split()
                    month_num = {
                        'Jan': '01', 'Feb': '02', 'Mar': '03', 'Apr': '04',
                        'May': '05', 'Jun': '06', 'Jul': '07', 'Aug': '08',
                        'Sep': '09', 'Oct': '10', 'Nov': '11', 'Dec': '12'
                    }
                    date = f"{month_num[month_str]}/{int(day_str):02d}"
                    
                    transaction = {
                        "date": date,
                        "description": description.strip(),
                        "amount": amount,
                        "card": current_card,
                        "statement_month": statement_month
                    }
                    current_transactions.append(transaction)
                except:
                    continue
    
    return all_transactions

def preprocess_text(text):
    """
    Preprocesses text for better classification.
    """
    # Convert to uppercase (since most transaction descriptions are in caps)
    text = text.upper()
    
    # Remove specific transaction patterns
    text = re.sub(r'\*+', ' ', text)  # Remove asterisks
    text = re.sub(r'#\d+', '', text)  # Remove store numbers
    text = re.sub(r'\d{2}/\d{2}', '', text)  # Remove dates
    text = re.sub(r'\$\d+\.\d{2}', '', text)  # Remove prices
    text = re.sub(r'\.COM', '', text)  # Remove .COM
    text = re.sub(r'\s+\d+$', '', text)  # Remove trailing numbers
    
    # Remove common transaction prefixes
    prefixes_to_remove = [
        'TST*', 'SQ *', 'AMZN MKTP', 'AMZN Digital*', 'GOOGLE *',
        'PAYPAL *', 'VENMO*', 'GRUBHUB*', 'DOORDASH*', 'UBER*'
    ]
    for prefix in prefixes_to_remove:
        text = text.replace(prefix, '')
    
    # Remove common transaction suffixes
    suffixes_to_remove = [
        '*PURCHASE', '*MOBILE', '*ONLINE', '*DELIVERY',
        '*ORDER', '*STORE', '*RESTAURANT', '*SERVICE'
    ]
    for suffix in suffixes_to_remove:
        text = text.replace(suffix, '')
    
    # Remove store/location identifiers
    text = re.sub(r'(STORE|RESTAURANT|SHOP)\s+[A-Z0-9\-]+', '', text)
    text = re.sub(r'[A-Z0-9]+\s+(STORE|RESTAURANT|SHOP)', '', text)
    
    # Remove state abbreviations
    states = r'\s+(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY)\s+'
    text = re.sub(states, ' ', text)
    
    # Remove common location words
    locations = [
        "NORTH", "SOUTH", "EAST", "WEST", "CENTRAL",
        "DOWNTOWN", "UPTOWN", "MIDTOWN", "PLAZA",
        "MALL", "CENTER", "SQUARE", "MARKET"
    ]
    for loc in locations:
        text = re.sub(r'\b' + loc + r'\b', '', text)
    
    # Remove extra whitespace and trim
    text = ' '.join(text.split())
    
    return text.strip()

def get_category_rules():
    """
    Returns a dictionary of categories and their associated keywords/rules.
    Each category contains a list of keywords that indicate that category.
    """
    return {
        "Food/Dining": {
            "keywords": [
                "RESTAURANT", "DOORDASH", "UBER EATS", "GRUBHUB", "MCDONALD",
                "CHIPOTLE", "STARBUCKS", "SUBWAY", "PANERA", "DUNKIN",
                "SHAKE SHACK", "WINGSTOP", "TACO BELL", "POPEYES", "SUSHI",
                "PIZZA", "CAFE", "DELI", "BAKERY", "COFFEE", "DAIRY QUEEN",
                "WENDY'S", "BURGER", "IHOP", "DOMINO'S", "CULVER", "COOKIE",
                "SWEET MARTHA", "U OF ST. THOMAS RETAIL", "CARIBOU",
                "JIMMY JOHN", "NOODLES", "PANDA EXPRESS", "CHICK-FIL-A",
                "BUFFALO WILD", "FIVE GUYS", "QDOBA", "ARBY", "KFC", "CHILIS",
                "JERSEY MIKES", "DAVANNIS", "OWLS-N-THINGS", "KRISPY KREME",
                "PANCEHROS", "SAKANASAINT", "FARMERS FRIDGE", "LOWCOUNTRY",
                "MITSUWA MRKTPLACE", "PASTRY HOUSE", "DAVES HOT CHICKEN", "CHERRYBERRY",
                "SPO*LOSOCAMPO", "LIONS TAPEDEN", "UEP*OKIDOKI", "PAPA MURPHY'S",
                "SONIC DRIVE IN"
                
            ],
            "prefixes": ["TST*", "SQ *", "GRUBHUB*", "DOORDASH*"],
            "exclusions": ["GROCERY", "MARKET", "WALMART", "TARGET"]
        },
        "Grocery": {
            "keywords": [
                "GROCERY", "MARKET", "WHOLE FOODS", "TRADER", "ALDI",
                "COSTCO", "SAM'S CLUB", "COOP", "HY-VEE", "CUB FOODS",
                "LUNDS", "BYERLYS", "FRESH THYME", "INSTACART",
                "CERMAK", "FESTIVAL FOODS", "FRESH MARKET",
                "JERRY'S FOODS", "KOWALSKI'S", "WALMART", "TARGET",
                "DOLLAR TREE", "FIVE BELOW", "WALGREENS", "CVS", "SUPER ONE"
            ],
            "prefixes": ["IC*", "WM SUPERCENTER", "TARGET"],
            "exclusions": []
        },
        "Automotive": {
            "keywords": [
                "SHELL", "EXXON", "MOBIL", "SPEEDWAY", "CHEVRON", "BP",
                "KWIK TRIP", "HOLIDAY", "GAS", "FLEET FARM FUEL", "AUTOZONE",
                "DISCOUNT TIRE", "JIFFY LUBE", "VALVOLINE", "MIDAS", "AUTO",
                "TGK AUTO", "O'REILLY", "ADVANCE AUTO", "CAR WASH", "NAPA",
                "MARATHON", "CASEY'S", "FLEET FARM CWASH", "FLEET FARM"
            ],
            "prefixes": [],
            "exclusions": []
        },
        "Transportation": {
            "keywords": [
                "UBER TRIP", "LYFT", "DELTA", "AMERICAN AIRLINES", "UNITED",
                "AMTRAK", "METRO", "TRANSIT", "PARKING", "TOLLWAY",
                "TAXI", "CAB", "RENTAL", "SPIRIT AIR", "FRONTIER",
                "SOUTHWEST", "AIRPORT", "RAIL", "BUS", "FERRY", "AMOCO",
                "MPLSMINNEAPOLISMN", "CHASKA LICENSE", "SUNCNTRY", "MN COURT",
                "ST PAUL IMPOUND", "CSC SERVICEWORKSAINT PAULMN", "60059 - CITY CENTER RAMINNEAPOLISMN"
            ],
            "prefixes": [],
            "exclusions": ["UBER EATS"]
        },
        "Entertainment": {
            "keywords": [
                "NETFLIX", "SPOTIFY", "HULU", "DISNEY+", "HBO MAX",
                "PARAMOUNT+", "AMC", "CINEMA", "THEATRE", "THEATER",
                "STEAM GAMES", "PLAYSTATION", "XBOX", "NINTENDO",
                "APPLE TV", "PRIME VIDEO", "PEACOCK", "SHOWTIME",
                "FANDANGO", "MOVIE", "BOWL", "ARCADE", "ZOO",
                "DISNEY", "UNIVERSAL", "CONCERT", "TICKET",
                "AMAZON", "AMZN MKTP", "BEST BUY", "EBAY", "ETSY",
                "WAYFAIR", "IKEA", "HOME DEPOT", "LOWES", "MICHAELS",
                "BED BATH", "APPLE.COM", "MICROSOFT", "OFFICE DEPOT",
                "STAPLES", "AT&T", "VERIZON", "T-MOBILE", "XFINITY",
                "INSURANCE", "GOOGLE", "PAYPAL", "VENMO", "GOLF ZONE",
                "INNOVATIVE FOTO BOOTH", "LIQOUR", "SALLYS", "BLARNEY",
                "PATINA", "MARSHALL LIQOUR", "MINNESOTA WLDST", "KINGSISLE",
                "OAKBROOK", "MALL", "IL", "SP TC RUNNING", "TLF*A JOHNSON FLORIST",
                "AE RETAIL", "U OF M-ARB", "GESMN ROSE CR", "KENDRA SCOTT", "MN STATE FAIR",
                "BEAUTY LABEDEN", "PANDORA", "MARSHALL", "SCOTTS LIQUORSAINT PAULMN", "WWW.", "QUICKNODE",
                "MINNESOTA STATE FAIR", "Can Can Wonderland", "AIRBNB", "TJMAXX", "PARK LIQUORSAINT PAULMN",
                "Scheels", "MENARDS", "ASIAN MARTEDEN PRAIRIEMN", "Sea Life Center", "TRUCLINH BUI", "DEXTOOLS API",
                "X CORP", "CRUNCHYROLL"
                
            ],
            "prefixes": ["AMZN*", "PAYPAL*", "GOOGLE*", "APPLE*"],
            "exclusions": []
        },
        "Personal Care": {
            "keywords": [
                "MASSAGE", "FITNESS", "GYM", "SALON", "BARBER",
                "GREAT CLIPS", "SUPERCUTS", "PLANET FITNESS",
                "LA FITNESS", "LIFETIME", "ANYTIME FITNESS",
                "VITAMIN", "SUPPLEMENTS", "CLINIC", "DENTAL",
                "PHARMACY", "WELLNESS", "HEALTH", "SEPHORA", "ULTA", "INTUIT","MEDTRONIC TWIN"
            ],
            "prefixes": [],
            "exclusions": []
        },
        "Clothes": {
            "keywords": [
                "NIKE", "ADIDAS", "GAP", "OLD NAVY", "ZARA", "H&M",
                "FOREVER 21", "LULULEMON", "REI", "NORTH FACE",
                "PATAGONIA", "UNDER ARMOUR", "FOOT LOCKER",
                "MARSHALLS", "TJ MAXX", "ROSS", "KOHL'S", "MACY'S",
                "NORDSTROM", "ATHLETA", "JCPENNEY", "UNIQLO",
                "AMERICAN EAGLE", "AERIE", "VICTORIA'S SECRET"
            ],
            "prefixes": [],
            "exclusions": []
        }
    }

def categorize_transaction(description, category_rules):
    """
    Categorizes a single transaction based on its description using keyword matching.
    Returns the category and the reason for the categorization.
    """
    description = description.upper()
    
    for category, rules in category_rules.items():
        # Check exclusions first
        excluded = any(excl in description for excl in rules["exclusions"])
        if excluded:
            continue
            
        # Check prefixes
        if any(description.startswith(prefix) for prefix in rules["prefixes"]):
            return category, f"Matched prefix for {category}"
            
        # Check keywords
        for keyword in rules["keywords"]:
            if keyword.upper() in description:
                return category, f"Matched keyword: {keyword}"
    
    return "Other", "No matching rules found"

def categorize_transactions(transactions):
    """
    Categorizes all transactions using keyword-based rules.
    Returns a DataFrame with categorized transactions.
    """
    # Create DataFrame
    df = pd.DataFrame(transactions)
    
    # Get category rules
    category_rules = get_category_rules()
    
    # Apply categorization
    categorization_results = [categorize_transaction(desc, category_rules) for desc in df['description']]
    df['category'] = [result[0] for result in categorization_results]
    df['category_reason'] = [result[1] for result in categorization_results]
    
    return df

def process_pdf_statements(base_directory):
    """
    Process all PDF statements in the given directories.
    """
    # Define month order for sorting
    month_order = {
        'Jan': 1, 'Feb': 2, 'Mar': 3, 'Apr': 4,
        'May': 5, 'Jun': 6, 'Jul': 7, 'Aug': 8,
        'Sep': 9, 'Oct': 10, 'Nov': 11, 'Dec': 12
    }
    
    # Define the statement directories to search
    statement_dirs = ['statements2023', 'statements2024', 'statements2025']
    
    # Get list of PDF files from all directories
    pdf_paths = []
    for dir_name in statement_dirs:
        dir_path = os.path.join(base_directory, dir_name)
        if os.path.exists(dir_path):
            pdf_paths.extend([os.path.join(dir_path, f) for f in os.listdir(dir_path) if f.endswith('.pdf')])
    
    if not pdf_paths:
        return None, None
    
    all_transactions = []
    
    print("\nProcessing Statements:")
    print("-" * 50)
    
    # Process each PDF
    for pdf_path in pdf_paths:
        text = extract_text_from_pdf(pdf_path)
        transactions = extract_transactions_from_text(text)
        if transactions:
            # Extract year from directory name
            year = None
            for dir_name in statement_dirs:
                if dir_name in pdf_path:
                    year = dir_name.replace('statements', '')
                    break
            if not year:
                year = '2024'  # Default if no year found
            
            # Extract month from statement text to validate year
            month_match = re.search(r'(\w{3})\s+\d{2},\s+\d{4}', text)
            if month_match:
                statement_month = month_match.group(1)
                # If the statement month is after the current month, it's from the previous year
                current_month = datetime.now().month
                current_year = datetime.now().year
                month_num = month_order.get(statement_month, 1)
                
                if int(year) == current_year and month_num > current_month:
                    year = str(int(year) - 1)
            
            for transaction in transactions:
                transaction['year'] = year
            all_transactions.extend(transactions)

    if not all_transactions:
        return None, None

    # Categorize transactions
    categorized_df = categorize_transactions(all_transactions)
    
    # Add month_num based on statement_month (which is in three-letter format)
    categorized_df['month_num'] = categorized_df['statement_month'].map(month_order)
    
    # Sort the main DataFrame
    categorized_df = categorized_df.sort_values(['card', 'year', 'month_num'])
    
    # Create summary by card and category, including month_num for sorting
    summary = (categorized_df.groupby(['card', 'year', 'statement_month', 'category'])
              ['amount'].sum()
              .reset_index())
    
    # Add month_num to summary for sorting
    summary['month_num'] = summary['statement_month'].map(month_order)
    
    # Sort the summary
    summary = summary.sort_values(['card', 'year', 'month_num'])
    
    print("\nCategory Distribution:")
    print("-" * 50)
    category_counts = categorized_df['category'].value_counts()
    for category, count in category_counts.items():
        print(f"{category}: {count} transactions")
    
    # Print all transactions categorized as Other
    other_transactions = categorized_df[categorized_df['category'] == 'Other']
    if not other_transactions.empty:
        print("\nUncategorized Transactions (Other):")
        print("-" * 50)
        for _, row in other_transactions.iterrows():
            print(f"Card: {row['card']} | Date: {row['date']} | Amount: ${row['amount']:.2f} | Description: {row['description']}")
    
    # Calculate and print monthly totals by card
    print("\nMonthly Totals by Card:")
    print("-" * 50)
    monthly_totals = categorized_df.groupby(['card', 'year', 'statement_month'])['amount'].sum().reset_index()
    # Add month_num to monthly_totals for sorting
    monthly_totals['month_num'] = monthly_totals['statement_month'].map(month_order)
    monthly_totals = monthly_totals.sort_values(['card', 'year', 'month_num'])
    
    for card in monthly_totals['card'].unique():
        print(f"\nCard {card}:")
        card_monthly = monthly_totals[monthly_totals['card'] == card]
        for _, row in card_monthly.iterrows():
            print(f"{row['year']} {row['statement_month']}: ${row['amount']:.2f}")
        
        # Calculate and print monthly average for the card
        card_avg = card_monthly['amount'].mean()
        print(f"Monthly Average: ${card_avg:.2f}")
    
    # Calculate and print yearly totals by card
    print("\nYearly Totals by Card:")
    print("-" * 50)
    yearly_totals = categorized_df.groupby(['card', 'year'])['amount'].sum().reset_index()
    yearly_totals = yearly_totals.sort_values(['card', 'year'])
    
    for card in yearly_totals['card'].unique():
        print(f"\nCard {card}:")
        card_yearly = yearly_totals[yearly_totals['card'] == card]
        for _, row in card_yearly.iterrows():
            print(f"{row['year']}: ${row['amount']:.2f}")
    
    # Calculate and print overall yearly total
    total_spending = categorized_df['amount'].sum()
    print(f"\nTotal Spending: ${total_spending:.2f}")
    
    # Calculate and print category monthly averages
    print("\nCategory Analysis:")
    print("-" * 50)
    category_monthly = categorized_df.groupby(['category', 'year', 'statement_month'])['amount'].sum().reset_index()
    # Add month_num to category_monthly for sorting
    category_monthly['month_num'] = category_monthly['statement_month'].map(month_order)
    category_monthly = category_monthly.sort_values(['category', 'year', 'month_num'])
    
    for category in category_monthly['category'].unique():
        category_data = category_monthly[category_monthly['category'] == category]
        monthly_avg = category_data['amount'].mean()
        
        print(f"\n{category}:")
        print(f"Monthly Average: ${monthly_avg:.2f}")
        
        # Print monthly breakdown
        print("Monthly Breakdown:")
        for _, row in category_data.iterrows():
            print(f"  {row['year']} {row['statement_month']}: ${row['amount']:.2f}")
    
    # Export to Excel for budget analysis
    excel_path = export_budget_analysis(category_monthly, base_directory)
    
    return categorized_df, summary

if __name__ == "__main__":
    # Get the directory containing the script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Process the statements
    transactions_df, summary_df = process_pdf_statements(script_dir)
    
    if summary_df is not None:
        # Print summary by card
        print("\nTransaction Summary by Card:")
        print("-" * 50)
        for card in summary_df['card'].unique():
            print(f"\nCard {card}:")
            card_summary = summary_df[summary_df['card'] == card]
            print(card_summary.to_string(index=False))
