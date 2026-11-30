import asyncio, logging, random
log=logging.getLogger(__name__)
async def retry_async(fn, attempts=3, base_delay=0.6):
    last=None
    for i in range(attempts):
        try: return await fn()
        except Exception as exc:
            last=exc
            if i == attempts-1: raise
            delay=base_delay*(2**i)+random.random()*0.2
            log.warning('Временная ошибка внешнего сервиса; повтор %s/%s: %s',i+1,attempts,type(exc).__name__)
            await asyncio.sleep(delay)
    raise last
