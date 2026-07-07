import os
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
print(f"Using key: {api_key[:10]}...{api_key[-10:] if api_key else ''}")

if not api_key:
    print("Error: GEMINI_API_KEY not found in .env")
    exit(1)

genai.configure(api_key=api_key)

try:
    print("Testing gemini-2.0-flash...")
    model = genai.GenerativeModel('gemini-2.0-flash')
    response = model.generate_content("Hello! Respond with 'Key is working!' if you can hear me.")
    print(f"Success! Response: {response.text.strip()}")
except Exception as e:
    print(f"Error with gemini-2.0-flash: {e}")

try:
    print("\nTesting gemini-1.5-flash...")
    # Standard name for 1.5 flash
    model = genai.GenerativeModel('models/gemini-1.5-flash')
    response = model.generate_content("Hello! Respond with 'Key is working!' if you can hear me.")
    print(f"Success! Response: {response.text.strip()}")
except Exception as e:
    print(f"Error with gemini-1.5-flash: {e}")
