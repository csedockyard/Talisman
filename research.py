from agents.technical_agent import technical_agent
from agents.news_filings_agent import news_filings_agent
from agents.flows_agent import flows_agent
from agents.options_agent import options_agent
from agents.catalyst_agent import catalyst_agent
from agents.macro_agent import macro_agent
from agents.synthesis_agent import run_synthesis
from agents.fundamental_agent import fundamental_agent
from agents.geopolitics_agent import geopolitics_agent

# Import our two new brains
from prompts import SWING_SYSTEM_PROMPT, VALUE_SYSTEM_PROMPT, CIO_SYSTEM_PROMPT

def research_stock(ticker: str, date: str = "latest"):
    print(f"[Orchestrator] Gathering live data for {ticker}...")

    macro = macro_agent()
    geo_news = geopolitics_agent()
    tech = technical_agent(ticker)
    news = news_filings_agent(ticker)
    flows = flows_agent(ticker)
    options = options_agent(ticker)
    catalysts = catalyst_agent(ticker)
    fundamentals = fundamental_agent(ticker)

    print(f"  -> Routing to Dual Engines...")

    # Engine A: Swing (Flash)
    swing_analysis = run_synthesis(
        SWING_SYSTEM_PROMPT, 
        "gemini-2.5-flash", 
        macro, tech, fundamentals, news, flows, options, catalysts, ticker, date
    )

    # Engine B: Value (Pro) - The Pro model will now devour the fundamentals payload
    value_analysis = run_synthesis(
        VALUE_SYSTEM_PROMPT, 
        "gemini-2.5-flash", 
        macro, tech, fundamentals, news, flows, options, catalysts, ticker, date
    )

    print(f"  -> Generating CIO Confluence Decision...")
    
    # Engine C: The CIO (Flash) - We pass empty placeholders for the raw data since it only needs the final reports
    cio_payload = f"Macro Regime Indicators:\n{macro}\n\nGlobal Geopolitics & News:\n{geo_news}\n\nEngine A (Swing):\n{swing_analysis}\n\nEngine B (Value):\n{value_analysis}"
    
    cio_analysis = run_synthesis(
        CIO_SYSTEM_PROMPT,
        "gemini-2.5-flash",
        macro, cio_payload, {}, [], [], [], [], ticker, date 
    )

    combined_report = f"{'='*50}\nENGINE A: SHORT-TERM SWING TACTICS\n{'='*50}\n{swing_analysis}\n\n"
    combined_report += f"{'='*50}\nENGINE B: LONG-TERM VALUE STRATEGY\n{'='*50}\n{value_analysis}\n\n"
    combined_report += f"{'='*50}\nCHIEF INVESTMENT OFFICER (CIO) OVERRIDE\n{'='*50}\n{cio_analysis}\n"

    return {
        "ticker": ticker,
        "analysis": combined_report
    }