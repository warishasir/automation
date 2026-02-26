import time
import random
import string
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth


class BytePlusAutomator:
    SIGNUP_URL = "https://console.byteplus.com/auth/signup"
    LOGIN_URL = "https://console.byteplus.com/auth/login"
    # Correct region URLs as specified by user
    APP_URL = "https://console.byteplus.com/ark/region:ark+ap-southeast-1/application"
    API_KEYS_URL = "https://console.byteplus.com/ark/region:ark+ap-southeast-1/apiKey?apikey=%7B%7D"

    def __init__(self, headless=False):
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(
            headless=headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ]
        )
        self.stealth = Stealth()
        self.context = self.browser.new_context(
            viewport={"width": 1280, "height": 720},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        )
        self.stealth.apply_stealth_sync(self.context)
        self.page = self.context.new_page()
        self.page.set_default_timeout(120000)
        
        # Track rate limit responses via network interception
        self.rate_limited = False
        self.page.on("response", self._on_response)

    def _on_response(self, response):
        """Monitor network responses for rate limiting."""
        if response.status == 429:
            self.rate_limited = True
            print(f"   ⚠ HTTP 429 Rate Limit on: {response.url}")
        # Also catch rate limit in response body for non-429 codes
        try:
            if "rate" in response.url.lower() or "verify" in response.url.lower() or "signup" in response.url.lower():
                if response.status >= 400:
                    print(f"   ⚠ API Error {response.status} on: {response.url}")
        except Exception:
            pass

    def _human_delay(self, min_s=0.3, max_s=1.2):
        """Random human-like delay."""
        time.sleep(random.uniform(min_s, max_s))

    def _handle_banners(self):
        """Hides cookie banners and legal popups."""
        try:
            self.page.evaluate(
                '() => document.querySelectorAll("#cookiebanner, .arco-modal-wrapper, [class*=cookie], [id*=cookie]").forEach(el => el.style.display = "none")'
            )
        except Exception:
            pass

    def _dismiss_toasts(self):
        """Dismiss any toast/notification messages on the page (e.g. rate limit toasts from previous API calls)."""
        try:
            self.page.evaluate('''
                () => {
                    // Remove Arco-design notification/message elements
                    document.querySelectorAll(
                        ".arco-message, .arco-notification, .arco-message-wrapper, " +
                        "[class*='message-wrapper'], [class*='notification'], " +
                        "[class*='toast'], [role='alert']"
                    ).forEach(el => el.remove());
                }
            ''')
            print("   Dismissed any stale toast notifications.")
        except Exception:
            pass

    def generate_password(self, length=12):
        """Generates a secure password meeting BytePlus requirements."""
        lower = random.choice(string.ascii_lowercase)
        upper = random.choice(string.ascii_uppercase)
        digit = random.choice(string.digits)
        special = random.choice("!@#$%^&*")
        rest = "".join(random.choice(string.ascii_letters + string.digits + "!@#$%^&*") for _ in range(length - 4))
        pwd = list(lower + upper + digit + special + rest)
        random.shuffle(pwd)
        return "".join(pwd)

    def generate_username(self, length=8):
        """Generates a random username."""
        return "".join(random.choice(string.ascii_lowercase) for _ in range(length))

    def fill_signup_form(self, email, username, password):
        """Navigates to signup and fills the form."""
        print(f"   Navigating to {self.SIGNUP_URL}...")
        self.page.goto(self.SIGNUP_URL, wait_until="domcontentloaded")
        time.sleep(3)

        # If redirected to login, click Sign up now
        if "login" in self.page.url.lower():
            print("   Landed on Login page. Clicking 'Sign up now'...")
            try:
                self.page.locator('text="Sign up now"').first.click(timeout=10000)
                self.page.wait_for_load_state("domcontentloaded")
                time.sleep(2)
            except Exception as e:
                print(f"   Failed to click 'Sign up now': {e}")

        self._handle_banners()
        self._human_delay(1.0, 2.0)

        print(f"   Filling form (Email: {email}, Username: {username})...")

        # Email - human-like interaction
        self.page.wait_for_selector("input#Email_input")
        self.page.click("input#Email_input")
        self._human_delay(0.5, 1.0)
        self.page.type("input#Email_input", email, delay=random.randint(50, 100))
        self._human_delay(0.8, 1.5)

        # Username
        self.page.click("input#Identity_input")
        self._human_delay(0.5, 1.0)
        self.page.type("input#Identity_input", username, delay=random.randint(50, 100))
        self._human_delay(0.8, 1.5)

        # Password
        self.page.click("input#Password_input")
        self._human_delay(0.5, 1.0)
        self.page.type("input#Password_input", password, delay=random.randint(60, 120))
        self._human_delay(1.0, 2.0)

        # Agreement checkbox
        print("   Checking agreement checkbox...")
        try:
            self.page.click("label#_read_input", timeout=5000)
        except Exception:
            self.page.click('label:has-text("Customer Agreement")', timeout=5000)
        self._human_delay(1.0, 2.0)

        self._handle_banners()

        # Click "Verify email address"
        print("   Clicking 'Verify email address' button...")
        verify_btn = self.page.locator('button:has-text("Verify email address")')
        verify_btn.wait_for(state="visible", timeout=10000)
        self._human_delay(0.5, 1.0)
        self.rate_limited = False  # Reset rate limit flag
        verify_btn.click()

        # Wait for OTP page to appear
        print("   Waiting for OTP input page...")
        try:
            self.page.wait_for_selector("#verifyInput, input.verify-input", timeout=30000)
            print("   OTP input page loaded!")
            time.sleep(1)
            
            # IMPORTANT: Dismiss any rate-limit toasts from the signup API call
            # These are from the "Verify email address" click, NOT from OTP submission
            self._dismiss_toasts()
        except Exception:
            print(f"   Timeout waiting for OTP page. URL: {self.page.url}")
            self.page.screenshot(path="after_verify_click.png")

    def enter_otp(self, code):
        """Enters the OTP and clicks Continue."""
        print(f"   Entering OTP: {code}...")
        self.rate_limited = False

        # FIRST: dismiss any stale toasts from the signup API call
        self._dismiss_toasts()
        time.sleep(0.5)

        # Scroll the verify input into view
        try:
            self.page.evaluate('''() => {
                const el = document.querySelector("#verifyInput") || document.querySelector("input.verify-input");
                if (el) {
                    el.scrollIntoView({ behavior: "smooth", block: "center" });
                    el.focus();
                }
            }''')
            time.sleep(0.5)
        except Exception:
            pass

        otp_selector = "#verifyInput, input.verify-input"
        self.page.wait_for_selector(otp_selector, state="attached", timeout=10000)

        # Clear and type code with human-like delays  
        try:
            self.page.fill(otp_selector, "")
            self._human_delay(0.2, 0.5)
            self.page.type(otp_selector, code, delay=random.randint(100, 200))
            print("   OTP typed successfully.")
        except Exception as e:
            print(f"   Standard type failed ({e}), trying JS injection...")
            self.page.evaluate(f'''() => {{
                const el = document.querySelector("#verifyInput") || document.querySelector("input.verify-input");
                if (el) {{
                    const nativeInputValueSetter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
                    nativeInputValueSetter.call(el, '{code}');
                    el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                    el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            }}''')
            print("   OTP injected via JS.")

        self.page.screenshot(path="before_otp_submit.png")

        # Wait before clicking Continue
        print("   Waiting 3s before clicking Continue...")
        time.sleep(3)

        # Dismiss any toasts AGAIN right before Continue click
        self._dismiss_toasts()

        # Check if auto-redirected
        if "auth/signup" not in self.page.url.lower() and "auth/login" not in self.page.url.lower():
            print(f"   Auto-submitted! Redirected to: {self.page.url}")
            self.page.screenshot(path="after_otp_submit.png")
            return True

        # Reset rate limit flag right before clicking Continue
        # so we only catch rate limits from THIS click
        self.rate_limited = False

        # Click Continue ONCE
        print("   Clicking 'Continue' button...")
        try:
            continue_btn = self.page.locator('button:has-text("Continue")')
            if continue_btn.is_visible(timeout=3000):
                self._human_delay(0.5, 1.0)
                continue_btn.click(timeout=5000)
                print("   Clicked 'Continue'.")
        except Exception as e:
            print(f"   Continue click error: {e}")

        # Wait for redirect — this is the REAL success test
        print("   Waiting for redirect after OTP...")
        try:
            self.page.wait_for_url(
                lambda url: "auth/signup" not in url.lower() and "auth/login" not in url.lower(),
                timeout=30000,
            )
            print(f"   ✓ Successfully redirected to: {self.page.url}")
            self.page.screenshot(path="after_otp_submit.png")
            return True
        except Exception:
            self.page.screenshot(path="after_otp_submit.png")
            # Only NOW check for rate limit
            if self.rate_limited:
                print("   ⚠ Rate limit detected via network response!")
                return False
            try:
                # Check specifically for NEW rate limit toasts (not stale ones)
                page_text = self.page.inner_text("body", timeout=2000)
                if "rate limit" in page_text.lower():
                    print("   ⚠ Rate limit toast visible!")
                    return False
            except Exception:
                pass
            print(f"   Timeout waiting for redirect. URL: {self.page.url}")
            self.page.screenshot(path="redirect_timeout.png")
            return False

    def resend_and_enter_otp(self, email_manager):
        """Click 'Resend code', get new OTP, and try again."""
        print("   Attempting to resend verification code...")
        
        # Wait for rate limit to cool down
        print("   Waiting 30s for rate limit cooldown...")
        time.sleep(30)
        
        # Look for "Resend code" link
        try:
            resend_link = self.page.locator('text="Resend code"')
            if resend_link.is_visible(timeout=5000):
                resend_link.click()
                print("   Clicked 'Resend code'.")
                time.sleep(3)
                
                # Poll for new OTP
                print("   Polling for new OTP...")
                new_otp = email_manager.poll_for_otp(timeout=120)
                if new_otp:
                    print(f"   New OTP received: {new_otp}")
                    # Wait a bit more for rate limit to fully clear
                    time.sleep(5)
                    return self.enter_otp(new_otp)
                else:
                    print("   Failed to get new OTP.")
                    return False
            else:
                print("   'Resend code' link not visible.")
                return False
        except Exception as e:
            print(f"   Resend error: {e}")
            return False

    def is_otp_page_active(self):
        """Check if the OTP verification page is still showing."""
        try:
            otp_input = self.page.locator("#verifyInput, input.verify-input")
            return otp_input.is_visible(timeout=2000)
        except Exception:
            return False

    def get_otp_timer_remaining(self):
        """Try to read the remaining time from the page."""
        try:
            import re
            text = self.page.inner_text("body", timeout=2000)
            match = re.search(r'Time remaining (\d+)s', text)
            if match:
                return int(match.group(1))
        except Exception:
            pass
        return -1

    def _handle_post_signup(self):
        """Handle any consent, region selection, or onboarding pages after signup."""
        time.sleep(3)
        print(f"   Post-signup URL: {self.page.url}")

        # Handle potential consent/agreement modals
        try:
            agree_btn = self.page.locator('button:has-text("Agree"), button:has-text("Accept"), button:has-text("Confirm")')
            if agree_btn.first.is_visible(timeout=5000):
                agree_btn.first.click()
                print("   Clicked post-signup agreement.")
                time.sleep(2)
        except Exception:
            pass

        # Handle checkbox + submit flows
        try:
            checkboxes = self.page.locator('input[type="checkbox"]:not(:checked)')
            for i in range(checkboxes.count()):
                checkboxes.nth(i).click()
                self._human_delay(0.2, 0.5)
            submit_btn = self.page.locator('button[type="submit"], button:has-text("Submit"), button:has-text("Start")')
            if submit_btn.first.is_visible(timeout=2000):
                submit_btn.first.click()
                time.sleep(3)
        except Exception:
            pass

    def extract_api_key(self):
        """Navigates to the application page, then API keys page, and creates an API Key."""
        self._handle_post_signup()

        # Step 1: Navigate to application page first (as user specified)
        print(f"   Navigating to application page: {self.APP_URL}...")
        self.page.goto(self.APP_URL, wait_until="domcontentloaded")
        time.sleep(5)
        self._handle_banners()

        # Check if we're logged in
        if "auth/login" in self.page.url.lower() or "auth/signup" in self.page.url.lower():
            print("   ERROR: Redirected to login — signup may have failed!")
            self.page.screenshot(path="api_key_error.png")
            return None

        self.page.screenshot(path="app_page.png")
        print(f"   Application page URL: {self.page.url}")

        # Step 2: Navigate to API keys page
        print(f"   Navigating to API keys page: {self.API_KEYS_URL}...")
        self.page.goto(self.API_KEYS_URL, wait_until="domcontentloaded")
        time.sleep(5)
        self._handle_banners()
        self.page.screenshot(path="api_key_page.png")
        print(f"   API keys page URL: {self.page.url}")

        # Check if we're still logged in
        if "auth/login" in self.page.url.lower() or "auth/signup" in self.page.url.lower():
            print("   ERROR: Redirected to login!")
            self.page.screenshot(path="api_key_error.png")
            return None

        # Click "+ Create API Key"
        print("   Looking for 'Create API Key' button...")
        try:
            create_btn = self.page.locator('button:has-text("Create API Key")')
            create_btn.wait_for(state="visible", timeout=15000)
            self._human_delay(0.5, 1.0)
            create_btn.click()
            print("   Clicked 'Create API Key'.")
            time.sleep(2)

            # Fill name if prompted
            try:
                name_input = self.page.locator('input[placeholder*="name"], input[placeholder*="Name"]').first
                if name_input.is_visible(timeout=3000):
                    name_input.fill(f"key-{random.randint(1000, 9999)}")
                    self._human_delay()
            except Exception:
                pass

            # Click "Create and use" or "Confirm"
            try:
                confirm_btn = self.page.locator('button:has-text("Create and use"), button:has-text("Confirm"), button:has-text("Create")')
                confirm_btn.first.click(timeout=10000)
                print("   Clicked confirm.")
                time.sleep(3)
            except Exception as e:
                print(f"   Confirm error: {e}")

        except Exception as e:
            print(f"   Create button error: {e}")

        # Extract the API key
        print("   Searching for API key on page...")
        self.page.screenshot(path="api_key_created.png")

        # Strategy 1: text search in relevant elements
        try:
            all_text = self.page.locator("td, span, div, p, code, pre").all_text_contents()
            for text in all_text:
                text = text.strip()
                if len(text) > 20 and len(text) < 200 and text.replace("-", "").replace("_", "").isalnum():
                    print(f"   Potential API Key: {text}")
                    return text
        except Exception:
            pass

        # Strategy 2: regex in page body
        try:
            key = self.page.evaluate("""
                () => {
                    const allText = document.body.innerText;
                    const match = allText.match(/[a-zA-Z0-9_-]{32,}/);
                    return match ? match[0] : null;
                }
            """)
            if key:
                print(f"   API Key via regex: {key}")
                return key
        except Exception:
            pass

        print("   Could not extract API key automatically.")
        self.page.screenshot(path="api_key_error.png")
        return None

    def close(self):
        try:
            self.browser.close()
            self.playwright.stop()
        except Exception:
            pass


if __name__ == "__main__":
    automator = BytePlusAutomator(headless=False)
    try:
        automator.fill_signup_form("test@example.com", "testuser123", "Pass12345!")
        print("Signup form filled.")
    finally:
        automator.close()
