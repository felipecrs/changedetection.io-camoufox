import asyncio
import importlib.util
from pathlib import Path

import pytest

# loaded by path: the package itself imports changedetection.io, which is not installed here
spec = importlib.util.spec_from_file_location(
    "resize", Path(__file__).parents[1] / "changedetectionio_camoucat" / "resize.py"
)
resize = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resize)


class Page:
    def __init__(self, answer):
        self.answer = answer

    async def set_viewport_size(self, size):
        await self.answer()


def test_a_lost_confirmation_is_given_up_on(monkeypatch):
    monkeypatch.setattr(resize, "TIMEOUT_SECONDS", 0.05)

    async def never():
        await asyncio.Event().wait()

    async def check():
        page = resize.give_up_on_lost_resizes(Page(never))
        await asyncio.wait_for(page.set_viewport_size({}), 5)

    asyncio.run(check())


def test_errors_still_surface():
    async def fail():
        raise ValueError("closed")

    page = resize.give_up_on_lost_resizes(Page(fail))
    with pytest.raises(ValueError):
        asyncio.run(page.set_viewport_size({}))
