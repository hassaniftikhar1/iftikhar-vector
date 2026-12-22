"""FastAPI integration. QUANTH starts on first visit in Vector."""
from pathlib import Path
from threading import Lock
from .engine import Lab,ALL

PAGE=Path(__file__).with_name('index.html')

def mount(app):
    from fastapi.responses import HTMLResponse,JSONResponse
    lock=Lock()
    def lab():
        with lock:
            if not hasattr(app.state,'quanth'):
                app.state.quanth=Lab()
                app.state.quanth.start()
            return app.state.quanth

    @app.get('/quanth/',response_class=HTMLResponse)
    def home():
        return PAGE.read_text()

    @app.get('/quanth/state')
    def state(symbol:str='NVDA'):
        return lab().view(symbol if symbol in ALL else 'NVDA')

    from fastapi import Request
    @app.post('/quanth/{action}')
    def control(action:str, request:Request):
        if request.headers.get('x-quanth')!='paper' or action not in ('pause','resume','check'):
            return JSONResponse({'error':'Use local control'},status_code=403)
        if action=='check':
            lab().run()
        else:
            lab().pause(action=='pause')
        return {'ok':True}
