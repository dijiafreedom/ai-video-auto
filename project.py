#!/usr/bin/env python3
"""多端同步: 项目 = 可携带的单个 project.json.

一个商品一个文件, 放在 projects/ 下, 内容只有相对路径,
手机和电脑用同一份文件就能接着做. 同步方法见 README:
Git / 网盘 / U 盘, 同步 projects/ 和 output/ 两个目录即可.

project.json 格式:
    {
      "name": "便携折叠水杯",            # 商品名
      "price": "29.9元",                 # 价格
      "points": ["卖点1", "卖点2"],      # 卖点, 每条一段
      "images_dir": "images/shuibei",   # 相对路径(相对仓库根目录), 可为空
      "voice": "zh-CN-XiaoxiaoNeural"   # 配音音色, null 表示无声
    }

本模块被 make_video.py / batch.py / web_ui.py 共用.
"""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

PROJECT_KEYS = ("name", "price", "points", "images_dir", "voice",
                "prompt", "images", "canvas")


def slugify(name):
    """商品名 -> 文件名可用的 slug; 中文保留, 只替换文件系统禁用的字符."""
    slug = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff_.-]+", "-", (name or "").strip())
    return slug.strip("-")


def project_filename(name, fallback="product"):
    slug = slugify(name)
    if slug:
        return f"{slug}.json"
    return f"{fallback}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"


def normalize(data):
    """商品 dict -> 标准 project dict(只保留已知字段, 补默认值).

    v3 画布字段也保留: prompt(提示词)、images(图片相对路径列表)、
    canvas({nodes, edges, camera}, 节点位置/缩放都在里面)。
    """
    out = {
        "name": data.get("name", "商品"),
        "price": data.get("price", ""),
        "points": data.get("points") or data.get("selling_points") or [],
        "images_dir": data.get("images_dir") or "",
        "voice": data.get("voice"),  # None = 无声
        "prompt": data.get("prompt") or "",
        "images": list(data.get("images") or []),
    }
    if data.get("canvas"):
        out["canvas"] = data["canvas"]
    return out


def load_project(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not data.get("name") or not data.get("points"):
        raise ValueError(f"project.json 缺 name 或 points: {path}")
    return normalize(data)


def save_project(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = normalize(data)
    out["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def list_projects(projects_dir):
    """返回 projects/ 下所有 project 的 (文件名, 数据) 列表, 按文件名排序."""
    projects_dir = Path(projects_dir)
    if not projects_dir.is_dir():
        return []
    result = []
    for p in sorted(projects_dir.glob("*.json")):
        try:
            result.append((p.name, load_project(p)))
        except Exception:
            continue
    return result


def export_project(src, dest):
    """导出: 把一份 project.json 复制到任意位置(发给手机/另一台电脑)."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return dest


def import_project(src, projects_dir):
    """导入: 把一份 project.json 复制进 projects/, 文件名按商品名重算.

    同名文件会被覆盖(以导入的为准). 返回导入后的路径.
    """
    data = load_project(src)
    dest = Path(projects_dir) / project_filename(data["name"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return dest
