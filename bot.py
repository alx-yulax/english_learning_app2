import os
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from datetime import datetime, timedelta
from config import Config
from models import db, User, Card, ReviewHistory
from audio_service import generate_audio
from app import app

bot = Bot(token=Config.TELEGRAM_BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

class AddWordStates(StatesGroup):
    waiting_for_russian = State()
    waiting_for_english = State()
    waiting_for_image = State()

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    """Start command handler"""
    telegram_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    
    # Register or update user
    with app.app_context():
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
            if username:
                user.username = username
            if first_name:
                user.first_name = first_name
            db.session.commit()
    
    # Create WebApp button
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📚 Открыть карточки",
            web_app=WebAppInfo(url=Config.TELEGRAM_WEBAPP_URL)
        )]
    ])
    
    await message.answer(
        f"Привет, {first_name}! 👋\n\n"
        "Я помогу тебе изучать английский с помощью интервального повторения.\n\n"
        "Команды:\n"
        "/addword - Добавить новое слово\n"
        "/review - Открыть карточки для повторения\n"
        "/stats - Статистика",
        reply_markup=keyboard
    )

@dp.message(Command("addword"))
async def cmd_addword(message: types.Message, state: FSMContext):
    """Start adding a new word"""
    await message.answer("Введите русское слово:")
    await state.set_state(AddWordStates.waiting_for_russian)

@dp.message(AddWordStates.waiting_for_russian)
async def process_russian_word(message: types.Message, state: FSMContext):
    """Process Russian word and ask for English"""
    russian_word = message.text.strip()
    if not russian_word:
        await message.answer("Пожалуйста, введите корректное русское слово:")
        return
    
    await state.update_data(russian_word=russian_word)
    await message.answer("Введите английское слово:")
    await state.set_state(AddWordStates.waiting_for_english)

@dp.message(AddWordStates.waiting_for_english)
async def process_english_word(message: types.Message, state: FSMContext):
    """Process English word and ask for image"""
    english_word = message.text.strip()
    if not english_word:
        await message.answer("Пожалуйста, введите корректное английское слово:")
        return
    
    await state.update_data(english_word=english_word)
    await message.answer(
        "Отправьте изображение для карточки (или отправьте /skip чтобы пропустить):"
    )
    await state.set_state(AddWordStates.waiting_for_image)

@dp.message(AddWordStates.waiting_for_image, F.photo)
async def process_image(message: types.Message, state: FSMContext):
    """Process image and create card"""
    data = await state.get_data()
    russian_word = data['russian_word']
    english_word = data['english_word']
    
    try:
        # Download image
        photo = message.photo[-1]  # Get highest resolution
        file = await bot.get_file(photo.file_id)
        
        # Save image
        filename = f"card_{message.from_user.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        filepath = os.path.join(Config.IMAGE_FOLDER, filename)
        await bot.download_file(file.file_path, filepath)
        
        # Create card
        await create_card(message.from_user.id, russian_word, english_word, filepath)
        await state.clear()
        
        await message.answer(
            f"✅ Карточка создана!\n"
            f"🇷🇺 {russian_word}\n"
            f"🇬🇧 {english_word}"
        )
    except Exception as e:
        print(f"Error processing image: {e}")
        await message.answer(
            "❌ Ошибка при обработке изображения. Попробуйте снова или используйте /skip для пропуска."
        )

@dp.message(AddWordStates.waiting_for_image, Command("skip"))
async def skip_image(message: types.Message, state: FSMContext):
    """Skip image and create card without image"""
    data = await state.get_data()
    russian_word = data['russian_word']
    english_word = data['english_word']
    
    # Create card without image
    await create_card(message.from_user.id, russian_word, english_word, None)
    await state.clear()
    
    await message.answer(
        f"✅ Карточка создана (без изображения)!\n"
        f"🇷🇺 {russian_word}\n"
        f"🇬🇧 {english_word}"
    )

@dp.message(Command("review"))
async def cmd_review(message: types.Message):
    """Open review WebApp"""
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📚 Открыть карточки",
            web_app=WebAppInfo(url=Config.TELEGRAM_WEBAPP_URL)
        )]
    ])
    await message.answer("Нажмите кнопку ниже чтобы открыть карточки:", reply_markup=keyboard)

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    """Show user statistics"""
    telegram_id = message.from_user.id
    
    with app.app_context():
        user = User.query.filter_by(telegram_id=telegram_id).first()
        if not user:
            await message.answer("Пользователь не найден. Используйте /start")
            return
        
        cards = Card.query.filter_by(user_id=user.id).all()
        ready_cards = [c for c in cards if c.is_ready_for_review()]
        total_reviews = sum(c.total_reviews for c in cards)
        correct_reviews = sum(c.correct_reviews for c in cards)
        
        accuracy = (correct_reviews / total_reviews * 100) if total_reviews > 0 else 0
        
        stats_text = (
            f"📊 Статистика:\n\n"
            f"Всего карточек: {len(cards)}\n"
            f"Готово к повторению: {len(ready_cards)}\n"
            f"Всего повторений: {total_reviews}\n"
            f"Правильных ответов: {correct_reviews}\n"
            f"Точность: {accuracy:.1f}%"
        )
        
        await message.answer(stats_text)

async def create_card(telegram_id: int, russian_word: str, english_word: str, image_path: str = None):
    """Create a new card with audio generation"""
    with app.app_context():
        user = User.query.filter_by(telegram_id=telegram_id).first()
        if not user:
            return
        
        # Generate audio for English word
        card = Card(
            user_id=user.id,
            russian_word=russian_word,
            english_word=english_word,
            image_path=image_path,
            current_stage=0,
            next_review=datetime.utcnow() + timedelta(minutes=Config.REPETITION_INTERVALS[0])
        )
        db.session.add(card)
        db.session.flush()  # Get card ID
        
        try:
            # Generate audio
            audio_path = generate_audio(english_word, card.id)
            card.audio_path = audio_path
        except Exception as e:
            print(f"Error generating audio: {e}")
            # Continue without audio
        
        db.session.commit()

async def check_and_send_reminders():
    """Check for cards ready to review and send reminders"""
    with app.app_context():
        # Get all cards ready for review
        ready_cards = Card.query.filter(
            Card.next_review <= datetime.utcnow()
        ).all()
        
        # Group by user
        user_cards = {}
        for card in ready_cards:
            if card.user_id not in user_cards:
                user_cards[card.user_id] = []
            user_cards[card.user_id].append(card)
        
        # Send reminders to users
        for user_id, cards in user_cards.items():
            user = User.query.get(user_id)
            if user:
                try:
                    keyboard = InlineKeyboardMarkup(inline_keyboard=[
                        [InlineKeyboardButton(
                            text="📚 Повторить карточки",
                            web_app=WebAppInfo(url=Config.TELEGRAM_WEBAPP_URL)
                        )]
                    ])
                    
                    await bot.send_message(
                        user.telegram_id,
                        f"⏰ У вас {len(cards)} карточек готовых к повторению!",
                        reply_markup=keyboard
                    )
                except Exception as e:
                    print(f"Error sending reminder to user {user_id}: {e}")

async def main():
    """Main function to start the bot"""
    print("Starting Telegram bot...")
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())

