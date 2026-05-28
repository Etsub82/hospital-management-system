import psycopg2
import psycopg2.extras
from config import Config

def get_db():
    conn = psycopg2.connect(Config.DATABASE_URL, sslmode='require')
    conn.autocommit = False
    return conn

def query(sql, params=(), fetchone=False, fetchall=False, commit=True, user_id=None, role=None):
    conn = get_db()
    try:
        if user_id and role:
            with conn.cursor() as cur:
                cur.execute("SELECT set_config('app.user_id', %s, TRUE)", (str(user_id),))
                cur.execute("SELECT set_config('app.user_role', %s, TRUE)", (role,))
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            result = None
            if fetchone:
                result = cur.fetchone()
            elif fetchall:
                result = cur.fetchall()
            if commit:
                conn.commit()
            return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
