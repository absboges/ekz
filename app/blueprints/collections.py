from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Collection, Book

collections_bp = Blueprint('collections', __name__, url_prefix='/collections')


def require_user_role(f):
    from functools import wraps
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Для выполнения данного действия необходимо пройти процедуру аутентификации', 'warning')
            return redirect(url_for('auth.login'))
        if current_user.role.name != 'user':
            flash('У вас недостаточно прав для выполнения данного действия', 'danger')
            return redirect(url_for('books.index'))
        return f(*args, **kwargs)
    return wrapper


@collections_bp.route('/')
@require_user_role
def index():
    cols = Collection.query.filter_by(user_id=current_user.id).all()
    return render_template('collections/index.html', collections=cols)


@collections_bp.route('/add', methods=['POST'])
@require_user_role
def add():
    name = request.form.get('name', '').strip()
    if not name:
        flash('Название подборки не может быть пустым', 'danger')
        return redirect(url_for('collections.index'))
    try:
        col = Collection(name=name, user_id=current_user.id)
        db.session.add(col)
        db.session.commit()
        flash(f'Подборка «{name}» успешно создана', 'success')
    except Exception:
        db.session.rollback()
        flash('Ошибка при создании подборки', 'danger')
    return redirect(url_for('collections.index'))


@collections_bp.route('/<int:col_id>')
@require_user_role
def view(col_id):
    col = Collection.query.filter_by(id=col_id, user_id=current_user.id).first_or_404()
    return render_template('collections/view.html', collection=col)


@collections_bp.route('/add-book', methods=['POST'])
@require_user_role
def add_book():
    book_id = request.form.get('book_id', type=int)
    collection_id = request.form.get('collection_id', type=int)

    book = Book.query.get_or_404(book_id)
    col = Collection.query.filter_by(id=collection_id, user_id=current_user.id).first_or_404()

    if book not in col.books:
        col.books.append(book)
        try:
            db.session.commit()
            flash(f'Книга «{book.title}» успешно добавлена в подборку «{col.name}»', 'success')
        except Exception:
            db.session.rollback()
            flash('Ошибка при добавлении книги в подборку', 'danger')
    else:
        flash('Эта книга уже есть в выбранной подборке', 'info')

    return redirect(url_for('books.view', book_id=book_id))
