import requests
import json
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

load_dotenv()

TENANT_ID = os.environ.get('AZURE_TENANT_ID')
CLIENT_ID = os.environ.get('AZURE_CLIENT_ID')
CLIENT_SECRET = os.environ.get('AZURE_CLIENT_SECRET')
SUBSCRIPTION_ID = os.environ.get('AZURE_SUBSCRIPTION_ID')
GOOGLE_CHAT_WEBHOOK = os.environ.get('GOOGLE_CHAT_WEBHOOK')

def get_azure_access_token():
    """Get Azure access token using service principal"""
    url = f"https://login.microsoftonline.com/{TENANT_ID}/oauth2/v2.0/token"
    
    data = {
        'grant_type': 'client_credentials',
        'client_id': CLIENT_ID,
        'client_secret': CLIENT_SECRET,
        'scope': 'https://management.azure.com/.default'
    }
    
    response = requests.post(url, data=data)
    response.raise_for_status()
    return response.json()['access_token']

def get_month_to_date_costs(access_token):
    """Fetch month-to-date costs from Azure Cost Management API"""
    # Get first day of current month
    today = datetime.now()
    first_day = today.replace(day=1).strftime('%Y-%m-%d')
    current_day = today.strftime('%Y-%m-%d')
    
    url = f"https://management.azure.com/subscriptions/{SUBSCRIPTION_ID}/providers/Microsoft.CostManagement/query?api-version=2023-03-01"
    
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    
    # Query for actual costs
    payload = {
        "type": "ActualCost",
        "timeframe": "Custom",
        "timePeriod": {
            "from": first_day,
            "to": current_day
        },
        "dataset": {
            "granularity": "None",
            "aggregation": {
                "totalCost": {
                    "name": "Cost",
                    "function": "Sum"
                }
            }
        }
    }
    
    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()

def parse_cost_data(cost_response):
    """Extract total cost from API response"""
    try:
        # print(cost_response)
        rows = cost_response['properties']['rows']
        if rows:
            total_cost = rows[0][0]  # First row, first column
            currency = rows[0][1] if len(rows[0]) > 1 else 'USD'
            return total_cost, currency
        return 0, 'USD'
    except (KeyError, IndexError):
        return 0, 'USD'

def send_to_google_chat(cost, currency):
    """Send formatted message to Google Chat"""
    today = datetime.now().strftime('%B %d, %Y')
    
    message = {
        "cards": [{
            "header": {
                "title": "Azure Cost Alert",
                "subtitle": f"Month-to-Date as of {today}",
                "imageUrl": "https://azure.microsoft.com/svghandler/cost-management-billing/"
            },
            "sections": [{
                "widgets": [{
                    "keyValue": {
                        "topLabel": "Total Cost (MTD)",
                        "content": f"${cost:.2f} USD",
                        "contentMultiline": False,
                        "icon": "DOLLAR"
                    }
                }]
            }]
        }]
    }
    
    response = requests.post(GOOGLE_CHAT_WEBHOOK, json=message)
    response.raise_for_status()
    return response.status_code == 200  

def main():
    try:
        print("Fetching Azure access token...")
        token = get_azure_access_token()
        
        print("Retrieving cost data...")
        cost_data = get_month_to_date_costs(token)
        
        print("Parsing cost information...")
        total_cost, currency = parse_cost_data(cost_data)
        
        print(f"Sending alert to Google Chat... (Cost: ${total_cost:.2f})")
        send_to_google_chat(total_cost, currency)
        
        print("✓ Alert sent successfully!")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        # Send error notification to Google Chat
        error_message = {
            "text": f"⚠️ Azure Cost Alert Failed: {str(e)}"
        }
        requests.post(GOOGLE_CHAT_WEBHOOK, json=error_message)
        raise

if __name__ == "__main__":
    main()