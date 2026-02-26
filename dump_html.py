from playwright.sync_api import sync_playwright

def p():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto('https://console.byteplus.com/auth/login')
        page.wait_for_load_state('networkidle')
        
        forms = page.locator('form').all()
        with open('login_form.txt', 'w', encoding='utf-8') as f:
            for i, form in enumerate(forms):
                f.write(f"--- FORM {i} ---\n")
                f.write(form.inner_html())
                f.write("\n\n")
        
        browser.close()

if __name__ == "__main__":
    p()
