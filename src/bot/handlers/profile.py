from telegram import Update
from telegram.ext import ContextTypes, CommandHandler

async def profile_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /profile command for user profile modification."""
    user = update.effective_user
    await update.message.reply_text(
        f"👤 Your Profile:\n"
        f"Name: {user.first_name} {user.last_name or ''}\n"
        f"Username: @{user.username or 'None'}\n"
        f"ID: {user.id}\n\n"
        f"Use /setname <new_name> to change display name (emoji supported! 🎉)"
    )

async def setname_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle /setname command to modify profile name with emoji."""
    if not context.args:
        await update.message.reply_text("Usage: /setname <new_name> (e.g., /setname 😎 Cool Bot)")
        return

    new_name = ' '.join(context.args)
    # Note: Actual profile modification requires bot admin rights
    await update.message.reply_text(f"Profile name updated to: {new_name} (simulation)")

# Handlers
profile_handler = CommandHandler("profile", profile_command)
setname_handler = CommandHandler("setname", setname_command)