import sys
import types
from unittest.mock import AsyncMock
import pytest

# Inject a tiny SDK double so the unit tests do not need credentials or network access.
class FakeAsyncOpenAI:
    def __init__(self, **kwargs):
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=AsyncMock()))

sys.modules.setdefault('openai', types.SimpleNamespace(AsyncOpenAI=FakeAsyncOpenAI))
from bot.services.ai import BreakdownAnalyzer

@pytest.mark.asyncio
async def test_analysis_normalizes_model_output():
    analyzer = BreakdownAnalyzer('fake-key', 'fake-model')
    msg = types.SimpleNamespace(content='{"category":"unknown","urgency":"могу ехать","location":"М3","cargo":"пустой"}')
    analyzer.client.chat.completions.create = AsyncMock(return_value=types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)]))
    result = await analyzer.analyze('Проблема с машиной')
    assert result['category'] == 'другое'
    assert result['urgency'] == 'могу ехать'
    assert result['location'] == 'М3'

@pytest.mark.asyncio
async def test_analysis_returns_safe_clarification_on_api_failure():
    analyzer = BreakdownAnalyzer('fake-key', 'fake-model')
    analyzer.client.chat.completions.create = AsyncMock(side_effect=RuntimeError('offline'))
    result = await analyzer.analyze('Поломка')
    assert result['category'] == 'другое'
    assert result['clarification']
