import os
import hashlib
import requests
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://globalapi.solarmanpv.com"

class SolarmanClient:
    def __init__(self):
        self.app_id = os.getenv("SOLARMAN_APP_ID")
        self.app_secret = os.getenv("SOLARMAN_APP_SECRET")
        self.username = os.getenv("SOLARMAN_USERNAME") or os.getenv("SOLARMAN_EMAIL")
        self.password = os.getenv("SOLARMAN_PASSWORD")
        self.token = None

    def get_sha256_password(self):
        if not self.password:
            raise ValueError("No password provided in env.")
        return hashlib.sha256(self.password.encode('utf-8')).hexdigest()

    def authenticate(self):
        """Authenticates with Solarman OpenAPI and retrieves the access token."""
        url = f"{BASE_URL}/account/v1.0/token"
        params = {"appId": self.app_id}
        payload = {
            "appSecret": self.app_secret,
            "email": self.username,
            "password": self.get_sha256_password()
        }
        headers = {"Content-Type": "application/json"}
        
        print(f"[i] Authenticating for user {self.username} with App ID {self.app_id}...")
        response = requests.post(url, params=params, json=payload, headers=headers)
        data = response.json()
        
        if response.status_code == 200 and data.get("success") is True:
            self.token = data.get("access_token")
            print("[+] Authentication successful!")
            return self.token
        else:
            raise Exception(f"Authentication failed: {data}")

    def get_headers(self):
        if not self.token:
            self.authenticate()
        return {
            "Authorization": f"bearer {self.token}",
            "Content-Type": "application/json"
        }

    def get_station_list(self):
        """Retrieves list of power stations."""
        url = f"{BASE_URL}/station/v1.0/list"
        payload = {"page": 1, "size": 100}
        response = requests.post(url, json=payload, headers=self.get_headers())
        return response.json()

    def get_station_devices(self, station_id):
        """Retrieves list of devices (inverters, loggers, batteries) for a station."""
        url = f"{BASE_URL}/station/v1.0/device"
        payload = {"stationId": int(station_id)}
        response = requests.post(url, json=payload, headers=self.get_headers())
        return response.json()

    def get_device_current_data(self, device_sn):
        """Gets current (real-time) data for a device serial number."""
        url = f"{BASE_URL}/device/v1.0/currentData"
        payload = {"deviceSn": str(device_sn)}
        response = requests.post(url, json=payload, headers=self.get_headers())
        return response.json()

    def get_device_historical_data(self, device_sn, start_date, end_date, param_keys=None):
        """
        Retrieves historical data for a specific device.
        Note: dates should be formatted as YYYY-MM-DD.
        """
        # Solarman API historically supports getting historical logs via:
        # POST /device/v1.0/historicalData
        # Or querying specific metrics. Let's start with basic device endpoints.
        url = f"{BASE_URL}/device/v1.0/historicalData"
        payload = {
            "deviceSn": str(device_sn),
            "startDate": start_date,
            "endDate": end_date
        }
        if param_keys:
            payload["paramKeys"] = param_keys
            
        response = requests.post(url, json=payload, headers=self.get_headers())
        return response.json()
