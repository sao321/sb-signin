import os
import sys
import re
import requests

def main():
    # Retrieve the entire raw cookie string from GitHub Secrets
    raw_cookie = os.environ.get('BBS_COOKIE')

    if not raw_cookie:
        print("❌ Error: BBS_COOKIE secret is missing!")
        sys.exit(1)

    signin_url = "https://sb.sb/signin/"
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

    # Set up session with the raw Cookie header
    session = requests.Session()
    session.headers.update({
        'User-Agent': user_agent,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Cookie': raw_cookie.strip()
    })

    print("Step 1: Fetching sign-in page to check status...")
    try:
        response = session.get(signin_url, timeout=30)
        response.raise_for_status()
        html = response.text
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to fetch sign-in page: {e}")
        sys.exit(1)

    # Check if session is expired
    if 'action="/login/"' in html:
        print("❌ Error: Session expired. Please re-copy your Cookie string from DevTools into BBS_COOKIE.")
        sys.exit(1)

    # Check if already signed in today
    if "今日已签到" in html:
        print("✅ Success: Already signed in today!")
        parse_and_print_stats(html)
        sys.exit(0)

    # Extract the CSRF token from the form
    match = re.search(r'name="_csrf" value="([^"]+)"', html)
    if not match:
        print("❌ Error: Could not find _csrf token on page. Forum layout may have changed.")
        sys.exit(1)
    
    csrf_token = match.group(1)
    print("Extracted CSRF token. Submitting sign-in...")

    # Step 2: POST the token to sign in
    post_headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Referer': signin_url
    }

    try:
        post_response = session.post(signin_url, data={'_csrf': csrf_token}, headers=post_headers, timeout=30)
        post_response.raise_for_status()
        post_html = post_response.text
    except requests.exceptions.RequestException as e:
        print(f"❌ Failed to submit sign-in request: {e}")
        sys.exit(1)

    if "今日已签到" in post_html:
        print("✅ Success: Sign-in completed just now!")
        parse_and_print_stats(post_html)
    else:
        print("❌ Error: Sign-in failed or unrecognized response from the server.")
        sys.exit(1)

def parse_and_print_stats(html):
    """Parses current streaks and total statistics."""
    print("\n--- Check-in Stats ---")
    streak = re.search(r'signin-streak-num">(\d+)<', html)
    if streak:
        print(f"Current Streak: {streak.group(1)} days")
        
    stats = re.findall(r'signin-stat-value">(\d+)<', html)
    if len(stats) >= 4:
        print(f"Longest Streak: {stats[0]} days")
        print(f"Month Total:    {stats[1]} days")
        print(f"Total Sign-ins: {stats[2]} days")
        print(f"Users Today:    {stats[3]}")

if __name__ == "__main__":
    main()
