from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'

    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role     = db.Column(db.String(20), default='user')   # 'admin' or 'user'

    borrows  = db.relationship('Borrow', backref='user', lazy=True,
                                cascade='all, delete-orphan')


class Book(db.Model):
    __tablename__ = 'books'

    id       = db.Column(db.Integer, primary_key=True)
    title    = db.Column(db.String(200), nullable=False)
    author   = db.Column(db.String(100), nullable=False)
    quantity = db.Column(db.Integer, default=1)

    borrows  = db.relationship('Borrow', backref='book', lazy=True)


class Borrow(db.Model):
    __tablename__ = 'borrows'

    id      = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    status  = db.Column(db.String(20), default='borrowed')  # 'borrowed' or 'returned'
