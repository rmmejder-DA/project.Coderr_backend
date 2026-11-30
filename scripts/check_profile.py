"""Manual smoke check: fetch /api/profile/ from a running server.

Usage (server must be running on 127.0.0.1:8000):
    set CODERR_API_TOKEN=<token>
    python scripts\\check_profile.py
"""
import json
import os
import sys
import urllib.error
import urllib.request

URL = 'http://127.0.0.1:8000/api/profile/'


def main():
    token = os.environ.get('CODERR_API_TOKEN')
    if not token:
        sys.exit('Set the CODERR_API_TOKEN environment variable first.')

    request = urllib.request.Request(URL, headers={'Authorization': f'Token {token}'})
    try:
        with urllib.request.urlopen(request) as response:
            status, body = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, body = error.code, error.read()
    except urllib.error.URLError as error:
        sys.exit(f'Could not reach {URL}: {error.reason}')

    print(f'Status: {status}')
    print(f'Response: {json.dumps(json.loads(body), ensure_ascii=False)}')


if __name__ == '__main__':
    main()
