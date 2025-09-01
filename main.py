import pandas as pd
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, parse_qs, unquote
from datetime import datetime, timedelta
import csv
# company_names = pd.read_csv('company_list.csv')['company_name'].tolist()
df = pd.read_csv('company_list.csv', header=None, encoding='utf-16')



# G列（インデックス6）だけをリストに変換
company_names = df[6].tolist()

# DuckDuckGoでURL取得
def get_company_url_via_duckduckgo(company_name):
    headers = {'User-Agent': 'Mozilla/5.0'}
    query = f"{company_name}"
    url = f"https://html.duckduckgo.com/html/?q={query}"
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"⚠️ 検索失敗: {company_name}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')
        link_tag = soup.find('a', {'class': 'result__a'})
        if not link_tag:
            return None

        raw_url = link_tag['href']
        # DuckDuckGoのリダイレクトを処理
        if 'duckduckgo.com/l/' in raw_url:
            parsed = urlparse(raw_url)
            params = parse_qs(parsed.query)
            actual_url = unquote(params.get('uddg', [''])[0])
            return actual_url
        else:
            return raw_url
    except Exception as e:
        print(f"❌ エラー: {company_name} - {e}")
        return None

# 直近スナップショットを取得
def get_wayback_history(url):
    api_url = f"https://archive.org/wayback/available?url={url}"
    print("📡 Wayback API URL:", api_url)
    try:
        response = requests.get(api_url, timeout=10)
        data = response.json()
        return data.get('archived_snapshots', {}).get('closest', None)
    except Exception as e:
        print(f"❌ Wayback エラー: {url} - {e}")
        return None

# 過去3か月のアーカイブ回数を取得

def get_wayback_snapshot_count_from_2025(url):
    # HTTPSかどうかをチェック
    parsed_url = urlparse(url)
    if parsed_url.scheme != 'https':
        print(f"⚠️ 注意: このサイトはHTTPSではありません: {url}")

    # 2025年1月1日から3か月後の期間を設定
    start_date = datetime(2025, 1, 1)
    end_date = start_date + timedelta(days=90)  # 2025年4月1日

    # 日付をYYYYMMDD形式に変換
    from_date = start_date.strftime('%Y%m%d')
    to_date = end_date.strftime('%Y%m%d')

    cdx_api = "http://web.archive.org/cdx/search/cdx"
    params = {
        "url": url,
        "from": from_date,
        "to": to_date,
        "output": "json",
        "fl": "timestamp",
        "filter": "statuscode:200"
    }

    try:
        response = requests.get(cdx_api, params=params, timeout=10)
        data = response.json()
        timestamps = data[1:] if len(data) > 1 else []
        return len(timestamps)
    except Exception as e:
        print(f"❌ CDX API エラー: {url} - {e}")
        return 0


# メイン処理
output_file = '集計後.csv'

# ヘッダーを書き込む（初回のみ）
with open(output_file, mode='w', newline='', encoding='utf-8') as f:
    writer = csv.writer(f)
    writer.writerow(['会社名', 'URL', '最新アーカイブ日時', '最新アーカイブURL', '2025年アーカイブ回数', 'httpsかどうか'])

# データを書き込むループ
for name in company_names:  # 必要なら [:10] などで制限
    print(f"🔍 会社名: {name}")
    url = get_company_url_via_duckduckgo(name)
    print(f"  🌐 URL: {url}")

    latest_timestamp = ''
    latest_archive_url = ''
    count_2025 = ''
    is_https = '×'  # 初期値を×に設定（httpsでない場合）

    # URLがhttpsで始まる場合はそのまま、そうでない場合は×を設定
    if url and url.startswith('https'):
        is_https = '✔️'  # httpsの場合は✔️に設定
    elif not url:
        url = 'URLなし'  # URLがない場合

    if url != 'URLなし':
        archive = get_wayback_history(url)
        if archive:
            latest_timestamp = archive.get('timestamp', '')
            latest_archive_url = archive.get('url', '')
            print(f"  🕒 最新アーカイブ: {latest_timestamp} - {latest_archive_url}")
        else:
            print("  🕒 アーカイブ情報なし")

        count_2025 = get_wayback_snapshot_count_from_2025(url)
        print(f"  📈 2025アーカイブ回数: {count_2025}")

    # 1件分の結果をCSVに追記
    with open(output_file, mode='a', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([name, url, latest_timestamp, latest_archive_url, count_2025, is_https])

    print('---')