import requests

# Define the market slug
market_slug = "ethereum-up-or-down-on-october-17"

# Construct the API URL
url = f"https://gamma-api.polymarket.com/markets?slug={market_slug}"

# Send the GET request
response = requests.get(url)

# Check if the request was successful
if response.status_code == 200:
    market_data = response.json()
    print(market_data)
else:
    print(f"Failed to fetch market data. Status code: {response.status_code}")