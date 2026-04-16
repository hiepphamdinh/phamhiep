import mysql.connector
from config import Config

cfg = Config()
conn = mysql.connector.connect(host=cfg.MYSQL_HOST, user=cfg.MYSQL_USER, password=cfg.MYSQL_PASSWORD, database=cfg.MYSQL_DB)
cur = conn.cursor()
for tbl in ['orders', 'order_items', 'order_statuses', 'coupons']:
    try:
        cur.execute(f'DESCRIBE {tbl}')
        print('TABLE', tbl)
        for row in cur.fetchall():
            print(' ', row)
    except Exception as e:
        print('ERR', tbl, repr(e))
cur.close()
conn.close()
