"""Messages inside the application. No email is sent."""
from backend.clock import now
from backend.storage.database import transaction


def notify(db, account_id, message, link):
    """Add a message inside the transaction that causes it, so both are saved or neither."""
    db.run("INSERT INTO notifications (account_id, message, link, created_at) VALUES (%s, %s, %s, %s)",
           (account_id, message[:300], link, now()))


def newest(account_id, how_many=30):
    with transaction() as db:
        return db.all("SELECT * FROM notifications WHERE account_id = %s ORDER BY id DESC LIMIT %s",
                      (account_id, how_many))


def unread_count(account_id):
    with transaction() as db:
        return db.value("SELECT COUNT(*) AS n FROM notifications WHERE account_id = %s AND read_at IS NULL",
                        (account_id,))


def mark_read(account_id):
    with transaction() as db:
        db.run("UPDATE notifications SET read_at = %s WHERE account_id = %s AND read_at IS NULL", (now(), account_id))
