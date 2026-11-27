#!/usr/bin/env python
import requests

token = "a562ce79a181a4e81e3b2181640cd59bb12f869f"
headers = {"Authorization": f"Token {token}"}

response = requests.get("http://127.0.0.1:8000/api/profile/9/", headers=headers)
print(f"Status: {response.status_code}")
print(f"Response: {response.json()}")
