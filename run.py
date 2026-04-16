from app import create_app

# Khởi tạo ứng dụng Flask bằng hàm Factory
# Hàm này sẽ tự động nạp cấu hình từ Config và đăng ký các Blueprints
app = create_app()

if __name__ == '__main__':
    """
    Điểm bắt đầu của ứng dụng.
    - host='0.0.0.0': Cho phép truy cập từ các thiết bị khác trong cùng mạng nội bộ.
    - port=5000: Cổng mặc định của Flask.
    - debug=True: Chế độ nhà phát triển (Tự động tải lại code khi thay đổi và hiển thị lỗi chi tiết).
    """
    try:
        print("--- Glow Beauty Store đang khởi động ---")
        app.run(host='0.0.0.0', port=5000, debug=True)
    except Exception as e:
        print(f"Không thể khởi chạy ứng dụng: {e}")
