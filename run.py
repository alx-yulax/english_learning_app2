import asyncio
import threading
from bot import bot, dp
from app import app
from scheduler import start_scheduler
import logging

logging.basicConfig(level=logging.INFO)

async def run_bot():
    """Run Telegram bot"""
    # Start scheduler in the async context
    from scheduler import start_scheduler
    start_scheduler()
    print("Starting Telegram bot...")
    await dp.start_polling(bot)

def run_flask():
    """Run Flask app in a separate thread"""
    print("Starting Flask server...")
    app.run(debug=False, host='0.0.0.0', port=5000, use_reloader=False)

if __name__ == '__main__':
    # Start Flask in a separate thread
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    
    # Run bot in main thread
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        print("Shutting down...")
        from scheduler import stop_scheduler
        stop_scheduler()

