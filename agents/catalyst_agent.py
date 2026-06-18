
# CHANGE TO THIS
from tools.search_tools import search_multiple
def catalyst_agent(ticker: str):
    print(f"  [Catalyst Agent] Identifying upcoming catalysts for {ticker}...")
    
    queries = [
        f"{ticker} upcoming results OR earnings date",
        f"{ticker} IPO OR major expansion OR new project",
        f"{ticker} policy impact OR regulatory news OR government announcement"
    ]
    
    results = search_multiple(queries, max_results_per_query=5)
    return results
