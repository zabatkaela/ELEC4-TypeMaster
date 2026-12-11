"""Classroom page and authenticated JSON resources."""
from functools import wraps
from datetime import datetime, timezone
from flask import Response
from services.class_reports import monthly_csv
from flask import Blueprint,current_app,g,jsonify,redirect,render_template,request,url_for
from services.classrooms import ClassroomError,ClassroomForbidden,ClassroomMissing,ClassroomConflict

classrooms=Blueprint('classrooms',__name__)

def store():
    return current_app.extensions['classrooms']

def api(fn):
    @wraps(fn)
    def wrapped(*args,**kwargs):
        if not g.user:
            return jsonify(error='Log in first.'),401
        try:
            return fn(*args,**kwargs)
        except ClassroomConflict as exc:
            return jsonify(error=str(exc)),409
        except ClassroomForbidden as exc:
            return jsonify(error=str(exc)),403
        except ClassroomMissing as exc:
            return jsonify(error=str(exc)),404
        except ClassroomError as exc:
            return jsonify(error=str(exc)),400
    return wrapped

def body():
    data=request.get_json(silent=True)
    if not isinstance(data,dict):
        raise ClassroomError('Expected a JSON object.')
    return data

@classrooms.get('/classes')
def page():
    if not g.user:
        return redirect(url_for('auth.login'))
    return render_template('classes.html')

@classrooms.get('/api/classes')
@api
def list_classes():
    return jsonify(store().list(g.user.id))

@classrooms.post('/api/classes')
@api
def create():
    return jsonify(store().create(g.user.id,body().get('name'))),201

@classrooms.post('/api/class-memberships')
@api
def join():
    return jsonify(store().join(g.user.id,body().get('code'))),201

@classrooms.put('/api/classes/<int:class_id>')
@api
def rename(class_id):
    return jsonify(store().rename(g.user.id,class_id,body().get('name')))

@classrooms.delete('/api/classes/<int:class_id>')
@api
def delete(class_id):
    store().delete(g.user.id,class_id)
    return '',204

@classrooms.delete('/api/class-memberships/<int:class_id>')
@api
def leave(class_id):
    store().leave(g.user.id,class_id)
    return '',204

@classrooms.get('/api/classes/<int:class_id>/members')
@api
def members(class_id):
    return jsonify(store().members(g.user.id,class_id))

@classrooms.get('/api/classes/<int:class_id>/leaderboard')
@api
def leaderboard(class_id):
    raw=request.args.get('duration','60')
    if raw not in ('15','30','60','120'):
        raise ClassroomError('Invalid duration.')
    duration=int(raw)
    return jsonify(store().leaderboard(g.user.id,class_id,request.args.get('level','beginner'),duration))

def monthly_report(class_id, *, owner_only=False):
    raw=request.args.get('duration','60')
    if raw not in ('15','30','60','120'):
        raise ClassroomError('Invalid duration.')
    return store().monthly(g.user.id,class_id,request.args.get('month',datetime.now(timezone.utc).strftime('%Y-%m')),request.args.get('level','beginner'),int(raw),owner_only=owner_only)

@classrooms.get('/api/classes/<int:class_id>/monthly')
@api
def monthly(class_id):
    return jsonify(monthly_report(class_id))

@classrooms.get('/api/classes/<int:class_id>/monthly.csv')
@api
def export_monthly(class_id):
    report = monthly_report(class_id, owner_only=True)
    level = request.args.get('level','beginner')
    duration = request.args.get('duration','60')
    response = Response(monthly_csv(report, level, duration), mimetype='text/csv')
    response.headers['Content-Disposition'] = f'attachment; filename="class-{class_id}-{report["month"]}-{level}-{duration}s.csv"'
    response.headers['Cache-Control'] = 'private, no-store'
    return response

@classrooms.get('/classes/<int:class_id>/monthly-report')
@api
def print_monthly(class_id):
    report = monthly_report(class_id, owner_only=True)
    response = current_app.make_response(render_template('monthly_report.html', report=report, class_id=class_id,
        level=request.args.get('level','beginner'), duration=request.args.get('duration','60')))
    response.headers['Cache-Control'] = 'private, no-store'
    return response
