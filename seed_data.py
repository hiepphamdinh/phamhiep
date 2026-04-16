from config import Config
import mysql.connector
from werkzeug.security import generate_password_hash

# Sample data to insert
sample_data = {
    'roles': [
        (1, 'admin'),
        (2, 'customer'),
        (3, 'staff')
    ],
    'categories': [
        'Skincare',
        'Trang điểm',
        'Chăm sóc tóc',
        'Nước hoa'
    ],
    'brands': [
        'GlowSkin',
        'Lumière',
        'Bloom',
        'Velvet Touch'
    ],
    'products': [
        {
            'product_name': 'Serum Dưỡng Ẩm GlowSkin',
            'description': 'Serum thấm nhanh, cấp nước sâu và giúp da sáng mịn tự nhiên.',
            'price': 349000.00,
            'discount_price': 299000.00,
            'stock_quantity': 120,
            'category': 'Skincare',
            'brand': 'GlowSkin',
            'thumbnail': None,
            'is_featured': True
        },
        {
            'product_name': 'Kem Nền Lumière Che Phủ Tự Nhiên',
            'description': 'Kem nền mịn màng, bám tốt và không gây nặng mặt.',
            'price': 429000.00,
            'discount_price': 379000.00,
            'stock_quantity': 80,
            'category': 'Trang điểm',
            'brand': 'Lumière',
            'thumbnail': None,
            'is_featured': False
        },
        {
            'product_name': 'Dầu Gội Dưỡng Ẩm Velvet Touch',
            'description': 'Dầu gội phục hồi tóc khô xơ, tạo độ bóng mượt tự nhiên.',
            'price': 259000.00,
            'discount_price': None,
            'stock_quantity': 60,
            'category': 'Chăm sóc tóc',
            'brand': 'Velvet Touch',
            'thumbnail': None,
            'is_featured': False
        },
        {
            'product_name': 'Nước Hoa Bloom Hương Hoa Ngọt',
            'description': 'Thiết kế sang trọng, lưu hương suốt ngày dài.',
            'price': 699000.00,
            'discount_price': 649000.00,
            'stock_quantity': 40,
            'category': 'Nước hoa',
            'brand': 'Bloom',
            'thumbnail': None,
            'is_featured': True
        }
    ],
    'order_statuses': [
        (1, 'Chờ xác nhận'),
        (2, 'Đang đóng gói'),
        (3, 'Đang giao'),
        (4, 'Đã hoàn thành'),
        (5, 'Đã hủy')
    ],
    'admin_user': {
        'username': 'admin',
        'password': 'admin123',
        'email': 'admin@glowbeauty.com',
        'full_name': 'Administrator',
        'role_id': 1
    }
}

def hash_password(password):
    return generate_password_hash(password)

def insert_sample_data():
    cnx = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        autocommit=True
    )
    cur = cnx.cursor()

    # Insert roles
    for role_id, role_name in sample_data['roles']:
        try:
            cur.execute('INSERT INTO roles (role_id, role_name) VALUES (%s, %s)', (role_id, role_name))
            print(f'Inserted role: {role_name}')
        except mysql.connector.Error as err:
            if err.errno == 1062:  # Duplicate entry
                print(f'Role {role_name} already exists, skipping')
            else:
                raise

    # Insert order statuses
    for status_id, status_name in sample_data['order_statuses']:
        try:
            cur.execute('INSERT INTO order_statuses (status_id, status_name) VALUES (%s, %s)', (status_id, status_name))
            print(f'Inserted order status: {status_name}')
        except mysql.connector.Error as err:
            if err.errno == 1062:
                print(f'Order status {status_name} already exists, skipping')
            else:
                raise

    # Insert admin user
    admin = sample_data['admin_user']
    hashed_password = hash_password(admin['password'])
    try:
        cur.execute('''
            INSERT INTO users (username, password_hash, email, full_name, role_id)
            VALUES (%s, %s, %s, %s, %s)
        ''', (admin['username'], hashed_password, admin['email'], admin['full_name'], admin['role_id']))
        print(f'Inserted admin user: {admin["username"]}')
    except mysql.connector.Error as err:
        if err.errno == 1062:
            print(f'Admin user {admin["username"]} already exists, skipping')
        else:
            raise

    cur.close()
    cnx.close()
    print('Sample data insertion completed.')

if __name__ == '__main__':
    insert_sample_data()