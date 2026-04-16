import os
from dotenv import load_dotenv

# Load các biến môi trường từ file .env
# Việc này giúp bảo mật thông tin như mật khẩu Database và Secret Key
load_dotenv()

class Config:
    """
    Lớp cấu hình chính của ứng dụng.
    Sử dụng os.environ.get để lấy giá trị từ .env, 
    nếu không tìm thấy sẽ dùng giá trị mặc định (fallback).
    """
    
    # Secret Key dùng để bảo mật Session và Cookie
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'glow-beauty-secret-2024-fallback'
    
    # Cấu hình kết nối MySQL
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'Hiep@2004'
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'shopmipham'
    
    # Cấu hình Upload (nếu bạn cần xử lý tải lên hình ảnh sản phẩm)
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'app/static/uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # Giới hạn kích thước file upload là 16MB