import asyncio
import websockets
import threading
import json
import queue

class BridgeServer:
    def __init__(self):
        self.clients           = set()
        self.loop              = None
        self._activate_cb      = None
        self._sleep_cb         = None
        self._quit_cb          = None
        self._chat_queue       = queue.Queue()

    def on_activate(self, callback):
        """Register callback for when user clicks the widget."""
        self._activate_cb = callback

    def on_sleep(self, callback):
        """Register callback for when user clicks Sleep in widget menu."""
        self._sleep_cb = callback

    def on_quit(self, callback):
        """Register callback for when user clicks Quit in widget menu."""
        self._quit_cb = callback

    async def _handler(self, websocket):
        self.clients.add(websocket)
        print("[ADVENT] Widget connected to bridge.")
        try:
            async for raw in websocket:
                try:
                    msg = json.loads(raw)
                    if msg.get('type') == 'activate' and self._activate_cb:
                        self._activate_cb()
                    elif msg.get('type') == 'chat':
                        text = msg.get('text', '').strip()
                        if text:
                            self._chat_queue.put(text)
                    elif msg.get('type') == 'sleep' and self._sleep_cb:
                        self._sleep_cb()
                    elif msg.get('type') == 'quit' and self._quit_cb:
                        self._quit_cb()
                except Exception:
                    pass
        finally:
            self.clients.discard(websocket)
            print("[ADVENT] Widget disconnected from bridge.")

    async def _broadcast(self, msg: dict):
        if not self.clients:
            return
        dead = set()
        payload = json.dumps(msg)
        for ws in list(self.clients):
            try:
                await ws.send(payload)
            except Exception:
                dead.add(ws)
        self.clients -= dead

    def send_state(self, state: str, **kwargs):
        """
        Thread-safe. Call this from anywhere in Python
        to update the widget's visual state.
        States: idle | listening | processing | speaking | error
        """
        if not self.loop:
            return
        msg = {"type": "state", "state": state, **kwargs}
        asyncio.run_coroutine_threadsafe(self._broadcast(msg), self.loop)

    def send_response(self, text: str):
        """Send a text response back to the widget chat panel."""
        if not self.loop:
            return
        msg = {"type": "response", "text": text}
        asyncio.run_coroutine_threadsafe(self._broadcast(msg), self.loop)
    
    def send_timer_update(self, timers: list):
        """Send timer/alarm status update to widget."""
        if not self.loop:
            return
        msg = {"type": "timer_update", "timers": timers}
        asyncio.run_coroutine_threadsafe(self._broadcast(msg), self.loop)

    def get_chat(self, timeout=0.1):
        """
        Non-blocking check for chat messages from the widget.
        Returns the text string or None.
        """
        try:
            return self._chat_queue.get(timeout=timeout)
        except queue.Empty:
            return None

    def has_chat(self):
        """Check if there are pending chat messages."""
        return not self._chat_queue.empty()

    def start(self, host='localhost', port=8765):
        async def _main():
            async with websockets.serve(self._handler, host, port):
                print(f"[ADVENT] Bridge live on ws://{host}:{port}")
                await asyncio.Future()  # run forever

        def _run():
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            self.loop.run_until_complete(_main())

        threading.Thread(target=_run, daemon=True).start()