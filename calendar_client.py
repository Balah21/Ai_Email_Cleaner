"""
Calendar Client Module

This module connects to the Google Calendar API and allows creating
events (both all-day deadlines and specific meetings) based on the AI's analysis.
"""

import os.path
import datetime
import logging
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ['https://www.googleapis.com/auth/calendar.events']


def get_calendar_service():
    """
    Authenticates the user and returns the Google Calendar service.
    
    Requires a 'credentials.json' file to be present. It generates
    'token.json' on first run to store the access and refresh tokens.
    
    Returns:
        service: An authenticated Google Calendar API resource.
    """
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES
            )
            creds = flow.run_local_server(port=0)
        
        with open('token.json', 'w') as token:
            token.write(creds.to_json())

    return build('calendar', 'v3', credentials=creds)


def create_deadline_event(title, date, description):
    """
    Creates an all-day event for a deadline on a given date.
    
    Args:
        title (str): Event title (summary).
        date (str): The date of the deadline ('YYYY-MM-DD').
        description (str): Description to include in the event body.
    """
    logging.info(f"Action: Creating Calendar Deadline Event '{title}' for {date}")
    try:
        service = get_calendar_service()
        event = {
            'summary': title,
            'description': description,
            'start': {
                'date': date,
            },
            'end': {
                'date': date,
            },
        }
        event_result = service.events().insert(
            calendarId='primary', body=event
        ).execute()
        logging.info(f"Success: Created deadline event: {event_result.get('htmlLink')}")
    except HttpError as error:
        logging.error(f"Calendar API error creating deadline: {error}")
    except Exception as e:
        logging.error(f"Failed to create deadline event: {e}")


def _calculate_end_datetime(start_datetime_str):
    """
    Calculates an end time (1 hour later) for a valid Google Calendar event.
    
    Args:
        start_datetime_str (str): The ISO format start time ('YYYY-MM-DDTHH:MM:SS').
        
    Returns:
        str: The ISO format end time.
    """
    try:
        start_dt = datetime.datetime.strptime(start_datetime_str, "%Y-%m-%dT%H:%M:%S")
        end_dt = start_dt + datetime.timedelta(hours=1)
        return end_dt.strftime("%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return start_datetime_str


def create_meeting_event(title, date, time_str, description):
    """
    Creates a specific-time event for a meeting.
    
    Args:
        title (str): Event title (summary).
        date (str): The date of the meeting ('YYYY-MM-DD').
        time_str (str): The time of the meeting ('HH:MM' or 'HH:MM:SS').
        description (str): Description to include in the event body.
    """
    logging.info(
        f"Action: Creating Calendar Meeting Event '{title}' on {date} at {time_str}"
    )
    try:
        service = get_calendar_service()
        
        # Pad seconds if only HH:MM was provided
        if len(time_str.split(':')) == 2:
            time_str += ":00"
            
        start_datetime_str = f"{date}T{time_str}"
        end_datetime_str = _calculate_end_datetime(start_datetime_str)
            
        event = {
            'summary': title,
            'description': description,
            'start': {
                'dateTime': start_datetime_str,
                'timeZone': 'UTC',
            },
            'end': {
                'dateTime': end_datetime_str,
                'timeZone': 'UTC',
            },
        }
        event_result = service.events().insert(
            calendarId='primary', body=event
        ).execute()
        logging.info(f"Success: Created meeting event: {event_result.get('htmlLink')}")
    except HttpError as error:
        logging.error(f"Calendar API error creating meeting: {error}")
    except Exception as e:
        logging.error(f"Failed to create meeting event: {e}")
