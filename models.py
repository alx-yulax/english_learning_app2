from datetime import datetime, timedelta
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, unique=True, nullable=False, index=True)
    username = db.Column(db.String(100))
    first_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    cards = db.relationship('Card', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<User {self.telegram_id}>'

class Card(db.Model):
    __tablename__ = 'cards'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    russian_word = db.Column(db.String(200), nullable=False)
    english_word = db.Column(db.String(200), nullable=False)
    image_path = db.Column(db.String(500))
    audio_path = db.Column(db.String(500))
    current_stage = db.Column(db.Integer, default=0)  # 0-7 (8 stages)
    next_review = db.Column(db.DateTime, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    total_reviews = db.Column(db.Integer, default=0)
    correct_reviews = db.Column(db.Integer, default=0)
    
    reviews = db.relationship('ReviewHistory', backref='card', lazy=True, cascade='all, delete-orphan')
    
    def update_next_review(self, is_correct: bool):
        """Update card stage and next review time based on answer"""
        if is_correct:
            if self.current_stage < len(Config.REPETITION_INTERVALS) - 1:
                self.current_stage += 1
        else:
            # Reset to first stage on wrong answer
            self.current_stage = 0
        
        # Calculate next review time
        interval_minutes = Config.REPETITION_INTERVALS[self.current_stage]
        self.next_review = datetime.utcnow() + timedelta(minutes=interval_minutes)
        
        self.total_reviews += 1
        if is_correct:
            self.correct_reviews += 1
    
    def is_ready_for_review(self):
        """Check if card is ready for review"""
        return datetime.utcnow() >= self.next_review
    
    def __repr__(self):
        return f'<Card {self.id}: {self.russian_word} - {self.english_word}>'

class ReviewHistory(db.Model):
    __tablename__ = 'review_history'
    
    id = db.Column(db.Integer, primary_key=True)
    card_id = db.Column(db.Integer, db.ForeignKey('cards.id'), nullable=False, index=True)
    is_correct = db.Column(db.Boolean, nullable=False)
    stage_before = db.Column(db.Integer)
    stage_after = db.Column(db.Integer)
    reviewed_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f'<ReviewHistory {self.id}: Card {self.card_id}, Correct: {self.is_correct}>'

