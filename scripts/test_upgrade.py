"""Executable compatibility example for PER-46. Consumer projects still test their actual engines."""
import sqlite3
import unittest
from uuid import UUID, uuid4


class Upgrade(unittest.TestCase):
    def test_overlapping_clients(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.create_function('new_id', 0, lambda: uuid4().hex)
        db.executescript("""
            PRAGMA foreign_keys=ON;
            CREATE TABLE item (code TEXT PRIMARY KEY, label TEXT NOT NULL);
            CREATE TABLE ref (code TEXT REFERENCES item(code));
            INSERT INTO item VALUES ('a', 'original');
            INSERT INTO ref VALUES ('a');
            CREATE TABLE replacement (
                id TEXT NOT NULL PRIMARY KEY DEFAULT (new_id()),
                code TEXT UNIQUE NOT NULL, label TEXT NOT NULL
            );
            INSERT INTO replacement(code, label) SELECT code, label FROM item;
            CREATE TABLE replacement_ref (code TEXT REFERENCES replacement(code));
            INSERT INTO replacement_ref SELECT code FROM ref;
            DROP TABLE ref;
            DROP TABLE item;
            ALTER TABLE replacement RENAME TO item;
            ALTER TABLE replacement_ref RENAME TO ref;
        """)
        self.assertEqual(db.execute('SELECT label FROM ref JOIN item USING(code)').fetchall(), [('original',)])
        db.execute("INSERT INTO item(code, label) VALUES ('b', 'old insert')")
        db.execute("INSERT INTO item(id, code, label) VALUES (?, 'c', 'new insert')", (uuid4().hex,))
        for code in 'abc':
            key = db.execute('SELECT id FROM item WHERE code=?', (code,)).fetchone()[0]
            self.assertEqual(UUID(key).hex, key)
            db.execute("UPDATE item SET label='old update' WHERE code=?", (code,))
            self.assertEqual(db.execute('SELECT label FROM item WHERE id=?', (key,)).fetchone(), ('old update',))
            db.execute("UPDATE item SET label='new update' WHERE id=?", (key,))
            self.assertEqual(db.execute('SELECT label FROM item WHERE code=?', (code,)).fetchone(), ('new update',))
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO item(code, label) VALUES ('a', 'duplicate')")
        self.assertFalse(db.execute('PRAGMA foreign_key_check').fetchall())
