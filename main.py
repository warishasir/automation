import os
import time
from email_handler import EmailHandler
from byteplus_automator import BytePlusAutomator
from dotenv import load_dotenv

load_dotenv()


def main():
    print("=== BytePlus Automation Started ===")

    email_manager = EmailHandler()
    automator = BytePlusAutomator(headless=False)

    try:
        # Step 1: Create Temp Email
        print("[1/5] Creating temporary email...")
        email = email_manager.create_inbox()
        print(f"   Email: {email}")
        email_manager.snapshot_inbox()  # Track existing messages to skip them

        # Step 2: Prepare credentials
        username = automator.generate_username()
        password = automator.generate_password()
        print(f"[2/5] Credentials generated")
        print(f"   Username: {username}")
        print(f"   Password: {password}")

        # Step 3: Fill Signup Form & trigger verification
        print("[3/5] Filling BytePlus signup form...")
        automator.fill_signup_form(email, username, password)

        # Step 4: Get OTP and enter it
        print("[4/5] Waiting for verification email...")
        otp = email_manager.poll_for_otp(timeout=180)

        if not otp:
            print("!!! ERROR: OTP not received in time.")
            return

        print(f"   OTP Received: {otp}")

        # Check timer status
        timer = automator.get_otp_timer_remaining()
        if timer >= 0:
            print(f"   OTP timer: {timer}s remaining")

        # If OTP page expired, try resend
        if not automator.is_otp_page_active():
            print("   OTP page expired. Using Resend code flow...")
            success = automator.resend_and_enter_otp(email_manager)
        else:
            success = automator.enter_otp(otp)

        # If rate limited, try resend flow
        if not success:
            print("   First OTP attempt failed (rate limit). Trying resend flow...")
            success = automator.resend_and_enter_otp(email_manager)

        if not success:
            print("   Second attempt also failed. Trying one more time with longer wait...")
            time.sleep(60)  # Wait a full minute for rate limit to clear
            success = automator.resend_and_enter_otp(email_manager)

        if not success:
            print("!!! ERROR: Could not complete OTP verification after multiple attempts.")
            # Still save credentials even if verification failed
            with open("api_key.txt", "w") as f:
                f.write(f"Email: {email}\n")
                f.write(f"Username: {username}\n")
                f.write(f"Password: {password}\n")
            print("   Credentials saved to api_key.txt")
            return

        # Give session time to settle
        time.sleep(5)

        # Step 5: Extract API Key
        print("[5/5] Extracting API Key...")
        api_key = automator.extract_api_key()

        if api_key and api_key != "CHECK_SCREENSHOT_API_KEY_MODAL":
            print(f"\n!!! SUCCESS: API Key extracted: {api_key}")
            with open("api_key.txt", "w") as f:
                f.write(f"Email: {email}\n")
                f.write(f"Username: {username}\n")
                f.write(f"Password: {password}\n")
                f.write(f"API_KEY: {api_key}\n")
            print("   Credentials and API Key saved to api_key.txt")
        else:
            print("\n!!! WARNING: Signup may have succeeded but API Key not found automatically.")
            with open("api_key.txt", "w") as f:
                f.write(f"Email: {email}\n")
                f.write(f"Username: {username}\n")
                f.write(f"Password: {password}\n")
            print("   Credentials saved to api_key.txt (check screenshots)")

    except Exception as e:
        print(f"!!! CRITICAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        print("\nClosing browser...")
        automator.close()
        print("=== Automation Finished ===")


if __name__ == "__main__":
    main()
