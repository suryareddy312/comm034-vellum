from pathlib import Path
import os
import re
from flask import Flask, render_template, jsonify, request
from werkzeug.exceptions import HTTPException
from editor import Editor, CHOICES
from collection import report, publish

SAMPLES = sorted(Path(__file__).parent.joinpath("examples").glob("*.txt"))


def build(store):
    app = Flask(__name__)
    app.config.update(MAX_CONTENT_LENGTH=840*1024, MAX_FORM_PARTS=15)
    editor = Editor(store)

    @app.after_request
    def protect(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        return response

    @app.errorhandler(Exception)
    def error(exc):
        if isinstance(exc, HTTPException):
            return jsonify(error=exc.description),exc.code
        if isinstance(exc, KeyError):
            return jsonify(error="This ticket expired. Submit the drafts again."),404
        if isinstance(exc, BlockingIOError):
            return jsonify(error=str(exc)),429
        app.logger.exception("Operation failed")
        return jsonify(error="The collection is busy. Try again shortly."),503

    @app.get("/")
    def home():
        return render_template("index.html", samples=[
            dict(name=p.name, text=p.read_text(encoding="utf8")) for p in SAMPLES])

    @app.get("/health")
    def health():
        return dict(backend=type(store).__name__,
                    schedule=os.getenv("EDITION_CLOCK","manual only"),
                    revision=os.getenv("REVISION","local"))

    @app.post("/analyse")
    def analyse():
        files = [(f.filename, f.read()) for f in request.files.getlist("draft")]
        choices = request.form.getlist("show")
        try:
            if request.form.get("example") == "bowl" and not files:
                files = [(p.name, p.read_bytes()) for p in SAMPLES]
            data = editor.submit(files, choices)
        except UnicodeDecodeError:
            return jsonify(error="Save each label in UTF-8 and try again."),400
        except ValueError as exc:
            return jsonify(error=str(exc)),400
        return data, 200 if data["done"] else 202

    @app.get("/jobs/<ticket>")
    def status(ticket):
        if not re.fullmatch("[a-f0-9]{32}", ticket):
            raise KeyError(ticket)
        data = editor.poll(ticket)
        return data, 200 if data["done"] else 202

    @app.get("/collection")
    def gallery():
        return render_template("gallery.html", data=report(store), gallery=True)

    @app.get("/edition")
    def edition():
        return report(store)

    @app.post("/publish")
    def refresh():
        if request.headers.get("X-Vellum") != "edition":
            return jsonify(error="Use the collection’s Publish button."),400
        return publish(store,"button")

    return app


if __name__ == "__main__":
    from local_store import LocalStore
    build(LocalStore()).run("127.0.0.1",5058,threaded=True)
