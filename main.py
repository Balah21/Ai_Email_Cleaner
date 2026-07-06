"""
Main Automation Module

This is the entry point for the AI Inbox Cleaner.
It runs a continuous polling loop, checking Gmail for new unread messages,
sending them to Gemini for AI analysis, and routing the results to the action handler.
"""

import time
import sys
import logging

from email_client import fetch_unread_emails, format_email_for_ai
from email_client import mark_as_read, GmailAPIError
from ai_analyzer import analyze_email
from action_handler import process_action
from notifier_client import send_error_notification

# Configure Global Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

POLL_INTERVAL = 60  # Seconds to wait between checking for new emails


def execute_with_retry(step_name, subject, func, *args, **kwargs):
    """
    Executes a function with a single retry mechanism.
    
    If the function fails, it sleeps for 2 seconds and retries once.
    If the failure is a GmailAPIError, it surfaces it immediately without retry,
    allowing the main loop to terminate gracefully.
    
    Args:
        step_name (str): The name of the step (for logging).
        subject (str): The subject of the email (for error notification).
        func (callable): The function to execute.
        *args: Positional arguments for the function.
        **kwargs: Keyword arguments for the function.
        
    Returns:
        The return value of the executed function.
        
    Raises:
        GmailAPIError: If a Gmail-specific error occurs.
        RuntimeError: If the function fails twice permanently.
    """
    try:
        return func(*args, **kwargs)
    except GmailAPIError as g_err:
        raise g_err
    except Exception as e:
        logging.warning(
            f"[{step_name}] failed: {e}. Retrying once in 2 seconds..."
        )
        time.sleep(2)
        try:
            return func(*args, **kwargs)
        except GmailAPIError as g_err:
            raise g_err
        except Exception as e2:
            logging.error(f"[{step_name}] failed again: {e2}.")
            send_error_notification(step_name, str(e2), subject)
            raise RuntimeError(f"Step '{step_name}' failed permanently.")


def process_email(msg):
    """
    Processes a single email message through the entire AI pipeline.
    
    Args:
        msg: The imap_tools email message object.
    """
    logging.info(f"\n--- Processing Email UID: {msg.uid} ---")
    
    try:
        # Step 1: Retrieve and Format
        email_data = execute_with_retry(
            "Retrieve Fields", msg.subject, format_email_for_ai, msg
        )
        subject = email_data['subject']
        logging.info(f"Subject: {subject}")
        logging.info(f"Sender: {email_data['sender']}")
        
        # Step 2: AI Analysis
        logging.info("Sending to AI for analysis...")
        analysis = execute_with_retry(
            "AI Analysis", subject, analyze_email, email_data
        )
        
        if analysis:
            logging.info("\n--- AI Analysis Result ---")
            logging.info(f"Summary: {analysis.get('summary')}")
            logging.info(f"Spam: {analysis.get('spam')}")
            logging.info(f"Category: {analysis.get('category')}")
            logging.info(f"Priority: {analysis.get('priority')}")
            logging.info(f"Deadline: {analysis.get('deadline')}")
            logging.info(f"Meeting: {analysis.get('meeting')}")
            logging.info(f"Meeting Date: {analysis.get('meeting_date')}")
            logging.info(f"Meeting Time: {analysis.get('meeting_time')}")
            logging.info("--------------------------\n")
            
            # Step 3: Perform Downstream Actions
            execute_with_retry(
                "Action Handler", subject, process_action, email_data, analysis
            )
        
        # Step 4: Mark as Read (Only if entirely successful)
        execute_with_retry("Mark as Read", subject, mark_as_read, msg.uid)
        
        logging.info(
            f"Success: Successfully processed email UID {msg.uid} ('{subject}')."
        )
        
    except GmailAPIError:
        # Surface this up to the main loop to terminate gracefully
        raise
    except Exception as e:
        logging.error(f"Error processing email UID {msg.uid}: {e}")
        logging.info("Continuing to the next email...")


def gmail_trigger_node():
    """
    Trigger Node: Polls the inbox for new, unread emails and initiates processing.
    """
    logging.info("Checking for new emails...")
    emails = execute_with_retry("Fetch Emails", "N/A", fetch_unread_emails)
    
    if not emails:
        logging.info("No new emails found.")
        return

    logging.info(f"Found {len(emails)} new email(s).")
    
    for msg in emails:
        process_email(msg)


def main():
    """
    The main polling loop that runs continuously, handling overarching 
    system errors and managing the sleep intervals.
    """
    logging.info("Starting AI Inbox Cleaner Automation...")
    while True:
        try:
            gmail_trigger_node()
        except GmailAPIError as e:
            logging.critical(f"Fatal Gmail error: {e}. Terminating gracefully.")
            sys.exit(1)
        except SystemExit:
            # Catch the graceful exit and stop the loop safely
            break
        except KeyboardInterrupt:
            logging.info("\nStopping automation manually via keyboard.")
            break
        except Exception as e:
            logging.error(f"An unexpected error occurred in polling loop: {e}")
        
        logging.info(f"Waiting for {POLL_INTERVAL} seconds...")
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
