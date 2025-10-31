from telegram import Update
from telegram.ext import ContextTypes

class CommandHandler:
    async def handle_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /start command."""
        await context.bot.send_message(chat_id=update.effective_chat.id, text="Welcome! Use /help to see available commands.")

    async def handle_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle the /help command."""
        help_text = "Available commands:\n/start - Start the bot\n/help - Show this help message"
        await context.bot.send_message(chat_id=update.effective_chat.id, text=help_text)