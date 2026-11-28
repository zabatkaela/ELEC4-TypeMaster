"""Private profile settings shared by students and instructors."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for
from services.accounts import AccountError

profile = Blueprint('profile', __name__)


@profile.route('/profile', methods=['GET', 'POST'])
def page():
    if not g.user:
        return redirect(url_for('auth.login'))
    error = None
    values = dict(name=g.user.name, nickname=g.user.nickname, bio=g.user.bio)
    if request.method == 'POST':
        store = current_app.extensions['accounts']
        action = request.form.get('action')
        try:
            if action == 'profile':
                values = {key: request.form.get(key, '') for key in values}
                store.update_profile(g.user.id, **values)
                flash('Profile updated.', 'notice')
            elif action == 'password':
                store.change_password(g.user.id, request.form.get('current',''),
                                      request.form.get('new',''), request.form.get('confirm',''))
                # Log out this session too; other sessions have the old auth_version.
                session.clear()
                return redirect(url_for('auth.login', password_changed=1))
            else:
                raise AccountError('Unknown profile action.')
            return redirect(url_for('profile.page'))
        except AccountError as exc:
            error = str(exc)
    response = current_app.make_response((render_template('profile.html', values=values, error=error), 400 if error else 200))
    response.headers['Cache-Control'] = 'private, no-store'
    return response
