CREATE DATABASE shopmipham;

USE shopmipham;

-- 1. Bảng Vai trò (Roles)
-- Phân biệt giữa Admin, Nhân viên và Khách hàng
CREATE TABLE roles (
    role_id INT PRIMARY KEY AUTO_INCREMENT,
    role_name VARCHAR(50) NOT NULL UNIQUE -- 'admin', 'customer', 'staff'
);

-- 2. Bảng Người dùng (Users)
-- Chứa thông tin đăng nhập (Login/Logout)
CREATE TABLE users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL, -- Lưu mật khẩu đã mã hóa (bcrypt/argon2)
    email VARCHAR(100) NOT NULL UNIQUE,
    full_name VARCHAR(100),
    phone VARCHAR(15),
    address TEXT,
    role_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL, -- Theo dõi lần đăng nhập cuối
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (role_id) REFERENCES roles(role_id)
);

-- 3. Bảng Danh mục (Categories)
-- Ví dụ: Chăm sóc da, Trang điểm, Nước hoa...
CREATE TABLE categories (
    category_id INT PRIMARY KEY AUTO_INCREMENT,
    category_name VARCHAR(100) NOT NULL,
    description TEXT,
    parent_id INT NULL, -- Hỗ trợ danh mục đa cấp
    FOREIGN KEY (parent_id) REFERENCES categories(category_id)
);

-- 4. Bảng Thương hiệu (Brands)
CREATE TABLE brands (
    brand_id INT PRIMARY KEY AUTO_INCREMENT,
    brand_name VARCHAR(100) NOT NULL,
    logo_url VARCHAR(255),
    origin VARCHAR(50) -- Xuất xứ (Hàn Quốc, Mỹ, Pháp...)
);

-- 5. Bảng Sản phẩm (Products)
CREATE TABLE products (
    product_id INT PRIMARY KEY AUTO_INCREMENT,
    product_name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(15, 2) NOT NULL,
    discount_price DECIMAL(15, 2),
    stock_quantity INT DEFAULT 0,
    category_id INT,
    brand_id INT,
    thumbnail VARCHAR(255),
    is_featured BOOLEAN DEFAULT FALSE, -- Sản phẩm nổi bật
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (category_id) REFERENCES categories(category_id),
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id)
);

-- 6. Bảng Hình ảnh Sản phẩm (Product_Images)
-- Một sản phẩm có thể có nhiều ảnh chi tiết
CREATE TABLE product_images (
    image_id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    image_url VARCHAR(255) NOT NULL,
    is_primary BOOLEAN DEFAULT FALSE,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
);

-- 7. Bảng Trạng thái Đơn hàng (Order_Statuses)
-- Chờ xác nhận, Đang đóng gói, Đang giao, Đã hoàn thành, Đã hủy
CREATE TABLE order_statuses (
    status_id INT PRIMARY KEY AUTO_INCREMENT,
    status_name VARCHAR(50) NOT NULL
);

-- 8. Bảng Mã khuyến mãi (Coupons)
CREATE TABLE coupons (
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
);

-- 9. Bảng Đơn hàng (Orders)
CREATE TABLE orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(15, 2) NOT NULL,
    status_id INT,
    coupon_id INT NULL,
    shipping_address TEXT NOT NULL,
    payment_method VARCHAR(50), -- COD, Bank Transfer, Momo...
    note TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (status_id) REFERENCES order_statuses(status_id),
    FOREIGN KEY (coupon_id) REFERENCES coupons(coupon_id)
);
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
);

-- 10. Bảng Lịch sử sử dụng mã khuyến mãi (Coupon_Uses)
CREATE TABLE coupon_uses (
    coupon_use_id INT PRIMARY KEY AUTO_INCREMENT,
    coupon_id INT,
    user_id INT,
    order_id INT,
    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (coupon_id) REFERENCES coupons(coupon_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (order_id) REFERENCES orders(order_id)
);

-- 11. Bảng Chi tiết Đơn hàng (Order_Items)
CREATE TABLE order_items (
    order_item_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT,
    product_id INT,
    quantity INT NOT NULL,
    price_at_time DECIMAL(15, 2) NOT NULL, -- Lưu giá tại thời điểm mua để tránh thay đổi sau này
    FOREIGN KEY (order_id) REFERENCES orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- 10. Bảng Đánh giá (Reviews)
CREATE TABLE reviews (
    review_id INT PRIMARY KEY AUTO_INCREMENT,
    product_id INT,
    user_id INT,
    rating INT CHECK (rating >= 1 AND rating <= 5),
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(product_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

-- 11. Bảng Giỏ hàng (Cart)
-- Lưu trữ sản phẩm khách hàng tạm thời thêm vào giỏ
CREATE TABLE cart (
    cart_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT,
    product_id INT,
    quantity INT DEFAULT 1,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
);