import json
from openai import OpenAI
from groq import Groq
import os
from dotenv import load_dotenv

load_dotenv()

# Aapki actual Groq API Key yahan aayegi
 

# The Secure Way
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def run_synthesis(system_prompt, model_name, macro, tech, fundamentals, news, flows, options, catalysts, ticker, date):
    """
    Yeh master AI function hai jo Talisman ke saare Engines (A, B, CIO) use karte hain.
    Ab yeh Google ke bajaye seedha Groq Llama-3 par data bhejega.
    """
    
    # AI ke liye saare parameters ko ek clean context block mein combine karna
    payload = f"""
    TARGET ASSET: {ticker} | DATE: {date}
    
    --- DATA PAYLOAD ---
    MACRO ENVIRONMENT: {macro}
    TECHNICAL SETUPS: {tech}
    FUNDAMENTALS: {fundamentals}
    BREAKING NEWS: {news}
    INSTITUTIONAL FLOWS: {flows}
    OPTIONS DATA: {options}
    LIVE CATALYSTS: {catalysts}
    """

    try:
        # Hamesha Llama-3 70B use karega (Google wale 'model_name' variable ko ignore karega)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile", 
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": payload}
            ],
            temperature=0.1 # Low temp for strict, professional quant analysis
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        print(f"  [AI CORE ERROR] Synthesis Agent failed on {ticker}: {str(e)}")
        # Error aane par pipeline crash na ho, isliye empty JSON string return karega
        return "{}"