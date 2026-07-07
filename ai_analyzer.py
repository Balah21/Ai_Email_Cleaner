"""
AI Analyzer Module

This module connects to the Gemini AI API to analyze incoming emails.
It parses the sender, subject, and body, and returns a structured JSON 
object containing classifications such as priority, category, and deadlines.
"""

import os
import json
import logging
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    raise ValueError("GEMINI_API_KEY is not set in .env")

# Initialize the model
model = genai.GenerativeModel('gemini-2.0-flash-lite')


def analyze_email(email_data):
    """
    Sends the email data to Gemini for analysis and returns a structured dictionary.
    
    Args:
        email_data (dict): A dictionary containing email 'subject', 'body', etc.
        
    Returns:
        dict: The parsed JSON analysis from Gemini.
        
    Raises:
        Exception: If the AI API call fails or JSON parsing fails.
    """
    subject = email_data.get("subject", "No Subject")
    body = email_data.get("body", "No Body")
    
    prompt = f"""
You are an intelligent Email Automation Assistant.

Analyze the following email.

Tasks:
1. Detect spam.
2. Detect category.
3. Detect priority.
4. Extract deadline.
5. Detect meeting.
6. Extract meeting date.
7. Extract meeting time.
8. Generate a one-line summary.

Return ONLY valid JSON.

{{
    "spam": false,
    "category": "",
    "priority": "",
    "deadline": "",
    "meeting": false,
    "meeting_date": "",
    "meeting_time": "",
    "summary": ""
}}

Subject:
{subject}

Body:
{body}

Do not return markdown.
Do not return explanations.
Return JSON only.
"""
    
    try:
        response = model.generate_content(prompt)
        raw_text = response.text.strip()
        
        # In case the model still outputs markdown blocks, strip them
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
            
        raw_text = raw_text.strip()
        analysis_dict = json.loads(raw_text)
        
        return analysis_dict

    except Exception as e:
        logging.error(f"Error during AI analysis: {e}")
        raise
