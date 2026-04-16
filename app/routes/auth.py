from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import bcrypt
from app import get_db_connection
from app.models.user import User
import datetime

# Khởi tạo Blueprint cho phần xác thực
auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Xử lý đăng ký tài khoản mới"""
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Mật khẩu và xác nhận mật khẩu không khớp.', 'danger')
            return redirect(url_for('auth.register'))

        # Kiểm tra xem tên đăng nhập đã tồn tại chưa
        if User.get_by_username(username):
            flash('Tên đăng nhập đã tồn tại. Vui lòng chọn tên khác.', 'danger')
            return redirect(url_for('auth.register'))
            
        # Mã hóa mật khẩu an toàn
        hashed_pw = generate_password_hash(password)
        
        # Tạo người dùng mới thông qua Model User
        user_id = User.create(username, hashed_pw, email, full_name)
        
        if user_id:
            flash('Đăng ký tài khoản thành công! Bây giờ bạn có thể đăng nhập.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Đã xảy ra lỗi trong quá trình đăng ký. Vui lòng thử lại.', 'danger')
            
    return render_template('auth/register.html')

@auth_bp.route('/profile')
def profile():
    """Hiển thị trang cá nhân và lịch sử đơn hàng của khách hàng."""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để truy cập trang cá nhân.', 'warning')
        return redirect(url_for('auth.login'))

    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT user_id, username, full_name, email, last_login FROM users WHERE user_id = %s', (user_id,))
        user = cursor.fetchone()
        if not user:
            flash('Không tìm thấy thông tin người dùng.', 'danger')
            return redirect(url_for('products.index'))

        cursor.execute(
            '''
            SELECT o.order_id, o.total_amount, o.order_date, o.payment_method, o.shipping_address, os.status_name
            FROM orders o
            LEFT JOIN order_statuses os ON o.status_id = os.status_id
            WHERE o.user_id = %s
            ORDER BY o.order_date DESC
            ''',
            (user_id,)
        )
        orders = cursor.fetchall() or []
        total_orders = len(orders)
        total_spent = sum(float(order['total_amount'] or 0) for order in orders)

        return render_template('profile.html', user=user, orders=orders, total_orders=total_orders, total_spent=total_spent)
    except Exception as e:
        flash(f'Lỗi khi tải trang cá nhân: {str(e)}', 'danger')
        return redirect(url_for('products.index'))
    finally:
        cursor.close()
        conn.close()

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Xử lý đăng nhập người dùng"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Tìm thông tin người dùng từ database
        user_data = User.get_by_username(username)

        def verify_password(stored_hash, raw_password):
            if not stored_hash:
                return False
            if isinstance(stored_hash, str) and stored_hash.startswith(('$2a$', '$2b$', '$2y$')):
                try:
                    return bcrypt.checkpw(raw_password.encode('utf-8'), stored_hash.encode('utf-8'))
                except ValueError:
                    return False
            try:
                return check_password_hash(stored_hash, raw_password)
            except ValueError:
                return False

        if user_data and verify_password(user_data['password_hash'], password):
            # Lưu thông tin vào session sau khi đăng nhập thành công
            session.clear()
            session['user_id'] = user_data['user_id']
            session['username'] = user_data['username']
            session['full_name'] = user_data.get('full_name')
            session['role_id'] = user_data['role_id']
            
            # Cập nhật thời gian đăng nhập cuối cùng
            User.update_login_timestamp(user_data['user_id'])
            
            flash(f"Chào mừng {user_data.get('full_name', user_data['username'])} quay trở lại!", 'success')
            return redirect(url_for('products.index'))
        else:
            flash('Tên đăng nhập hoặc mật khẩu không chính xác.', 'danger')
            
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    """Xử lý đăng xuất và xóa session"""
    session.clear()
    flash('Bạn đã đăng xuất khỏi hệ thống.', 'info')
    return redirect(url_for('products.index'))