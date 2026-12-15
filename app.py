import argparse
import base64
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from copy import copy
from queue import Queue, Empty
from threading import Thread, Condition, Event
from time import monotonic, sleep
from types import SimpleNamespace
from pathlib import Path

import mujoco as mj
import numpy as np
from PIL import Image

from control import KEYS, Session, DEMO, STEPS, VISUAL_FIELDS
from tasks import TASKS, DEFAULT
import traceback


def simplify_visuals(model):
    """Cluster vertices on the renderer's private copy before GL builds its lists."""
    for i, count in enumerate(model.mesh_facenum):
        if count < 800:
            continue
        v = model.mesh_vertadr[i]
        vertices = model.mesh_vert[v:v + model.mesh_vertnum[i]]
        # Keep small parts detailed, especially fingers and the peg.
        spacing = np.clip(np.ptp(vertices, axis=0).max() / 26, .001, .025)
        cells = np.round(vertices / spacing).astype(int)
        _, first, inverse = np.unique(cells, axis=0, return_index=True, return_inverse=True)
        start = model.mesh_faceadr[i]
        faces = slice(start, start + count)
        tri = first[inverse[model.mesh_face[faces]]]
        a, b, c = tri.T
        keep = (a != b) & (b != c) & (c != a)
        n = int(keep.sum())
        if n < 16:
            continue
        dest = slice(start, start + n)
        model.mesh_face[dest] = tri[keep]
        for attr in (model.mesh_facenormal, model.mesh_facetexcoord):
            attr[dest] = attr[faces][keep]
        model.mesh_facenum[i] = n


class Display:
    def __init__(self, env):
        self.env = env
        env.model.vis.quality.offsamples = 0
        env.model.vis.global_.offwidth = max(480, env.model.vis.global_.offwidth)
        env.model.vis.global_.offheight = max(324, env.model.vis.global_.offheight)
        self.renderer = mj.Renderer(env.model, 324, 480)
        overhead = mj.MjvCamera()
        mj.mjv_defaultCamera(overhead)
        overhead.lookat[:] = [-.25, 0, 1.02]
        overhead.distance, overhead.azimuth, overhead.elevation = 1.11, 0, -89.9
        if env.dual:
            self.cameras = ("back", overhead, "handcam_rgb_left", "handcam_rgb_right")
        else:
            # Single-arm XML "back" cameras are below the tabletop.
            overview = mj.MjvCamera()
            mj.mjv_defaultCamera(overview)
            overview.lookat[:] = [-.23, 0, 1.13]
            overview.distance, overview.azimuth, overview.elevation = 1.18, 42, -32
            self.cameras = (overview, overhead, "front", "handcam_rgb")
        self.frames = []
        self.closeup = False

    def detail(self, side):
        cam = mj.MjvCamera()
        mj.mjv_defaultCamera(cam)
        data = self.env.data
        suffix = "_" + side if self.env.dual else ""
        cam.lookat[:] = (data.body("ff_tip" + suffix).xpos + data.body("th_tip" + suffix).xpos) / 2
        cam.distance, cam.elevation = .32, -17
        cam.azimuth = -80 if side == "left" else 80
        return cam

    def render(self):
        r = self.renderer
        frames = []
        cameras = self.cameras
        if self.closeup:
            cameras = (*cameras[:2], self.detail("left"), self.detail("right"))
        for cam in cameras:
            r.update_scene(self.env.data, camera=cam)
            r.scene.flags[mj.mjtRndFlag.mjRND_SHADOW] = False
            stream = io.BytesIO()
            Image.fromarray(r.render()).save(stream, "JPEG", quality=87)
            frames.append("data:image/jpeg;base64," + base64.b64encode(stream.getvalue()).decode())
        self.frames = frames


class Live:
    def __init__(self, session, fast=False):
        self.fast = fast
        self.session = session
        self.commands = Queue()
        self.changed = Condition()
        self.stop = Event()
        self.closeup = False
        self.seq = 0
        self.latest = None
        self.watched = 0
        self.view = self.build_view(session)

    def build_view(self, session):
        # Render from a separate model and data to keep GL off the physics loop.
        model = copy(session.env.model)
        if self.fast:
            simplify_visuals(model)
        return SimpleNamespace(model=model, data=mj.MjData(model), dual=session.dual)

    def switch(self, task):
        new = Session(self.session.seed, task)
        try:
            view = self.build_view(new)
        except Exception:
            new.env.close()
            raise
        old = self.session
        self.session, self.view = new, view
        self.closeup = False
        self.latest = None
        old.env.close()

    def handle(self, keys):
        s = self.session
        if keys.startswith("TASK:"):
            self.switch(keys[5:])
        elif keys == "H":
            self.closeup = not self.closeup
        elif keys == "RESET":
            s.reset()
        elif keys == "DEMO":
            if s.demo_until is not None:
                s.demo_until = None
            elif s.task == DEFAULT and s.seed == 0 and DEMO.startswith(s.keys) and s.keys != DEMO:
                s.demo_until = s.ticks
        else:
            s.demo_until = None
            for key in keys:
                s.press(key)

    def run(self):
        s = self.session
        deadline = monotonic()
        while True:
            sleep(max(0, deadline - monotonic()))
            pending = []
            with self.changed:
                for _ in range(16):
                    try:
                        keys, reply = self.commands.get_nowait()
                    except Empty:
                        break
                    try:
                        self.handle(keys)
                    except Exception as exc:
                        traceback.print_exc()
                        reply.put({"error": str(exc)})
                        deadline = monotonic()
                        continue
                    if keys == "RESET" or keys.startswith("TASK:"):
                        s = self.session
                        deadline = monotonic()
                    pending.append(reply)
                s.tick()
                self.seq += 1
                if pending or self.watched > monotonic():
                    self.status = dict(s.status(), seq=self.seq, closeup=self.closeup)
                    for reply in pending:
                        reply.put(self.status)
                self.changed.notify_all()
            deadline += s.control_dt

    def render(self):
        display = None
        try:
            prev = -1
            while not self.stop.is_set():
                with self.changed:
                    self.changed.wait_for(lambda: self.stop.is_set() or
                        (self.watched > monotonic() and self.seq != prev and
                         getattr(self, "status", {}).get("seq") == self.seq))
                    if self.stop.is_set():
                        break
                    prev = self.seq
                    snapshot = self.status
                    view = self.view
                    env = self.session.env
                    for name in VISUAL_FIELDS:
                        getattr(view.model, name)[:] = getattr(env.model, name)
                    for name in ("qpos", "mocap_pos", "mocap_quat"):
                        getattr(view.data, name)[:] = getattr(env.data, name)
                if display is None or display.env is not view:
                    if display is not None:
                        display.renderer.close()
                    display = Display(view)
                display.closeup = snapshot["closeup"]
                mj.mj_forward(view.model, view.data)
                display.render()
                data = json.dumps(dict(snapshot, frames=display.frames)).encode()
                with self.changed:
                    if view is not self.view:
                        continue
                    self.latest = (prev, data)
                    self.changed.notify_all()
                sleep(.001)
        finally:
            if display is not None:
                display.renderer.close()


class Handler(BaseHTTPRequestHandler):
    def log_request(self, *args):
        pass

    def reply(self, data, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Browser navigated away during a frame.

    def do_GET(self):
        if self.path == "/":
            self.reply(Path("index.html").read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/tasks":
            self.reply(json.dumps(TASKS).encode(), "application/json")
        elif self.path == "/trace":
            with self.server.live.changed:
                s = self.server.live.session
                data = dict(task=s.task, seed=s.seed, steps=STEPS, keys=s.keys, ticks=s.ticks,
                            success=s.success, outcome=s.outcome, key_ticks=list(s.timeline), dt=s.control_dt)
            self.reply(json.dumps(data).encode(), "application/json")
        elif self.path == "/state" or self.path.startswith("/state?after="):
            live = self.server.live
            try:
                after = int(self.path.partition("=")[2] or -1)
            except ValueError:
                return self.send_error(400)
            with live.changed:
                live.watched = monotonic() + 3
                minimum = live.seq + 1 if after < 0 else after + 1
                live.changed.notify_all()
                ok = live.changed.wait_for(lambda: live.latest and live.latest[0] >= minimum, 45)
                result = live.latest
            if not ok:
                return self.send_error(503)
            self.reply(result[1], "application/json")
        else:
            self.send_error(404)

    def do_POST(self):
        # Require a same-origin browser request. Never expose arbitrary file paths.
        if self.path != "/step" or self.headers.get("X-RUA") != "1":
            return self.send_error(403)
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
            return self.send_error(403)
        length = self.headers.get("Content-Length", "")
        if not length.isdigit() or not 1 <= int(length) <= 48:
            return self.send_error(400)
        keys = self.rfile.read(int(length)).decode("ascii", errors="replace")
        if keys.startswith("TASK:"):
            if keys[5:] not in TASKS:
                return self.send_error(400)
        elif len(keys) > 16 or (keys not in ("H", "RESET", "DEMO") and not all(key in KEYS for key in keys)):
            return self.send_error(400)
        reply = Queue()
        self.server.live.commands.put((keys, reply))
        try:
            self.reply(json.dumps(reply.get(timeout=60)).encode(), "application/json")
        except Empty:
            self.send_error(503)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--task", choices=TASKS, default=DEFAULT)
    parser.add_argument("--fast", action="store_true", help="Simplify only the display meshes")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        live = server.live = Live(Session(args.seed, args.task), args.fast)
        renderer = Thread(target=live.render)
        renderer.start()
        Thread(target=server.serve_forever, daemon=True).start()
        print(f"Dex RUA ready at http://127.0.0.1:{server.server_port}")
        try:
            live.run()
        finally:
            live.stop.set()
            with live.changed:
                live.changed.notify_all()
            renderer.join()
            server.shutdown()
            live.session.env.close()
