name: 暗盤數據自動抓取
on:
  schedule:
    - cron: '5,20,35,50 8-10 * * 1-5'
  workflow_dispatch:

jobs:
  scrape:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - name: 檢出倉庫
        uses: actions/checkout@v4
      
      - name: 設置 Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      
      - name: 安裝依賴與瀏覽器
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          # 關鍵：這行指令會下載 Playwright 專用的 Chromium 瀏覽器
          playwright install chromium --with-deps
          
      - name: 執行爬蟲
        run: python scrape_aastocks.py
        
      - name: 提交並推送 data.json 與除錯檔
        run: |
          git config --global user.name "github-actions[bot]"
          git config --global user.email "github-actions[bot]@users.noreply.github.com"
          git add data.json debug_raw.html
          git diff --staged --quiet || git commit -m "自動更新暗盤數據 $(date -u +'%Y-%m-%d %H:%M UTC')"
          git push
