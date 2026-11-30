import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.storage.redis import RedisStorage
from dotenv import load_dotenv
from redis.asyncio import Redis

from bot.config import Settings
from bot.database.repository import Repository
from bot.handlers.dispatcher import router as dispatcher_router
from bot.handlers.driver import router as driver_router
from bot.logging_setup import setup_logging
from bot.middlewares.update_dedup import UpdateDedupMiddleware
from bot.services.ai import BreakdownAnalyzer


async def main() -> None:
    load_dotenv()
    settings = Settings()
    setup_logging(settings.log_level)
    log = logging.getLogger(__name__)
    log.info("Starting breakdown bot")

    redis = Redis.from_url(settings.redis_url)
    storage = RedisStorage(redis=redis)
    # The bot container uses host networking on Linux so this SOCKS5 endpoint
    # is the proxy running on the host, not 127.0.0.1 inside a bridge container.
    telegram_session = AiohttpSession(proxy=settings.telegram_proxy or None)
    bot = Bot(token=settings.bot_token, session=telegram_session)

    repo = Repository(
        settings.supabase_url,
        settings.supabase_service_role_key,
        settings.supabase_bucket,
    )
    analyzer = BreakdownAnalyzer(settings.openai_api_key, settings.openai_model)

    dp = Dispatcher(storage=storage)
    dp["settings"] = settings
    dp["repo"] = repo
    dp["analyzer"] = analyzer
    dp.update.middleware(UpdateDedupMiddleware())
    dp.include_router(driver_router)
    dp.include_router(dispatcher_router)

    try:
        await asyncio.wait_for(redis.ping(), timeout=10)
        log.info("Redis connection established")
        me = await asyncio.wait_for(bot.get_me(), timeout=30)
        log.info("Connected to Telegram as @%s", me.username)
        await bot.delete_webhook(drop_pending_updates=False)
        log.info("Starting Telegram polling")
        await dp.start_polling(
            bot,
            settings=settings,
            repo=repo,
            analyzer=analyzer,
            allowed_updates=dp.resolve_used_update_types(),
        )
    except Exception:
        log.exception("Bot startup or polling failed")
        raise
    finally:
        log.info("Stopping breakdown bot")
        await bot.session.close()
        await storage.close()
        await redis.aclose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
