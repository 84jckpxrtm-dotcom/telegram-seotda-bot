from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
from bot.handlers.game import GameHandler
import logging
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.DEBUG)

def start(update: Update, context: CallbackContext) -> None:
    update.message.reply_text("Welcome to the Telegram Bot!")

def help_command(update: Update, context: CallbackContext) -> None:
    help_text = """
관리 봇 명령어:
/start - 봇 시작
/help - 도움말
/ban - 답장한 메시지의 사용자 밴 (관리자 전용)
/mute [시간(분)] - 답장한 메시지의 사용자 뮤트 (관리자 전용, 기본 60분)
/unmute - 답장한 메시지의 사용자 언뮤트 (관리자 전용)
/warn [이유] - 답장한 메시지의 사용자 경고 (관리자 전용, 3번 누적 시 자동 밴)
/userstats - 답장한 메시지의 사용자 통계 보기
/poll 질문 옵션1 옵션2 ... - 그룹 투표 생성
/tempban [시간(분)] - 답장한 메시지의 사용자 임시 밴 (관리자 전용)
/abong - 재미있는 아봉 응답
/reply [메시지] - 답장할 메시지에 답장하여 메시지 전송

재미있는 명령어:
/cute - 귀여운 응답
/angry - 화난 척 응답  
/love - 사랑 고백 응답
/dance - 춤 응답
/food - 음식 추천

자동 기능:
- 욕설 제한 없음 (자유로운 채팅)
    """
    update.message.reply_text(help_text)

def main() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN not found in .env file")

    updater = Updater(token)

    # Initialize handlers
    game_handler = GameHandler()

    # Register command handlers
    updater.dispatcher.add_handler(CommandHandler("start", start))
    updater.dispatcher.add_handler(CommandHandler("help", help_command))
    updater.dispatcher.add_handler(CommandHandler("ban", game_handler.ban_user))
    updater.dispatcher.add_handler(CommandHandler("mute", game_handler.mute_user))
    updater.dispatcher.add_handler(CommandHandler("unmute", game_handler.unmute_user))
    updater.dispatcher.add_handler(CommandHandler("warn", game_handler.warn_user))
    updater.dispatcher.add_handler(CommandHandler("userstats", game_handler.user_stats))
    updater.dispatcher.add_handler(CommandHandler("poll", game_handler.create_poll))
    updater.dispatcher.add_handler(CommandHandler("tempban", game_handler.temp_ban_user))
    updater.dispatcher.add_handler(CommandHandler("abong", game_handler.abong_command))
    updater.dispatcher.add_handler(CommandHandler("reply", game_handler.reply_command))
    updater.dispatcher.add_handler(CommandHandler("cute", game_handler.cute_command))
    updater.dispatcher.add_handler(CommandHandler("angry", game_handler.angry_command))
    updater.dispatcher.add_handler(CommandHandler("love", game_handler.love_command))
    updater.dispatcher.add_handler(CommandHandler("dance", game_handler.dance_command))
    updater.dispatcher.add_handler(CommandHandler("food", game_handler.food_command))
    
    # Auto mute for bad words - 비활성화됨 (욕설 자유 사용)
    # updater.dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, game_handler.auto_mute))
    
    # Welcome/Goodbye messages
    updater.dispatcher.add_handler(MessageHandler(Filters.status_update.new_chat_members, game_handler.welcome_message))
    updater.dispatcher.add_handler(MessageHandler(Filters.status_update.left_chat_member, game_handler.goodbye_message))

    # Start the bot
    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()