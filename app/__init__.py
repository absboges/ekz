from flask import Flask
from flask_login import LoginManager
from .models import db, User
import os

login_manager = LoginManager()

def create_app(config=None):
    app = Flask(__name__)
    
    if config is None:
        from config import Config
        app.config.from_object(Config)
    else:
        app.config.from_object(config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Для выполнения данного действия необходимо пройти процедуру аутентификации'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from .blueprints.auth import auth_bp
    from .blueprints.books import books_bp
    from .blueprints.reviews import reviews_bp
    from .blueprints.collections import collections_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(books_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(collections_bp)

    # Создание таблиц и данных при первом запуске
    with app.app_context():
        db.create_all()
        _seed_data()

    return app


def _seed_data():
    from .models import Role, Genre, User
    import hashlib

    if Role.query.count() == 0:
        roles = [
            Role(name='administrator', description='Суперпользователь, имеет полный доступ к системе'),
            Role(name='moderator', description='Может редактировать данные книг и модерировать рецензии'),
            Role(name='user', description='Может оставлять рецензии'),
        ]
        db.session.add_all(roles)
        db.session.commit()

    if Genre.query.count() == 0:
        genres = [
            Genre(name='Фантастика'),
            Genre(name='Детектив'),
            Genre(name='Роман'),
            Genre(name='Научная литература'),
            Genre(name='Приключения'),
            Genre(name='Поэзия'),
        ]
        db.session.add_all(genres)
        db.session.commit()

    if User.query.count() == 0:
        admin_role = Role.query.filter_by(name='administrator').first()
        mod_role = Role.query.filter_by(name='moderator').first()
        user_role = Role.query.filter_by(name='user').first()

        users = [
            User(
                login='admin',
                password_hash=hashlib.sha256('admin123'.encode()).hexdigest(),
                last_name='Администратор',
                first_name='Системный',
                middle_name=None,
                role_id=admin_role.id
            ),
            User(
                login='moder',
                password_hash=hashlib.sha256('moder123'.encode()).hexdigest(),
                last_name='Модератор',
                first_name='Тестовый',
                middle_name='Петрович',
                role_id=mod_role.id
            ),
            User(
                login='user1',
                password_hash=hashlib.sha256('user123'.encode()).hexdigest(),
                last_name='Пользователь',
                first_name='Тестовый',
                middle_name='Иванович',
                role_id=user_role.id
            ),
        ]
        db.session.add_all(users)
        db.session.commit()
