import emoji

def add_emoji_to_text(text: str, emoji_code: str = "😊") -> str:
    """Add emoji to text for fun responses."""
    return f"{emoji.emojize(emoji_code)} {text}"

def get_random_emoji() -> str:
    """Get a random emoji for responses."""
    emojis = ["🎉", "😎", "🚀", "💯", "🔥"]
    import random
    return random.choice(emojis)

# Example usage in bot responses
# response = add_emoji_to_text("Hello!", ":wave:")