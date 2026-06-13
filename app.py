from flask import Flask, render_template, request, redirect, session, flash
from models import db, User, Book, Borrow
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from dotenv import load_dotenv
import os

# ─── Load environment variables from .env file ────────────────────────────────
load_dotenv()

app = Flask(__name__)

# ─── Config (all secrets come from .env, never hardcoded) ─────────────────────
app.secret_key = os.environ.get("SECRET_KEY")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# ─── Safety check: crash on startup if secrets are missing ────────────────────
if not app.secret_key:
    raise RuntimeError("SECRET_KEY is not set in .env file")
if not app.config["SQLALCHEMY_DATABASE_URI"]:
    raise RuntimeError("DATABASE_URL is not set in .env file")

db.init_app(app)

# Auto-create tables on first run
with app.app_context():
    db.create_all()


# ─── Decorators ────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/login')
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect('/login')
        if session.get('role') != 'admin':
            return redirect('/dashboard')
        return f(*args, **kwargs)
    return decorated


# ─── Auth Routes ───────────────────────────────────────────────────────────────

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        # ✅ FIX: Role is always forced to 'user' — never trusted from form input.
        # Previously: role = request.form.get('role', 'user')
        # That allowed anyone to POST role=admin and become an admin instantly.
        role = 'user'

        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
            return redirect('/register')

        hashed = generate_password_hash(password)
        user   = User(username=username, password=hashed, role=role)
        db.session.add(user)
        db.session.commit()
        flash('Account created! Please log in.', 'success')
        return redirect('/login')

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id']  = user.id
            session['username'] = user.username
            session['role']     = user.role
            return redirect('/dashboard')

        flash('Invalid username or password.', 'error')
        return redirect('/login')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')


# ─── Dashboard ─────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    total_books    = Book.query.count()
    total_users    = User.query.count()
    active_borrows = Borrow.query.filter_by(status='borrowed').count()
    recent_borrows = (
        db.session.query(Borrow, User, Book)
        .join(User, Borrow.user_id == User.id)
        .join(Book, Borrow.book_id == Book.id)
        .order_by(Borrow.id.desc())
        .limit(5)
        .all()
    )
    return render_template('dashboard.html',
                           total_books=total_books,
                           total_users=total_users,
                           active_borrows=active_borrows,
                           recent_borrows=recent_borrows)


# ─── Books ─────────────────────────────────────────────────────────────────────

@app.route('/books')
@login_required
def books():
    query     = request.args.get('q', '')
    if query:
        book_list = Book.query.filter(
            (Book.title.ilike(f'%{query}%')) | (Book.author.ilike(f'%{query}%'))
        ).all()
    else:
        book_list = Book.query.all()
    return render_template('books.html', books=book_list, query=query)

@app.route('/add_book', methods=['POST'])
@admin_required
def add_book():
    title    = request.form['title'].strip()
    author   = request.form['author'].strip()
    quantity = int(request.form['quantity'])

    book = Book(title=title, author=author, quantity=quantity)
    db.session.add(book)
    db.session.commit()
    flash('Book added successfully.', 'success')
    return redirect('/books')

@app.route('/delete_book/<int:book_id>', methods=['POST'])
@admin_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    flash('Book deleted.', 'success')
    return redirect('/books')

@app.route('/edit_book/<int:book_id>', methods=['GET', 'POST'])
@admin_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    if request.method == 'POST':
        book.title    = request.form['title'].strip()
        book.author   = request.form['author'].strip()
        book.quantity = int(request.form['quantity'])
        db.session.commit()
        flash('Book updated.', 'success')
        return redirect('/books')
    return render_template('edit_book.html', book=book)


# ─── Borrow ────────────────────────────────────────────────────────────────────

@app.route('/borrow', methods=['GET', 'POST'])
@login_required
def borrow():
    books = Book.query.filter(Book.quantity > 0).all()

    if request.method == 'POST':
        book_id = int(request.form['book_id'])
        book    = Book.query.get_or_404(book_id)

        already = Borrow.query.filter_by(
            user_id=session['user_id'], book_id=book_id, status='borrowed'
        ).first()
        if already:
            flash('You already borrowed this book.', 'error')
            return redirect('/borrow')

        if book.quantity < 1:
            flash('Book is out of stock.', 'error')
            return redirect('/borrow')

        book.quantity -= 1
        record = Borrow(user_id=session['user_id'], book_id=book_id, status='borrowed')
        db.session.add(record)
        db.session.commit()
        flash(f'You borrowed "{book.title}".', 'success')
        return redirect('/my_borrows')

    return render_template('borrow.html', books=books)

@app.route('/my_borrows')
@login_required
def my_borrows():
    records = (
        db.session.query(Borrow, Book)
        .join(Book, Borrow.book_id == Book.id)
        .filter(Borrow.user_id == session['user_id'])
        .all()
    )
    return render_template('my_borrows.html', records=records)

@app.route('/return_book/<int:borrow_id>', methods=['POST'])
@login_required
def return_book(borrow_id):
    record = Borrow.query.get_or_404(borrow_id)
    if record.user_id != session['user_id'] and session.get('role') != 'admin':
        flash('Unauthorized.', 'error')
        return redirect('/my_borrows')

    if record.status == 'borrowed':
        record.status = 'returned'
        book = Book.query.get(record.book_id)
        if book:
            book.quantity += 1
        db.session.commit()
        flash('Book returned successfully.', 'success')

    return redirect('/my_borrows')


# ─── Admin Panel ───────────────────────────────────────────────────────────────

@app.route('/admin')
@admin_required
def admin():
    users   = User.query.all()
    borrows = (
        db.session.query(Borrow, User, Book)
        .join(User, Borrow.user_id == User.id)
        .join(Book, Borrow.book_id == Book.id)
        .order_by(Borrow.id.desc())
        .all()
    )
    return render_template('admin.html', users=users, borrows=borrows)

@app.route('/delete_user/<int:user_id>', methods=['POST'])
@admin_required
def delete_user(user_id):
    if user_id == session['user_id']:
        flash("You can't delete yourself.", 'error')
        return redirect('/admin')
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('User deleted.', 'success')
    return redirect('/admin')


# ─── Init DB ───────────────────────────────────────────────────────────────────

@app.cli.command('init-db')
def init_db():
    db.create_all()
    if not User.query.filter_by(role='admin').first():
        admin = User(
            username='admin',
            password=generate_password_hash('admin123'),
            role='admin'
        )
        db.session.add(admin)
        db.session.commit()
        print('Default admin created: admin / admin123')
    print('Database initialised.')


if __name__ == '__main__':
    # ✅ FIX: debug=True removed. Never run debug mode in production —
    # it exposes an interactive Python shell to anyone who triggers an error.
    # Use: flask run   (not python app.py) for development.
    # For production, use gunicorn: gunicorn app:app
    app.run(debug=False)
