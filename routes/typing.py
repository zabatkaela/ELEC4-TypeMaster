"""Authenticated typing pages and JSON API."""
from flask import Blueprint, current_app, g, jsonify, redirect, render_template, request, url_for
from services.typing_engine import TypingError

typing = Blueprint('typing',__name__)

def store():
    return current_app.extensions['typing']

def denied():
    if not g.user:
        return jsonify(error='Log in first.'),401
    if g.user.role != 'student':
        return jsonify(error='Student account required.'),403
    return None

@typing.get('/student/typing')
def page():
    if not g.user:
        return redirect(url_for('auth.login'))
    if g.user.role != 'student':
        return 'Student account required.',403
    return render_template('typing.html')

@typing.post('/api/typing-sessions')
def start():
    if (error := denied()) is not None:
        return error
    data = request.get_json(silent=True)
    if not isinstance(data,dict):
        return jsonify(error='Expected a JSON object.'),400
    try:
        return jsonify(store().start(g.user.id,data.get('level'),data.get('mode'),data.get('duration'))),201
    except TypingError as exc:
        return jsonify(error=str(exc)),400

@typing.post('/api/typing-sessions/<token>/result')
def finish(token):
    if (error := denied()) is not None:
        return error
    data = request.get_json(silent=True)
    if not isinstance(data,dict):
        return jsonify(error='Expected a JSON object.'),400
    try:
        return jsonify(store().finish(g.user.id,token,data.get('typed'))),201
    except TypingError as exc:
        return jsonify(error=str(exc)),400
    except LookupError as exc:
        return jsonify(error=str(exc)),404
    except FileExistsError as exc:
        return jsonify(error=str(exc)),409

@typing.get('/api/test-results')
def history():
    if (error := denied()) is not None:
        return error
    return jsonify(store().history(g.user.id))
