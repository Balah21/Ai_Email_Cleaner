"""
Action Handler Module

This module orchestrates the downstream tasks for an email based on the
AI's analysis. It routes the structured JSON response through the appropriate
Google APIs (Gmail labels, Calendar, Sheets) and triggers notifications.
"""

import logging
import datetime
import email_client
import calendar_client
import notifier_client
import sheets_client


def process_action(email_data, analysis):
    """
    Takes the structured JSON output from the AI and executes the corresponding
    actions on the email.
    
    Args:
        email_data (dict): The original email metadata (uid, subject, sender).
        analysis (dict): The parsed JSON analysis from Gemini.
    """
    if not analysis:
        logging.warning("Skipping actions due to missing analysis.")
        return

    # Extract base metadata
    uid = email_data.get("uid")
    subject = email_data.get("subject", "No Subject")
    sender = email_data.get("sender", "Unknown Sender")

    # Extract AI analysis
    is_spam = analysis.get("spam", False)
    category = analysis.get("category", "Others")
    priority = analysis.get("priority", "Low")
    deadline = analysis.get("deadline", "")
    meeting = analysis.get("meeting", False)
    meeting_date = analysis.get("meeting_date", "")
    meeting_time = analysis.get("meeting_time", "")
    summary = analysis.get("summary", "")

    # Step 1: Handle Spam
    if is_spam:
        logging.info(f"Action: Email {uid} is SPAM. Moving to the Spam folder.")
        email_client.move_email(uid, "[Gmail]/Spam")
        return  # Stop processing for spam

    # Step 2: Apply Gmail Label
    valid_categories = [
        "Work", "College", "Finance", "Shopping", "Personal", "Others"
    ]
    if category not in valid_categories:
        category = "Others"

    logging.info(f"Action: Ensuring label '{category}' exists...")
    email_client.create_label_if_not_exists(category)

    logging.info(f"Action: Applying label '{category}' to email {uid}.")
    email_client.apply_label(uid, category)

    # Step 3: Handle Deadlines
    if deadline and str(deadline).lower() not in ["none", "null", "", "no", "false"]:
        title = f"Deadline: {subject}"
        calendar_client.create_deadline_event(title, deadline, summary)

    # Step 4: Handle Meetings
    if meeting:
        title = f"Meeting: {subject}"
        calendar_client.create_meeting_event(
            title, meeting_date, meeting_time, summary
        )

    # Step 5: Send Priority Notifications
    if priority and str(priority).lower() == "high":
        title = "High Priority Email"
        message = f"Sender: {sender}\nSubject: {subject}\nSummary: {summary}"
        notifier_client.send_notification(title, message)

    # Step 6: Log Data to Google Sheets
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_data = {
        "Timestamp": timestamp,
        "Sender": sender,
        "Subject": subject,
        "Category": category,
        "Priority": priority,
        "Deadline": deadline,
        "Meeting": meeting,
        "Spam": is_spam,
        "Summary": summary
    }
    sheets_client.save_email_log(log_data)

    logging.info(f"Finished processing actions for email {uid}.\n")
