import os
from byteplus_automator import BytePlusAutomator

def main():
    print("=== Testing Login & API Key Extraction ===")
    
    automator = BytePlusAutomator(headless=False)
    try:
        # Read credentials
        email, username, password = None, None, None
        with open("api_key.txt", "r") as f:
            for line in f:
                if line.startswith("Email:"):
                    email = line.split(":", 1)[1].strip()
                elif line.startswith("Username:"):
                    username = line.split(":", 1)[1].strip()
                elif line.startswith("Password:"):
                    password = line.split(":", 1)[1].strip()
        
        if not (username and password):
            print("Credentials not found in api_key.txt")
            return
            
        automator.login(email, password) # Might need email or username, wait let's check what login needs
        
        print("Extracting API Key...")
        api_key = automator.extract_api_key()
        if api_key:
            print(f"!!! SUCCESS: API Key extracted: {api_key}")
        else:
            print("Failed to extract.")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        automator.close()

if __name__ == "__main__":
    main()
