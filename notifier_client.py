"""
Notifier Client Module

This module utilizes the plyer library to send native desktop notifications.
It's primarily used for alerting the user to High Priority emails or critical errors.
"""

import logging
from plyer import notification


def send_notification(title, message):
    """
    Displays a desktop notification using plyer.
    
    Args:
        title (str): The title of the notification.
        message (str): The main body text of the notification.
    """
    try:
        notification.notify(
            title=title,
            message=message,
            app_name="AI Inbox Cleaner",
            timeout=10
        )
        logging.info(f"Success: Sent desktop notification '{title}'")
    except Exception as e:
        # Swallow the exception to prevent workflow disruption
        logging.error(f"Failed to send desktop notification: {e}")


def send_error_notification(step_name, error_msg, subject):
    """
    Displays an error notification when a critical workflow step fails permanently.
    
    Args:
        step_name (str): The name of the pipeline step that failed.
        error_msg (str): The string representation of the exception.
        subject (str): The subject of the email being processed.
    """
    title = "Workflow Error"
    message = f"Failed at {step_name}\nSubject: {subject}\nError: {error_msg}"
    send_notification(title, message)
