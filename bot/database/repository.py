import asyncio, logging
from supabase import create_client
from bot.services.retry import retry_async
log=logging.getLogger(__name__)

class Repository:
    def __init__(self,url,key,bucket): self.client=create_client(url,key); self.bucket=bucket
    async def _run(self, fn): return await retry_async(lambda: asyncio.to_thread(fn))
    async def get_driver(self, telegram_id):
        rows=await self._run(lambda:self.client.table('drivers').select('*').eq('telegram_id',telegram_id).limit(1).execute().data)
        return rows[0] if rows else None
    async def save_driver(self, telegram_id,name,phone,vehicle):
        return await self._run(lambda:self.client.table('drivers').upsert({'telegram_id':telegram_id,'name':name,'phone':phone,'vehicle_number':vehicle},on_conflict='telegram_id').execute().data)
    async def upload_photo(self, request_key, file_id, content):
        path=f'{request_key}/{file_id}.jpg'
        await self._run(lambda:self.client.storage.from_(self.bucket).upload(path,content,{'content-type':'image/jpeg','upsert':'true'}))
        signed=self.client.storage.from_(self.bucket).create_signed_url(path, 604800)
        url=signed.get('signedURL') or signed.get('signedUrl') or ''
        return {'storage_bucket':self.bucket,'storage_path':path,'public_url':url,'telegram_file_id':file_id}
    async def create_request(self, payload, photos, update_id):
        # update_id is a unique idempotency key protected by the DB unique constraint.
        def insert():
            row=self.client.table('requests').insert({**payload,'telegram_update_id':update_id}).execute().data[0]
            for photo in photos:
                self.client.table('request_photos').upsert({'request_id':row['id'],**photo},on_conflict='request_id,telegram_file_id').execute()
            self.client.table('request_status_history').upsert({'request_id':row['id'],'status':'new','changed_by':'system'},on_conflict='request_id,status').execute()
            return row
        try: return await self._run(insert)
        except Exception as exc:
            # If Telegram redelivered the final update, return the already persisted request.
            rows=await self._run(lambda:self.client.table('requests').select('*').eq('telegram_update_id',update_id).limit(1).execute().data)
            if rows:
                row=rows[0]
                # Repair a partially completed multi-table write after a transient failure.
                for photo in photos:
                    await self._run(lambda photo=photo:self.client.table('request_photos').upsert({'request_id':row['id'],**photo},on_conflict='request_id,telegram_file_id').execute())
                await self._run(lambda:self.client.table('request_status_history').upsert({'request_id':row['id'],'status':'new','changed_by':'system'},on_conflict='request_id,status').execute())
                return row
            log.exception('Supabase request insert failed: %s',type(exc).__name__); raise
    async def get_request(self, request_id):
        rows=await self._run(lambda:self.client.table('requests').select('*,drivers(*)').eq('id',request_id).limit(1).execute().data)
        return rows[0] if rows else None
    async def update_status(self, request_id,status,dispatcher_id):
        def update():
            row=self.client.table('requests').update({'status':status}).eq('id',request_id).execute().data[0]
            self.client.table('request_status_history').upsert({'request_id':request_id,'status':status,'changed_by':str(dispatcher_id)},on_conflict='request_id,status').execute()
            return row
        return await self._run(update)
