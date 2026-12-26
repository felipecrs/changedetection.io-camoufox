"""A way out of a viewport resize that Camoucat never confirms."""

import asyncio

from loguru import logger

# a resize takes well under a second, this only has to cover a busy machine
TIMEOUT_SECONDS = 5


# TODO: remove once Camoucat's wait for a resize has a timeout. The page does get resized, but now
# and then set_viewport_size() never returns. No upstream issue yet, Camoucat's note on that wait:
# https://github.com/CamouBrowser/camoucore/blob/282083a537bf7f8e60bb445c5600a55de5c7bd90/python/camoucat/src/utils.py#L911-L920
def give_up_on_lost_resizes(page):
    resize = page.set_viewport_size

    async def set_viewport_size(size):
        resizing = asyncio.ensure_future(resize(size))
        done, _ = await asyncio.wait({resizing}, timeout=TIMEOUT_SECONDS)
        if done:
            resizing.result()
        else:
            logger.debug("Camoucat: the resize was not confirmed, continuing")
            # it fails when the page closes, read that so asyncio doesn't report it
            resizing.add_done_callback(lambda task: task.cancelled() or task.exception())

    page.set_viewport_size = set_viewport_size
    return page
