import bleach
import markdown as md_lib
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from ..models import db, Book, Review

reviews_bp = Blueprint('reviews', __name__)

ALLOWED_TAGS = list(bleach.sanitizer.ALLOWED_TAGS) + [
    'p', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
    'pre', 'code', 'blockquote', 'ul', 'ol', 'li',
    'strong', 'em', 'a', 'table', 'thead', 'tbody', 'tr', 'th', 'td'
]
ALLOWED_ATTRS = {**bleach.sanitizer.ALLOWED_ATTRIBUTES}

RATING_LABELS = {
    5: 'Отлично',
    4: 'Хорошо',
    3: 'Удовлетворительно',
    2: 'Неудовлетворительно',
    1: 'Плохо',
    0: 'Ужасно',
}


def sanitize(text):
    return bleach.clean(text, tags=ALLOWED_TAGS, attributes=ALLOWED_ATTRS)


@reviews_bp.route('/books/<int:book_id>/review/add', methods=['GET', 'POST'])
@login_required
def add(book_id):
    if current_user.role.name not in ('administrator', 'moderator', 'user'):
        flash('У вас недостаточно прав для выполнения данного действия', 'danger')
        return redirect(url_for('books.index'))

    book = Book.query.get_or_404(book_id)
    existing = Review.query.filter_by(book_id=book_id, user_id=current_user.id).first()
    if existing:
        flash('Вы уже оставляли рецензию на эту книгу', 'info')
        return redirect(url_for('books.view', book_id=book_id))

    if request.method == 'POST':
        rating_str = request.form.get('rating', '5')
        text = request.form.get('text', '').strip()

        try:
            rating = int(rating_str)
            if rating not in range(0, 6):
                raise ValueError
        except ValueError:
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('reviews/form.html', book=book, rating_labels=RATING_LABELS, form_data=request.form)

        if not text:
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('reviews/form.html', book=book, rating_labels=RATING_LABELS, form_data=request.form)

        try:
            safe_text = sanitize(text)
            review = Review(
                book_id=book_id,
                user_id=current_user.id,
                rating=rating,
                text=safe_text
            )
            db.session.add(review)
            db.session.commit()
            flash('Рецензия успешно добавлена', 'success')
            return redirect(url_for('books.view', book_id=book_id))
        except Exception:
            db.session.rollback()
            flash('При сохранении данных возникла ошибка. Проверьте корректность введённых данных.', 'danger')
            return render_template('reviews/form.html', book=book, rating_labels=RATING_LABELS, form_data=request.form)

    return render_template('reviews/form.html', book=book, rating_labels=RATING_LABELS, form_data={})
