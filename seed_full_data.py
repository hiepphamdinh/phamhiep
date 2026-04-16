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


def get_connection():
    return mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB,
        autocommit=True
    )


def insert_roles(cursor):
    for role_id, role_name in sample_data['roles']:
        cursor.execute('SELECT role_id FROM roles WHERE role_id = %s', (role_id,))
        if cursor.fetchone():
            print(f'Role {role_name} already exists, skipping')
            continue
        cursor.execute('INSERT INTO roles (role_id, role_name) VALUES (%s, %s)', (role_id, role_name))
        print(f'Inserted role: {role_name}')


def insert_categories(cursor):
    for category_name in sample_data['categories']:
        cursor.execute('SELECT category_id FROM categories WHERE category_name = %s', (category_name,))
        if cursor.fetchone():
            print(f'Category {category_name} already exists, skipping')
            continue
        cursor.execute('INSERT INTO categories (category_name) VALUES (%s)', (category_name,))
        print(f'Inserted category: {category_name}')


def insert_brands(cursor):
    for brand_name in sample_data['brands']:
        cursor.execute('SELECT brand_id FROM brands WHERE brand_name = %s', (brand_name,))
        if cursor.fetchone():
            print(f'Brand {brand_name} already exists, skipping')
            continue
        cursor.execute('INSERT INTO brands (brand_name) VALUES (%s)', (brand_name,))
        print(f'Inserted brand: {brand_name}')


def insert_order_statuses(cursor):
    for status_id, status_name in sample_data['order_statuses']:
        cursor.execute('SELECT status_id FROM order_statuses WHERE status_id = %s', (status_id,))
        if cursor.fetchone():
            print(f'Order status {status_name} already exists, skipping')
            continue
        cursor.execute('INSERT INTO order_statuses (status_id, status_name) VALUES (%s, %s)', (status_id, status_name))
        print(f'Inserted order status: {status_name}')


def upsert_admin_user(cursor):
    admin = sample_data['admin_user']
    password_hash = hash_password(admin['password'])
    cursor.execute('SELECT user_id FROM users WHERE username = %s', (admin['username'],))
    if cursor.fetchone():
        cursor.execute(
            'UPDATE users SET password_hash = %s, email = %s, full_name = %s, role_id = %s WHERE username = %s',
            (password_hash, admin['email'], admin['full_name'], admin['role_id'], admin['username'])
        )
        print(f'Updated admin user password and profile for: {admin["username"]}')
    else:
        cursor.execute(
            'INSERT INTO users (username, password_hash, email, full_name, role_id) VALUES (%s, %s, %s, %s, %s)',
            (admin['username'], password_hash, admin['email'], admin['full_name'], admin['role_id'])
        )
        print(f'Inserted admin user: {admin["username"]}')


def get_id(cursor, table, id_column, name_column, name_value):
    cursor.execute(f'SELECT {id_column} FROM {table} WHERE {name_column} = %s', (name_value,))
    row = cursor.fetchone()
    return row[0] if row else None


def insert_products(cursor):
    for product in sample_data['products']:
        cursor.execute('SELECT product_id FROM products WHERE product_name = %s', (product['product_name'],))
        if cursor.fetchone():
            print(f"Product '{product['product_name']}' already exists, skipping")
            continue

        category_id = get_id(cursor, 'categories', 'category_id', 'category_name', product['category'])
        brand_id = get_id(cursor, 'brands', 'brand_id', 'brand_name', product['brand'])

        cursor.execute(
            '''
            INSERT INTO products (product_name, description, price, discount_price, stock_quantity, category_id, brand_id, thumbnail, is_featured)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ''',
            (
                product['product_name'],
                product['description'],
                product['price'],
                product['discount_price'],
                product['stock_quantity'],
                category_id,
                brand_id,
                product['thumbnail'],
                product['is_featured']
            )
        )
        print(f"Inserted product: {product['product_name']}")


def insert_sample_data():
    conn = get_connection()
    cursor = conn.cursor()
    try:
        insert_roles(cursor)
        insert_categories(cursor)
        insert_brands(cursor)
        insert_order_statuses(cursor)
        upsert_admin_user(cursor)
        insert_products(cursor)
    finally:
        cursor.close()
        conn.close()
        print('Sample data insertion completed.')


if __name__ == '__main__':
    insert_sample_data()
