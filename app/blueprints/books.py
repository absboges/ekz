import os
import hashlib
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import login_required, current_user
from ..models import db, Book, Genre, Cover
import bleach
import markdown as md_lib

books_bp = Blueprint('books', __name__)

ALLOWED_TAGS = list(bleach.sanitizer.ALLOWED_TAGS) + [
    'p', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'pre', 'code', 'blockquote', 'ul', 'ol', 'li',
    'strong', 'em', 'a', 'img', 'table', 'thead', 'tbody', 'tr', 'th', 'td'
]
ALLOWED_ATTRS = {**bleach.sanitizer.ALLOWED_ATTRIBUTES, 'img': ['src', 'alt'], 'a': ['href', 'title']}


def sanitize(text):
    return bleach.clean(text, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)


def require_role(*roles):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Для выполнения данного действия необходимо пройти процедуру аутентификации', 'warning')
                return redirect(url_for('auth.login'))
            if current_user.role.name not in roles:
                flash('У вас недостаточно прав для выполнения данного действия', 'danger')
                return redirect(url_for('books.index'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


@books_bp.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    books = Book.query.order_by(Book.year.desc()).paginate(page=page, per_page=10, error_out=False)
    return render_template('books/index.html', books=books)


@books_bp.route('/books/<int:book_id>')
def view(book_id):
    book = Book.query.get_or_404(book_id)
    description_html = sanitize(md_lib.markdown(book.description, extensions=['extra', 'fenced_code']))
    
    user_review = None
    if current_user.is_authenticated:
        from ..models import Review
        user_review = Review.query.filter_by(book_id=book_id, user_id=current_user.id).first()

    # Подборки пользователя для модального окна (Вариант 2)
    user_collections = []
    if current_user.is_authenticated and current_user.is_user():
        from ..models import Collection
        user_collections = Collection.query.filter_by(user_id=current_user.id).all()

    return render_template('books/view.html',
                           book=book,
                           description_html=description_html,
                           user_review=user_review,
                           user_collections=user_collections)


@books_bp.route('/books/add', methods=['GET', 'POST'])
@require_role('administrator')
def add():
    genres = Genre.query.order_by(Genre.name).all()
    errors = {}

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        year = request.form.get('year', '').strip()
        publisher = request.form.get('publisher', '').strip()
        author = request.form.get('author', '').strip()
        pages = request.form.get('pages', '').strip()
        genre_ids = request.form.getlist('genres')
        cover_file = request.files.get('cover')

        if not title:
            errors['title'] = 'Обязательное поле'
        if not description:
            errors['description'] = 'Обязательное поле'
        if not year:
            errors['year'] = 'Обязательное поле'
        else:
            try:
                year = int(year)
            except ValueError:
                errors['year'] = 'Должно быть числом'
        if not publisher:
            errors['publisher'] = 'Обязательное поле'
        if not author:
            errors['author'] = 'Обязательное поле'
        if not pages:
            errors['pages'] = 'Обязательное поле'
        else:
            try:
                pages = int(pages)
            except ValueError:
                errors['pages'] = 'Должно быть числом'
        if not genre_ids:
            errors['genres'] = 'Выберите хотя бы один жанр'
        if not cover_file or cover_file.filename == '':
            errors['cover'] = 'Обложка обязательна'

        if errors:
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('books/form.html', genres=genres, errors=errors,
                                   form_data=request.form, is_edit=False, selected_genre_ids=request.form.getlist("genres"))

        safe_desc = sanitize(description)

        try:
            book = Book(
                title=title,
                description=safe_desc,
                year=year,
                publisher=publisher,
                author=author,
                pages=pages
            )
            selected_genres = Genre.query.filter(Genre.id.in_(genre_ids)).all()
            book.genres = selected_genres
            db.session.add(book)
            db.session.flush()  # получаем book.id

            # Обработка обложки
            file_data = cover_file.read()
            md5 = hashlib.md5(file_data).hexdigest()
            existing_cover = Cover.query.filter_by(md5_hash=md5).first()

            if existing_cover:
                new_cover = Cover(
                    filename=existing_cover.filename,
                    mime_type=existing_cover.mime_type,
                    md5_hash=md5,
                    book_id=book.id
                )
            else:
                ext = os.path.splitext(cover_file.filename)[1].lower()
                upload_dir = current_app.config['UPLOAD_FOLDER']
                os.makedirs(upload_dir, exist_ok=True)
                cover_obj_temp = Cover(
                    filename='temp',
                    mime_type=cover_file.mimetype,
                    md5_hash=md5,
                    book_id=book.id
                )
                db.session.add(cover_obj_temp)
                db.session.flush()
                filename = f"{cover_obj_temp.id}{ext}"
                cover_obj_temp.filename = filename
                filepath = os.path.join(upload_dir, filename)
                with open(filepath, 'wb') as f:
                    f.write(file_data)
                db.session.commit()
                flash('Книга успешно добавлена', 'success')
                return redirect(url_for('books.view', book_id=book.id))

            db.session.add(new_cover)
            db.session.commit()
            flash('Книга успешно добавлена', 'success')
            return redirect(url_for('books.view', book_id=book.id))

        except Exception as e:
            db.session.rollback()
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('books/form.html', genres=genres, errors=errors,
                                   form_data=request.form, is_edit=False, selected_genre_ids=request.form.getlist("genres"))

    return render_template('books/form.html', genres=genres, errors={},
                           form_data={}, is_edit=False, selected_genre_ids=[])


@books_bp.route('/books/<int:book_id>/edit', methods=['GET', 'POST'])
@require_role('administrator', 'moderator')
def edit(book_id):
    book = Book.query.get_or_404(book_id)
    genres = Genre.query.order_by(Genre.name).all()
    errors = {}

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        year = request.form.get('year', '').strip()
        publisher = request.form.get('publisher', '').strip()
        author = request.form.get('author', '').strip()
        pages = request.form.get('pages', '').strip()
        genre_ids = request.form.getlist('genres')

        if not title:
            errors['title'] = 'Обязательное поле'
        if not description:
            errors['description'] = 'Обязательное поле'
        if not year:
            errors['year'] = 'Обязательное поле'
        else:
            try:
                year = int(year)
            except ValueError:
                errors['year'] = 'Должно быть числом'
        if not publisher:
            errors['publisher'] = 'Обязательное поле'
        if not author:
            errors['author'] = 'Обязательное поле'
        if not pages:
            errors['pages'] = 'Обязательное поле'
        else:
            try:
                pages = int(pages)
            except ValueError:
                errors['pages'] = 'Должно быть числом'
        if not genre_ids:
            errors['genres'] = 'Выберите хотя бы один жанр'

        if errors:
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('books/form.html', genres=genres, errors=errors,
                                   form_data=request.form, book=book, is_edit=True, selected_genre_ids=request.form.getlist("genres"))

        try:
            book.title = title
            book.description = sanitize(description)
            book.year = year
            book.publisher = publisher
            book.author = author
            book.pages = pages
            book.genres = Genre.query.filter(Genre.id.in_(genre_ids)).all()
            db.session.commit()
            flash('Книга успешно обновлена', 'success')
            return redirect(url_for('books.view', book_id=book.id))
        except Exception:
            db.session.rollback()
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('books/form.html', genres=genres, errors=errors,
                                   form_data=request.form, book=book, is_edit=True, selected_genre_ids=request.form.getlist("genres"))

    return render_template('books/form.html', genres=genres, errors={},
                           form_data={}, book=book, is_edit=True, selected_genre_ids=[])


@books_bp.route('/books/<int:book_id>/delete', methods=['POST'])
@require_role('administrator')
def delete(book_id):
    book = Book.query.get_or_404(book_id)
    try:
        # Удалить файл обложки с диска
        if book.cover:
            upload_dir = current_app.config['UPLOAD_FOLDER']
            filepath = os.path.join(upload_dir, book.cover.filename)
            if os.path.exists(filepath):
                os.remove(filepath)
        db.session.delete(book)
        db.session.commit()
        flash(f'Книга «{book.title}» успешно удалена', 'success')
    except Exception:
        db.session.rollback()
        flash('Ошибка при удалении книги', 'danger')
    return redirect(url_for('books.index'))
