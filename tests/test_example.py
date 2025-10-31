import pytest

def test_example():
    """A simple example test."""
    assert 1 + 1 == 2

def test_another_example():
    """Another test to demonstrate pytest."""
    assert "hello".upper() == "HELLO"

@pytest.mark.parametrize("input,expected", [
    (1, 2),
    (2, 3),
    (3, 4),
])
def test_parametrized(input, expected):
    """Parametrized test example."""
    assert input + 1 == expected