import asyncio
from collections import OrderedDict


class Busy(Exception):
    pass


class Batcher:
    def __init__(self, generate, batch_size=4, queue_size=32, cache_size=32, wait=0.025):
        self.generate = generate
        self.batch_size = batch_size
        self.cache_size = cache_size
        self.wait = wait
        self.queue = asyncio.Queue(maxsize=queue_size)
        self.cache = OrderedDict()
        self.worker = None

    def start(self):
        self.worker = asyncio.create_task(self.run())

    async def close(self):
        await self.queue.put(None)
        await self.worker

    async def submit(self, prompt):
        if prompt in self.cache:
            self.cache.move_to_end(prompt)
            return self.cache[prompt]
        result = asyncio.get_running_loop().create_future()
        try:
            self.queue.put_nowait((prompt, result))
        except asyncio.QueueFull as exc:
            raise Busy from exc
        return await result

    async def run(self):
        while first := await self.queue.get():
            batch = [first]
            stop = False
            deadline = asyncio.get_running_loop().time() + self.wait
            while len(batch) < self.batch_size:
                remaining = deadline - asyncio.get_running_loop().time()
                if remaining <= 0:
                    break
                try:
                    entry = await asyncio.wait_for(self.queue.get(), remaining)
                except TimeoutError:
                    break
                if entry is None:
                    stop = True
                    break
                batch.append(entry)
            active = [(prompt, result) for prompt, result in batch if not result.cancelled()]
            if active:
                await self.resolve(active)
            if stop:
                break

    async def resolve(self, batch):
        prompts = list(dict.fromkeys(prompt for prompt, _ in batch))
        try:
            answers = await asyncio.to_thread(self.generate, prompts)
            if len(answers) != len(prompts):
                raise RuntimeError("model returned the wrong number of results")
            by_prompt = dict(zip(prompts, answers))
        except Exception as exc:
            for _, result in batch:
                if not result.done():
                    result.set_exception(exc)
            return

        self.cache.update(by_prompt)
        for prompt in by_prompt:
            self.cache.move_to_end(prompt)
        while len(self.cache) > self.cache_size:
            self.cache.popitem(last=False)
        for prompt, result in batch:
            if not result.done():
                result.set_result(by_prompt[prompt])
