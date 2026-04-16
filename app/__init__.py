import mysql.connector
from flask import Flask
from datetime import timedelta
from werkzeug.security import generate_password_hash
from config import Config

def get_db_connection():
    """Tạo kết nối tới database dựa trên cấu hình từ Config class"""
    config = Config()
    return mysql.connector.connect(
        host=config.MYSQL_HOST,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD,
        database=config.MYSQL_DB
    )


def initialize_default_roles():
    """Đảm bảo bảng roles có các bản ghi mặc định cần thiết."""
    conn = get_db_connection()
    if conn is None:
        return

    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM roles")
        count = cursor.fetchone()[0]
        if count == 0:
            cursor.executemany(
                "INSERT INTO roles (role_name) VALUES (%s)",
                [("admin",), ("customer",), ("staff",)]
            )
            conn.commit()
    except mysql.connector.Error as err:
        print(f"Lỗi khi khởi tạo dữ liệu roles: {err}")
    finally:
        cursor.close()
        conn.close()

def initialize_default_admin():
    """Tạo tài khoản admin mặc định nếu chưa tồn tại."""
    conn = get_db_connection()
    if conn is None:
        return

    cursor = conn.cursor()
    try:
        cursor.execute("SELECT user_id FROM users WHERE username = %s", ("admin",))
        if cursor.fetchone():
            return

        cursor.execute("SELECT role_id FROM roles WHERE role_name = %s", ("admin",))
        role_row = cursor.fetchone()
        admin_role_id = role_row[0] if role_row else 1

        password_hash = generate_password_hash("admin123")
        cursor.execute(
            "INSERT INTO users (username, password_hash, email, full_name, role_id) VALUES (%s, %s, %s, %s, %s)",
            ("admin", password_hash, "admin@glowbeauty.com", "Administrator", admin_role_id)
        )
        conn.commit()
        print("Default admin user created: admin / admin123")
    except mysql.connector.Error as err:
        print(f"Lỗi khi khởi tạo admin mặc định: {err}")
    finally:
        cursor.close()
        conn.close()


def initialize_order_statuses():
    """Tạo các trạng thái đơn hàng mặc định nếu chưa tồn tại."""
    conn = get_db_connection()
    if conn is None:
        return

    cursor = conn.cursor()
    try:
        cursor.execute("SELECT COUNT(*) FROM order_statuses")
        if cursor.fetchone()[0] == 0:
            cursor.executemany(
                "INSERT INTO order_statuses (status_name) VALUES (%s)",
                [
                    ("Chờ xác nhận",),
                    ("Đang xử lý",),
                    ("Đã giao",),
                    ("Đã hủy",)
                ]
            )
            conn.commit()
    except mysql.connector.Error as err:
        print(f"Lỗi khi khởi tạo trạng thái đơn hàng: {err}")
    finally:
        cursor.close()
        conn.close()


def initialize_coupon_tables():
    """Tạo các bảng mã khuyến mãi và dữ liệu mặc định nếu chưa tồn tại."""
    conn = get_db_connection()
    if conn is None:
        return

    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS coupons (
                coupon_id INT PRIMARY KEY AUTO_INCREMENT,
                code VARCHAR(50) NOT NULL UNIQUE,
                coupon_type ENUM('percent', 'fixed') NOT NULL,
                value DECIMAL(15, 2) NOT NULL,
                description VARCHAR(255),
                min_total DECIMAL(15, 2) DEFAULT 0,
                min_quantity INT DEFAULT 0,
                max_discount DECIMAL(15, 2) DEFAULT NULL,
                one_time_use BOOLEAN DEFAULT FALSE,
                uses_limit INT DEFAULT NULL,
                active BOOLEAN DEFAULT TRUE,
                expires_at DATETIME DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS coupon_uses (
                coupon_use_id INT PRIMARY KEY AUTO_INCREMENT,
                coupon_id INT,
                user_id INT,
                order_id INT,
                used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (coupon_id) REFERENCES coupons(coupon_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (order_id) REFERENCES orders(order_id)
            )
        """)

        cursor.execute("SHOW COLUMNS FROM orders LIKE 'coupon_id'")
        coupon_column_exists = cursor.fetchone() is not None
        if not coupon_column_exists:
            try:
                cursor.execute("ALTER TABLE orders ADD COLUMN coupon_id INT NULL")
                conn.commit()
            except mysql.connector.Error as alter_err:
                print(f"Lỗi khi thêm cột coupon_id cho đơn hàng: {alter_err}")

        cursor.execute("SELECT COUNT(*) FROM coupons")
        count = cursor.fetchone()[0]
        if count == 0:
            cursor.executemany(
                "INSERT INTO coupons (code, coupon_type, value, description, min_total, min_quantity, max_discount, one_time_use, active) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                [
                    ("GLOW10", "percent", 10.00, "Giảm 10% tối đa 200.000đ", 0.00, 0, 200000.00, False, True),
                    ("GLOW150", "fixed", 150000.00, "Giảm 150.000đ cho đơn hàng từ 300.000đ", 300000.00, 0, None, False, True),
                    ("BEAUTY5", "percent", 5.00, "Giảm 5% cho đơn hàng từ 500.000đ", 500000.00, 0, None, False, True)
                ]
            )
            conn.commit()
    except mysql.connector.Error as err:
        print(f"Lỗi khi khởi tạo dữ liệu mã khuyến mãi: {err}")
    finally:
        cursor.close()
        conn.close()


def create_app():
    """Hàm Factory để khởi tạo ứng dụng Flask"""
    app = Flask(__name__)
    
    # Nạp cấu hình từ file config.py
    app.config.from_object(Config)
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

    # Đảm bảo bảng roles có dữ liệu mặc định để không bị lỗi khi đăng ký user
    initialize_default_roles()
    # Tạo tài khoản admin mặc định nếu cần thiết
    initialize_default_admin()
    # Tạo trạng thái đơn hàng mặc định nếu cần thiết
    initialize_order_statuses()
    # Tạo bảng và dữ liệu mã khuyến mãi nếu cần
    initialize_coupon_tables()

    # Đăng ký các Blueprint với tiền tố URL rõ ràng
    # Điều này giúp tránh lỗi 404 khi truy cập /auth/login
    from app.routes.auth import auth_bp
    from app.routes.products import products_bp
    from app.routes.cart import cart_bp
    from app.routes.support import support_bp

    # Đăng ký auth_bp với tiền tố /auth -> các route sẽ là /auth/login, /auth/register
    app.register_blueprint(auth_bp, url_prefix='/auth')
    
    # products_bp không có tiền tố để làm trang chủ (/)
    app.register_blueprint(products_bp)
    
    # cart_bp có tiền tố /cart -> đường dẫn là /cart/
    app.register_blueprint(cart_bp, url_prefix='/cart')

    # support_bp không có tiền tố để truy cập trang hỗ trợ bằng /support
    app.register_blueprint(support_bp)

    @app.context_processor
    def inject_vars():
        from flask import session
        cart_count = 0
        if session.get('user_id'):
            conn = get_db_connection()
            if conn:
                cursor = conn.cursor()
                try:
                    cursor.execute("SELECT SUM(quantity) FROM cart WHERE user_id = %s", (session['user_id'],))
                    result = cursor.fetchone()
                    cart_count = result[0] if result[0] else 0
                except Exception as e:
                    print(f"Lỗi khi lấy số lượng giỏ hàng: {e}")
                finally:
                    cursor.close()
                    conn.close()
        return {'shop_name': 'Glow Beauty', 'cart_count': cart_count}

    return app