from flask import Blueprint, render_template, redirect, url_for, request, flash, session
from app import get_db_connection

# Import blueprints from submodules
from .auth import auth_bp
from .products import products_bp

# Khởi tạo Blueprint cho phần giỏ hàng
cart_bp = Blueprint('cart', __name__)

@cart_bp.route('/cart')
def index():
    """Hiển thị danh sách sản phẩm trong giỏ hàng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để xem giỏ hàng.', 'warning')
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Lấy thông tin sản phẩm trong giỏ hàng từ database
        query = """
            SELECT c.cart_id, p.product_id, p.product_name, p.price, p.thumbnail, c.quantity 
            FROM cart c 
            JOIN products p ON c.product_id = p.product_id 
            WHERE c.user_id = %s
        """
        cursor.execute(query, (user_id,))
        cart_items = cursor.fetchall()
        
        # Tính tổng tiền
        total_price = sum(item['price'] * item['quantity'] for item in cart_items)
        
        return render_template('cart.html', items=cart_items, total=total_price)
    except Exception as e:
        flash(f'Lỗi khi tải giỏ hàng: {str(e)}', 'danger')
        return redirect(url_for('products.index'))
    finally:
        cursor.close()
        conn.close()

@cart_bp.route('/cart/add/<int:product_id>', methods=['POST'])
def add(product_id):
    """Thêm sản phẩm vào giỏ hàng hoặc tăng số lượng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để thêm sản phẩm vào giỏ hàng.', 'warning')
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    quantity = int(request.form.get('quantity', 1))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Kiểm tra sản phẩm đã tồn tại trong giỏ hàng chưa
        cursor.execute("SELECT cart_id, quantity FROM cart WHERE user_id = %s AND product_id = %s", (user_id, product_id))
        item = cursor.fetchone()
        
        if item:
            # Nếu có rồi thì cập nhật số lượng
            new_quantity = item['quantity'] + quantity
            cursor.execute("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_quantity, item['cart_id']))
        else:
            # Nếu chưa có thì thêm mới
            cursor.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)", (user_id, product_id, quantity))
        
        conn.commit()
        flash('Đã thêm sản phẩm vào giỏ hàng thành công!', 'success')
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'danger')
    finally:
        cursor.close()
        conn.close()
        
    return redirect(url_for('cart.index'))

@cart_bp.route('/cart/remove/<int:cart_id>')
def remove(cart_id):
    """Xóa sản phẩm khỏi giỏ hàng"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("DELETE FROM cart WHERE cart_id = %s AND user_id = %s", (cart_id, session['user_id']))
        conn.commit()
        flash('Đã xóa sản phẩm khỏi giỏ hàng.', 'info')
    except Exception as e:
        flash(f'Lỗi khi xóa: {str(e)}', 'danger')
    finally:
        cursor.close()
        conn.close()
        
    return redirect(url_for('cart.index'))