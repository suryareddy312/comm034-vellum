"""Azure Functions Python v2 bindings for the editor, reader and publisher."""
from functools import lru_cache
import json
import azure.functions as func
from cloud import AzureStore
from collection import publish
from editor import Editor
from web import build

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
store = lru_cache(maxsize=1)(AzureStore)


@lru_cache(maxsize=1)
def http_adapter():
    return func.WsgiMiddleware(build(store()).wsgi_app)


@app.route(route="{*path}", methods=["GET","POST"])
def desk(req: func.HttpRequest, context: func.Context) -> func.HttpResponse:
    return http_adapter().handle(req, context)


@app.queue_trigger(arg_name="task", queue_name="labels", connection="Work")
def read_label(task: func.QueueMessage):
    key, token = json.loads(task.get_body())
    Editor(store()).work(key, token)


@app.timer_trigger(schedule="%EDITION_CLOCK%", arg_name="tick",
                   run_on_startup=False, use_monitor=True)
def issue(tick: func.TimerRequest):
    publish(store(), "timer")
