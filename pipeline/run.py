"""Run a clearly labeled simulated typing submission, using the real pipeline."""
import json
import secrets
from pathlib import Path
from services.accounts import AccountStore, DuplicateEmail
from services.typing_store import TypingStore

def main():
    path = Path(__file__).resolve().parents[1] / 'instance' / 'typemaster.db'
    path.parent.mkdir(exist_ok=True)
    accounts = AccountStore(str(path))
    # A separate account prevents simulated results from polluting real student history.
    password = secrets.token_urlsafe(24)
    try:
        user = accounts.register('Pipeline CLI Demo','pipeline-cli@example.test',password,'student')
        uid = user.id
    except DuplicateEmail:
        from contextlib import closing
        with closing(accounts._connect()) as db:
            uid = db.execute('SELECT id FROM users WHERE email=?',('pipeline-cli@example.test',)).fetchone()['id']
    now = [1000.0]
    store = TypingStore(str(path),clock=lambda:now[0])
    session = store.start(uid,'beginner','practice',0)
    now[0] += 20
    result = store.finish(uid,session['id'],session['passage'][:40],source='cli-simulated')
    print(json.dumps({'simulation':True,'result':result,'pipeline':store.last_pipeline(uid)},indent=2))

if __name__ == '__main__':
    main()
