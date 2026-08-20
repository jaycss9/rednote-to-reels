#!/usr/bin/env python3
"""
Helper script to log into Instagram via Session ID or Username/Password
"""
import sys
import os
from instagrapi import Client

def main():
    print("=" * 60)
    print("INSTAGRAM QUICK AUTHENTICATION HELPER")
    print("=" * 60)

    client = Client()

    session_id = input("\nPaste your Instagram 'sessionid' cookie (press Enter to skip): ").strip()

    if session_id:
        try:
            print("Authenticating with sessionid...")
            client.login_by_sessionid(session_id)
            client.dump_settings('session.pkl')
            print("\n[SUCCESS] Successfully authenticated and saved session.pkl!")
            print("You can now run 'python main.py' and it will use this saved session.")
            return
        except Exception as e:
            print(f"\n[ERROR] Session ID login failed: {e}")

    username = input("\nEnter Instagram Username: ").strip()
    password = input("Enter Instagram Password: ").strip()

    if username and password:
        try:
            print(f"Logging in as {username}...")
            client.login(username, password)
            client.dump_settings('session.pkl')
            print("\n[SUCCESS] Successfully logged in and saved session.pkl!")
            print("You can now run 'python main.py'!")
        except Exception as e:
            print(f"\n[ERROR] Login failed: {e}")
            print("\nTIP: Instagram blocks script password logins. Extracting your 'sessionid' cookie from browser DevTools is the 100% reliable solution!")

if __name__ == "__main__":
    main()
