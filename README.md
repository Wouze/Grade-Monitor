# Grade Monitor

A Telegram bot that monitors your grades and notifies you when grades are posted or changed.

## Setup

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd test
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Get a Telegram bot token:**
   - Message [@BotFather](https://t.me/BotFather) on Telegram
   - Send `/newbot` and follow the prompts
   - Copy the token it gives you

4. **Configure `config.py`:**
   ```python
   USERNAME = 'your_id'
   PASSWORD = 'your_password'
   BOT_TOKEN = 'your_telegram_bot_token'  # Get from @BotFather
   ```

5. **Run the bot:**
   ```bash
   python bot.py
   ```

6. **Send `/start`** to your bot on Telegram — this registers your chat for notifications.

## Commands

| Command | Description |
|---------|-------------|
| `/start` | Register for notifications |
| `/grades` | View current grades |
| `/fetch` | Fetch fresh grades with details |
| `/check` | Manually check for changes |

## How It Works

- Automatically checks for grade changes every 1-2 hours
- Sends a notification when a new grade is posted
- Saves grades locally in `grades.json`
