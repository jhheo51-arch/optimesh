import sys
from app.auth import Identity
from app.durable import Store,DomainError
store=Store(sys.argv[1])
try:
    crash='--crash' in sys.argv
    token=store.claim(sys.argv[2],Identity(sys.argv[3],'ADMIN'),['pr-1','pr-2'] if crash else ['pr-1'],'execute')
    if crash:
        store.apply(sys.argv[2],token,'pr-1','execute')
        __import__('os')._exit(17)
    print('CLAIMED')
except DomainError as exc:
    print(exc.code)
