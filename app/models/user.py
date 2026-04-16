from app import get_db_connection
import datetime

class User:
    def __init__(self, user_data):
        """
        Khởi tạo đối tượng User từ dữ liệu dictionary trả về từ database
        """
        self.user_id = user_data.get('user_id')
        self.username = user_data.get('username')
        self.email = user_data.get('email')
        self.full_name = user_data.get('full_name')
        self.role_id = user_data.get('role_id')
        self.last_login = user_data.get('last_login')

    @staticmethod
    def get_by_username(username):
        """
        Tìm kiếm thông tin người dùng dựa trên tên đăng nhập
        """
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            query = "SELECT * FROM users WHERE username = %s"
            cursor.execute(query, (username,))
            user_data = cursor.fetchone()
            return user_data
        except Exception as e:
            print(f"Lỗi khi tìm người dùng: {e}")
            return None
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def create(username, password_hash, email, full_name, role_id=2):
        """
        Thêm một người dùng mới vào cơ sở dữ liệu (mặc định role_id=2 cho khách hàng)
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            query = """
                INSERT INTO users (username, password_hash, email, full_name, role_id)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (username, password_hash, email, full_name, role_id))
            conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Lỗi khi đăng ký người dùng: {e}")
            return None
        finally:
            cursor.close()
            conn.close()

    @staticmethod
    def update_login_timestamp(user_id):
        """
        Cập nhật thời gian đăng nhập cuối cùng của người dùng
        """
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            query = "UPDATE users SET last_login = %s WHERE user_id = %s"
            cursor.execute(query, (datetime.datetime.now(), user_id))
            conn.commit()
            return True
        except Exception as e:
            print(f"Lỗi khi cập nhật thời gian đăng nhập: {e}")
            return False
        finally:
            cursor.close()
            conn.close()