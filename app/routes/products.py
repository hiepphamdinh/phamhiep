import os
from flask import Blueprint, render_template, abort, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from app import get_db_connection
from config import Config

# Khởi tạo Blueprint cho phần sản phẩm
products_bp = Blueprint('products', __name__)

ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def admin_required():
    if not session.get('user_id'):
        flash('Bạn cần đăng nhập bằng tài khoản admin để truy cập trang này.', 'danger')
        return False
    if session.get('role_id') != 1:
        flash('Bạn không có quyền truy cập. Chỉ admin mới sử dụng chức năng này.', 'danger')
        return False
    return True


def save_thumbnail(file):
    if file and file.filename != '' and allowed_file(file.filename):
        upload_folder = Config.UPLOAD_FOLDER
        base_upload_folder = os.path.dirname(upload_folder)
        folder_name = os.path.basename(upload_folder)

        # Nếu thư mục uploads đã tồn tại dưới dạng file, tìm tên mới
        counter = 0
        while os.path.exists(upload_folder):
            if os.path.isdir(upload_folder):
                break  # Thư mục đã tồn tại, dùng luôn
            else:
                # Là file, tăng counter để tạo tên mới
                counter += 1
                folder_name = f'uploads_{counter}'
                upload_folder = os.path.join(base_upload_folder, folder_name)

        # Tạo thư mục nếu chưa tồn tại
        os.makedirs(upload_folder, exist_ok=True)

        filename = secure_filename(file.filename)
        save_path = os.path.join(upload_folder, filename)
        file.save(save_path)
        return f'{folder_name}/{filename}'
    return None


def remove_thumbnail_file(thumbnail_path):
    if not thumbnail_path:
        return

    # Xử lý đường dẫn như uploads/filename.jpg hoặc uploads_1/filename.jpg
    if '/' in thumbnail_path:
        folder_name, filename = thumbnail_path.split('/', 1)
        file_path = os.path.join(os.path.dirname(Config.UPLOAD_FOLDER), folder_name, filename)
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"Không xóa được file thumbnail: {e}")


@products_bp.route('/')
def index():
    """Trang chủ: Hiển thị giao diện landing page và các sản phẩm nổi bật."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Truy vấn sản phẩm nổi bật để hiển thị ở slider
        featured_query = '''
            SELECT p.*, b.brand_name, c.category_name
            FROM products p
            LEFT JOIN brands b ON p.brand_id = b.brand_id
            LEFT JOIN categories c ON p.category_id = c.category_id
            WHERE p.is_featured = 1
            ORDER BY p.created_at DESC
            LIMIT 10
        '''
        cursor.execute(featured_query)
        featured_products = cursor.fetchall()

        if not featured_products:
            cursor.execute("SELECT * FROM products ORDER BY created_at DESC LIMIT 10")
            featured_products = cursor.fetchall()

        return render_template('index.html', featured_products=featured_products)
    except Exception as e:
        print(f"Lỗi khi lấy danh sách sản phẩm: {e}")
        return render_template('index.html', featured_products=[])
    finally:
        cursor.close()
        conn.close()


@products_bp.route('/products')
def all_products():
    """Trang sản phẩm: hiển thị toàn bộ danh sách sản phẩm."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = "SELECT * FROM products ORDER BY created_at DESC"
        cursor.execute(query)
        products = cursor.fetchall()
        return render_template('products.html', products=products)
    except Exception as e:
        print(f"Lỗi khi lấy danh sách sản phẩm toàn bộ: {e}")
        return render_template('products.html', products=[])
    finally:
        cursor.close()
        conn.close()

@products_bp.route('/product/<int:id>')
def detail(id):
    """Trang chi tiết: Hiển thị thông tin cụ thể của một sản phẩm"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        # Truy vấn sản phẩm theo ID kèm tên danh mục và thương hiệu
        query = '''
            SELECT p.*, b.brand_name, c.category_name
            FROM products p
            LEFT JOIN brands b ON p.brand_id = b.brand_id
            LEFT JOIN categories c ON p.category_id = c.category_id
            WHERE p.product_id = %s
        '''
        cursor.execute(query, (id,))
        product = cursor.fetchone()
        
        if not product:
            # Nếu không tìm thấy sản phẩm, trả về lỗi 404
            abort(404)
            
        # Truy vấn các sản phẩm liên quan trong cùng danh mục, không bao gồm sản phẩm hiện tại
        related_products = []
        if product.get('category_id'):
            related_query = '''
                SELECT p.*, b.brand_name, c.category_name
                FROM products p
                LEFT JOIN brands b ON p.brand_id = b.brand_id
                LEFT JOIN categories c ON p.category_id = c.category_id
                WHERE p.category_id = %s AND p.product_id != %s
                ORDER BY RAND()
                LIMIT 4
            '''
            cursor.execute(related_query, (product['category_id'], id))
            related_products = cursor.fetchall()

        if not related_products:
            cursor.execute('''
                SELECT p.*, b.brand_name, c.category_name
                FROM products p
                LEFT JOIN brands b ON p.brand_id = b.brand_id
                LEFT JOIN categories c ON p.category_id = c.category_id
                WHERE p.product_id != %s
                ORDER BY RAND()
                LIMIT 4
            ''', (id,))
            related_products = cursor.fetchall()

        return render_template('product_detail.html', product=product, related_products=related_products)
    except Exception as e:
        print(f"Lỗi khi lấy chi tiết sản phẩm: {e}")
        abort(500)
    finally:
        cursor.close()
        conn.close()

@products_bp.route('/brands')
def brands():
    """Hiển thị danh sách thương hiệu"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = "SELECT * FROM brands ORDER BY brand_name ASC"
        cursor.execute(query)
        brands = cursor.fetchall()
        return render_template('brands.html', brands=brands)
    except Exception as e:
        print(f"Lỗi khi lấy danh sách thương hiệu: {e}")
        return render_template('brands.html', brands=[])
    finally:
        cursor.close()
        conn.close()

@products_bp.route('/admin/products/add', methods=['GET', 'POST'])
def add():
    """Thêm sản phẩm mới vào hệ thống"""
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối với database để thêm sản phẩm.', 'danger')
        return redirect(url_for('products.index'))

    cursor = conn.cursor(dictionary=True)
    categories = []
    brands = []
    try:
        cursor.execute('SELECT category_id, category_name FROM categories ORDER BY category_name ASC')
        categories = cursor.fetchall()
    except Exception:
        categories = []
    try:
        cursor.execute('SELECT brand_id, brand_name FROM brands ORDER BY brand_name ASC')
        brands = cursor.fetchall()
    except Exception:
        brands = []

    if request.method == 'POST':
        name = request.form.get('product_name')
        description = request.form.get('description')
        price = request.form.get('price')
        discount_price = request.form.get('discount_price')
        stock_quantity = request.form.get('stock_quantity')
        category_id = request.form.get('category_id')
        brand_id = request.form.get('brand_id')
        thumbnail_file = request.files.get('thumbnail')

        if not name or not price or not stock_quantity:
            flash('Vui lòng điền đủ tên sản phẩm, giá và số lượng.', 'danger')
            return render_template('add_product.html', categories=categories, brands=brands)

        try:
            price_value = float(price)
            stock_value = int(stock_quantity)
            discount_value = float(discount_price) if discount_price else None
        except ValueError:
            flash('Giá, giá khuyến mãi và số lượng phải là số hợp lệ.', 'danger')
            return render_template('add_product.html', categories=categories, brands=brands)

        thumbnail = None
        if thumbnail_file and thumbnail_file.filename:
            if allowed_file(thumbnail_file.filename):
                try:
                    thumbnail = save_thumbnail(thumbnail_file)
                except FileExistsError as err:
                    flash(str(err), 'danger')
                    return render_template('add_product.html', categories=categories, brands=brands)
            else:
                flash('Chỉ cho phép tải lên ảnh PNG, JPG, JPEG, GIF, WEBP.', 'danger')
                return render_template('add_product.html', categories=categories, brands=brands)

        try:
            insert_query = '''
                INSERT INTO products (product_name, description, price, discount_price, stock_quantity, category_id, brand_id, thumbnail)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            '''
            cursor.execute(insert_query, (
                name,
                description,
                price_value,
                discount_value,
                stock_value,
                int(category_id) if category_id else None,
                int(brand_id) if brand_id else None,
                thumbnail
            ))
            conn.commit()
            flash('Thêm sản phẩm thành công!', 'success')
            return redirect(url_for('products.admin_products'))
        except Exception as e:
            print(f"Lỗi khi thêm sản phẩm: {e}")
            flash('Đã xảy ra lỗi khi thêm sản phẩm. Vui lòng thử lại.', 'danger')

    return render_template('add_product.html', categories=categories, brands=brands)


@products_bp.route('/admin/products/<int:id>/edit', methods=['GET', 'POST'])
def edit(id):
    """Chỉnh sửa sản phẩm"""
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối với database để lấy thông tin sản phẩm.', 'danger')
        return redirect(url_for('products.admin_products'))

    cursor = conn.cursor(dictionary=True)
    product = None
    categories = []
    brands = []
    try:
        cursor.execute('SELECT category_id, category_name FROM categories ORDER BY category_name ASC')
        categories = cursor.fetchall()
    except Exception:
        categories = []
    try:
        cursor.execute('SELECT brand_id, brand_name FROM brands ORDER BY brand_name ASC')
        brands = cursor.fetchall()
    except Exception:
        brands = []

    try:
        query = '''
            SELECT * FROM products WHERE product_id = %s
        '''
        cursor.execute(query, (id,))
        product = cursor.fetchone()
    except Exception as e:
        print(f"Lỗi khi tải sản phẩm để sửa: {e}")
        product = None

    if not product:
        flash('Sản phẩm không tồn tại.', 'danger')
        cursor.close()
        conn.close()
        return redirect(url_for('products.admin_products'))

    if request.method == 'POST':
        name = request.form.get('product_name')
        description = request.form.get('description')
        price = request.form.get('price')
        discount_price = request.form.get('discount_price')
        stock_quantity = request.form.get('stock_quantity')
        category_id = request.form.get('category_id')
        brand_id = request.form.get('brand_id')
        thumbnail_file = request.files.get('thumbnail')

        if not name or not price or not stock_quantity:
            flash('Vui lòng điền đủ tên sản phẩm, giá và số lượng.', 'danger')
            return render_template('edit_product.html', product=product, categories=categories, brands=brands)

        try:
            price_value = float(price)
            discount_value = float(discount_price) if discount_price else None
            stock_value = int(stock_quantity)
        except ValueError:
            flash('Giá, giá khuyến mãi và số lượng phải là số hợp lệ.', 'danger')
            return render_template('edit_product.html', product=product, categories=categories, brands=brands)

        thumbnail = product.get('thumbnail')
        if thumbnail_file and thumbnail_file.filename:
            if allowed_file(thumbnail_file.filename):
                new_thumbnail = save_thumbnail(thumbnail_file)
                remove_thumbnail_file(thumbnail)
                thumbnail = new_thumbnail
            else:
                flash('Chỉ cho phép tải lên ảnh PNG, JPG, JPEG, GIF, WEBP.', 'danger')
                return render_template('edit_product.html', product=product, categories=categories, brands=brands)

        try:
            update_query = '''
                UPDATE products
                SET product_name = %s,
                    description = %s,
                    price = %s,
                    discount_price = %s,
                    stock_quantity = %s,
                    category_id = %s,
                    brand_id = %s,
                    thumbnail = %s
                WHERE product_id = %s
            '''
            cursor.execute(update_query, (
                name,
                description,
                price_value,
                discount_value,
                stock_value,
                int(category_id) if category_id else None,
                int(brand_id) if brand_id else None,
                thumbnail,
                id
            ))
            conn.commit()
            flash('Cập nhật sản phẩm thành công!', 'success')
            return redirect(url_for('products.admin_products'))
        except Exception as e:
            print(f"Lỗi khi cập nhật sản phẩm: {e}")
            flash('Đã xảy ra lỗi khi cập nhật sản phẩm. Vui lòng thử lại.', 'danger')

    cursor.close()
    conn.close()
    return render_template('edit_product.html', product=product, categories=categories, brands=brands)


@products_bp.route('/admin/products/<int:id>/delete', methods=['POST'])
def delete_product(id):
    """Xóa sản phẩm"""
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối với database để xóa sản phẩm.', 'danger')
        return redirect(url_for('products.admin_products'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT thumbnail FROM products WHERE product_id = %s', (id,))
        product = cursor.fetchone()
        if not product:
            flash('Sản phẩm không tồn tại.', 'danger')
            return redirect(url_for('products.admin_products'))

        remove_thumbnail_file(product.get('thumbnail'))
        cursor.execute('DELETE FROM products WHERE product_id = %s', (id,))
        conn.commit()
        flash('Xóa sản phẩm thành công!', 'success')
    except Exception as e:
        print(f"Lỗi khi xóa sản phẩm: {e}")
        flash('Đã xảy ra lỗi khi xóa sản phẩm. Vui lòng thử lại.', 'danger')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('products.admin_products'))


@products_bp.route('/admin/products')
def admin_products():
    """Quản lý sản phẩm cho admin"""
    if not admin_required():
        return redirect(url_for('products.index'))

    search_query = request.args.get('search', '', type=str).strip()
    selected_category = request.args.get('category_id', type=int)
    selected_brand = request.args.get('brand_id', type=int)
    selected_stock = request.args.get('stock_status', '', type=str)
    page = request.args.get('page', 1, type=int)
    per_page = 10
    offset = (page - 1) * per_page

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối với database để lấy danh sách sản phẩm.', 'danger')
        return redirect(url_for('products.index'))

    cursor = conn.cursor(dictionary=True)
    try:
        categories = []
        brands = []
        try:
            cursor.execute('SELECT category_id, category_name FROM categories ORDER BY category_name ASC')
            categories = cursor.fetchall()
        except Exception:
            categories = []
        try:
            cursor.execute('SELECT brand_id, brand_name FROM brands ORDER BY brand_name ASC')
            brands = cursor.fetchall()
        except Exception:
            brands = []

        filters = []
        values = []

        if search_query:
            filters.append('(p.product_name LIKE %s OR p.description LIKE %s)')
            values.extend([f'%%{search_query}%%', f'%%{search_query}%%'])
        if selected_category:
            filters.append('p.category_id = %s')
            values.append(selected_category)
        if selected_brand:
            filters.append('p.brand_id = %s')
            values.append(selected_brand)
        if selected_stock == 'in_stock':
            filters.append('p.stock_quantity > 0')
        elif selected_stock == 'out_of_stock':
            filters.append('p.stock_quantity = 0')

        where_clause = 'WHERE ' + ' AND '.join(filters) if filters else ''

        count_query = f"SELECT COUNT(*) AS total FROM products p {where_clause}"
        cursor.execute(count_query, tuple(values))
        total_products = cursor.fetchone().get('total', 0)
        total_pages = max((total_products + per_page - 1) // per_page, 1)

        start_page = max(1, page - 2)
        end_page = min(total_pages, start_page + 4)
        if end_page - start_page < 4:
            start_page = max(1, end_page - 4)
        pages = list(range(start_page, end_page + 1))

        query = f'''
            SELECT p.*, b.brand_name, c.category_name
            FROM products p
            LEFT JOIN brands b ON p.brand_id = b.brand_id
            LEFT JOIN categories c ON p.category_id = c.category_id
            {where_clause}
            ORDER BY p.created_at DESC
            LIMIT %s OFFSET %s
        '''
        cursor.execute(query, tuple(values) + (per_page, offset))
        products = cursor.fetchall()

        return render_template(
            'admin_products.html',
            products=products,
            categories=categories,
            brands=brands,
            search_query=search_query,
            selected_category=selected_category,
            selected_brand=selected_brand,
            selected_stock=selected_stock,
            page=page,
            total_pages=total_pages,
            total_products=total_products,
            pages=pages
        )
    except Exception as e:
        print(f"Lỗi khi lấy danh sách sản phẩm admin: {e}")
        flash('Đã xảy ra lỗi khi tải danh sách sản phẩm.', 'danger')
        return render_template(
            'admin_products.html',
            products=[],
            categories=[],
            brands=[],
            search_query=search_query,
            selected_category=selected_category,
            selected_brand=selected_brand,
            selected_stock=selected_stock,
            page=page,
            total_pages=1,
            total_products=0,
            pages=[1]
        )
    finally:
        cursor.close()
        conn.close()


@products_bp.route('/admin')
def admin_root():
    """Chuyển hướng đến dashboard admin."""
    if not admin_required():
        return redirect(url_for('products.index'))
    return redirect(url_for('products.admin_dashboard'))


@products_bp.route('/admin/dashboard')
def admin_dashboard():
    """Trang dashboard admin cho quản lý sản phẩm."""
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối với database để tải dashboard.', 'danger')
        return redirect(url_for('products.index'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT COUNT(*) AS total FROM products')
        total_products = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COUNT(*) AS total FROM categories')
        total_categories = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COUNT(*) AS total FROM brands')
        total_brands = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COUNT(*) AS total FROM products WHERE stock_quantity <= 5')
        low_stock_products = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COUNT(*) AS total FROM orders')
        total_orders = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COALESCE(SUM(total_amount), 0) AS total FROM orders')
        total_revenue = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COUNT(*) AS total FROM orders WHERE status_id = 1')
        pending_orders = cursor.fetchone().get('total', 0)

        cursor.execute('SELECT COUNT(*) AS total FROM coupons WHERE active = 1')
        active_coupons = cursor.fetchone().get('total', 0)

        cursor.execute('''
            SELECT s.status_name,
                   COUNT(o.order_id) AS order_count,
                   COALESCE(SUM(o.total_amount), 0) AS total_revenue
            FROM order_statuses s
            LEFT JOIN orders o ON s.status_id = o.status_id
            GROUP BY s.status_id, s.status_name
            ORDER BY s.status_id
        ''')
        revenue_by_status = cursor.fetchall()

        return render_template(
            'admin_dashboard.html',
            total_products=total_products,
            total_categories=total_categories,
            total_brands=total_brands,
            low_stock_products=low_stock_products,
            total_orders=total_orders,
            total_revenue=total_revenue,
            pending_orders=pending_orders,
            active_coupons=active_coupons,
            revenue_by_status=revenue_by_status
        )
    except Exception as e:
        print(f"Lỗi khi tải dashboard admin: {e}")
        flash('Đã xảy ra lỗi khi tải dashboard admin.', 'danger')
        return redirect(url_for('products.admin_products'))
    finally:
        cursor.close()
        conn.close()


@products_bp.route('/admin/coupons')
def admin_coupons():
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối tới database để tải danh sách mã giảm giá.', 'danger')
        return redirect(url_for('products.admin_dashboard'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM coupons ORDER BY created_at DESC')
        coupons = cursor.fetchall()
        return render_template('admin_coupons.html', coupons=coupons)
    except Exception as e:
        print(f"Lỗi khi tải danh sách mã giảm giá: {e}")
        flash('Đã xảy ra lỗi khi tải danh sách mã giảm giá.', 'danger')
        return render_template('admin_coupons.html', coupons=[])
    finally:
        cursor.close()
        conn.close()


@products_bp.route('/admin/coupons/add', methods=['GET', 'POST'])
def add_coupon():
    if not admin_required():
        return redirect(url_for('products.index'))

    if request.method == 'POST':
        code = request.form.get('code')
        coupon_type = request.form.get('coupon_type')
        value = request.form.get('value')
        description = request.form.get('description')
        min_total = request.form.get('min_total')
        min_quantity = request.form.get('min_quantity')
        max_discount = request.form.get('max_discount')
        one_time_use = request.form.get('one_time_use') == 'on'
        uses_limit = request.form.get('uses_limit')
        active = request.form.get('active') == 'on'
        expires_at = request.form.get('expires_at')

        if not code or not coupon_type or not value:
            flash('Vui lòng nhập mã, loại và giá trị giảm giá.', 'danger')
            return render_template('add_coupon.html')

        try:
            value_decimal = float(value)
            min_total_decimal = float(min_total) if min_total else 0.0
            min_quantity_int = int(min_quantity) if min_quantity else 0
            max_discount_decimal = float(max_discount) if max_discount else None
            uses_limit_int = int(uses_limit) if uses_limit else None
            expires_at_value = expires_at.replace('T', ' ') if expires_at else None
        except ValueError:
            flash('Các giá trị số phải là hợp lệ.', 'danger')
            return render_template('add_coupon.html')

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                '''INSERT INTO coupons (code, coupon_type, value, description, min_total, min_quantity, max_discount, one_time_use, uses_limit, active, expires_at)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
                (code, coupon_type, value_decimal, description, min_total_decimal, min_quantity_int, max_discount_decimal, one_time_use, uses_limit_int, active, expires_at_value)
            )
            conn.commit()
            flash('Tạo mã giảm giá thành công!', 'success')
            return redirect(url_for('products.admin_coupons'))
        except Exception as e:
            print(f"Lỗi khi tạo mã giảm giá: {e}")
            flash('Đã xảy ra lỗi khi tạo mã giảm giá.', 'danger')
        finally:
            cursor.close()
            conn.close()

    return render_template('add_coupon.html')


@products_bp.route('/admin/coupons/<int:coupon_id>/edit', methods=['GET', 'POST'])
def edit_coupon(coupon_id):
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối tới database để tải thông tin mã giảm giá.', 'danger')
        return redirect(url_for('products.admin_coupons'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT * FROM coupons WHERE coupon_id = %s', (coupon_id,))
        coupon = cursor.fetchone()
    except Exception as e:
        print(f"Lỗi khi tải thông tin mã giảm giá: {e}")
        coupon = None

    if not coupon:
        flash('Mã giảm giá không tồn tại.', 'danger')
        cursor.close()
        conn.close()
        return redirect(url_for('products.admin_coupons'))

    if request.method == 'POST':
        code = request.form.get('code')
        coupon_type = request.form.get('coupon_type')
        value = request.form.get('value')
        description = request.form.get('description')
        min_total = request.form.get('min_total')
        min_quantity = request.form.get('min_quantity')
        max_discount = request.form.get('max_discount')
        one_time_use = request.form.get('one_time_use') == 'on'
        uses_limit = request.form.get('uses_limit')
        active = request.form.get('active') == 'on'
        expires_at = request.form.get('expires_at')

        if not code or not coupon_type or not value:
            flash('Vui lòng nhập mã, loại và giá trị giảm giá.', 'danger')
            return render_template('edit_coupon.html', coupon=coupon)

        try:
            value_decimal = float(value)
            min_total_decimal = float(min_total) if min_total else 0.0
            min_quantity_int = int(min_quantity) if min_quantity else 0
            max_discount_decimal = float(max_discount) if max_discount else None
            uses_limit_int = int(uses_limit) if uses_limit else None
            expires_at_value = expires_at.replace('T', ' ') if expires_at else None
        except ValueError:
            flash('Các giá trị số phải là hợp lệ.', 'danger')
            return render_template('edit_coupon.html', coupon=coupon)

        try:
            cursor.execute(
                '''UPDATE coupons SET code=%s, coupon_type=%s, value=%s, description=%s, min_total=%s, min_quantity=%s, max_discount=%s, one_time_use=%s, uses_limit=%s, active=%s, expires_at=%s WHERE coupon_id=%s''',
                (code, coupon_type, value_decimal, description, min_total_decimal, min_quantity_int, max_discount_decimal, one_time_use, uses_limit_int, active, expires_at_value, coupon_id)
            )
            conn.commit()
            flash('Cập nhật mã giảm giá thành công!', 'success')
            return redirect(url_for('products.admin_coupons'))
        except Exception as e:
            print(f"Lỗi khi cập nhật mã giảm giá: {e}")
            flash('Đã xảy ra lỗi khi cập nhật mã giảm giá.', 'danger')
            return render_template('edit_coupon.html', coupon=coupon)

    cursor.close()
    conn.close()
    return render_template('edit_coupon.html', coupon=coupon)


@products_bp.route('/admin/coupons/<int:coupon_id>/delete', methods=['POST'])
def delete_coupon(coupon_id):
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM coupons WHERE coupon_id = %s', (coupon_id,))
        conn.commit()
        flash('Xóa mã giảm giá thành công.', 'success')
    except Exception as e:
        print(f"Lỗi khi xóa mã giảm giá: {e}")
        flash('Đã xảy ra lỗi khi xóa mã giảm giá.', 'danger')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('products.admin_coupons'))


@products_bp.route('/admin/orders')
def admin_orders():
    if not admin_required():
        return redirect(url_for('products.index'))

    selected_status = request.args.get('status_id', type=int)
    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối tới database để tải danh sách đơn hàng.', 'danger')
        return redirect(url_for('products.admin_dashboard'))

    cursor = conn.cursor(dictionary=True)
    try:
        status_query = 'SELECT status_id, status_name FROM order_statuses ORDER BY status_id'
        cursor.execute(status_query)
        order_statuses = cursor.fetchall()

        query = '''
            SELECT o.*, u.full_name AS customer_name, u.email AS customer_email, s.status_name
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
            LEFT JOIN order_statuses s ON o.status_id = s.status_id
        '''
        values = []
        if selected_status:
            query += ' WHERE o.status_id = %s'
            values.append(selected_status)

        query += ' ORDER BY o.order_date DESC'
        cursor.execute(query, tuple(values))
        orders = cursor.fetchall()

        return render_template('admin_orders.html', orders=orders, order_statuses=order_statuses, selected_status=selected_status)
    except Exception as e:
        print(f"Lỗi khi tải danh sách đơn hàng: {e}")
        flash('Đã xảy ra lỗi khi tải danh sách đơn hàng.', 'danger')
        return render_template('admin_orders.html', orders=[], order_statuses=[], selected_status=selected_status)
    finally:
        cursor.close()
        conn.close()


@products_bp.route('/admin/orders/<int:order_id>/update', methods=['POST'])
def update_order_status(order_id):
    if not admin_required():
        return redirect(url_for('products.index'))

    status_id = request.form.get('status_id')
    if not status_id:
        flash('Vui lòng chọn trạng thái đơn hàng.', 'danger')
        return redirect(url_for('products.admin_orders'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('UPDATE orders SET status_id = %s WHERE order_id = %s', (int(status_id), order_id))
        conn.commit()
        flash('Cập nhật trạng thái đơn hàng thành công.', 'success')
    except Exception as e:
        print(f"Lỗi khi cập nhật trạng thái đơn hàng: {e}")
        flash('Đã xảy ra lỗi khi cập nhật trạng thái đơn hàng.', 'danger')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('products.admin_orders'))


@products_bp.route('/admin/orders/<int:order_id>')
def admin_order_detail(order_id):
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    if conn is None:
        flash('Không thể kết nối tới database để tải chi tiết đơn hàng.', 'danger')
        return redirect(url_for('products.admin_orders'))

    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute('SELECT status_id, status_name FROM order_statuses ORDER BY status_id')
        order_statuses = cursor.fetchall()

        cursor.execute(
            '''
            SELECT o.*, u.full_name AS customer_name, u.email AS customer_email, u.phone AS customer_phone,
                   u.address AS customer_address, s.status_name, c.code AS coupon_code, c.coupon_type, c.value AS coupon_value
            FROM orders o
            LEFT JOIN users u ON o.user_id = u.user_id
            LEFT JOIN order_statuses s ON o.status_id = s.status_id
            LEFT JOIN coupons c ON o.coupon_id = c.coupon_id
            WHERE o.order_id = %s
            ''',
            (order_id,)
        )
        order = cursor.fetchone()
        if not order:
            flash('Đơn hàng không tồn tại.', 'danger')
            return redirect(url_for('products.admin_orders'))

        cursor.execute(
            '''
            SELECT oi.*, p.product_name, p.thumbnail
            FROM order_items oi
            LEFT JOIN products p ON oi.product_id = p.product_id
            WHERE oi.order_id = %s
            ''',
            (order_id,)
        )
        order_items = cursor.fetchall()

        return render_template('admin_order_detail.html', order=order, order_items=order_items, order_statuses=order_statuses)
    except Exception as e:
        print(f"Lỗi khi tải chi tiết đơn hàng: {e}")
        flash('Đã xảy ra lỗi khi tải chi tiết đơn hàng.', 'danger')
        return redirect(url_for('products.admin_orders'))
    finally:
        cursor.close()
        conn.close()


@products_bp.route('/admin/orders/<int:order_id>/delete', methods=['POST'])
def delete_order(order_id):
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM orders WHERE order_id = %s', (order_id,))
        if cursor.rowcount == 0:
            flash('Đơn hàng không tồn tại.', 'danger')
        else:
            conn.commit()
            flash('Đã xóa đơn hàng thành công.', 'success')
    except Exception as e:
        print(f"Lỗi khi xóa đơn hàng: {e}")
        flash('Đã xảy ra lỗi khi xóa đơn hàng.', 'danger')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('products.admin_orders'))


@products_bp.route('/admin/orders/<int:order_id>/reopen', methods=['POST'])
def reopen_order(order_id):
    if not admin_required():
        return redirect(url_for('products.index'))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT status_id FROM order_statuses ORDER BY status_id LIMIT 1')
        row = cursor.fetchone()
        if not row:
            flash('Không tìm thấy trạng thái mặc định để mở lại đơn hàng.', 'danger')
            return redirect(url_for('products.admin_orders'))

        reopen_status = row[0]
        cursor.execute('UPDATE orders SET status_id = %s WHERE order_id = %s', (reopen_status, order_id))
        if cursor.rowcount == 0:
            flash('Đơn hàng không tồn tại.', 'danger')
        else:
            conn.commit()
            flash('Đã mở lại đơn hàng và chuyển về trạng thái chờ.', 'success')
    except Exception as e:
        print(f"Lỗi khi mở lại đơn hàng: {e}")
        flash('Đã xảy ra lỗi khi mở lại đơn hàng.', 'danger')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('products.admin_orders'))


@products_bp.route('/category/<int:category_id>')
def category(category_id):
    """Lọc sản phẩm theo danh mục"""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    try:
        query = "SELECT * FROM products WHERE category_id = %s ORDER BY created_at DESC"
        cursor.execute(query, (category_id,))
        products = cursor.fetchall()
        
        return render_template('index.html', products=products)
    finally:
        cursor.close()
        conn.close()