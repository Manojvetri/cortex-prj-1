import asyncio
import unittest

from batcher import Batcher


class Tests(unittest.IsolatedAsyncioTestCase):
    async def test_batch_and_cache(self):
        seen = []

        def generate(prompts):
            seen.append(prompts)
            return [prompt.upper() for prompt in prompts]

        batcher = Batcher(generate)
        batcher.start()
        try:
            result = await asyncio.gather(*(batcher.submit(p) for p in ["a", "b", "a"]))
            self.assertEqual(result, ["A", "B", "A"])
            self.assertEqual(await batcher.submit("a"), "A")
        finally:
            await batcher.close()
        self.assertEqual(seen, [["a", "b"]])

    async def test_model_error_propagates(self):
        def generate(_):
            raise ValueError("unavailable")

        batcher = Batcher(generate, batch_size=1)
        batcher.start()
        try:
            with self.assertRaisesRegex(ValueError, "unavailable"):
                await batcher.submit("a")
        finally:
            await batcher.close()
