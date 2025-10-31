from datetime import datetime

def log_message(message: str) -> None:
    """Logs a message with a timestamp."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")

def format_response(text: str, chat_id: int) -> dict:
    """Formats a response for sending to a chat."""
    return {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown"
    }