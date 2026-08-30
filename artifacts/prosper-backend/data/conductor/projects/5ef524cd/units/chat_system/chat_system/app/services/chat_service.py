from sqlalchemy.orm import Session
from .. import models, schemas
from .profanity import filter_profanity

class ChatService:
    def __init__(self, db: Session):
        self.db = db

    def send_message(self, user_id: str, message: schemas.MessageCreate) -> schemas.MessageOut:
        filtered_content = filter_profanity(message.content)
        db_msg = models.ChatMessage(
            user_id=user_id,
            channel_type=message.channel_type,
            channel_id=message.channel_id,
            content=filtered_content,
        )
        self.db.add(db_msg)
        self.db.commit()
        self.db.refresh(db_msg)
        return schemas.MessageOut.from_orm(db_msg)

    def get_history(self, channel_type: schemas.ChannelType, channel_id: str | None, limit: int, before: int | None):
        query = self.db.query(models.ChatMessage).filter(
            models.ChatMessage.channel_type == channel_type
        )
        if channel_type != schemas.ChannelType.GLOBAL:
            if not channel_id:
                raise HTTPException(status_code=400, detail="channel_id required")
            query = query.filter(models.ChatMessage.channel_id == channel_id)
        if before:
            query = query.filter(models.ChatMessage.id < before)
        query = query.order_by(models.ChatMessage.id.desc()).limit(limit + 1)
        messages = query.all()
        next_cursor = None
        if len(messages) > limit:
            next_cursor = messages[-1].id
            messages = messages[:limit]
        messages.reverse()
        return [schemas.MessageOut.from_orm(m) for m in messages], next_cursor