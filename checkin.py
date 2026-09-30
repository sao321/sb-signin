import os
import sys
import re
from urllib.parse import urljoin
from curl_cffi import requests

def main():
    raw_cookie = os.environ.get('BBS_COOKIE')

    if not raw_cookie:
        print("❌ Error: BBS_COOKIE secret is missing!")
        sys.exit(1)

    signin_url = "https://sb.sb/signin/"
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    # Initialize session with Chrome impersonation
    session = requests.Session(impersonate="chrome120")
    session.headers.update({
        'User-Agent': user_agent,
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        'Cookie': raw_cookie.strip()
    })

    print("Step 1: Fetching sign-in page...")
    try:
        response = session.get(signin_url, timeout=30)
        response.raise_for_status()
        html = response.text
    except Exception as e:
        print(f"❌ Failed to fetch sign-in page: {e}")
        sys.exit(1)

    # Check session status
    if 'action="/login/"' in html:
        print("❌ Error: Session expired. Update BBS_COOKIE in GitHub Secrets.")
        sys.exit(1)

    if "今日已签到" in html:
        print("✅ Success: Already signed in today!")
        parse_and_print_stats(html)
        sys.exit(0)

    # Extract CSRF token
    csrf_match = re.search(r'name="_csrf" value="([^"]+)"', html)
    if not csrf_match:
        print("❌ Error: Could not find _csrf token in HTML. Response might be blocked by a challenge.")
        sys.exit(1)
    
    csrf_token = csrf_match.group(1)
    print("Extracted CSRF token.")

    # Dynamically resolve form action target
    action_match = re.search(r'<form[^>]+action=["\']([^"\']*)["\']', html, re.IGNORECASE)
    if action_match and action_match.group(1):
        post_url = urljoin(signin_url, action_match.group(1))
    else:
        # Fallback: Strip trailing slash if present
        post_url = signin_url.rstrip('/') if signin_url.endswith('/') else signin_url

    print(f"Submitting sign-in request to: {post_url}")

    # Step 2: POST sign-in request
    post_headers = {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Referer': signin_url,
        'Origin': 'https://sb.sb',
        'X-Requested-With': 'XMLHttpRequest'
    }

    try:
        post_response = session.post(
            post_url, 
            data={'_csrf': csrf_token}, 
            headers=post_headers, 
            timeout=30
        )
        post_response.raise_for_status()
        post_html = post_response.text
    except Exception as e:
        print(f"❌ Failed to submit sign-in request: {e}")
        sys.exit(1)

    if "今日已签到" in post_html or post_response.status_code == 200:
        print("✅ Success: Sign-in completed successfully!")
        parse_and_print_stats(post_html)
    else:
        print("❌ Error: Unrecognized response after submitting sign-in.")
        sys.exit(1)

def parse_and_print_stats(html):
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
