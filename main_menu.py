import tkinter as tk
from tkinter import font, messagebox
import subprocess
import sys
import os

# --- 定数 ---
BG_GREEN = "#0B6121"
BORDER_YELLOW = "#FFD700"
FG_WHITE = "white"

class MainMenu(tk.Tk):
    """各麻雀ツールを起動するためのメインメニューGUI"""
    def __init__(self):
        super().__init__()
        self.title("麻雀 分析・練習ツール")
        self.geometry("600x500") # ボタン追加のため少し縦幅を広げます
        self.configure(bg=BG_GREEN)

        title_font = font.Font(family="Yu Gothic UI", size=28, weight="bold")
        button_font = font.Font(family="Yu Gothic UI", size=14)

        tk.Label(
            self, text="麻雀 分析・練習ツール", font=title_font,
            bg=BG_GREEN, fg=BORDER_YELLOW, pady=30
        ).pack()

        button_frame = tk.Frame(self, bg=BG_GREEN, pady=20)
        button_frame.pack(expand=True)

        tk.Button(
            button_frame, text="受け入れ牌計算モード", font=button_font,
            command=lambda: self.launch_script("ukeire_analyzer_gui.py"),
            width=25, pady=10
        ).pack(pady=10)

        tk.Button(
            button_frame, text="点数計算ツール", font=button_font,
            command=lambda: self.launch_script("score_calculator_gui.py"),
            width=25, pady=10
        ).pack(pady=10)

        tk.Button(
            button_frame, text="お手本練習モード", font=button_font,
            command=lambda: self.launch_script("mahjong_practice_gui.py"),
            width=25, pady=10
        ).pack(pady=10)

        # ▼▼▼ 新しいボタンを追加 ▼▼▼
        tk.Button(
            button_frame, text="麻雀 対局モード", font=button_font,
            command=lambda: self.launch_script("mahjong_game_gui.py"), # この行で対局モードを起動
            width=25, pady=10
        ).pack(pady=10)
        # ▲▲▲ ここまで ▲▲▲

    def launch_script(self, script_name):
        """指定されたPythonスクリプトを別プロセスで起動する"""
        try:
            python_executable = sys.executable
            if not os.path.exists(script_name):
                messagebox.showerror("ファイルエラー", f"{script_name} が見つかりません。")
                return
            # subprocess.Popenを使用して非同期にスクリプトを起動
            subprocess.Popen([python_executable, script_name])
        except Exception as e:
            messagebox.showerror("起動エラー", f"{script_name} の起動に失敗しました。\nエラー: {e}")

if __name__ == "__main__":
    app = MainMenu()
    app.mainloop()
