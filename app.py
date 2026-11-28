"""TypeMaster application factory; run with python app.py."""
import os
import secrets
from pathlib import Path
from flask import Flask, abort, g, render_template, request, session
from services.accounts import AccountStore
from routes.auth import auth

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

    @app.before_request
    def prepare_request():
        g.user = app.extensions['accounts'].get(session['user_id']) if 'user_id' in session else None
        if 'csrf' not in session:
            session['csrf'] = secrets.token_urlsafe(32)
        if request.method == 'POST' and not secrets.compare_digest(session['csrf'], request.form.get('csrf','')):
            abort(400, 'Invalid form token. Refresh and try again.')

    @app.context_processor
    def context():
        return {'csrf_token': session.get('csrf','')}

    @app.get('/')
    def index():
        return render_template('index.html')

    app.register_blueprint(auth)
    return app

if __name__ == '__main__':
    create_app().run(port=5001)
else:
    app = create_app()
