import mysql.connector

db_config = {
    'host': 'localhost',
    'user': 'root',           # your MySQL username
    'password': '1234', # your MySQL password
    'database': 'delivery_database'
}

def get_db_connection():
    return mysql.connector.connect(**db_config)

