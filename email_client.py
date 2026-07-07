"""
Email Client Module

This module provides the necessary functions to interface with a Gmail account
via IMAP. It handles fetching unread emails, moving emails, and applying labels.
"""

import os
import logging
from contextlib import contextmanager
from imap_tools import MailBox, AND
from dotenv import load_dotenv

load_dotenv()

EMAIL_HOST = os.getenv("EMAIL_HOST")
EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_FOLDER = os.getenv("EMAIL_FOLDER", "INBOX")


class GmailAPIError(Exception):
    """Custom exception raised for any Gmail/IMAP API failure."""
    pass


@contextmanager
def get_mailbox():
    """
    Context manager to handle IMAP login and folder selection.
    
    Yields:
        mailbox: An authenticated imap_tools.MailBox instance.
        
    Raises:
        ValueError: If email credentials are missing.
        GmailAPIError: If connection or login fails.
    """
    if not all([EMAIL_HOST, EMAIL_USER, EMAIL_PASSWORD]):
        raise ValueError("Email credentials are not fully set in .env")
        
    try:
        with MailBox(EMAIL_HOST).login(EMAIL_USER, EMAIL_PASSWORD) as mailbox:
            mailbox.folder.set(EMAIL_FOLDER)
            yield mailbox
    except Exception as e:
        logging.error(f"Failed to connect to mailbox: {e}")
        raise GmailAPIError(f"Mailbox connection error: {e}")


def fetch_unread_emails():
    """
    Connects to the IMAP server and fetches unread emails from the last 10 days.
    
    Returns:
        list: A list of parsed email objects.
    """
    import datetime
    emails = []
    try:
        ten_days_ago = datetime.date.today() - datetime.timedelta(days=10)
        with get_mailbox() as mailbox:
            for msg in mailbox.fetch(AND(seen=False, date_gte=ten_days_ago), limit=10):
                emails.append(msg)
    except Exception as e:
        logging.error(f"Failed to fetch emails: {e}")
        raise GmailAPIError(f"Failed to fetch emails: {e}")
    
    return emails


def format_email_for_ai(msg):
    """
    Formats the email object into a dictionary suitable for AI analysis.
    
    Args:
        msg: The imap_tools email object.
        
    Returns:
        dict: A dictionary containing email metadata and content.
    """
    attachments = [
        {"filename": att.filename, "payload": att.payload}
        for att in msg.attachments
    ]
    
    return {
        "uid": msg.uid,
        "subject": msg.subject,
        "sender": msg.from_,
        "date": msg.date_str,
        "body": msg.text or msg.html,  # Prefer text, fallback to html
        "attachments": attachments
    }


def mark_as_read(uid):
    """
    Marks an email as read by its UID.
    
    Args:
        uid (str): The unique identifier of the email.
    """
    try:
        with get_mailbox() as mailbox:
            mailbox.flag(uid, 'SEEN', True)
            logging.info(f"Marked email {uid} as read.")
    except Exception as e:
        logging.error(f"Failed to mark email {uid} as read: {e}")
        raise GmailAPIError(f"Failed to mark email {uid} as read: {e}")


def move_email(uid, target_folder):
    """
    Moves an email to a target folder by its UID.
    
    Args:
        uid (str): The unique identifier of the email.
        target_folder (str): The destination IMAP folder.
    """
    try:
        with get_mailbox() as mailbox:
            mailbox.move(uid, target_folder)
            logging.info(f"Moved email {uid} to {target_folder}")
    except Exception as e:
        logging.error(f"Failed to move email {uid}: {e}")
        raise GmailAPIError(f"Failed to move email {uid}: {e}")


def add_flag(uid, flag):
    """
    Adds a custom flag (like Flagged/Starred) to the email.
    
    Args:
        uid (str): The unique identifier of the email.
        flag (str): The flag to add.
    """
    try:
        with get_mailbox() as mailbox:
            mailbox.flag(uid, flag, True)
            logging.info(f"Added flag {flag} to email {uid}")
    except Exception as e:
        logging.error(f"Failed to add flag to email {uid}: {e}")
        raise GmailAPIError(f"Failed to add flag to email {uid}: {e}")


def apply_label(uid, label_name):
    """
    Applies a Gmail label by copying the email to the label's IMAP folder.
    
    Args:
        uid (str): The unique identifier of the email.
        label_name (str): The name of the label (IMAP folder) to apply.
    """
    try:
        with get_mailbox() as mailbox:
            mailbox.copy(uid, label_name)
            logging.info(f"Applied label '{label_name}' to email {uid}")
    except Exception as e:
        logging.error(f"Failed to apply label '{label_name}' to email {uid}: {e}")
        raise GmailAPIError(f"Failed to apply label '{label_name}' to email {uid}: {e}")


def create_label_if_not_exists(label_name):
    """
    Creates a label (IMAP folder) if it does not already exist.
    
    Args:
        label_name (str): The name of the label to create.
    """
    try:
        with get_mailbox() as mailbox:
            if not mailbox.folder.exists(label_name):
                mailbox.folder.create(label_name)
                logging.info(f"Created label (folder): '{label_name}'")
    except Exception as e:
        logging.error(f"Failed to create label '{label_name}': {e}")
        raise GmailAPIError(f"Failed to create label '{label_name}': {e}")
