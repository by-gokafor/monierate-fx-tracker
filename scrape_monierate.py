
#%% cell 1: Imports
import csv
import re
from datetime import datetime
from pathlib import Path
import requests 
from bs4 import BeautifulSoup

#%% cell 2: Fetch page
url = 'https://monierate.com/'

# Save CSV and log file inside the exact same folder as this script

base_dir = Path(__file__).resolve().parent
csv_file = base_dir / 'monierate_rates.csv'
log_file = base_dir / 'scraper.log'

def clean_rate(raw_text: str):
    """Extracts numeric Naira rate from strings like 'NGN1,492 per $1', or returns None for '-'. """
    if not raw_text or raw_text.strip() == '-':
        return None
    match = re.search(r'[\d,]+(?:\.\d+)?', raw_text)
    if match:
        return float(match.group().replace(',', ''))
    return None

def scrape_monierate():
    headers = {
        'User-Agent': (
            'Mozilla/5.0 (Windows NT 10.0; Win64:) '
            'AppleWebKit/537.36 (KHTML, like Gecko) '
            'Chrome/124.0.0.0 Safari/537.36'
        )
    }

    response = requests.get(url, headers=headers, timeout=20)
    response.raise_for_status()
    response.encoding = 'utf-8' 

    soup = BeautifulSoup(response.text, 'html.parser')
    table = soup.find('table')
    if not table: 
        raise ValueError('Could not find the rates table on Monirerate.')

    scraped_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    rows_to_save = []

    for tr in table.find_all('tr')[1:]: 
        cells = [td.get_text(' ', strip=True) for td in tr.find_all('td')]
        if len(cells) < 5:
            continue

        rank = cells[0]

        raw_provider = cells[1].strip()
        words = raw_provider.split()
        half = len(words) // 2 
        if len(words) >= 2 and words[:half] == words[half:]:
            provider = ' '.join(words[:half])
        else:
            provider = raw_provider

        buy_raw = cells[2]
        sell_raw = cells[3]
        last_updated = cells[4]

        rows_to_save.append({
            'scraped_at': scraped_at,
            'rank': rank,
            'provider': provider,
            'buy_rate': clean_rate(buy_raw),
            'sell_rate': clean_rate(sell_raw),
            'buy_raw': buy_raw,
            'sell_raw': sell_raw,
            'last_updated_raw': last_updated
        })
    
    file_exists = csv_file.exists()
    fieldnames = [
        'scraped_at',
        'rank',
        'provider',
        'buy_rate',
        'sell_rate',
        'buy_raw',
        'sell_raw',
        'last_updated_raw',
    ]

    with open(csv_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerows(rows_to_save)

    return len(rows_to_save), scraped_at

if __name__ == '__main__':
    try:
        count, timestamp = scrape_monierate()
        msg = f'[{timestamp}] SUCCESS: Saved {count} provider rows.\n'
    except Exception as e:
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        msg = f'[{timestamp}] ERROR: {e}\n'
        
    print(msg.strip())
    with open(log_file, mode='a', encoding='utf-8') as log:
        log.write(msg)