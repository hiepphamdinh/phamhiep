from flask import Flask
import mysql.connector
from config import Config

# Đây là file "init.py" nằm trực tiếp trong thư mục app/ theo ảnh của bạn.
# Nó chứa logic khởi tạo Flask app và cấu hình kết nối Database.

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Đăng ký các Blueprint từ thư mục routes
    from app.routes import auth_bp, products_bp, cart_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(cart_bp)

    return app

def get_db_connection():
    """Hàm tạo kết nối đến MySQL để sử dụng trong toàn bộ ứng dụng"""
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        database=Config.MYSQL_DB
    )
    return conn