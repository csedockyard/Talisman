import os
import sys
from dotenv import load_dotenv
from datetime import datetime
import json
from research import research_stock

load_dotenv()

# ====================== GET INPUT ======================
if len(sys.argv) > 1:
    tickers = sys.argv[1:]
else:
    # Read from watchlist.txt
    try:
        with open("watchlist.txt", "r") as f:
            tickers = [line.strip() for line in f if line.strip()]
    except:
        tickers = ["RELIANCE.NS"]

date = "2026-06-04"
# =========================================================

print(f"\n{'='*70}")
print(f"TALISMAN ANALYSIS STARTED | Date: {date}")
print(f"{'='*70}\n")

all_results = []

for ticker in tickers:
    try:
        print(f"\n{'='*60}")
        print(f"Analyzing: {ticker}")
        print('='*60)

        # Call research function
        result = research_stock(ticker, date)

        # Print the actual deep analysis
        print(result["analysis"])

        # Save the analysis
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        filename = f"output/{ticker}_{timestamp}.txt"
        os.makedirs("output", exist_ok=True)

        with open(filename, "w", encoding="utf-8") as f:
            f.write(result["analysis"])

        print(f"\n Analysis saved to: {filename}\n")

    except Exception as e:
        print(f"\n Error analyzing {ticker}: {str(e)}\n")
        continue

print(f"\n{'='*70}")
print("TALISMAN ANALYSIS COMPLETED")
print(f"{'='*70}\n")
