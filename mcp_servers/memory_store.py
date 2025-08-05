import datetime

_store = {}

def save_turn(session_id: str, question: str, answer: str, tables_used: list = None):
    if session_id not in _store:
        _store[session_id] = []

    _store[session_id].append({
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "question": question,
        "answer": answer,
        "tables_used": tables_used or []
    })

def get_history(session_id: str):
    return _store.get(session_id, [])

def clear_session(session_id: str):
    if session_id in _store:
        del _store[session_id]

class MemoryStore:
    def save_turn(self, session_id, question, answer, tables_used: list = None):
        save_turn(session_id, question, answer, tables_used)

    def get_history(self, session_id):
        return get_history(session_id)

    def clear_session(self, session_id):
        clear_session(session_id)

memory_store = MemoryStore()
