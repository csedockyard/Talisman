# CHANGE TO THIS
from tools.search_tools import search_multiple

def news_filings_agent(ticker: str):
    print(f"  [News & Filings Agent] Gathering results and filings for {ticker}...")
    
    queries = [
        f"{ticker} latest quarterly results OR Q4 results OR annual report key highlights",
        f"{ticker} management commentary OR earnings call highlights",
        f"{ticker} annual report OR financial results summary"
    ]
    
    results = search_multiple(queries, max_results_per_query=5)
    return results
