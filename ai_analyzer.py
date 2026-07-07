"""
AI Analyzer Module

This module connects to the Groq API to analyze incoming emails.
It parses the sender, subject, and body, and returns a structured JSON 
object containing classifications such as priority, category, and deadlines.
"""

import os
import json
import logging
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if GROQ_API_KEY:
    client = Groq(api_key=GROQ_API_KEY)
else:
    raise ValueError("GROQ_API_KEY is not set in .env")

# Initialize the model (using Llama 3.1 8B as the lightweight model)
MODEL_NAME = 'llama-3.1-8b-instant'


def analyze_email(email_data):
    """
    Sends the email data to Groq for analysis and returns a structured dictionary.
    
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
        response = client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            model=MODEL_NAME,
            temperature=0.0,
            response_format={"type": "json_object"}
        )
        raw_text = response.choices[0].message.content.strip()
        
        # In case the model still outputs markdown blocks, strip them
        if raw_text.startswith("```json"):
            raw_text = raw_text[7:]
        elif raw_text.startswith("```"):
            raw_text = raw_text[3:]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]
            
        raw_text = raw_text.strip()
        analysis_dict = json.loads(raw_text)
        
        return analysis_dict

    except Exception as e:
        logging.error(f"Error during AI analysis: {e}")
        raise
