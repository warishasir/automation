from byteplus_automator import BytePlusAutomator

if __name__ == "__main__":
    automator = BytePlusAutomator(headless=False)
    try:
        api_key = automator.extract_api_key("cpxano@dreampeaks.qzz.io", "g*Kw&5Fq9dqv")
        print(f"Extraction result: {api_key}")
    finally:
        automator.close()
