#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import time
import json
import requests
from datetime import datetime, timedelta
import pytz

# ============ 配置区（你可以改）============

# 1. 运行时从环境变量读取，不要写死 token
BOT_TOKEN = os.environ.get("BOT_TOKEN")      # Telegram Bot Token
CHANNEL_ID = os.environ.get("CHANNEL_ID")    # 频道 ID，例如 -100xxxxxxxxxx

# 2. 文件路径
QUOTES_FILE = "quotes.txt"       # 金句库
MARKETING_FILE = "marketing.txt" # 软广库
STATE_FILE = "quote_state.json"  # 状态记录文件

# 3. 发送间隔（秒）
INTERVAL_SECONDS = 60 * 60       # 每 1 小时发一次

# 4. 马来西亚时区 & 作息时间
TZ = pytz.timezone("Asia/Kuala_Lumpur")
ACTIVE_START_HOUR = 8   # 08:00（含）
ACTIVE_END_HOUR = 23    # 23:00（含），23:xx 还会发，00 点后就不发

# 5. 营销插入规则
MARKETING_EVERY_N_QUOTES = 10   # 每发 N 条“普通金句”，插入 1 条软广
ENABLE_MARKETING = True         # 没 marketing.txt 或关掉就不会发

# 6. 统一尾巴（Hashtag）
TAIL_TEXT = "\n\n#加密貨幣 #交易金句 #心態 #TraderNews"

# ==========================================


def log(*args):
    """简单打印日志"""
    print("[BOT]", *args, flush=True)


def load_lines(path):
    """读取文本文件，按行返回非空内容"""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]
    return lines


def load_state():
    """加载状态，如果没有就初始化"""
    if not os.path.exists(STATE_FILE):
        return {
            "quote_index": 0,
            "marketing_index": 0,
            "sent_count_since_marketing": 0
        }
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        log("讀取狀態文件失敗，重置。錯誤：", e)
        return {
            "quote_index": 0,
            "marketing_index": 0,
            "sent_count_since_marketing": 0
        }


def save_state(state):
    """保存状态到文件"""
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)


def get_now_my_time():
    """获取馬來西亞當前時間（帶時區）"""
    return datetime.now(TZ)


def is_active_time(now=None):
    """判斷當前時間是否在發送時段內"""
    if now is None:
        now = get_now_my_time()
    hour = now.hour
    return ACTIVE_START_HOUR <= hour <= ACTIVE_END_HOUR


def seconds_until_next_active(now=None):
    """計算距離下一個可發送時間的秒數"""
    if now is None:
        now = get_now_my_time()
    if is_active_time(now):
        return 0

    # 當前時間在凌晨（0~ACTIVE_START_HOUR-1）：睡到今天的 ACTIVE_START_HOUR
    if now.hour < ACTIVE_START_HOUR:
        next_time = now.replace(hour=ACTIVE_START_HOUR, minute=0, second=0, microsecond=0)
    else:
        # 當前時間超過 ACTIVE_END_HOUR：睡到明天的 ACTIVE_START_HOUR
        next_day = now + timedelta(days=1)
        next_time = next_day.replace(hour=ACTIVE_START_HOUR, minute=0, second=0, microsecond=0)

    delta = (next_time - now).total_seconds()
    return max(int(delta), 0)


def send_to_telegram(text):
    """發送消息到 Telegram"""
    if not BOT_TOKEN or not CHANNEL_ID:
        raise RuntimeError("請先設置 BOT_TOKEN 和 CHANNEL_ID 環境變量")

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "disable_web_page_preview": True,
    }
    resp = requests.post(url, json=payload, timeout=20)
    if not resp.ok:
        log("發送失敗：", resp.status_code, resp.text)
        resp.raise_for_status()
    else:
        short = text.replace("\n", " ")
        if len(short) > 40:
            short = short[:40] + "..."
        log("已發送：", short)


def main():
    # 1. 加載文案
    quotes = load_lines(QUOTES_FILE)
    marketing = load_lines(MARKETING_FILE) if ENABLE_MARKETING else []

    if not quotes:
        raise ValueError(f"{QUOTES_FILE} 為空或不存在，請先準備金句")

    log(f"成功加載 {len(quotes)} 條金句，{len(marketing)} 條軟廣。")

    # 2. 加載狀態
    state = load_state()
    quote_index = state.get("quote_index", 0)
    marketing_index = state.get("marketing_index", 0)
    sent_count_since_marketing = state.get("sent_count_since_marketing", 0)

    while True:
        now = get_now_my_time()

        # 2.1 如果當前不在發送時間段，直接睡到下一個時間
        if not is_active_time(now):
            sleep_sec = seconds_until_next_active(now)
            log(
                f"現在是 {now.strftime('%Y-%m-%d %H:%M:%S')}（非發送時間），"
                f"將睡眠 {sleep_sec} 秒後再繼續。"
            )
            time.sleep(sleep_sec)
            continue

        # 2.2 判斷這一條要發金句還是軟廣
        send_marketing_now = False
        if ENABLE_MARKETING and marketing and MARKETING_EVERY_N_QUOTES > 0:
            if sent_count_since_marketing >= MARKETING_EVERY_N_QUOTES:
                send_marketing_now = True

        if send_marketing_now:
            # 發軟廣
            text = marketing[marketing_index % len(marketing)]
            marketing_index += 1
            sent_count_since_marketing = 0
            prefix = "【溫馨提示】"
        else:
            # 發普通金句
            text = quotes[quote_index % len(quotes)]
            quote_index += 1
            sent_count_since_marketing += 1
            prefix = "【今日一句】"

        # 加上前綴 + 尾巴
        final_text = f"{prefix}\n{text}{TAIL_TEXT}"

        try:
            send_to_telegram(final_text)
        except Exception as e:
            log("發送時出錯：", e)

        # 2.3 更新狀態
        state["quote_index"] = quote_index
        state["marketing_index"] = marketing_index
        state["sent_count_since_marketing"] = sent_count_since_marketing
        save_state(state)

        # 2.4 等待下一輪
        log(f"休息 {INTERVAL_SECONDS} 秒後發下一條。")
        time.sleep(INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
