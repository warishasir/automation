import requests
import time
import re
import json

class EmailHandler:
    BASE_URL = "https://temail.dreampeaks.qzz.io"

    def __init__(self):
        self.address = None
        self.recovery_key = None
        self.seen_message_ids = set()  # Track already-seen messages
        self.initial_message_count = 0

    def create_inbox(self, max_retries=5):
        """Creates a new temporary inbox with retries for transient failures."""
        for attempt in range(1, max_retries + 1):
            try:
                response = requests.get(f"{self.BASE_URL}/api/new", timeout=15)
                if response.status_code == 200:
                    data = response.json()
                    self.address = data['address']
                    self.recovery_key = data['recovery_key']
                    return self.address
                else:
                    raise Exception(f"Failed to create inbox: {response.text}")
            except requests.exceptions.ConnectionError as e:
                if attempt < max_retries:
                    wait = 2 ** attempt
                    print(f"   Connection error (attempt {attempt}/{max_retries}), retrying in {wait}s...")
                    time.sleep(wait)
                else:
                    raise Exception(f"Failed to create inbox after {max_retries} attempts: {e}")

    def snapshot_inbox(self):
        """Take a snapshot of current messages so we can detect NEW ones later."""
        if not self.address or not self.recovery_key:
            return
        headers = {"X-Recovery-Key": self.recovery_key}
        params = {"address": self.address}
        try:
            response = requests.get(f"{self.BASE_URL}/api/check", headers=headers, params=params, timeout=15)
            if response.status_code == 200:
                data = response.json()
                results = data.get('results', [])
                self.initial_message_count = len(results)
                for msg in results:
                    self.seen_message_ids.add(msg['id'])
                print(f"   Inbox snapshot: {self.initial_message_count} existing messages (will be skipped)")
        except Exception as e:
            # Non-fatal — if this fails, we'll just read all messages (old behavior)
            print(f"   Snapshot skipped (non-fatal): {type(e).__name__}")

    def poll_for_otp(self, timeout=120, interval=3):
        """Polls for NEW emails (not previously seen) and extracts a 6-digit OTP."""
        if not self.address or not self.recovery_key:
            raise Exception("Inbox not initialized. Call create_inbox() first.")

        headers = {"X-Recovery-Key": self.recovery_key}
        params = {"address": self.address}

        start_time = time.time()
        attempt = 0
        print(f"   Polling for NEW emails on {self.address} for {timeout}s...")
        while time.time() - start_time < timeout:
            attempt += 1
            try:
                response = requests.get(f"{self.BASE_URL}/api/check", headers=headers, params=params, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    results = data.get('results', [])
                    
                    # Filter out already-seen messages
                    new_messages = [m for m in results if m['id'] not in self.seen_message_ids]
                    
                    if attempt <= 3 or attempt % 5 == 0:
                        print(f"   Poll #{attempt}: {len(results)} total, {len(new_messages)} new messages.")
                    
                    if new_messages:
                        # Read the MOST RECENT new message (last one in the list)
                        # Try all new messages in reverse order (newest first)
                        for msg in reversed(new_messages):
                            msg_id = msg['id']
                            otp = self._read_otp(msg_id)
                            if otp:
                                elapsed = time.time() - start_time
                                print(f"   OTP extracted in {elapsed:.1f}s: {otp}")
                                self.seen_message_ids.add(msg_id)
                                return otp
                            self.seen_message_ids.add(msg_id)
                else:
                    print(f"   API Error ({response.status_code}): {response.text}")
            except Exception as e:
                print(f"   Request failed: {str(e)}")
            
            # Faster polling at the start (1s for first 5 attempts)
            wait = 1 if attempt <= 5 else interval
            time.sleep(wait)
        
        return None

    def _read_otp(self, msg_id):
        """Reads the email body and extracts the 6-digit verification code."""
        headers = {"X-Recovery-Key": self.recovery_key}
        params = {"id": msg_id}
        
        response = requests.get(f"{self.BASE_URL}/api/read", headers=headers, params=params, timeout=15)
        if response.status_code == 200:
            data = response.json()
            
            # Debug: Save full JSON for inspection
            with open("email_response.json", "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
                f.flush()
            print("   Saved full email response to email_response.json.")

            # Aggressive search: convert entire JSON to string and search for 6-digit code
            full_text = json.dumps(data)
            match = re.search(r'(?<!\d)(\d\s*){6}(?!\d)', full_text)
            if match:
                code = re.sub(r'\D', '', match.group(0))
                print(f"   Extracted OTP: {code}")
                return code
            else:
                print("   Failed to find 6-digit code in email response.")
        
        return None

if __name__ == "__main__":
    handler = EmailHandler()
    print(f"Creating inbox...")
    email = handler.create_inbox()
    print(f"Email: {email}")
    handler.snapshot_inbox()
    print("Waiting for emails (run a test signup if needed)...")
    otp = handler.poll_for_otp(timeout=30)
    if otp:
        print(f"Found OTP: {otp}")
    else:
        print("No OTP found (expected if no email was sent).")
