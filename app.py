from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from models import db, User, Card, ReviewHistory
from config import Config
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.config.from_object(Config)
Config.init_app(app)

CORS(app)
db.init_app(app)
jwt = JWTManager(app)

# Initialize database
with app.app_context():
    db.create_all()

@app.route('/api/auth', methods=['POST'])
def auth():
    """Authenticate user via Telegram WebApp initData"""
    data = request.get_json()
    
    # In production, verify Telegram initData signature
    # For now, we'll trust the telegram_id from the request
    telegram_id = data.get('telegram_id')
    username = data.get('username')
    first_name = data.get('first_name')
    
    if not telegram_id:
        return jsonify({'error': 'telegram_id required'}), 400
    
    # Get or create user
    user = User.query.filter_by(telegram_id=telegram_id).first()
    if not user:
        user = User(
            telegram_id=telegram_id,
            username=username,
            first_name=first_name
        )
        db.session.add(user)
        db.session.commit()
    else:
        # Update user info
        if username:
            user.username = username
        if first_name:
            user.first_name = first_name
        db.session.commit()
    
    # Create JWT token
    access_token = create_access_token(identity=str(telegram_id))
    
    return jsonify({
        'access_token': access_token,
        'user_id': user.id,
        'telegram_id': user.telegram_id
    })

@app.route('/api/cards/ready', methods=['GET'])
@jwt_required()
def get_ready_cards():
    """Get cards ready for review"""
    telegram_id = int(get_jwt_identity())
    user = User.query.filter_by(telegram_id=telegram_id).first()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    # Get cards ready for review
    ready_cards = Card.query.filter(
        Card.user_id == user.id,
        Card.next_review <= datetime.utcnow()
    ).order_by(Card.next_review.asc()).all()
    
    cards_data = []
    for card in ready_cards:
        cards_data.append({
            'id': card.id,
            'russian_word': card.russian_word,
            'english_word': card.english_word,
            'image_path': f"/api/files/images/{os.path.basename(card.image_path)}" if card.image_path else None,
            'audio_path': f"/api/files/audio/{os.path.basename(card.audio_path)}" if card.audio_path else None,
            'current_stage': card.current_stage,
            'total_reviews': card.total_reviews,
            'correct_reviews': card.correct_reviews
        })
    
    return jsonify({'cards': cards_data})

@app.route('/api/cards/<int:card_id>/review', methods=['POST'])
@jwt_required()
def review_card(card_id):
    """Submit card review (correct/incorrect)"""
    telegram_id = int(get_jwt_identity())
    user = User.query.filter_by(telegram_id=telegram_id).first()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    card = Card.query.filter_by(id=card_id, user_id=user.id).first()
    if not card:
        return jsonify({'error': 'Card not found'}), 404
    
    data = request.get_json()
    is_correct = data.get('is_correct', False)
    
    # Record review history
    stage_before = card.current_stage
    card.update_next_review(is_correct)
    stage_after = card.current_stage
    
    review_history = ReviewHistory(
        card_id=card.id,
        is_correct=is_correct,
        stage_before=stage_before,
        stage_after=stage_after
    )
    db.session.add(review_history)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'card': {
            'id': card.id,
            'current_stage': card.current_stage,
            'next_review': card.next_review.isoformat(),
            'total_reviews': card.total_reviews,
            'correct_reviews': card.correct_reviews
        }
    })

@app.route('/api/cards', methods=['GET'])
@jwt_required()
def get_all_cards():
    """Get all user cards"""
    telegram_id = int(get_jwt_identity())
    user = User.query.filter_by(telegram_id=telegram_id).first()
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    cards = Card.query.filter_by(user_id=user.id).order_by(Card.created_at.desc()).all()
    
    cards_data = []
    for card in cards:
        cards_data.append({
            'id': card.id,
            'russian_word': card.russian_word,
            'english_word': card.english_word,
            'current_stage': card.current_stage,
            'next_review': card.next_review.isoformat(),
            'is_ready': card.is_ready_for_review(),
            'total_reviews': card.total_reviews,
            'correct_reviews': card.correct_reviews
        })
    
    return jsonify({'cards': cards_data})

@app.route('/api/files/images/<filename>')
def serve_image(filename):
    """Serve image files"""
    return send_from_directory(Config.IMAGE_FOLDER, filename)

@app.route('/api/files/audio/<filename>')
def serve_audio(filename):
    """Serve audio files"""
    return send_from_directory(Config.AUDIO_FOLDER, filename)

@app.route('/')
def index():
    """Serve main web app page"""
    return send_file('static/index.html')

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

