#!/usr/bin/env python3
"""
Authentication module for Instagram
"""
import os
import logging
import time
from instagrapi import Client
from instagrapi.exceptions import (
    LoginRequired,
    ChallengeRequired,
    ClientError,
    ClientConnectionError
)
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def handle_challenge_code(username, choice):
    """Callback function to handle Instagram verification code challenge"""
    logging.info(f"Instagram security challenge code required for {username} (type: {choice})")
    try:
        return input(f"Enter verification code for {username}: ")
    except Exception:
        return False


def create_client(debug=False, max_retries=3):
    """
    Create an authenticated Instagram client with retry logic

    Args:
        debug (bool): Enable debug mode
        max_retries (int): Maximum number of retry attempts

    Returns:
        Client/None: Authenticated client if successful, None otherwise
    """
    try:
        # Create client
        client = Client()
        client.challenge_code_handler = handle_challenge_code
        client.delay_range = [1, 3]
        client.request_timeout = 30

        # Try to load session file first if it exists
        if os.path.exists('session.pkl'):
            try:
                client.load_settings('session.pkl')
                # Test if session is still valid
                try:
                    client.get_timeline_feed()
                    logging.info("Session loaded and validated successfully")
                    return client
                except (LoginRequired, ClientError):
                    logging.warning("Session expired, attempting new login")
                    if os.path.exists('session.pkl'):
                        os.remove('session.pkl')
            except Exception as e:
                logging.warning(f"Failed to load session: {e}")
                if os.path.exists('session.pkl'):
                    os.remove('session.pkl')

        # Check if INSTAGRAM_SESSIONID is provided in environment variables
        raw_session_id = os.getenv('INSTAGRAM_SESSIONID')
        if raw_session_id and raw_session_id.strip():
            import urllib.parse
            session_id = urllib.parse.unquote(raw_session_id.strip())
            user_id = session_id.split(":")[0].split("%3A")[0]
            try:
                logging.info(f"Logging in using INSTAGRAM_SESSIONID (User ID: {user_id})...")
                try:
                    client.login_by_sessionid(session_id)
                except Exception:
                    # Fallback to direct settings injection
                    client.set_settings({
                        'authorization_data': {
                            'ds_user_id': str(user_id),
                            'sessionid': session_id
                        }
                    })
                    client.get_timeline_feed()

                client.dump_settings('session.pkl')
                logging.info("Login via INSTAGRAM_SESSIONID successful")
                return client
            except Exception as e:
                logging.error(f"INSTAGRAM_SESSIONID login failed: {e}")
                logging.error("Your INSTAGRAM_SESSIONID cookie may have expired or been invalidated by Instagram.")
                logging.error("Please refresh instagram.com in your browser and copy a fresh 'sessionid' cookie value.")

        # Get credentials from environment variables
        username = os.getenv('INSTAGRAM_USERNAME')
        password = os.getenv('INSTAGRAM_PASSWORD')

        if not username or not password:
            logging.error("Instagram credentials or INSTAGRAM_SESSIONID not found in environment variables")
            return None

        # Login with retry logic
        for attempt in range(max_retries):
            try:
                logging.info(f"Login attempt {attempt + 1}/{max_retries}")
                client.login(username, password)

                # Save session for future use
                client.dump_settings('session.pkl')
                logging.info("Login successful")
                return client

            except ChallengeRequired as e:
                logging.info("Challenge required, handling verification...")
                try:
                    if hasattr(client, 'last_json') and client.last_json:
                        client.challenge_resolve(client.last_json)
                        client.dump_settings('session.pkl')
                        logging.info("Challenge resolved successfully")
                        return client
                    else:
                        logging.warning("No challenge data available to resolve")
                        if attempt == max_retries - 1:
                            raise
                except Exception as challenge_error:
                    logging.error(f"Challenge handling failed: {challenge_error}")
                    if attempt == max_retries - 1:
                        raise
                    time.sleep(5)  # Wait before retry

            except (ClientConnectionError, ClientError) as e:
                logging.error(f"Connection error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(5)  # Wait before retry

            except Exception as e:
                logging.error(f"Login failed on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(5)  # Wait before retry

        return None

    except Exception as e:
        logging.error(f"Failed to create client: {e}")
        return None
