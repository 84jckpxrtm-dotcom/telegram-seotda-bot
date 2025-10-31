import pytest
from src.bot.handlers.game import GameHandler
from src.bot.handlers.commands import CommandHandler

@pytest.fixture
def game_handler():
    return GameHandler()

@pytest.fixture
def command_handler():
    return CommandHandler()

def test_start_game(game_handler):
    response = game_handler.start_game()
    assert response == "Game started!"

def test_end_game(game_handler):
    response = game_handler.end_game()
    assert response == "Game ended!"

def test_handle_start(command_handler):
    response = command_handler.handle_start()
    assert response == "Welcome! Type /help for assistance."

def test_handle_help(command_handler):
    response = command_handler.handle_help()
    assert response == "Available commands: /start, /help"