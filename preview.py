"""Run an isolated demonstration on loopback with a real interval timer."""
import argparse
import logging
from threading import Event, Thread
from collection import publish
from local_store import LocalStore
from web import build


def clock(store, interval, stop):
    while not stop.wait(interval):
        try:
            logging.info("Edition %s",publish(store, "timer"))
        except Exception:
            logging.exception("Publication failed")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=8*60*60)
    parser.add_argument("--port", type=int, default=5058)
    settings=parser.parse_args()
    if settings.interval < 10:
        parser.error("Wait at least ten seconds between previews.")
    stop=Event()
    store=LocalStore()
    thread=Thread(target=clock,args=(store,settings.interval,stop),daemon=True)
    thread.start()
    try:
        build(store).run("127.0.0.1",settings.port,threaded=True)
    finally:
        stop.set()
        thread.join()
        store.pool.shutdown()
