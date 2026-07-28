class ConversationService:
    def __init__(self, repository):
        self.repository = repository

    def create(self, title="新對話"):
        return self.repository.create_ai_session(title)

    def list(self):
        return self.repository.list_ai_sessions()

    def get(self, session_id):
        return self.repository.get_ai_session(session_id)

    def get_or_create(self, session_id=None):
        if session_id:
            session = self.repository.get_ai_session(session_id)
            if session:
                return session
        return self.create()

    def messages(self, session_id):
        return self.repository.list_ai_messages(session_id)

    def add_message(self, session_id, role, content, **metadata):
        return self.repository.add_ai_message(session_id, role, content, metadata)
