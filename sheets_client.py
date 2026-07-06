"""
Google Sheets Client Module

This module connects to Google Sheets using a Service Account to log
the results of processed emails. It requires 'service_account.json'.
"""

import os
import logging
import gspread
from dotenv import load_dotenv

load_dotenv()


def get_sheet():
    """
    Authenticates with Google Sheets and opens the target worksheet.
    
    Returns:
        Worksheet: The gspread Worksheet object for the first sheet.
        
    Raises:
        ValueError: If SPREADSHEET_ID is missing in .env.
    """
    spreadsheet_id = os.getenv("SPREADSHEET_ID")
    if not spreadsheet_id:
        raise ValueError("SPREADSHEET_ID is not set in .env")
    
    # Authenticate using the service account credentials
    gc = gspread.service_account(filename="service_account.json")
    
    # Open the spreadsheet and select the first sheet
    workbook = gc.open_by_key(spreadsheet_id)
    return workbook.sheet1


def save_email_log(data):
    """
    Appends a new row to the Google Sheet with the email's processed data.
    
    Expected Columns (in order):
    Timestamp, Sender, Subject, Category, Priority, Deadline, Meeting, Spam, Summary
    
    Args:
        data (dict): A dictionary containing the log fields.
    """
    subject = data.get('Subject', '')
    logging.info(f"Action: Saving email log to Google Sheets for subject '{subject}'")
    
    try:
        sheet = get_sheet()
        
        # Prepare row in the exact order requested
        row = [
            data.get("Timestamp", ""),
            data.get("Sender", ""),
            data.get("Subject", ""),
            data.get("Category", ""),
            data.get("Priority", ""),
            data.get("Deadline", ""),
            str(data.get("Meeting", "")),
            str(data.get("Spam", "")),
            data.get("Summary", "")
        ]
        
        sheet.append_row(row)
        logging.info("Success: Appended new row to Google Sheets.")
        
    except Exception as e:
        # We swallow exceptions here so the workflow can continue
        logging.error(f"Failed to save email log to Google Sheets: {e}")
