"""TypeMaster application factory; run with python app.py."""
import os
import secrets
from pathlib import Path
from flask import Flask, abort, g, render_template, request, session
from services.accounts import AccountStore
from routes.auth import auth
from routes.typing import typing
from routes.pipeline_api import pipeline_api
from services.dictionary import DictionaryService
from services.typing_store import TypingStore
from services.classrooms import ClassroomStore
from routes.classrooms import classrooms
from services.analytics import ProgressAnalytics
from routes.progress import progress
from routes.profile import profile
from routes.evidence import evidence

def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    app.config.update(DATABASE=str(Path(app.instance_path)/'typemaster.db'),
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
                      SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE') == '1',
                      MAX_CONTENT_LENGTH=16_384)
    if config:
        app.config.update(config)
    if not app.config.get('SECRET_KEY'):
        key = os.getenv('SECRET_KEY')
        if not key:
            key_path = Path(app.instance_path)/'.session_secret'
            try:
                with key_path.open('x') as file:
                    file.write(secrets.token_hex(32))
            except FileExistsError:
                pass
            key = key_path.read_text().strip()
        app.config['SECRET_KEY'] = key
    app.extensions['accounts'] = AccountStore(app.config['DATABASE'])

    app.extensions['typing'] = TypingStore(app.config['DATABASE'])
    app.extensions['dictionary'] = DictionaryService()
    app.extensions['classrooms'] = ClassroomStore(app.config['DATABASE'])
    app.extensions['analytics'] = ProgressAnalytics(app.config['DATABASE'])

    @app.before_request
    def prepare_request():
        g.user = app.extensions['accounts'].get(session['user_id']) if 'user_id' in session else None
        if 'user_id' in session and (g.user is None or session.get('auth_version', 0) != g.user.auth_version):
            session.clear()
            g.user = None
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        if request.method in ('POST','PUT','PATCH','DELETE') and not secrets.compare_digest(session['csrf'], request.headers.get('X-CSRF-Token','') if request.is_json else request.form.get('csrf','')):
            if request.path.startswith('/api/'):
                return {'error': 'Invalid request token. Refresh and try again.'}, 400
            abort(400, 'Invalid form token. Refresh and try again.')

    @app.context_processor
    def context():
        return {'csrf_token': session.get('csrf','')}

    @app.get('/')
    def index():
        return render_template('index.html')

    app.register_blueprint(auth)
    app.register_blueprint(typing)
    app.register_blueprint(pipeline_api)
    app.register_blueprint(classrooms)
    app.register_blueprint(progress)
    app.register_blueprint(profile)
    app.register_blueprint(evidence)
    return app

if __name__ == '__main__':
    create_app().run(port=5001)
else:
    app = create_app()
