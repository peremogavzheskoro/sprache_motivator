"""Stylistics Mini App API."""
import logging

from aiohttp import web

from bot.services import mongo_service, stylistics_service

logger = logging.getLogger(__name__)


def install_stylistics_routes(app, authenticate, get_registered_user):
    async def registered_user_id(request) -> int:
        user_id = authenticate(request)
        if not user_id:
            raise web.HTTPUnauthorized(text="Invalid authentication")
        if not mongo_service.is_ready():
            raise web.HTTPServiceUnavailable(text="Database unavailable")
        if await get_registered_user(user_id) is None:
            raise web.HTTPForbidden(text="Start the bot first")
        return user_id

    async def session(request):
        user_id = await registered_user_id(request)
        return web.json_response(await stylistics_service.get_session(user_id, request.query.get("level")))

    async def answer(request):
        user_id = await registered_user_id(request)
        try:
            body = await request.json()
        except ValueError:
            raise web.HTTPBadRequest(text="Invalid JSON body")
        if not isinstance(body, dict):
            raise web.HTTPBadRequest(text="Invalid JSON body")
        correct = await stylistics_service.save_answer(user_id, body.get("id"), body.get("words"))
        if correct is None:
            raise web.HTTPNotFound(text="Unknown sentence")
        return web.json_response({"correct": correct})

    app.router.add_get("/api/stylistics/session", session)
    app.router.add_post("/api/stylistics/answer", answer)
