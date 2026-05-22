from telethon import TelegramClient, events
import re
import requests
import asyncio
import time

# ==========================
# TELEGRAM API
# ==========================
api_id = 39964387
api_hash = '57c2240ba352de414ea2c26dc7f662c0'

# ==========================
# SOURCE CHANNELS
# ==========================
channel1 = 'BIG_Mumbai_0127'
channel2 = 'wingohack000'

# TARGET CHANNEL
target_channel = 'GuluSignal'

# ==========================
# RESULT API
# ==========================
RESULT_API = "https://draw.ar-lottery01.com/WinGo/WinGo_1M/GetHistoryIssuePage.json"

# ==========================
# TELEGRAM CLIENT
# ==========================
client = TelegramClient(
    'newsession',
    api_id,
    api_hash
)

# ==========================
# STORAGE
# ==========================
signals = {}

last_sent = ""

# ==========================
# GET SIGNAL
# ==========================
def get_signal(text):

    text = text.upper()

    if "SMALL" in text:
        return "SMALL"

    if "BIG" in text:
        return "BIG"

    return None

# ==========================
# GET PERIOD
# ==========================
def get_period(text):

    numbers = re.findall(r'\d+', text)

    longest = ""

    for num in numbers:

        if len(num) >= 10:

            if len(num) > len(longest):
                longest = num

    if longest:
        return longest

    return None

# ==========================
# NUMBER TO SIGNAL
# ==========================
def number_to_signal(number):

    number = int(number)

    if number >= 5:
        return "BIG"

    return "SMALL"

# ==========================
# RESULT CHECK
# ==========================
async def check_result(period, signal):

    print(f"\n⏳ WAITING RESULT -> {period}")

    while True:

        try:

            url = RESULT_API + "?ts=" + str(int(time.time() * 1000))

            headers = {
                "User-Agent": "Mozilla/5.0"
            }

            response = requests.get(
                url,
                headers=headers,
                timeout=10
            )

            if not response.text.strip():

                await asyncio.sleep(2)

                continue

            try:

                data = response.json()

            except:

                await asyncio.sleep(2)

                continue

            if "data" not in data:

                await asyncio.sleep(2)

                continue

            if "list" not in data["data"]:

                await asyncio.sleep(2)

                continue

            results = data["data"]["list"]

            for item in results:

                issue = str(item["issueNumber"])

                if issue == str(period):

                    number = int(item["number"])

                    actual_signal = number_to_signal(number)

                    # WIN
                    if actual_signal == signal:

                        await client.send_message(
                            target_channel,
                            "✅ WIN"
                        )

                        print(f"\n✅ WIN -> {period}")

                    # LOSS
                    else:

                        await client.send_message(
                            target_channel,
                            "❌ LOSS"
                        )

                        print(f"\n❌ LOSS -> {period}")

                    return

            await asyncio.sleep(2)

        except Exception as e:

            print("RESULT ERROR:", e)

            await asyncio.sleep(2)

# ==========================
# MATCH CHECK
# ==========================
async def check_match(period):

    global last_sent

    if period not in signals:
        return

    data = signals[period]

    if "c1" not in data:
        return

    if "c2" not in data:
        return

    signal1 = data["c1"]
    signal2 = data["c2"]

    print(
        f"\n🔍 CHECKING -> "
        f"{period} | "
        f"C1={signal1} | "
        f"C2={signal2}"
    )

    # SAME SIGNAL
    if signal1 == signal2:

        final_signal = signal1

    # DIFFERENT SIGNAL => TREND LOGIC
    else:

        try:

            url = RESULT_API + "?ts=" + str(int(time.time() * 1000))

            response = requests.get(url, timeout=10)

            data_api = response.json()

            history = data_api["data"]["list"][:10]

            big = 0
            small = 0

            for item in history:

                num = int(item["number"])

                if num >= 5:
                    big += 1
                else:
                    small += 1

            print(
                f"\n📊 TREND -> "
                f"BIG={big} | SMALL={small}"
            )

            if big > small:
                final_signal = "BIG"
            else:
                final_signal = "SMALL"

        except:

            final_signal = signal1

    unique_key = f"{period}_{final_signal}"

    if unique_key == last_sent:
        return

    final_message = f"""
🔥 CONFIRMED SIGNAL 🔥

🕒 PERIOD : {period}

🎯 SIGNAL : {final_signal}
"""

    # SEND SIGNAL
    await client.send_message(
        target_channel,
        final_message
    )

    print(
        f"\n✅ SENT -> "
        f"{final_signal} | {period}"
    )

    last_sent = unique_key

    # START RESULT CHECK
    asyncio.create_task(
        check_result(period, final_signal)
    )

# ==========================
# MESSAGE HANDLER
# ==========================
@client.on(events.NewMessage)
async def handler(event):

    global signals

    try:

        chat = await event.get_chat()

        if not hasattr(chat, 'username'):
            return

        if not chat.username:
            return

        username = chat.username.lower()

        allowed_channels = [
            channel1.lower(),
            channel2.lower()
        ]

        if username not in allowed_channels:
            return

        text = event.raw_text

        signal = get_signal(text)
        period = get_period(text)

        if signal is None:
            return

        if period is None:
            return

        if period not in signals:
            signals[period] = {}

        # CHANNEL1
        if username == channel1.lower():

            signals[period]["c1"] = signal

            print(
                f"\n📥 CHANNEL1 -> "
                f"{signal} | {period}"
            )

            await check_match(period)

        # CHANNEL2
        elif username == channel2.lower():

            signals[period]["c2"] = signal

            print(
                f"\n📥 CHANNEL2 -> "
                f"{signal} | {period}"
            )

            await check_match(period)

    except Exception as e:

        print("ERROR:", e)

# ==========================
# START BOT
# ==========================
print("🚀 BOT RUNNING...")

client.start()

print("✅ CONNECTED TO TELEGRAM")

client.run_until_disconnected()