import os
from datetime import timedelta

class Config:
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///english_learning.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # JWT
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    
    # Telegram
    TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN') or ''
    TELEGRAM_WEBAPP_URL = os.environ.get('TELEGRAM_WEBAPP_URL') or 'https://your-domain.com'
    
    # File storage
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
    AUDIO_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads', 'audio')
    IMAGE_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads', 'images')
    
    # Spaced repetition intervals (in minutes)
    REPETITION_INTERVALS = [
        20,      # 20 minutes
        60,      # 1 hour
        120,     # 2 hours
        240,     # 4 hours
        480,     # 8 hours
        1440,    # 1 day
        5760,    # 4 days
        20160,   # 2 weeks
    ]
    
    @staticmethod
    def init_app(app):
        # Create upload directories
        os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
        os.makedirs(Config.AUDIO_FOLDER, exist_ok=True)
        os.makedirs(Config.IMAGE_FOLDER, exist_ok=True)

