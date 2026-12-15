"""Integration test for a dedicated, disposable Dex RUA server."""
import argparse
import base64
import io
import json
import time
from urllib.request import build_opener, ProxyHandler, Request

from PIL import Image


def exercise(port):
    client = build_opener(ProxyHandler({}))

    def request(path, keys=None):
        data = keys.encode() if keys else None
        req = Request(f"http://127.0.0.1:{port}/{path}", data, {"X-RUA": "1"})
        with client.open(req, timeout=80) as response:
            result = json.load(response)
        assert "error" not in result, result
        return result

    def check_images(snapshot):
        assert len(snapshot["frames"]) == 4
        for frame in snapshot["frames"]:
            image = Image.open(io.BytesIO(base64.b64decode(frame.split(",")[1])))
            assert image.size == (480, 324) and image.convert("L").getextrema()[1] > 10

    tasks = list(request("tasks"))
    for task in tasks + ["bimanual_assembly"]:
        start = time.monotonic()
        status = request("step", "TASK:" + task)
        assert status["task"] == task and not status["keys"], status
        dual = task.startswith("bimanual_")
        assert set(status["hands"]) == ({"left", "right"} if dual else {"right"})
        initial = request("state")
        assert initial["task"] == task
        check_images(initial)
        moved = request("step", "35w7g")
        assert moved["active"] == ("3" if dual else "2")
        request("step", "H")
        time.sleep(.55)
        final = request("state")
        check_images(final)
        assert final["closeup"] and final["ticks"] > initial["ticks"]
        for side, hand in final["hands"].items():
            assert hand["pos"][0] > initial["hands"][side]["pos"][0], hand
            assert hand["curl"][0] > initial["hands"][side]["curl"][0], hand
        assert request("trace")["task"] == task
        assert request("step", "p")["keys"] == "35w7"
        assert not request("step", "RESET")["keys"]
        request("step", "H")
        print(f"{task:28} ok   {time.monotonic()-start:.1f}s", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8766)
    exercise(parser.parse_args().port)
