from .db import Database

class DataService:
    def __init__(self, db_path):
        self.db = Database(db_path)

    def get_data(self, query):
        return self.db.fetch_all(query)

    def insert_data(self, query, params):
        self.db.execute(query, params)