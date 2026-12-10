#!/bin/bash
# 水豚噜噜桌宠 启动器（双击运行）
# 首次运行会自动创建 Python 虚拟环境并安装 PySide6，之后双击即可直接启动。
HERE="$(cd "$(dirname "$0")" && pwd)"
# 启动器既可以放在 LuluDesktopPet 文件夹旁边（桌面快捷方式），也可以放在项目文件夹里面
if [ -d "$HERE/lulu_pet" ]; then APP_DIR="$HERE"; else APP_DIR="$HERE/LuluDesktopPet"; fi
VENV="$APP_DIR/.venv"
LOG="$APP_DIR/lulu.log"

if [ ! -d "$APP_DIR/lulu_pet" ]; then
  echo "找不到程序文件夹：$APP_DIR"
  echo "请保持“噜噜桌宠.command”和“LuluDesktopPet”文件夹在同一个位置。"
  read -n 1 -s -r -p "按任意键关闭…"; exit 1
fi
cd "$APP_DIR" || exit 1

version_ok() { "$1" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' >/dev/null 2>&1; }

find_python() {
  export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
  local c
  for c in python3.12 python3.13 python3.11 python3.14 python3 \
           /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
           "$HOME/miniconda3/bin/python3" "$HOME/anaconda3/bin/python3" \
           "$HOME/miniforge3/bin/python3" /opt/anaconda3/bin/python3 /opt/miniconda3/bin/python3; do
    local p; p="$(command -v "$c" 2>/dev/null)" || continue
    if version_ok "$p"; then echo "$p"; return 0; fi
  done
  return 1
}

if [ ! -x "$VENV/bin/python" ] || ! "$VENV/bin/python" -c "import PySide6" >/dev/null 2>&1; then
  echo "首次运行：正在准备环境，大约需要 1~3 分钟…"
  PY="$(find_python)"
  if [ -z "$PY" ]; then
    echo
    echo "没有找到 Python 3.11 或更高版本（macOS 自带的 3.9 版本太旧）。"
    echo "请先安装 Python：即将为你打开 https://www.python.org/downloads/macos/"
    echo "下载并安装 macOS installer 后，再双击本图标即可。"
    open "https://www.python.org/downloads/macos/"
    read -n 1 -s -r -p "按任意键关闭…"; exit 1
  fi
  echo "使用 Python：$PY ($("$PY" --version 2>&1))"
  rm -rf "$VENV"
  "$PY" -m venv "$VENV" || { echo "创建虚拟环境失败"; read -n 1 -s -r -p "按任意键关闭…"; exit 1; }
  "$VENV/bin/python" -m pip install --upgrade pip -q -i https://pypi.tuna.tsinghua.edu.cn/simple >/dev/null 2>&1
  "$VENV/bin/python" -m pip install "PySide6>=6.7" -i https://pypi.tuna.tsinghua.edu.cn/simple \
    || "$VENV/bin/python" -m pip install "PySide6>=6.7" \
    || { echo "安装 PySide6 失败，请检查网络后重试。"; read -n 1 -s -r -p "按任意键关闭…"; exit 1; }
  echo "环境准备完成。"
fi

# 只保留一只噜噜：先关掉所有已经在运行的噜噜，再启动新的
if pgrep -f -- "-m lulu_pet" >/dev/null 2>&1; then
  echo "正在关闭已经在运行的噜噜…"
  pkill -f -- "-m lulu_pet"
  for _ in 1 2 3 4 5 6; do
    pgrep -f -- "-m lulu_pet" >/dev/null 2>&1 || break
    sleep 0.5
  done
  pkill -9 -f -- "-m lulu_pet" >/dev/null 2>&1
  sleep 0.5
fi

nohup "$VENV/bin/python" -m lulu_pet >"$LOG" 2>&1 &
sleep 3
if kill -0 $! 2>/dev/null; then
  echo "噜噜已启动！这个终端窗口可以直接关闭。"
  echo "退出噜噜：右键点击噜噜 → 退出，或使用菜单栏图标。"
  sleep 2
  osascript -e 'tell application "Terminal" to close (every window whose name contains "噜噜桌宠")' >/dev/null 2>&1 &
else
  echo "启动失败，错误信息如下（也保存在 $LOG）："
  cat "$LOG"
  read -n 1 -s -r -p "按任意键关闭…"
fi
