Stand-ins for the libraries the original app imports that can't run in the browser (Pyodide). Each keeps the
names and the small part of the interface the app uses, and calls handler.py (through ./api) where the real one
called OpenAI or ran a local model. `backend.py` does the HTTP calls.
