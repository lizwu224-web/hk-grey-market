# .github/workflows/scrape.yml
name: 暗盤數據自動抓取

on:
  schedule:
    - cron: '5,20,35,50 8-10 * * 1-5'   # 香港 16:05–18:50
  workflow_dispatch:

jobs:
  scrape:
    runs-on: ubuntu-latest
    permissions:
      contents: write
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: 安裝 Playwright
        run: |
          pip install playwright
          playwright install chromium --with-deps
      - name: 執行爬蟲
        run: python scrape_aastocks.py
      - name: 提交 data.json
        run: |
          git config --global user.name "github-actions[bot]"
          git config --global user.email "github-actions[bot]@users.noreply.github.com"
          git add data.json
          git diff --staged --quiet || git commit -m "自動更新暗盤數據 $(date -u +'%Y-%m-%d %H:%M UTC')"
          git push
