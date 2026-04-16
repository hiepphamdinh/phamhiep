from datetime import datetime
from flask import Blueprint, jsonify, render_template, redirect, url_for, request, flash, session, current_app
from app import get_db_connection

# Khởi tạo Blueprint cho phần giỏ hàng
cart_bp = Blueprint('cart', __name__)


def get_cart_items_for_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT c.cart_id, p.product_id, p.product_name, p.price, p.discount_price, p.thumbnail, c.quantity 
            FROM cart c 
            JOIN products p ON c.product_id = p.product_id 
            WHERE c.user_id = %s
        """, (user_id,))
        items = cursor.fetchall()
        return items
    finally:
        cursor.close()
        conn.close()


def enrich_cart_items(cart_items):
    total_price = 0
    total_quantity = 0
    for item in cart_items:
        unit_price = item['discount_price'] if item.get('discount_price') else item['price']
        item['display_price'] = unit_price
        item['subtotal'] = unit_price * item['quantity']
        total_price += item['subtotal']
        total_quantity += item['quantity']
    return total_price, total_quantity


def get_coupon_by_code(code):
    if not code:
        return None

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT * FROM coupons WHERE code = %s AND active = TRUE LIMIT 1",
            (code,)
        )
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def coupon_used_by_user(coupon_id, user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT COUNT(*) FROM coupon_uses WHERE coupon_id = %s AND user_id = %s",
            (coupon_id, user_id)
        )
        return cursor.fetchone()[0] > 0
    finally:
        cursor.close()
        conn.close()


def record_coupon_use(coupon_id, user_id, order_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO coupon_uses (coupon_id, user_id, order_id) VALUES (%s, %s, %s)",
            (coupon_id, user_id, order_id)
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def calculate_coupon_discount(subtotal, total_quantity, coupon, user_id=None):
    if not coupon:
        return 0, 'Mã khuyến mãi không hợp lệ.'

    if coupon.get('expires_at') and coupon['expires_at'] is not None:
        if isinstance(coupon['expires_at'], str):
            coupon_expire = datetime.fromisoformat(coupon['expires_at'])
        else:
            coupon_expire = coupon['expires_at']
        if coupon_expire < datetime.now():
            return 0, 'Mã khuyến mãi đã hết hạn.'

    if coupon.get('min_total') and subtotal < float(coupon['min_total']):
        return 0, f'Mã này chỉ áp dụng cho đơn hàng từ {int(coupon["min_total"]):,}đ.'

    if coupon.get('min_quantity') and total_quantity < coupon['min_quantity']:
        return 0, f'Mã này chỉ áp dụng cho đơn hàng có tối thiểu {coupon["min_quantity"]} sản phẩm.'

    if coupon.get('one_time_use') and user_id and coupon_used_by_user(coupon['coupon_id'], user_id):
        return 0, 'Mã này chỉ được sử dụng một lần cho mỗi khách hàng.'

    if coupon.get('uses_limit') is not None:
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT COUNT(*) FROM coupon_uses WHERE coupon_id = %s", (coupon['coupon_id'],))
            if cursor.fetchone()[0] >= coupon['uses_limit']:
                return 0, 'Mã này đã hết lượt sử dụng.'
        finally:
            cursor.close()
            conn.close()

    if coupon['coupon_type'] == 'percent':
        discount = subtotal * float(coupon['value']) / 100
        if coupon.get('max_discount'):
            discount = min(discount, float(coupon['max_discount']))
    else:
        discount = float(coupon['value'])

    return int(discount), None

def get_order_for_tracking(order_id, user_id=None, email=None):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        query = """
            SELECT o.*, os.status_name, u.full_name, u.email
            FROM orders o
            LEFT JOIN order_statuses os ON o.status_id = os.status_id
            LEFT JOIN users u ON o.user_id = u.user_id
            WHERE o.order_id = %s
        """
        params = [order_id]
        if user_id:
            query += " AND o.user_id = %s"
            params.append(user_id)
        elif email:
            query += " AND u.email = %s"
            params.append(email)
        else:
            return None

        cursor.execute(query, tuple(params))
        return cursor.fetchone()
    finally:
        cursor.close()
        conn.close()


def get_order_items(order_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT oi.*, p.product_name, p.thumbnail
            FROM order_items oi
            JOIN products p ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
        """, (order_id,))
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()


def get_order_statuses():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute("SELECT status_id, status_name FROM order_statuses ORDER BY status_id")
        return cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

def validate_coupon_code(code, user_id, subtotal, total_quantity):
    if not code:
        return 0, False, 'Vui lòng nhập mã giảm giá.'

    coupon = get_coupon_by_code(code)
    if not coupon:
        return 0, False, 'Mã khuyến mãi không hợp lệ hoặc đã bị vô hiệu.'

    discount_amount, coupon_error = calculate_coupon_discount(subtotal, total_quantity, coupon, user_id)
    if coupon_error:
        return 0, False, coupon_error

    return discount_amount, True, f'Mã giảm giá hợp lệ, bạn tiết kiệm được {discount_amount:,}đ.'

@cart_bp.route('')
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
            SELECT c.cart_id, p.product_id, p.product_name, p.price, p.discount_price, p.thumbnail, c.quantity 
            FROM cart c 
            JOIN products p ON c.product_id = p.product_id 
            WHERE c.user_id = %s
        """
        cursor.execute(query, (user_id,))
        cart_items = cursor.fetchall()
        
        # Tính tổng tiền
        total_price = 0
        for item in cart_items:
            unit_price = item['discount_price'] if item.get('discount_price') else item['price']
            item['display_price'] = unit_price
            item['subtotal'] = unit_price * item['quantity']
            total_price += item['subtotal']
        
        return render_template('cart.html', items=cart_items, total=total_price)
    except Exception as e:
        flash(f'Lỗi khi tải giỏ hàng: {str(e)}', 'danger')
        return redirect(url_for('products.index'))
    finally:
        cursor.close()
        conn.close()

@cart_bp.route('/add/<int:product_id>', methods=['POST'])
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
        # Kiểm tra tồn kho sản phẩm
        cursor.execute("SELECT stock_quantity FROM products WHERE product_id = %s", (product_id,))
        product_stock = cursor.fetchone()
        if not product_stock or product_stock['stock_quantity'] < 1:
            flash('Sản phẩm hiện đã hết hàng.', 'danger')
            return redirect(url_for('products.index'))

        # Kiểm tra sản phẩm đã tồn tại trong giỏ hàng chưa
        cursor.execute("SELECT cart_id, quantity FROM cart WHERE user_id = %s AND product_id = %s", (user_id, product_id))
        item = cursor.fetchone()
        
        if item:
            # Nếu có rồi thì cập nhật số lượng, không vượt quá tồn kho
            new_quantity = item['quantity'] + quantity
            if new_quantity > product_stock['stock_quantity']:
                flash(f"Chỉ còn {product_stock['stock_quantity']} sản phẩm trong kho. Vui lòng giảm số lượng.", 'danger')
                return redirect(url_for('cart.index'))
            cursor.execute("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_quantity, item['cart_id']))
        else:
            if quantity > product_stock['stock_quantity']:
                flash(f"Chỉ còn {product_stock['stock_quantity']} sản phẩm trong kho. Vui lòng giảm số lượng.", 'danger')
                return redirect(url_for('products.index'))
            cursor.execute("INSERT INTO cart (user_id, product_id, quantity) VALUES (%s, %s, %s)", (user_id, product_id, quantity))
        
        conn.commit()
        flash('Đã thêm sản phẩm vào giỏ hàng thành công!', 'success')
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'danger')
    finally:
        cursor.close()
        conn.close()
        
    return redirect(url_for('cart.index'))

@cart_bp.route('/remove/<int:cart_id>')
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

@cart_bp.route('/update/<int:cart_id>', methods=['POST'])
def update_quantity(cart_id):
    """Cập nhật số lượng sản phẩm trong giỏ hàng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để cập nhật giỏ hàng.', 'warning')
        return redirect(url_for('auth.login'))
    
    change = int(request.form.get('change', 0))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT c.cart_id, c.quantity, p.stock_quantity FROM cart c JOIN products p ON c.product_id = p.product_id WHERE c.cart_id = %s AND c.user_id = %s", (cart_id, session['user_id']))
        item = cursor.fetchone()
        if not item:
            flash('Sản phẩm không tồn tại trong giỏ hàng.', 'danger')
            return redirect(url_for('cart.index'))
        
        new_quantity = item['quantity'] + change
        if new_quantity <= 0:
            cursor.execute("DELETE FROM cart WHERE cart_id = %s AND user_id = %s", (cart_id, session['user_id']))
            flash('Đã xóa sản phẩm khỏi giỏ hàng.', 'info')
        else:
            if new_quantity > item['stock_quantity']:
                flash(f"Chỉ còn {item['stock_quantity']} sản phẩm trong kho. Vui lòng giảm số lượng.", 'danger')
                return redirect(url_for('cart.index'))
            cursor.execute("UPDATE cart SET quantity = %s WHERE cart_id = %s", (new_quantity, cart_id))
            flash('Số lượng giỏ hàng đã được cập nhật.', 'success')
        conn.commit()
    except Exception as e:
        conn.rollback()
        flash(f'Lỗi khi cập nhật giỏ hàng: {str(e)}', 'danger')
    finally:
        cursor.close()
        conn.close()
    
    return redirect(url_for('cart.index'))

@cart_bp.route('/validate-coupon')
def validate_coupon():
    if 'user_id' not in session:
        return jsonify({
            'valid': False,
            'message': 'Vui lòng đăng nhập để sử dụng mã giảm giá.',
            'discount_amount': 0,
            'final_total': 0
        }), 401

    coupon_code = request.args.get('code', '').strip().upper()
    cart_items = get_cart_items_for_user(session['user_id'])
    if not cart_items:
        return jsonify({
            'valid': False,
            'message': 'Giỏ hàng của bạn hiện đang trống.',
            'discount_amount': 0,
            'final_total': 0
        })

    subtotal, total_quantity = enrich_cart_items(cart_items)
    discount_amount, valid, message = validate_coupon_code(coupon_code, session['user_id'], subtotal, total_quantity)
    return jsonify({
        'valid': valid,
        'message': message,
        'discount_amount': discount_amount,
        'final_total': subtotal - discount_amount,
        'subtotal': subtotal
    })

@cart_bp.route('/track-order', methods=['GET', 'POST'])
def track_order():
    """Cho phép khách hàng tra cứu trạng thái đơn hàng."""
    order = None
    statuses = []
    search_order_id = request.args.get('order_id', '').strip()
    search_email = ''

    if 'user_id' in session:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute('SELECT email FROM users WHERE user_id = %s', (session['user_id'],))
            user_row = cursor.fetchone()
            search_email = user_row['email'] if user_row else ''
        finally:
            cursor.close()
            conn.close()

    if request.method == 'POST':
        search_order_id = request.form.get('order_id', '').strip()
        search_email = request.form.get('email', '').strip()

        if not search_order_id or not search_order_id.isdigit():
            flash('Vui lòng nhập mã đơn hàng hợp lệ.', 'danger')
        else:
            if 'user_id' in session:
                order = get_order_for_tracking(int(search_order_id), user_id=session['user_id'])
            else:
                if not search_email:
                    flash('Vui lòng nhập địa chỉ email để xác nhận đơn hàng.', 'danger')
                else:
                    order = get_order_for_tracking(int(search_order_id), email=search_email)

        if order:
            statuses = get_order_statuses()
            return render_template('track_order.html', order=order, statuses=statuses, search_order_id=search_order_id, email=search_email)

        flash('Không tìm thấy đơn hàng. Vui lòng kiểm tra lại mã đơn hàng và email.', 'danger')

    elif request.method == 'GET' and search_order_id.isdigit() and 'user_id' in session:
        order = get_order_for_tracking(int(search_order_id), user_id=session['user_id'])
        if order:
            statuses = get_order_statuses()
            return render_template('track_order.html', order=order, statuses=statuses, search_order_id=search_order_id, email=search_email)

    return render_template('track_order.html', order=order, statuses=statuses, search_order_id=search_order_id, email=search_email)


@cart_bp.route('/order/<int:order_id>')
def order_detail(order_id):
    """Hiển thị chi tiết một đơn hàng của người dùng."""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để xem chi tiết đơn hàng.', 'warning')
        return redirect(url_for('auth.login'))

    order = get_order_for_tracking(order_id, user_id=session['user_id'])
    if not order:
        flash('Không tìm thấy đơn hàng của bạn.', 'danger')
        return redirect(url_for('auth.profile'))

    items = get_order_items(order_id)
    statuses = get_order_statuses()
    return render_template('order_detail.html', order=order, items=items, statuses=statuses)


@cart_bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    """Xử lý thanh toán và tạo đơn hàng"""
    if 'user_id' not in session:
        flash('Vui lòng đăng nhập để thanh toán.', 'warning')
        return redirect(url_for('auth.login'))
    
    user_id = session['user_id']
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if request.method == 'GET':
        # Hiển thị form thanh toán
        try:
            # Lấy thông tin giỏ hàng
            query = """
                SELECT c.cart_id, p.product_id, p.product_name, p.price, p.discount_price, p.thumbnail, c.quantity 
                FROM cart c 
                JOIN products p ON c.product_id = p.product_id 
                WHERE c.user_id = %s
            """
            cursor.execute(query, (user_id,))
            cart_items = cursor.fetchall()
            
            if not cart_items:
                flash('Giỏ hàng của bạn trống!', 'warning')
                return redirect(url_for('cart.index'))
            
            total_price, total_quantity = enrich_cart_items(cart_items)
            
            # Lấy thông tin người dùng để điền vào form
            cursor.execute('SELECT * FROM users WHERE user_id = %s', (user_id,))
            user = cursor.fetchone()
            
            return render_template('checkout.html', items=cart_items, total=total_price, user=user, coupon_code='', discount_amount=0, final_total=total_price)
        except Exception as e:
            flash(f'Lỗi khi tải thông tin thanh toán: {str(e)}', 'danger')
            return redirect(url_for('cart.index'))
        finally:
            cursor.close()
            conn.close()
    
    elif request.method == 'POST':
        # Xử lý thanh toán
        current_app.logger.debug('Checkout POST form data: %s', request.form.to_dict())
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        shipping_address = request.form.get('shipping_address')
        payment_method = request.form.get('payment_method', 'COD')
        note = request.form.get('note', '')
        
        if not shipping_address:
            flash('Vui lòng nhập địa chỉ giao hàng.', 'danger')
            return redirect(url_for('cart.checkout'))
        
        try:
            cursor.execute("SELECT COUNT(*) AS cart_count FROM cart WHERE user_id = %s", (user_id,))
            cart_count_row = cursor.fetchone()
            if not cart_count_row or cart_count_row.get('cart_count', 0) == 0:
                flash('Giỏ hàng của bạn trống!', 'warning')
                return redirect(url_for('cart.index'))
            
            # Lấy tất cả sản phẩm trong giỏ hàng cùng tồn kho hiện tại
            cursor.execute("""
                SELECT c.cart_id, p.product_id, p.product_name, p.price, p.discount_price, p.stock_quantity, c.quantity 
                FROM cart c 
                JOIN products p ON c.product_id = p.product_id 
                WHERE c.user_id = %s
            """, (user_id,))
            cart_items = cursor.fetchall()
            
            # Kiểm tra tồn kho
            for item in cart_items:
                if item['quantity'] > item['stock_quantity']:
                    flash(f"Sản phẩm '{item['product_name']}' chỉ còn {item['stock_quantity']} sản phẩm trong kho.", 'danger')
                    return redirect(url_for('cart.index'))
            
            # Lấy thông tin người dùng để điền vào form
            cursor.execute('SELECT * FROM users WHERE user_id = %s', (user_id,))
            user = cursor.fetchone()

            # Cập nhật lại thông tin người nhận nếu có
            update_fields = []
            update_params = []
            if full_name:
                update_fields.append('full_name = %s')
                update_params.append(full_name)
            if phone:
                update_fields.append('phone = %s')
                update_params.append(phone)
            if shipping_address:
                update_fields.append('address = %s')
                update_params.append(shipping_address)
            if update_fields:
                update_params.append(user_id)
                cursor.execute(
                    f"UPDATE users SET {', '.join(update_fields)} WHERE user_id = %s",
                    tuple(update_params)
                )

            # Làm mới dữ liệu người dùng để hiển thị lại nếu cần
            if update_fields:
                cursor.execute('SELECT * FROM users WHERE user_id = %s', (user_id,))
                user = cursor.fetchone()

            # Tính tổng tiền
            total_amount, total_quantity = enrich_cart_items(cart_items)
            coupon_code = request.form.get('coupon_code', '').strip().upper()
            discount_amount, valid_coupon, coupon_message = validate_coupon_code(coupon_code, user_id, total_amount, total_quantity)

            if coupon_code and not valid_coupon:
                flash(coupon_message, 'danger')
                cursor.close()
                conn.close()
                return render_template('checkout.html', items=cart_items, total=total_amount, user=user, coupon_code=coupon_code, discount_amount=0, final_total=total_amount)

            final_total = total_amount - discount_amount
            
            # Lấy status_id cho trạng thái "Chờ xác nhận" (mặc định là 1)
            cursor.execute("SELECT status_id FROM order_statuses WHERE status_name = 'Chờ xác nhận' LIMIT 1")
            status_row = cursor.fetchone()
            if status_row and status_row.get('status_id'):
                status_id = status_row['status_id']
            else:
                cursor.execute("SELECT status_id FROM order_statuses LIMIT 1")
                fallback_status = cursor.fetchone()
                status_id = fallback_status['status_id'] if fallback_status and fallback_status.get('status_id') else 1
            
            # Ghi chú mã giảm giá nếu có
            if coupon_code:
                note = (note or '') + f' | Mã khuyến mãi: {coupon_code}'

            coupon_id = None
            if coupon_code:
                coupon = get_coupon_by_code(coupon_code)
                coupon_id = coupon['coupon_id'] if coupon else None

            # Tạo đơn hàng
            insert_order = """
                INSERT INTO orders (user_id, total_amount, status_id, coupon_id, shipping_address, payment_method, note)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(insert_order, (user_id, final_total, status_id, coupon_id, shipping_address, payment_method, note))
            conn.commit()
            
            order_id = cursor.lastrowid
            if not order_id:
                raise Exception('Không tạo được đơn hàng. Vui lòng thử lại.')
            
            # Thêm lịch sử sử dụng mã giảm giá nếu có
            if coupon_id:
                record_coupon_use(coupon_id, user_id, order_id)

            # Thêm chi tiết đơn hàng và cập nhật tồn kho
            for item in cart_items:
                insert_item = """
                    INSERT INTO order_items (order_id, product_id, quantity, price_at_time)
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(insert_item, (order_id, item['product_id'], item['quantity'], item['display_price']))
                cursor.execute(
                    "UPDATE products SET stock_quantity = stock_quantity - %s WHERE product_id = %s AND stock_quantity >= %s",
                    (item['quantity'], item['product_id'], item['quantity'])
                )
                if cursor.rowcount == 0:
                    raise Exception(f"Không đủ tồn kho cho sản phẩm {item['product_name']}.")
            conn.commit()
            
            # Xóa giỏ hàng
            cursor.execute("DELETE FROM cart WHERE user_id = %s", (user_id,))
            conn.commit()
            
            flash(f'Đặt hàng thành công! Mã đơn hàng: {order_id}', 'success')
            return redirect(url_for('cart.order_success', order_id=order_id))
        except Exception as e:
            conn.rollback()
            current_app.logger.exception('Lỗi khi tạo đơn hàng: %s', e)
            flash(f'Lỗi khi đặt hàng: {str(e)}', 'danger')
            return redirect(url_for('cart.checkout'))
        finally:
            cursor.close()
            conn.close()

@cart_bp.route('/order-success/<int:order_id>')
def order_success(order_id):
    """Hiển thị trang xác nhận đơn hàng"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        cursor.execute("""
            SELECT o.*, os.status_name, u.full_name, u.email
            FROM orders o
            LEFT JOIN order_statuses os ON o.status_id = os.status_id
            LEFT JOIN users u ON o.user_id = u.user_id
            WHERE o.order_id = %s AND o.user_id = %s
        """, (order_id, session['user_id']))
        order = cursor.fetchone()
        
        if not order:
            flash('Đơn hàng không tồn tại.', 'danger')
            return redirect(url_for('cart.index'))
        
        # Lấy chi tiết đơn hàng
        cursor.execute("""
            SELECT oi.*, p.product_name, p.thumbnail
            FROM order_items oi
            JOIN products p ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
        """, (order_id,))
        items = cursor.fetchall()
        
        return render_template('order_success.html', order=order, items=items)
    except Exception as e:
        flash(f'Lỗi khi tải đơn hàng: {str(e)}', 'danger')
        return redirect(url_for('cart.index'))
    finally:
        cursor.close()
        conn.close()
