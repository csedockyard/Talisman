from ddgs import DDGS

def clean_ticker_for_search(ticker: str) -> str:
    """Removes exchange suffixes like .NS or .BSE and maps common names"""
    cleaned = ticker.upper().replace(".NS", "").replace(".BSE", "")
    
    # Optional mapping for cleaner search queries on major companies
    mapping = {
        "RELIANCE": "Reliance Industries",
        "TCS": "Tata Consultancy Services",
        "INFY": "Infosys",
        "HDFCBANK": "HDFC Bank"
    }
    return mapping.get(cleaned, cleaned)

def search_multiple(queries: list, max_results_per_query: int = 3):
    """Run multiple queries on DuckDuckGo and return tight, token-efficient snippets"""
    all_results = []
    seen_urls = set()

    try:
        with DDGS() as ddgs:
            for query in queries:
                # DDGS text search returns an iterator of dicts
                results = ddgs.text(query, max_results=max_results_per_query)
                for r in results:
                    url = r.get('href', '')
                    if url and url not in seen_urls:
                        seen_urls.add(url)
                        all_results.append({
                            "title": r.get('title', ''),
                            "content": r.get('body', '') # Returns only the ~150 char snippet
                        })
    except Exception as e:
        print(f"  [Search Error] {str(e)}")

    return all_results

def get_sector_keywords(ticker: str) -> dict:
    """Dynamically determines the sector to inject hyper-specific KPI queries."""
    cleaned = ticker.upper().replace(".NS", "").replace(".BSE", "")
    
    # Sector Maps
    conglomerate_energy = ["RELIANCE"]
    it_services = ["TCS", "INFY", "WIPRO", "HCLTECH"]
    banking_finance = ["HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK"]
    
    if cleaned in conglomerate_energy:
        return {
            "catalysts": "IPO timeline OR capex expansion OR major project completion",
            "metrics": "segment revenue OR margins OR production capacity"
        }
    elif cleaned in it_services:
        return {
            "catalysts": "deal pipeline OR major order wins OR attrition rate",
            "metrics": "operating margins OR constant currency growth OR headcount change"
        }
    elif cleaned in banking_finance:
        return {
            "catalysts": "regulatory changes OR RBI guidelines OR rate cuts impact",
            "metrics": "NIM net interest margin OR NPA non performing assets OR credit growth"
        }
    else:
        # High-value generic fallback for any other stock in the market
        return {
            "catalysts": "upcoming catalysts OR major project expansion OR corporate restructuring",
            "metrics": "segment revenue OR operating margins OR guidance metrics"
        }

def search_focused(ticker: str, focus: str, max_results: int = 7):
    """Focused search using clean terms and dynamic sector-aware metrics."""
    search_term = clean_ticker_for_search(ticker)
    sector = get_sector_keywords(ticker)
    
    queries = {
        "results": [
            f"{search_term} quarterly results OR earnings release highlights",
            f"{search_term} annual report OR financial results summary",
            f"{search_term} management commentary OR earnings call transcripts"
        ],
        "flows": [
            f"{search_term} FII DII flows OR institutional activity",
            f"{search_term} FII selling pressure OR mutual fund buying",
            f"{search_term} shareholding pattern changes"
        ],
        "options": [
            f"{search_term} options chain OR put call ratio PCR",
            f"{search_term} Open Interest OI buildup OR options activity",
            f"{search_term} implied volatility IV skew"
        ],
        "catalysts": [
            f"{search_term} upcoming results release date",
            f"{search_term} {sector['catalysts']}",
            f"{search_term} {sector['metrics']}"
        ]
    }

    queries_list = queries.get(focus, [f"{search_term} {focus}"])
    return search_multiple(queries_list, max_results)

def search_global_macro_news(max_results: int = 5):
    """Hunts for global geopolitical and macroeconomic shockwaves."""
    queries = [
        "Federal Reserve interest rates OR US inflation data",
        "Middle East conflict crude oil impact OR global supply chain",
        "Global stock market sentiment OR institutional selling"
    ]
    
    print("  [Data Tools] Scanning global geopolitical headlines...")
    return search_multiple(queries, max_results_per_query=2)

    