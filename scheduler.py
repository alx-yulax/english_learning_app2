import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from bot import check_and_send_reminders

scheduler = AsyncIOScheduler()

def start_scheduler():
    """Start the background scheduler for checking reminders"""
    # Check every 30 minutes for cards ready to review
    scheduler.add_job(
        check_and_send_reminders,
        trigger=IntervalTrigger(minutes=30),
        id='check_reminders',
        name='Check for cards ready to review',
        replace_existing=True
    )
    scheduler.start()
    print("Scheduler started - checking for reminders every 30 minutes")

def stop_scheduler():
    """Stop the scheduler"""
    scheduler.shutdown()

