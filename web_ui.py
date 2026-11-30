#!/usr/bin/env python3
"""网页界面 v2: 只用 Python 标准库, 不引入重型框架.

打开后在浏览器里填商品名、价格、卖点(每行一条)、选配音,
点生成后调用 make_video.py 出片, 页面上可预览 / 下载 mp4 和 srt.

同时读写同一份 project.json(projects/ 下), 和命令行是同一份文件,
手机和电脑用同一份文件就能接着做(同步方法见 README).

用法:
    python3 web_ui.py                # http://127.0.0.1:8000
    python3 web_ui.py --port 8001
    ./start.sh                       # 一键启动(还会自动打开浏览器)
"""
import argparse
import html
import json
import mimetypes
import sys
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_video import build_product, DEFAULT_VOICE  # noqa: E402
from project import list_projects, load_project, project_filename, save_project  # noqa: E402

ROOT = Path(__file__).resolve().parent
PROJECTS_DIR = ROOT / "projects"
OUTPUT_DIR = ROOT / "output"
ASSETS_DIR = ROOT / "assets"  # v3 画布上传的图片, 相对路径 assets/<商品>/xxx.jpg
VOICES = ["zh-CN-XiaoxiaoNeural", "zh-CN-YunyangNeural", "zh-CN-YunjianNeural"]

HINT = ("第一步: 在下面填商品名和卖点(每行一条), 点“保存为项目”, "
        "再点“生成视频”就行. 不会就先看 <a href=\"/tutorial\">新手教程</a>.")


def md_to_html(path):
    """把 docs/TUTORIAL.md 转成简单 HTML(只处理标题、代码块、列表)."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    out, in_code, in_list = [], False, False
    for line in lines:
        if line.startswith("```"):
            out.append("</pre>" if in_code else "<pre>")
            in_code = not in_code
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        if line.startswith("### "):
            out.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{html.escape(line[2:])}</li>")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            if line.strip():
                out.append(f"<p>{html.escape(line)}</p>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def page(title, body):
    return ("<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{html.escape(title)}</title>"
            "<style>body{font-family:system-ui;max-width:760px;margin:24px auto;padding:0 16px}"
            "input,textarea,select{width:100%;padding:8px;margin:4px 0 12px;box-sizing:border-box}"
            "button{padding:10px 18px;margin-right:8px}.hint{background:#f0f7ff;padding:12px}"
            "video{width:100%;max-width:360px}</style></head><body>"
            f"<h1>{html.escape(title)}</h1>{body}"
            "<hr><p><a href=\"/\">首页</a> | <a href=\"/tutorial\">新手教程</a></p>"
            "</body></html>").encode("utf-8")


def form_page(load=None, msg=""):
    projects = list_projects(PROJECTS_DIR)
    data = {"name": "", "price": "", "points": [], "voice": DEFAULT_VOICE}
    if load:
        try:
            data = load_project(PROJECTS_DIR / load)
        except Exception:
            msg = f"加载项目失败: {load}"
    points_text = "\n".join(data.get("points") or [])
    voice_opts = "".join(
        f"<option value=\"{v}\" {'selected' if v == data.get('voice') else ''}>{v}</option>"
        for v in VOICES)
    voice_opts += (f"<option value=\"\" {'selected' if not data.get('voice') else ''}>"
                   "无配音(只出字幕)</option>")
    plist = "".join(
        f"<li><a href=\"/?load={html.escape(fn)}\">{html.escape(d['name'])}</a>"
        f" — {html.escape(d.get('price', ''))}"
        f" (<a href=\"/projects/{html.escape(fn)}\">下载 project.json</a>)</li>"
        for fn, d in projects) or "<li>还没有项目, 填表保存一个吧</li>"
    body = ("<p class=\"hint\">想在画布上拼图出片? 去 "
            "<a href=\"/canvas\">无限画布</a>: 放一张图、写一句话、加提示词, 一键出片.</p>"
            f"<p class=\"hint\">{HINT}</p>"
            + (f"<p>{html.escape(msg)}</p>" if msg else "")
            + "<form method=\"post\" action=\"/generate\">"
            "商品名 <input name=\"name\" required value=\"" + html.escape(data["name"]) + "\">"
            "价格 <input name=\"price\" value=\"" + html.escape(data.get("price", "")) + "\">"
            "卖点(每行一条) <textarea name=\"points\" rows=\"5\" required>" + html.escape(points_text) + "</textarea>"
            f"配音 <select name=\"voice\">{voice_opts}</select>"
            "<button type=\"submit\">生成视频</button>"
            "<button type=\"submit\" formaction=\"/save\">保存为项目</button></form>"
            f"<h2>已保存的项目</h2><ul>{plist}</ul>")
    return page("ai-video-auto — 带货视频一键出片", body)


def result_page(out_mp4, srt, timeline, voice_note):
    rel = Path(out_mp4).relative_to(OUTPUT_DIR)
    srt_rel = Path(srt).relative_to(OUTPUT_DIR)
    body = (f"<p>已生成: {len(timeline['segments'])} 段, "
            f"{timeline['total_duration']} 秒, 音频={'有' if timeline['has_audio'] else '无'}"
            f"<br>配音: {html.escape(voice_note)}</p>"
            f"<video controls src=\"/output/{html.escape(str(rel))}\"></video>"
            f"<p><a href=\"/output/{html.escape(str(rel))}\" download>下载 mp4</a> | "
            f"<a href=\"/output/{html.escape(str(srt_rel))}\" download>下载字幕 srt</a></p>")
    return page("生成完成", body)


def _json_bytes(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def _parse_multipart(body, ctype):
    """最小 multipart 解析(只用标准库): 返回 {字段名: (文件名, bytes)}."""
    import re
    m = re.search(r"boundary=([^;]+)", ctype or "")
    if not m:
        return {}
    boundary = ("--" + m.group(1).strip().strip('"')).encode()
    out = {}
    for part in body.split(boundary):
        if b"\r\n\r\n" not in part:
            continue
        head, data = part.split(b"\r\n\r\n", 1)
        if data.endswith(b"\r\n"):
            data = data[:-2]
        hm = re.search(rb'name="([^"]+)"(?:;\s*filename="([^"]*)")?', head)
        if hm:
            out[hm.group(1).decode()] = (hm.group(2).decode() if hm.group(2) else None, data)
    return out


def _safe_filename(name):
    import re
    base = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff_.\-]+", "_", (name or "image").strip())
    return base.strip("._") or "image.jpg"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # 安静一点, 不刷日志
        pass

    def _send(self, body, ctype="text/html; charset=utf-8"):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, url):
        self.send_response(303)
        self.send_header("Location", url)
        self.end_headers()

    def do_GET(self):  # noqa: N802 - http.server 命名
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            q = urllib.parse.parse_qs(parsed.query)
            load = q.get("load", [None])[0]
            self._send(form_page(load=load, msg=q.get("msg", [""])[0]))
        elif parsed.path == "/tutorial":
            self._send(page("新手教程", md_to_html(ROOT / "docs" / "TUTORIAL.md")))
        elif parsed.path == "/canvas":
            self._send((ROOT / "canvas.html").read_bytes(), "text/html; charset=utf-8")
        elif parsed.path == "/api/canvas":
            q = urllib.parse.parse_qs(parsed.query)
            fname = q.get("project", ["demo-canvas.json"])[0]
            target = (PROJECTS_DIR / fname).resolve()
            if not str(target).startswith(str(PROJECTS_DIR.resolve())) or not target.is_file():
                self._send(_json_bytes({"ok": False, "error": "no such project"}),
                           "application/json")
                return
            try:
                data = load_project(target)
                self._send(_json_bytes({"ok": True, "name": data["name"],
                                        "price": data.get("price", ""),
                                        "voice": data.get("voice"),
                                        "canvas": data.get("canvas")}),
                           "application/json")
            except Exception as e:  # noqa: BLE001
                self._send(_json_bytes({"ok": False, "error": str(e)}), "application/json")
        elif parsed.path.startswith("/output/"):
            self._serve_file(OUTPUT_DIR, parsed.path[len("/output/"):])
        elif parsed.path.startswith("/assets/"):
            self._serve_file(ASSETS_DIR, parsed.path[len("/assets/"):])
        elif parsed.path.startswith("/projects/"):
            self._serve_file(PROJECTS_DIR, parsed.path[len("/projects/"):])
        else:
            self.send_error(404, "not found")

    def _serve_file(self, base, rel):
        target = (base / urllib.parse.unquote(rel)).resolve()
        if not str(target).startswith(str(base.resolve())) or not target.is_file():
            self.send_error(404, "not found")
            return
        ctype, _ = mimetypes.guess_type(str(target))
        self._send(target.read_bytes(), ctype or "application/octet-stream")

    def do_POST(self):  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)
        # ---- v3 画布接口: JSON / multipart, 在表单解析之前处理 ----
        if parsed.path == "/api/canvas/save":
            try:
                data = json.loads(raw.decode("utf-8"))
                from project import slugify as _slug
                fname = data.get("filename") or project_filename(data.get("name", "canvas"))
                fname = _safe_filename(fname)
                if not fname.endswith(".json"):
                    fname += ".json"
                save_project(PROJECTS_DIR / fname, data)
                self._send(_json_bytes({"ok": True, "file": fname}), "application/json")
            except Exception as e:  # noqa: BLE001
                self._send(_json_bytes({"ok": False, "error": str(e)}), "application/json")
            return
        if parsed.path == "/canvas/upload":
            try:
                parts = _parse_multipart(raw, self.headers.get("Content-Type", ""))
                fname, blob = parts.get("image", (None, b""))
                proj = parts.get("project", (None, b"canvas"))[1].decode("utf-8", "ignore") or "canvas"
                if not blob:
                    raise ValueError("没收到图片")
                from project import slugify as _slug
                slug = _slug(proj) or "canvas"
                dest_dir = ASSETS_DIR / slug
                dest_dir.mkdir(parents=True, exist_ok=True)
                name = _safe_filename(fname or "image.jpg")
                dest = dest_dir / name
                if dest.exists():
                    dest = dest_dir / (dest.stem + "-" + __import__("time").strftime("%H%M%S") + dest.suffix)
                dest.write_bytes(blob)
                rel = f"assets/{slug}/{dest.name}"
                self._send(_json_bytes({"ok": True, "path": rel, "url": "/" + rel}),
                           "application/json")
            except Exception as e:  # noqa: BLE001
                self._send(_json_bytes({"ok": False, "error": str(e)}), "application/json")
            return
        if parsed.path == "/canvas/generate":
            try:
                data = json.loads(raw.decode("utf-8"))
                from project import slugify as _slug
                fname = project_filename(data.get("name", "canvas"))
                save_project(PROJECTS_DIR / fname, data)  # 出片即保存, 刷新不丢
                slug = _slug(data.get("name", "canvas")) or "canvas"
                out = OUTPUT_DIR / "canvas" / slug / "video.mp4"
                r = build_product(data, out, voice=data.get("voice"),
                                  no_voice=not data.get("voice"), base_dir=str(ROOT))
                rel = out.relative_to(OUTPUT_DIR)
                srt_rel = Path(r["srt"]).relative_to(OUTPUT_DIR)
                self._send(_json_bytes({
                    "ok": True, "video_url": f"/output/{rel}", "srt_url": f"/output/{srt_rel}",
                    "duration": r["timeline"]["total_duration"],
                    "segments": len(r["timeline"]["segments"]),
                    "voice_note": r["voice_note"]}), "application/json")
            except Exception as e:  # noqa: BLE001
                self._send(_json_bytes({"ok": False, "error": str(e)}), "application/json")
            return
        form = urllib.parse.parse_qs(raw.decode("utf-8"))
        get = lambda k: form.get(k, [""])[0].strip()  # noqa: E731
        data = {
            "name": get("name"),
            "price": get("price"),
            "points": [p.strip() for p in get("points").splitlines() if p.strip()],
            "images_dir": "",
            "voice": get("voice") or None,
        }
        if self.path == "/save":
            fname = project_filename(data["name"])
            save_project(PROJECTS_DIR / fname, data)
            self._redirect(f"/?msg={urllib.parse.quote('已保存为项目 ' + fname)}")
            return
        if self.path == "/generate":
            from project import project_filename as _pf
            fname = _pf(data["name"])
            save_project(PROJECTS_DIR / fname, data)  # 生成即自动保存, 手机电脑接着做
            out = OUTPUT_DIR / Path(fname).stem / "video.mp4"
            try:
                r = build_product(data, out, voice=data["voice"],
                                  no_voice=not data["voice"], base_dir=str(ROOT))
            except Exception as e:  # noqa: BLE001 - 把错误显示在页面上
                self._send(page("生成失败", f"<p>出错了: {html.escape(str(e))}</p>"
                              "<p><a href=\"/\">返回重填</a></p>"))
                return
            self._send(result_page(r["video"], r["srt"], r["timeline"], r["voice_note"]))
            return
        self.send_error(404, "not found")


def main():
    ap = argparse.ArgumentParser(description="ai-video-auto 网页界面")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"打开浏览器访问: http://{args.host}:{args.port}/  (按 Ctrl+C 停止)")
    srv.serve_forever()


if __name__ == "__main__":
    main()
