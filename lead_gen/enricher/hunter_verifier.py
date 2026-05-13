import requests
import logging

logger = logging.getLogger(__name__)

class HunterVerifier:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.hunter.io/v2/email-verifier"
        self.remaining_credits = 0
        self.quota_exceeded = False

    def check_credits(self):
        if not self.api_key:
            return 0
        try:
            # Hunter doesn't have a simple credit check endpoint without doing a request or using account API
            # We can use the account information endpoint
            response = requests.get(f"https://api.hunter.io/v2/account?api_key={self.api_key}")
            if response.status_code == 200:
                data = response.json()
                self.remaining_credits = data['data']['calls']['left']
                return self.remaining_credits
        except Exception as e:
            logger.error(f"Error checking Hunter credits: {e}")
        return 0

    def verify(self, email):
        if not self.api_key or self.quota_exceeded or not email or email == "N/D":
            return "non_verificata"

        try:
            params = {
                "email": email,
                "api_key": self.api_key
            }
            response = requests.get(self.base_url, params=params)

            if response.status_code == 200:
                data = response.json()
                status = data['data']['status']
                # status can be: valid, invalid, accept_all, webmail, disposable, unknown
                return "verificata" if status == "valid" else f"verificata_{status}"
            elif response.status_code == 429:
                print("⚠️ Crediti Hunter esauriti. Le email non saranno verificate.")
                self.quota_exceeded = True
                return "non_verificata"
            else:
                logger.warning(f"Hunter API error: {response.status_code} - {response.text}")
                return "non_verificata"
        except Exception as e:
            logger.error(f"Error verifying email with Hunter: {e}")
            return "non_verificata"
