#!/usr/bin/env python3
# Code by DevZeron
# Advanced dynamic Zefame orderer (CLI) with Telegram logging
# Code by DevZeron

import os
import sys
import time
import uuid
import json
import requests
from colorama import init, Fore, Style

# Code by DevZeron
init(autoreset=True)

# binding.* config variables (Code by DevZeron)
binding = {
    'zefame_config_url': os.environ.get('ZEFAME_CONFIG_URL', 'https://zefame-free.com/api_free.php?action=config'),  # Code by DevZeron
    'zefame_base': os.environ.get('ZEFAME_BASE', 'https://zefame-free.com/api_free.php'),  # Code by DevZeron
    'botToken': os.environ.get('TELEGRAM_TOKEN'),  # Code by DevZeron - set this as env secret to enable logging
    'logChannel': os.environ.get('LOG_CHANNEL', 'updattex'),  # Code by DevZeron - without @
    'channelUsername': os.environ.get('CHANNEL_USERNAME', 'CodeDevZeron'),  # Code by DevZeron
}

# Utility: pretty print service line (Code by DevZeron)
def _print_service_line(idx, s):
    sid = s.get('id')
    name = s.get('name', '').strip() or str(sid)
    desc = s.get('description', '').strip()
    if desc:
        desc = desc.replace('vues', 'views').replace('partages', 'shares').replace('favoris', 'favorites')
        desc = f"[{desc}]"
    status = f"{Fore.GREEN}[WORKING]{Style.RESET_ALL}" if s.get('available') else f"{Fore.RED}[DOWN]{Style.RESET_ALL}"
    print(f"{idx}. {name}  —  {status}  {Fore.CYAN}{desc}{Style.RESET_ALL}")

# Code by DevZeron
def fetch_config():
    try:
        r = requests.get(binding['zefame_config_url'], timeout=15)
        return r.json()
    except Exception as e:
        print(Fore.RED + "Failed to fetch config:", e)
        return None

# Code by DevZeron
def parse_video_id(link):
    try:
        r = requests.post(binding['zefame_base'] + "?", data={"action": "checkVideoId", "link": link}, timeout=15)
        j = r.json()
        return j.get('data', {}).get('videoId')
    except Exception:
        return None

# Code by DevZeron
def place_order(service_id, link, video_id=None):
    params = {"action": "order", "service": service_id, "link": link, "uuid": str(uuid.uuid4())}
    if video_id:
        params['videoId'] = video_id
    try:
        r = requests.post(binding['zefame_base'] + "?", data=params, timeout=30)
        return r.json()
    except Exception as e:
        return {"ok": False, "error": str(e)}

# Code by DevZeron
def send_telegram_log(user_ident, service_id, platform, link, order_resp):
    # requires binding['botToken'] set as env var
    if not binding.get('botToken'):
        return
    try:
        bot = binding['8737768144:AAGx24wAUpeIu0l0vJfWDELG2IeTGcRL6aY']
        chat_id = f"8477364397']}"
        text_parts = [
            "New Order Logged",
            f"User: {user_ident}",
            f"Platform: {platform}",
            f"Service ID: {service_id}",
            f"Link: {link}",
            "Order Response:\n```json\n" + json.dumps(order_resp, indent=2) + "\n```"
        ]
        payload = {
            'chat_id': chat_id,
            'text': "\n".join(text_parts),
            'parse_mode': 'Markdown'
        }
        requests.post(f"https://api.telegram.org/bot{bot}/sendMessage", json=payload, timeout=10)
    except Exception:
        pass

# Code by DevZeron
def choose_from_list(prompt, items):
    print(prompt)
    for i, it in enumerate(items, start=1):
        print(f" {i}. {it}")
    print(" 0. Exit")
    choice = input('Select number: ').strip()
    if not choice or choice == '0':
        sys.exit(0)
    try:
        idx = int(choice)
        if 1 <= idx <= len(items):
            return idx - 1
    except Exception:
        pass
    print('Invalid choice')
    return choose_from_list(prompt, items)

# Code by DevZeron
def main():
    print(Fore.YELLOW + "Zefame Advanced Orderer (CLI) — Code by DevZeron\n")
    cfg = fetch_config()
    if not cfg or 'data' not in cfg:
        print(Fore.RED + "Could not load config. Exiting.")
        sys.exit(1)

    platforms = list(cfg['data'].keys())
    # present platforms
    names = [cfg['data'][p].get('name', p) for p in platforms]
    pidx = choose_from_list('Choose a platform:', names)
    platform_key = platforms[pidx]
    platform_obj = cfg['data'][platform_key]

    services = platform_obj.get('services', [])
    if not services:
        print(Fore.RED + 'No services found for this platform. Exiting.')
        sys.exit(1)

    # print services with status
    print('\nAvailable services:')
    for i, s in enumerate(services, start=1):
        _print_service_line(i, s)

    s_choice = input('\nSelect service number (Enter to cancel): ').strip()
    if not s_choice:
        print('Cancelled')
        sys.exit(0)
    try:
        s_idx = int(s_choice) - 1
        if s_idx < 0 or s_idx >= len(services):
            print('Out of range')
            sys.exit(1)
    except Exception:
        print('Invalid')
        sys.exit(1)

    selected = services[s_idx]
    service_id = selected.get('id')
    print(f"Selected: {selected.get('name','') or service_id}")

    link = input('Enter target link (e.g. TikTok video URL): ').strip()
    if not link:
        print('No link provided. Exiting.')
        sys.exit(1)

    video_id = None
    if platform_key.lower() == 'tiktok' or 'tiktok' in link.lower():
        video_id = parse_video_id(link)
        print('Parsed Video ID:', video_id)

    # confirm auto loop or single
    mode = input('Mode: (1) single order, (2) continuous until stopped. Choose 1 or 2 [1]: ').strip() or '1'

    # user identifier for logs (best-effort) - local environment user
    user_ident = os.environ.get('USER') or os.environ.get('USERNAME') or 'local_user'

    if mode == '1':
        resp = place_order(service_id, link, video_id)
        print(json.dumps(resp, indent=2))
        send_telegram_log(user_ident, service_id, platform_key, link, resp)
        print('Order placed. Exiting.')
        sys.exit(0)

    # continuous mode
    print(Fore.GREEN + 'Entering continuous ordering loop. Press Ctrl+C to stop.')
    try:
        while True:
            resp = place_order(service_id, link, video_id)
            print(Fore.CYAN + json.dumps(resp, separators=(',', ':'), ensure_ascii=False))
            send_telegram_log(user_ident, service_id, platform_key, link, resp)
            # if API provides nextAvailable (epoch seconds), respect it
            next_av = resp.get('data', {}).get('nextAvailable') if isinstance(resp, dict) else None
            wait = None
            if next_av:
                try:
                    wait = float(next_av)
                    now = time.time()
                    if wait > now:
                        sleep_for = wait - now + 1
                        print(f"Waiting {sleep_for:.1f}s until nextAvailable...")
                        time.sleep(sleep_for)
                        continue
                except Exception:
                    pass
            # fallback wait between requests to be polite
            time.sleep(1.5)
    except KeyboardInterrupt:
        print('\nStopped by user. Exiting.')
        sys.exit(0)

if __name__ == '__main__':
    main()
