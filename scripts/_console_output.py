#!/usr/bin/env python3
"""scripts 内部 stdout/stderr 编码边界。"""

import sys


def configure_stdio_utf8() -> None:
    """尽力把 CLI stdout/stderr 固定为 UTF-8，无法编码字符用 replacement。

    只在 CLI main() 内调用，避免 import time 改变宿主进程 stdio。对不支持
    reconfigure 的 stream 或受限宿主静默降级；输出可读性不得阻断检查语义。
    """
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass
