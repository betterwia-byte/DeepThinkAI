import sqlite3


def connect(path='data.db'):
    return sqlite3.connect(path)
