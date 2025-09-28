import os
from flask import Flask, render_template, request, redirect, url_for, flash, send_file, session
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from io import BytesIO

# --- Cấu hình Flask và DB ---
app = Flask(__name__)
# Thiết lập khóa bí mật
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your_secret_key_default')
# Cấu hình SQLite database (SQLite hoạt động tốt cho miễn phí hosting, nhưng cần lưu ý nếu Render reset drive)
# Để làm việc tốt hơn trên hosting, ta sẽ dùng đường dẫn tuyệt đối cho SQLite
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///' + os.path.join(os.getcwd(), 'database.db'))
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)

# --- Định nghĩa Mô hình Database (Models) ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

# --- Dữ liệu Công thức Toán học ---
# Công thức được lưu trữ dưới dạng cú pháp LaTeX
FORMULAS = {
    "Đại Số & Giải Tích": [
        {
            "name": "Công thức nghiệm Phương trình bậc hai",
            "latex": "x = \\frac{-b \\pm \\sqrt{b^2 - 4ac}}{2a}",
            "definition": "Nghiệm của phương trình $ax^2 + bx + c = 0$ ($a \\neq 0$).",
            "note": "Điều kiện có nghiệm thực: $\\Delta = b^2 - 4ac \\geq 0$."
        },
        {
            "name": "Công thức đổi cơ số logarit",
            "latex": "\\log_a b = \\frac{\\log_c b}{\\log_c a}",
            "definition": "Công thức cho phép đổi cơ số logarit từ $a$ sang $c$.",
            "note": "Điều kiện: $a, b, c > 0$ và $a, c \\neq 1$."
        },
        {
            "name": "Công thức tính phần trăm",
            "latex": "P = \\frac{p}{100} \\times S",
            "definition": "Công thức tính giá trị phần trăm $P$ của tổng $S$.",
            "note": "Áp dụng trong các bài toán thống kê hoặc lãi suất."
        }
    ],
    "Hình Học & Vectơ": [
        {
            "name": "Độ dài Vectơ",
            "latex": "|\\vec{u}| = \\sqrt{x^2 + y^2}",
            "definition": "Độ dài của vectơ $\\vec{u} = (x; y)$ trong mặt phẳng tọa độ.",
            "note": "Áp dụng định lý Pitago trong hệ trục tọa độ vuông góc."
        },
        {
            "name": "Công thức trung điểm đoạn thẳng",
            "latex": "M = \\left(\\frac{x_A + x_B}{2}; \\frac{y_A + y_B}{2}\\right)",
            "definition": "Tọa độ trung điểm $M$ của đoạn thẳng $AB$.",
            "note": "Áp dụng cho mọi vị trí của $A$ và $B$ trong mặt phẳng."
        },
        {
            "name": "Công thức diện tích tam giác",
            "latex": "S = \\frac{1}{2}ab\\sin C",
            "definition": "Diện tích tam giác khi biết hai cạnh $a, b$ và góc xen giữa $C$.",
            "note": "Công thức thường dùng trong định lý sin, cos."
        }
    ]
}

# --- Route (Xử lý các đường dẫn) ---

@app.before_request
def create_db():
    # Tạo database và các bảng nếu chưa tồn tại
    # Kiểm tra chỉ tạo nếu đang chạy cục bộ hoặc chưa có file
    db_path = os.path.join(os.getcwd(), 'database.db')
    if not os.path.exists(db_path):
        with app.app_context():
            db.create_all()
            print("Database created!")

@app.route('/')
def index():
    is_logged_in = 'user_id' in session
    return render_template('index.html', formulas=FORMULAS, is_logged_in=is_logged_in)

# Route Đăng ký
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if User.query.filter_by(username=username).first():
            flash('Tên người dùng đã tồn tại!', 'danger')
            return redirect(url_for('register'))
        if not username or not password or len(password) < 6:
            flash('Tên người dùng và mật khẩu (tối thiểu 6 ký tự) không được trống!', 'danger')
            return redirect(url_for('register'))
        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        flash('Đăng ký thành công! Bạn có thể Đăng nhập ngay.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

# Route Đăng nhập
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            flash('Đăng nhập thành công!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Tên người dùng hoặc Mật khẩu không đúng.', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')

# Route Đăng xuất
@app.route('/logout')
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    flash('Bạn đã đăng xuất.', 'success')
    return redirect(url_for('index'))

# Route Tải file
@app.route('/download')
def download_formulas():
    if 'user_id' not in session:
        flash('Bạn cần đăng nhập để tải file.', 'danger')
        return redirect(url_for('login'))

    content = "TỔNG HỢP CÔNG THỨC TOÁN LỚP 10\n\n"
    for category, formulas in FORMULAS.items():
        content += f"--- {category.upper()} ---\n\n"
        for item in formulas:
            content += f"Tên: {item['name']}\n"
            content += f"Định nghĩa: {item['definition']}\n"
            content += f"CÔNG THỨC (LaTeX): ${item['latex']}$\n" 
            content += f"Lưu ý: {item['note']}\n"
            content += "--------------------------------------\n"

    buffer = BytesIO(content.encode('utf-8'))
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name='Cong_Thuc_Toan_10_Full.txt',
        mimetype='text/plain'
    )

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    # Thêm host 0.0.0.0 để chạy được trên nhiều môi trường cục bộ/docker
    app.run(host='0.0.0.0', debug=True)