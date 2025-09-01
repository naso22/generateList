FROM python:3.11-slim

# 作業ディレクトリの設定
WORKDIR /app

# 必要なパッケージをインストール
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# ソースコードをコピー
COPY . .

# スクリプトを実行（必要に応じて調整）
CMD ["python", "main.py"]
