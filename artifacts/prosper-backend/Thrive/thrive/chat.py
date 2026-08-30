"""Chat service — persistent chat sessions with live event streaming.

Each session is a thread of messages owned by an operator. A user
message goes through the same Gateway.handle_inbound pipeline the
relay CLI and Telegram bridge use (so all three surfaces share one
planner, one policy, one approval flow). Goals launched from a chat
session are linked to that session; live Notifier events (approval
requested, status change, file produced) get published to the
session's pubsub topic so the WebSocket can stream them in.

Messages come in four kinds:
  - text: free-form text from user/assistant
  - approval_card: surfaced when an approval becomes pending; carries
    the apr_id so the chat UI can render approve/deny buttons
  - file_card: surfaced when an artifact is produced; carries
    artifact_id and a one-click download URL
  - status: machine-generated updates (goal started/completed, etc.)

This is the source of truth that any surface (web, Telegram, voice)
can render consistently.
"""
from __future__ import annotations

import asyncio
import json

from .ids import new_id


class ChatService:
    def __init__(self, store, gateway, notifier, pubsub):
        self.store = store
        self.gateway = gateway
        self.notifier = notifier
        self.pubsub = pubsub

    # -- sessions ---------------------------------------------------------

    def create_session(self, operator_id: str, title: str = "",
                       origin: str = "web") -> dict:
        return self.store.create_chat_session(operator_id, title, origin)

    def list_sessions(self, operator_id: str,
                      include_archived: bool = False) -> list[dict]:
        return self.store.list_chat_sessions(
            operator_id, include_archived=include_archived)

    def get_session(self, session_id: str) -> dict | None:
        return self.store.get_chat_session(session_id)

    def rename_session(self, session_id: str, title: str) -> dict | None:
        self.store.rename_chat_session(session_id, title)
        return self.store.get_chat_session(session_id)

    def archive_session(self, session_id: str,
                        archived: bool = True) -> dict | None:
        self.store.archive_chat_session(session_id, archived)
        return self.store.get_chat_session(session_id)

    def delete_session(self, session_id: str) -> bool:
        before = self.store.get_chat_session(session_id)
        if not before:
            return False
        self.store.delete_chat_session(session_id)
        return True

    # -- messages ---------------------------------------------------------

    def history(self, session_id: str, since_id: str = "",
                limit: int = 500) -> list[dict]:
        return self.store.list_chat_messages(
            session_id, since_id=since_id, limit=limit)

    def get_message(self, message_id: str) -> dict | None:
        return self.store.get_chat_message(message_id)

    def add_event(self, session_id: str, kind: str, content: str,
                  payload: dict | None = None,
                  goal_id: str = "") -> dict:
        """Machine-generated message: status, file_card, approval_card,
        tool_output. Persists + publishes to the session topic."""
        msg = self.store.add_chat_message(
            session_id, role="event", content=content, kind=kind,
            payload=payload or {}, goal_id=goal_id)
        self._publish(session_id, msg)
        return msg

    def add_assistant(self, session_id: str, content: str,
                      payload: dict | None = None,
                      goal_id: str = "") -> dict:
        msg = self.store.add_chat_message(
            session_id, role="assistant", content=content,
            payload=payload or {}, goal_id=goal_id)
        self._publish(session_id, msg)
        return msg

    def add_user(self, session_id: str, content: str) -> dict:
        msg = self.store.add_chat_message(
            session_id, role="user", content=content)
        self._publish(session_id, msg)
        return msg

    # -- user message -> assistant reply ----------------------------------

    async def post_user_message(self, session_id: str,
                                operator_id: str, text: str) -> dict:
        """Persist the user message, route through the gateway (same
        path the relay_cli and Telegram bridge use), persist the
        assistant reply, and return it. Goals launched from a chat
        session are tagged with the session so Notifier events flow
        back here."""
        sess = self.store.get_chat_session(session_id)
        if sess is None:
            raise ValueError(f"unknown chat session {session_id}")
        self.add_user(session_id, text)
        # Stamp the session on every goal the gateway launches so
        # downstream events can be linked. We do this by attaching a
        # threadlocal-ish hint: easier to just look at recent goals
        # for the operator after the call. Simpler: pass the session
        # id through a per-call attribute the gateway respects.
        prev = getattr(self.gateway, "_active_session_id", None)
        self.gateway._active_session_id = session_id
        self.gateway._active_operator_id = operator_id
        try:
            reply = await asyncio.to_thread(
                self.gateway.handle_inbound, text, operator_id)
        finally:
            self.gateway._active_session_id = prev
            self.gateway._active_operator_id = getattr(
                self.gateway, "_active_operator_id", None)
        assistant_text = reply.get("reply") or reply.get("error") or \
            json.dumps(reply)[:600]
        # link the assistant message to the goal the gateway just
        # launched, if any
        goal_id = reply.get("goal_id", "")
        msg = self.add_assistant(session_id, assistant_text,
                                 payload=reply, goal_id=goal_id)
        return msg

    # -- pubsub -----------------------------------------------------------

    def _publish(self, session_id: str, message: dict) -> None:
        topic = f"chat:{session_id}"
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            return
        if loop.is_running():
            loop.create_task(self.pubsub.publish(topic, message))

    @staticmethod
    def topic_for_session(session_id: str) -> str:
        return f"chat:{session_id}"
