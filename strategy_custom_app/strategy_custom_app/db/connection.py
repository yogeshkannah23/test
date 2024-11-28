import os
from sqlalchemy import create_engine, text

DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_DATABASE = os.getenv("DB_DATABASE")

DB_PASSWORD = 'strategy%40123'
DB_HOST = '54.37.65.120'
DB_DATABASE = 'sigici_data'

def get_connect_to_sigici_db(query):
    engine = create_engine(f'postgresql://postgres:{DB_PASSWORD}@{DB_HOST}:5432/{DB_DATABASE}')
    
    with engine.connect() as connection:
        result = connection.execute(text(query))
        return result.mappings().all()