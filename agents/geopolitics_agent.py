from tools.search_tools import search_global_macro_news

def geopolitics_agent():
    print("  [Geopolitics Agent] Assessing global news and shock-events...")
    headlines = search_global_macro_news()
    
    if not headlines:
        return "No major global macro disruptions detected."
        
    formatted_news = "\n".join([f"- {x.get('title', '')}: {x.get('content', '')[:150]}" for x in headlines])
    return formatted_news