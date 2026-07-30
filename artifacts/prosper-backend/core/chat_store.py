"""
Chat Store — Permanent multi-session chat storage
================================================
Stores chat sessions persistently across restarts using file system.
Each chat session has a unique ID, title, and message history.
"""
import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class ChatStore:
    """Permanent chat storage with multiple sessions."""
    
    def __init__(self, storage_dir: Optional[str] = None):
        self.storage_dir = Path(storage_dir or os.getenv("PROSPER_CHAT_DIR", "/tmp/prosper/chats"))
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = self.storage_dir / "index.json"
        self._load_index()
    
    def _load_index(self):
        """Load chat session index."""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r') as f:
                    self.index = json.load(f)
            except:
                self.index = {}
        else:
            self.index = {}
    
    def _save_index(self):
        """Save chat session index."""
        with open(self.index_file, 'w') as f:
            json.dump(self.index, f, indent=2)
    
    def _get_chat_file(self, chat_id: str) -> Path:
        """Get file path for a chat session."""
        return self.storage_dir / f"{chat_id}.json"
    
    def create_chat(self, title: str = "New Chat") -> str:
        """Create a new chat session. Returns chat ID."""
        chat_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        self.index[chat_id] = {
            "id": chat_id,
            "title": title,
            "created_at": timestamp,
            "updated_at": timestamp,
            "message_count": 0
        }
        
        # Initialize empty chat file
        chat_file = self._get_chat_file(chat_id)
        with open(chat_file, 'w') as f:
            json.dump([], f)
        
        self._save_index()
        return chat_id
    
    def list_chats(self) -> List[Dict]:
        """List all chat sessions sorted by updated_at."""
        chats = list(self.index.values())
        chats.sort(key=lambda x: x["updated_at"], reverse=True)
        return chats
    
    def get_chat(self, chat_id: str) -> Optional[Dict]:
        """Get a chat session with its messages."""
        if chat_id not in self.index:
            return None
        
        chat_file = self._get_chat_file(chat_id)
        if not chat_file.exists():
            return None
        
        with open(chat_file, 'r') as f:
            messages = json.load(f)
        
        return {
            **self.index[chat_id],
            "messages": messages
        }
    
    def update_chat(self, chat_id: str, messages: List[Dict], title: Optional[str] = None) -> bool:
        """Update a chat session's messages and optionally title."""
        if chat_id not in self.index:
            return False
        
        chat_file = self._get_chat_file(chat_id)
        
        # Save messages
        with open(chat_file, 'w') as f:
            json.dump(messages, f)
        
        # Update index
        self.index[chat_id]["updated_at"] = datetime.now().isoformat()
        self.index[chat_id]["message_count"] = len(messages)
        if title:
            self.index[chat_id]["title"] = title
        
        self._save_index()
        return True
    
    def delete_chat(self, chat_id: str) -> bool:
        """Delete a chat session."""
        if chat_id not in self.index:
            return False
        
        # Delete chat file
        chat_file = self._get_chat_file(chat_id)
        if chat_file.exists():
            chat_file.unlink()
        
        # Remove from index
        del self.index[chat_id]
        self._save_index()
        return True
    
    def add_message(self, chat_id: str, role: str, content: str) -> bool:
        """Add a single message to a chat session."""
        chat = self.get_chat(chat_id)
        if not chat:
            return False
        
        messages = chat["messages"]
        messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat()
        })
        
        return self.update_chat(chat_id, messages)


# Global instance
_store: Optional[ChatStore] = None


def get_chat_store() -> ChatStore:
    """Get or create global chat store instance."""
    global _store
    if _store is None:
        _store = ChatStore()
    return _store
