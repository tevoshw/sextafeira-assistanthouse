import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

conn = sqlite3.connect("memoria.db", check_same_thread=False)
saver = SqliteSaver(conn)

