from aiogram import BaseMiddleware
from collections import OrderedDict
import asyncio
class UpdateDedupMiddleware(BaseMiddleware):
    def __init__(self,limit=20000): self.seen=OrderedDict(); self.lock=asyncio.Lock(); self.limit=limit
    async def __call__(self,handler,event,data):
        update=getattr(event,'update_id',None)
        if update is None: return await handler(event,data)
        data['telegram_update_id'] = update
        async with self.lock:
            if update in self.seen: return None
            self.seen[update]=True
            if len(self.seen)>self.limit: self.seen.popitem(last=False)
        return await handler(event,data)
