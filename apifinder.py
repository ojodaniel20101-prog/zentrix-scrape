#!/data/data/com.termux/files/usr/bin/python
import time, sys, re, json, threading, os, csv
from datetime import datetime
from urllib.parse import urljoin, urlparse
from collections import deque
from selenium import webdriver
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.common.by import By
import urllib.request

print("""\033[96m
█░░ █▀ ▄▀▄
█░░ █▀ █░█
▀▀▀ ▀▀ ░▀░
░█░█ ▄▀▄ █░░ █░░ ▄▀▄ █▀▀▄
░█░█ █▀█ █░░ █░░ █░█ █▐█▀
░░▀░ ▀░▀ ▀▀▀ ▀▀▀ ░▀░ ▀░▀▀
░▄▀▀ ▄▀ █▀▀▄ ▄▀▄ █▀▄ █▀
░░▀▄ █░ █▐█▀ █▀▀ █▄█ █▀
░▀▀░ ░▀ ▀░▀▀ ▀░▀ ▀░░ ▀▀
\033[0m""")
print("🔥 Deep API Finder - Enhanced Mode\n")
print("   by UNKNOWN · ZENTRIX Tech\n")

save_dir = os.path.expanduser("~/api_scans")
os.makedirs(save_dir, exist_ok=True)

MAX_PAGES   = 300
MAX_DEPTH   = 9
TEST_LIVE   = True
EXPORT_JSON = True
EXPORT_CSV  = True

def check_live(url, timeout=5):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        res = urllib.request.urlopen(req, timeout=timeout)
        return res.status, True
    except urllib.error.HTTPError as e:
        return e.code, False
    except:
        return None, False

def run_scan():
    url = input("\n🌐 Input link: ").strip()
    if not url.startswith("http"):
        url = "https://" + url

    try:
        depth_input = input(f"🔢 Max crawl depth (default {MAX_DEPTH}): ").strip()
        max_depth = int(depth_input) if depth_input else MAX_DEPTH
        pages_input = input(f"📄 Max pages (default {MAX_PAGES}): ").strip()
        max_pages = int(pages_input) if pages_input else MAX_PAGES
    except ValueError:
        max_depth, max_pages = MAX_DEPTH, MAX_PAGES

    session_name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    session_folder = os.path.join(save_dir, session_name)
    os.makedirs(session_folder, exist_ok=True)

    live_txt  = os.path.join(session_folder, "apis_found.txt")
    json_file = os.path.join(session_folder, "apis_found.json")
    csv_file  = os.path.join(session_folder, "apis_found.csv")

    print(f"\n🚀 Target : {url}")
    print(f"   Depth  : {max_depth}  |  Max pages: {max_pages}")
    print("="*70)

    loading_done = False
    def loading():
        frames = [
            "███████░░░░░░░░░░░",
            "██████████░░░░░░░░",
            "█████████████░░░░░",
            "████████████████░░",
            "██████████████████"
        ]
        i = 0
        while not loading_done:
            frame = frames[i % len(frames)]
            print(f"\033[96m")
            print(f"    🔍 DEEP API SCANNING IN PROGRESS")
            print(f"    [{frame}]  {i*8}%")
            print(f"    Extracting APIs • Following Links • Analyzing JS\033[0m")
            print("    Press Ctrl+C to stop")
            print("\033[0m", end="")
            sys.stdout.flush()
            time.sleep(0.35)
            print("\033[F\033[K" * 5, end="")
            i += 1
        print("\033[F\033[K" * 5, end="")

    threading.Thread(target=loading, daemon=True).start()

    service = Service("/data/data/com.termux/files/usr/bin/geckodriver")
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Firefox(service=service, options=options)

    visited   = set()
    seen_urls = set()
    apis      = []
    queue     = deque([(url, 0)])

    def same_domain(a, b):
        return urlparse(a).netloc == urlparse(b).netloc

    def normalize(u):
        p = urlparse(u)
        return f"{p.scheme}://{p.netloc.lower()}{p.path.rstrip('/')}?{p.query}".rstrip("?")

    def classify_api(u):
        lower = u.lower()
        if any(k in lower for k in ['login','auth','token','oauth']): return "🔑 Authentication"
        if 'user' in lower:                                            return "👤 User"
        if any(k in lower for k in ['chat','completion','generate','model','qwen']): return "🤖 AI API"
        if 'graphql' in lower:                                         return "⚡ GraphQL"
        if '.json' in lower:                                           return "📄 JSON"
        if 'websocket' in lower or 'ws://' in lower:                   return "🔌 WebSocket"
        if any(k in lower for k in ['payment','pay','billing']):       return "💳 Payment"
        return "🌐 General API"

    patterns = [
        r'["\']((https?://|/)[\w/:\-._~?=#\[\]@!$&\'()*+,;%]*?(api|auth|user|chat|completion|generate|model|qwen|v[0-9]|json|graphql|ws)[^"\']*?)["\']',
        r'fetch\(["\']([^"\']+)["\']',
        r'axios\.[a-z]+\(["\']([^"\']+)["\']',
        r'XMLHttpRequest[^"\']*?open\(["\'][A-Z]+["\'],\s*["\']([^"\']+)["\']',
    ]

    with open(live_txt, "w") as f:
        f.write(f"Target: {url}\nScan Date: {datetime.now()}\n\n")

    try:
        while queue and len(visited) < max_pages:
            current, depth = queue.popleft()
            if current in visited:
                continue
            visited.add(current)
            try:
                driver.get(current)
                time.sleep(2)
                for _ in range(5):
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    time.sleep(1.5)
                text = driver.page_source
                for pattern in patterns:
                    for match in re.findall(pattern, text, re.IGNORECASE):
                        m = match[0] if isinstance(match, tuple) else match
                        full = urljoin(current, m.strip('"\''))
                        norm = normalize(full)
                        if norm in seen_urls:
                            continue
                        seen_urls.add(norm)
                        if not any(k in full.lower() for k in ['api','auth','user','chat','completion','model','json','graphql','qwen','ws']):
                            continue
                        api_type = classify_api(full)
                        status, live = (None, None)
                        if TEST_LIVE:
                            status, live = check_live(full)
                        live_str = f"✅ {status}" if live else (f"❌ {status}" if status else "⚠️  unknown")
                        entry = {"url": full, "type": api_type, "source": current, "status": status, "live": live}
                        apis.append(entry)
                        print(f"\n   {api_type}  {live_str}\n      → {full}")
                        with open(live_txt, "a") as f:
                            f.write(f"{api_type}  [{live_str}]\n   {full}\n   Source: {current}\n\n")
            except Exception:
                pass
            if depth < max_depth:
                try:
                    links = driver.find_elements(By.TAG_NAME, "a")[:150]
                    for link in links:
                        try:
                            href = link.get_attribute("href")
                            if (href and same_domain(href, url) and href not in visited
                                    and not any(href.endswith(x) for x in ['.jpg','.png','.pdf','.zip','.css','.ico','.svg'])):
                                queue.append((href, depth + 1))
                        except:
                            pass
                except:
                    pass
    finally:
        loading_done = True
        time.sleep(0.5)
        driver.quit()

    if EXPORT_JSON:
        with open(json_file, "w") as f:
            json.dump({"target": url, "scan_date": str(datetime.now()), "total": len(apis), "apis": apis}, f, indent=2)
    if EXPORT_CSV:
        with open(csv_file, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["url","type","source","status","live"])
            writer.writeheader()
            writer.writerows(apis)

    print(f"\n\n🎉 SCAN COMPLETE!")
    print(f"   Pages crawled : {len(visited)}")
    print(f"   APIs found    : {len(apis)}")
    print(f"   📁 Folder : ~/api_scans/{session_name}/")
    if EXPORT_JSON: print(f"   📦 JSON   : apis_found.json")
    if EXPORT_CSV:  print(f"   📊 CSV    : apis_found.csv")
    print(f"   📝 TXT    : apis_found.txt")

while True:
    run_scan()
    again = input("\n🔄 Scan another link? (y/n): ").strip().lower()
    if again != 'y':
        print("\n👋 Goodbye! All results saved in ~/api_scans/")
        break
