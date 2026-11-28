from flask import Blueprint, abort, current_app, g, redirect, render_template, request, session, url_for
from services.accounts import AccountError
from services.dashboard import DashboardStore

auth = Blueprint('auth', __name__)

def accounts():
    return current_app.extensions['accounts']

@auth.route('/register', methods=['GET','POST'])
def register():
    error = None
    if request.method == 'POST':
        try:
            password = request.form.get('password','')
            if password != request.form.get('confirm',''):
                raise AccountError('Passwords do not match.')
            accounts().register(request.form.get('name',''), request.form.get('email',''), password, request.form.get('role',''))
            return redirect(url_for('auth.login', registered=1))
        except AccountError as exc:
            error = str(exc)
    return render_template('register.html', error=error), 400 if error else 200

@auth.route('/login', methods=['GET','POST'])
def login():
    error = None
    if request.method == 'POST':
        user = accounts().authenticate(request.form.get('email',''), request.form.get('password',''))
        if user:
            session.clear()
            session['user_id'] = user.id
            session['auth_version'] = user.auth_version
            return redirect(url_for('auth.dashboard'))
        error = 'Invalid email or password.'
    return render_template('login.html', error=error), 401 if error else 200

@auth.get('/dashboard')
def dashboard():
    if not g.user:
        return redirect(url_for('auth.login'))
    return redirect(url_for('auth.student' if g.user.role == 'student' else 'auth.instructor'))

@auth.get('/student')
def student():
    if not g.user:
        return redirect(url_for('auth.login'))
    if g.user.role != 'student':
        abort(403)
    return render_template('dashboard.html', role='student', data=DashboardStore(current_app.config['DATABASE']).report(g.user.id))

@auth.get('/instructor')
def instructor():
    if not g.user:
        return redirect(url_for('auth.login'))
    if g.user.role != 'instructor':
        abort(403)
    return render_template('dashboard.html', role='instructor', data=DashboardStore(current_app.config['DATABASE']).report(g.user.id))

@auth.post('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))
