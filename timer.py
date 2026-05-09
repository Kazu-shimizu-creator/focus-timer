#!/usr/bin/env python3
"""Focus Timer — ポモドーロ風ターミナルタイマー"""

import time
import sys
import os
import signal
import subprocess
from datetime import datetime

# ANSI カラーコード
RED    = "\033[91m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
RESET  = "\033[0m"

BAR_WIDTH = 40

sessions = []
interrupted = False


def clear_line():
    sys.stdout.write("\r\033[K")
    sys.stdout.flush()


def move_up(n=1):
    sys.stdout.write(f"\033[{n}A")
    sys.stdout.flush()


def hide_cursor():
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def show_cursor():
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


def play_sound():
    sounds = [
        "/System/Library/Sounds/Glass.aiff",
        "/System/Library/Sounds/Ping.aiff",
        "/System/Library/Sounds/Tink.aiff",
    ]
    for s in sounds:
        if os.path.exists(s):
            subprocess.Popen(["afplay", s], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return


def progress_bar(elapsed, total, color):
    pct = elapsed / total
    filled = int(BAR_WIDTH * pct)
    bar = "█" * filled + "░" * (BAR_WIDTH - filled)
    return f"{color}[{bar}]{RESET} {int(pct * 100):3d}%"


def format_time(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m:02d}:{s:02d}"


def countdown(label, total_seconds, color, icon):
    hide_cursor()
    start = time.time()

    # 3行分のスペースを確保
    print()
    print()
    print()

    try:
        while True:
            elapsed = time.time() - start
            remaining = total_seconds - elapsed

            if remaining <= 0:
                break

            bar = progress_bar(elapsed, total_seconds, color)
            elapsed_str  = format_time(elapsed)
            remain_str   = format_time(remaining)

            move_up(3)
            clear_line()
            print(f"  {BOLD}{color}{icon}  {label}{RESET}")
            clear_line()
            print(f"  {bar}")
            clear_line()
            print(f"  {DIM}経過 {elapsed_str}  残り {CYAN}{remain_str}{RESET}")

            sys.stdout.flush()
            time.sleep(0.25)

        # 完了表示
        move_up(3)
        clear_line()
        print(f"  {BOLD}{color}{icon}  {label}{RESET}")
        clear_line()
        print(f"  {color}[{'█' * BAR_WIDTH}]{RESET} 100%")
        clear_line()
        print(f"  {GREEN}{BOLD}完了！{RESET}")
        print()

        play_sound()
        return True

    except KeyboardInterrupt:
        return False

    finally:
        show_cursor()


def ask_duration(prompt, default):
    try:
        val = input(f"  {prompt} [{default}分] → ").strip()
        if val == "":
            return default
        v = int(val)
        return v if v > 0 else default
    except (ValueError, EOFError):
        return default


def print_summary():
    if not sessions:
        return

    print(f"\n{BOLD}  ── セッション記録 ─────────────────{RESET}")
    total_focus = sum(s["duration"] for s in sessions if s["type"] == "focus")
    focus_count = sum(1 for s in sessions if s["type"] == "focus")

    for i, s in enumerate(sessions, 1):
        icon = "🍅" if s["type"] == "focus" else "☕"
        label = "集中" if s["type"] == "focus" else "休憩"
        print(f"  {DIM}#{i:02d}{RESET}  {icon} {label}  {s['duration']}分  {DIM}{s['started_at']}{RESET}")

    print(f"\n  {GREEN}{BOLD}集中セッション: {focus_count}回 / 合計 {total_focus}分{RESET}")
    print()


def handle_sigint(sig, frame):
    global interrupted
    interrupted = True
    show_cursor()
    print(f"\n\n  {YELLOW}中断しました。{RESET}")
    print_summary()
    sys.exit(0)


def main():
    signal.signal(signal.SIGINT, handle_sigint)

    os.system("clear")
    print(f"""
  {BOLD}{CYAN}🍅 Focus Timer{RESET}
  {DIM}ポモドーロ風ターミナルタイマー{RESET}
""")

    work_min  = ask_duration("集中時間 (分)", 25)
    break_min = ask_duration("休憩時間 (分)", 5)
    print()

    session_num = 0

    while True:
        session_num += 1
        print(f"  {DIM}─── セッション {session_num} ───────────────────{RESET}\n")

        started = datetime.now().strftime("%H:%M")
        ok = countdown(
            f"集中タイム  ({work_min}分)",
            work_min * 60,
            RED,
            "🍅"
        )

        if not ok:
            print(f"\n  {YELLOW}中断しました。{RESET}")
            print_summary()
            break

        sessions.append({"type": "focus", "duration": work_min, "started_at": started})

        # 次のアクションを確認
        try:
            print(f"  {BOLD}休憩しますか？  [Enter] 休憩  [s] スキップ  [q] 終了{RESET}  ", end="")
            choice = input().strip().lower()
        except EOFError:
            choice = ""

        if choice == "q":
            print_summary()
            break

        if choice != "s":
            started_b = datetime.now().strftime("%H:%M")
            ok = countdown(
                f"休憩タイム  ({break_min}分)",
                break_min * 60,
                GREEN,
                "☕"
            )
            if not ok:
                print(f"\n  {YELLOW}中断しました。{RESET}")
                sessions.append({"type": "break", "duration": break_min, "started_at": started_b})
                print_summary()
                break
            sessions.append({"type": "break", "duration": break_min, "started_at": started_b})

        try:
            print(f"\n  {BOLD}続けますか？  [Enter] 次のセッション  [q] 終了{RESET}  ", end="")
            choice = input().strip().lower()
        except EOFError:
            choice = "q"

        if choice == "q":
            print_summary()
            break

        print()


if __name__ == "__main__":
    main()
