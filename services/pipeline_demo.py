"""Execute the real pipeline in a disposable SQLite database."""
from pathlib import Path
from tempfile import TemporaryDirectory
from secrets import token_urlsafe
from services.accounts import AccountStore
from services.typing_store import TypingStore


def simulate():
    with TemporaryDirectory() as directory:
        path=str(Path(directory)/'demo.db')
        user=AccountStore(path).register('Pipeline Demo','demo@example.test',token_urlsafe(24),'student')
        now=[1000.0]
        store=TypingStore(path,clock=lambda:now[0])
        session=store.start(user.id,'beginner','practice',0)
        now[0]+=20
        result=store.finish(user.id,session['id'],session['passage'][:40],source='manual-simulated')
        return {'simulation':True,'result':result,'pipeline':store.last_pipeline(user.id)}
