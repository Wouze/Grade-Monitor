import json
import time
import random
import threading
import requests
from bs4 import BeautifulSoup
import telebot
import config

# --- Bot Setup ---
bot = telebot.TeleBot(config.BOT_TOKEN)
GRADES_FILE = "grades.json"
CHAT_ID_FILE = "chat_id.txt"


def get_chat_id():
    """Load saved chat ID from file."""
    try:
        with open(CHAT_ID_FILE, 'r') as f:
            return f.read().strip()
    except FileNotFoundError:
        return None


def save_chat_id(chat_id):
    """Save chat ID to file."""
    with open(CHAT_ID_FILE, 'w') as f:
        f.write(str(chat_id))

# --- URLs ---
LOGIN_URL = "https://edugate.ksu.edu.sa/ksu/ui/home.faces"
GRADES_URL = "https://edugate.ksu.edu.sa/ksu/ui/student/courses_results/index/forwardCoursesResults.faces"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
}


def fetch_grades():
    """Login to Edugate and fetch current grades."""
    session = requests.Session()
    session.headers.update(HEADERS)
    
    try:
        # Step 1: Get login page and ViewState
        login_page = session.get(LOGIN_URL)
        soup = BeautifulSoup(login_page.text, 'html.parser')
        viewstate = soup.find("input", {"name": "javax.faces.ViewState"})
        if not viewstate:
            return None
        
        # Step 2: Login
        login_data = {
            "loginForm": "loginForm",
            "biConnectionConfig": "true",
            "token": "",
            "username": config.USERNAME,
            "password": config.PASSWORD,
            "newsCode": "",
            "javax.faces.ViewState": viewstate["value"],
            "loginUsersLink": "loginUsersLink"
        }
        session.post(LOGIN_URL, data=login_data)
        
        # Step 3: Get grades page
        grades_page = session.get(GRADES_URL)
        soup = BeautifulSoup(grades_page.text, 'html.parser')
        viewstate = soup.find("input", {"name": "javax.faces.ViewState"})
        if not viewstate:
            return None
        
        # Step 4: Click to reveal table
        grades_data = {
            "myForm": "myForm",
            "javax.faces.ViewState": viewstate["value"],
            "myForm:serLinkCrsRes": "myForm:serLinkCrsRes"
        }
        final_page = session.post(GRADES_URL, data=grades_data)
        
        # Step 5: Parse grades
        return parse_grades(final_page.text)
        
    except Exception as e:
        print(f"Error fetching grades: {e}")
        return None


def parse_grades(html):
    """Parse the grades table and return dict of {code: grade}."""
    soup = BeautifulSoup(html, 'html.parser')
    table = soup.find("table", {"id": "myForm:courseTable"})
    
    if not table:
        return None
    
    grades = {}
    for row in table.find_all("tr"):
        cols = row.find_all("td")
        if len(cols) >= 3:
            code = cols[0].text.strip()
            name = cols[1].text.strip()
            grade = cols[2].text.strip() or "--"
            grades[code] = {"name": name, "grade": grade}
    
    return grades


def load_saved_grades():
    """Load previously saved grades from JSON."""
    try:
        with open(GRADES_FILE, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_grades(grades):
    """Save grades to JSON file."""
    with open(GRADES_FILE, 'w') as f:
        json.dump(grades, f, ensure_ascii=False, indent=2)


def format_grades(grades):
    """Format grades dict into readable message."""
    if not grades:
        return "❌ Could not fetch grades."
    
    lines = ["📊 *Current Grades:*\n"]
    for code, info in grades.items():
        grade_emoji = "✅" if info["grade"] != "--" else "⏳"
        lines.append(f"{grade_emoji} `{code}` → *{info['grade']}*\n   _{info['name']}_")
    
    return "\n".join(lines)


def check_for_changes():
    """Check for grade changes and notify if any."""
    chat_id = get_chat_id()
    if not chat_id:
        print("⚠️ No chat ID registered. Someone needs to /start the bot first.")
        return
    
    print("🔍 Checking for grade changes...")
    
    current = fetch_grades()
    if not current:
        return
    
    saved = load_saved_grades()
    changes = []
    
    for code, info in current.items():
        old = saved.get(code, {})
        old_grade = old.get("grade", "--")
        new_grade = info["grade"]
        
        # New grade posted or grade changed
        if old_grade == "--" and new_grade != "--":
            changes.append(f"🆕 *{code}*: New grade posted → *{new_grade}*\n   _{info['name']}_")
        elif old_grade != new_grade and new_grade != "--":
            changes.append(f"📝 *{code}*: Grade changed {old_grade} → *{new_grade}*\n   _{info['name']}_")
    
    if changes:
        message = "🚨 *Grade Update!*\n\n" + "\n\n".join(changes)
        bot.send_message(chat_id, message, parse_mode="Markdown")
        print("✅ Notification sent!")
    else:
        print("✅ No changes detected.")
    
    save_grades(current)


def scheduler():
    """Run grade check every 1-2 hours randomly."""
    while True:
        try:
            check_for_changes()
        except Exception as e:
            error_msg = f"⚠️ *Error during grade check:*\n`{e}`"
            chat_id = get_chat_id()
            if chat_id:
                try:
                    bot.send_message(chat_id, error_msg, parse_mode="Markdown")
                except:
                    print(f"Failed to send error notification: {e}")
        # Random delay between 1-2 hours
        delay = random.randint(60*60, 2*60*60)
        print(f"⏰ Next check in {delay//60} minutes...")
        time.sleep(delay)


# --- Bot Commands ---
@bot.message_handler(commands=['start'])
def cmd_start(message):
    existing = get_chat_id()
    if not existing:
        save_chat_id(message.chat.id)
        bot.reply_to(message, "✅ Registered! You'll receive grade notifications here.\n\nUse /grades to check your current grades.")
    else:
        bot.reply_to(message, "👋 Hello! Use /grades to check your current grades.")


@bot.message_handler(commands=['grades'])
def cmd_grades(message):
    bot.reply_to(message, "⏳ Fetching grades...")
    grades = fetch_grades()
    save_grades(grades)
    bot.send_message(message.chat.id, format_grades(grades), parse_mode="Markdown")


@bot.message_handler(commands=['check'])
def cmd_check(message):
    bot.reply_to(message, "🔍 Checking for changes...")
    check_for_changes()
    bot.reply_to(message, "✅ Done!")


@bot.message_handler(commands=['fetch'])
def cmd_fetch(message):
    bot.reply_to(message, "📥 Fetching fresh grades from Edugate...")
    grades = fetch_grades()
    
    if not grades:
        bot.send_message(message.chat.id, "❌ Failed to fetch grades. Check credentials.")
        return
    
    save_grades(grades)
    
    # Format nicely
    lines = ["📊 *Your Grades*\n"]
    graded = []
    pending = []
    
    for code, info in grades.items():
        if info["grade"] != "--":
            graded.append(f"✅ `{code}` → *{info['grade']}*\n   _{info['name']}_")
        else:
            pending.append(f"⏳ `{code}` → _pending_\n   _{info['name']}_")
    
    if graded:
        lines.append("*Graded:*")
        lines.extend(graded)
    
    if pending:
        lines.append("\n*Awaiting Grades:*")
        lines.extend(pending)
    
    lines.append(f"\n📈 *{len(graded)}/{len(grades)}* courses graded")
    
    bot.send_message(message.chat.id, "\n".join(lines), parse_mode="Markdown")


# --- Main ---
if __name__ == "__main__":
    print("🤖 Bot starting...")
    chat_id = get_chat_id()
    if chat_id:
        print(f"📬 Notifications will be sent to Chat ID: {chat_id}")
    else:
        print("📬 No chat ID registered yet. Send /start to the bot to register.")
    
    # Start scheduler in background thread
    thread = threading.Thread(target=scheduler, daemon=True)
    thread.start()
    
    # Start bot polling
    print("✅ Bot is running! Press Ctrl+C to stop.")
    bot.infinity_polling()