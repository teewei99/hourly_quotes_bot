\# Hourly Quotes Bot（馬來西亞版）



\## 功能簡介



\- 每小時自動發一條金句到 Telegram 頻道

\- 使用馬來西亞時區（Asia/Kuala\_Lumpur）

\- 只在 08:00–23:00 之間發送，晚上自動休眠

\- 每隔 N 條金句自動插播一條軟廣（來自 `marketing.txt`）

\- 每條後面自動加上 Hashtag 尾巴

\- 使用 `quote\_state.json` 記錄進度，重啟不會重頭來



---



\## 文件說明



\- `hourly\_quotes\_bot.py`：主程序（不要改檔名，Railway 用這個跑）

\- `quotes.txt`：金句庫，一行一條，建議上千條

\- `marketing.txt`：軟廣庫，一行一條，可選

\- `quote\_state.json`：程序自動生成的狀態文件

\- `requirements.txt`：Python 依賴（requests + pytz）



---



\## 本地測試



1\. 建議創建虛擬環境：



&nbsp;  ```bash

&nbsp;  python -m venv venv

&nbsp;  source venv/bin/activate  # Windows: venv\\Scripts\\activate



