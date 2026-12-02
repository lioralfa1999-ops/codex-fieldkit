# Open the local approval fixture

Serve this directory with a local static server and open `http://127.0.0.1:8765/`. Python's standard library can serve it.

```sh
python -m http.server --bind 127.0.0.1 8765
```

On Windows, use `py` in place of `python` if your Python installation uses the launcher.

The approval service is simulated in the browser. Open `/?approval=manual` to control completion order without a timer. In this mode, `window.approvalFixture.pending()` returns the IDs of requests waiting for a response. `window.approvalFixture.resolve(id)` delivers the selected response. Use the real page controls to open, confirm, and cancel a review.
