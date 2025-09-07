import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
import os
import mahjong_logic as mj_logic # 計算ロジックをインポート

# --- 定数 ---
TILE_WIDTH, TILE_HEIGHT = 50, 75
SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT = 30, 45 
TILE_FOLDER = "tiles"
BG_GREEN = "#0B6121"
BORDER_YELLOW = "#FFD700"
FG_WHITE = "white"

class UkeireAnalyzerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("麻雀 受け入れ牌計算モード")
        self.geometry("1200x900")
        self.configure(bg=BORDER_YELLOW)
        self.selected_tiles = [0] * 34
        self.tile_images = {}
        self.small_tile_images = {}
        self.load_images()
        self.create_widgets()

    def load_images(self):
        try:
            for name in mj_logic.TILE_ORDER:
                path = os.path.join(TILE_FOLDER, f"{name}.png")
                img = Image.open(path)
                self.tile_images[name] = ImageTk.PhotoImage(img.resize((TILE_WIDTH, TILE_HEIGHT)))
                self.small_tile_images[name] = ImageTk.PhotoImage(img.resize((SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT)))
            self.empty_hand_image = ImageTk.PhotoImage(Image.new("RGBA", (TILE_WIDTH, TILE_HEIGHT), (0,0,0,0)))
        except Exception as e:
            messagebox.showerror("画像読み込みエラー", f"'{TILE_FOLDER}' フォルダから画像の読み込みに失敗しました。\nエラー: {e}")
            self.destroy()

    def create_widgets(self):
        main_frame = tk.Frame(self, bg=BG_GREEN)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # 手牌フレームの上に説明文を追加
        instruction_frame = tk.Frame(main_frame, bg=BG_GREEN)
        instruction_frame.pack(pady=(10, 0))
        instruction_font = ("Yu Gothic UI", 11)
        tk.Label(instruction_frame, text="13枚または14枚の手牌を選択してください。13枚の場合はツモを想定して分析します。", bg=BG_GREEN, fg=FG_WHITE, font=instruction_font).pack()
        # ★★★ 追加ここまで ★★★

        self.hand_frame = tk.Frame(main_frame, bg=BG_GREEN)
        self.hand_frame.pack(pady=10)
        self.hand_labels = [tk.Label(self.hand_frame, image=self.empty_hand_image, relief="ridge", bd=1, bg=BG_GREEN) for _ in range(14)]
        for lbl in self.hand_labels: lbl.pack(side="left", padx=2)

        selector_container = tk.Frame(main_frame, bg=BG_GREEN)
        selector_container.pack(pady=5)
        
        selectors = [tk.Frame(selector_container, bg=BG_GREEN) for _ in range(2)]
        for s in selectors: s.pack(side="left", padx=20, anchor="n")
        
        containers = {"萬子": selectors[0], "筒子": selectors[0], "索子": selectors[1], "字牌": selectors[1]}
        for group_name, names in mj_logic.TILE_GROUPS.items():
            parent = containers[group_name]
            group_frame = tk.LabelFrame(parent, text=group_name, padx=5, pady=5, bg=BG_GREEN, fg=FG_WHITE)
            group_frame.pack(side="top", padx=10, pady=5)
            rows = [tk.Frame(group_frame, bg=BG_GREEN) for _ in range(2)]; [r.pack() for r in rows]
            items_per_row = 5 if group_name != "字牌" else 4
            for i, name in enumerate(names):
                target_frame = rows[0] if i < items_per_row else rows[1]
                btn = tk.Button(target_frame, image=self.tile_images[name], command=lambda n=name: self.tile_clicked(n))
                btn.pack(side="left", padx=1, pady=1)

        btn_frame = tk.Frame(main_frame, bg=BG_GREEN)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="クリア", font=("", 12), command=self.clear_all).pack(side="left", padx=10)
        tk.Button(btn_frame, text="分析する", font=("", 12), command=self.analyze).pack(side="left", padx=10)

        # 結果表示エリア（スクロール付き）
        result_outer_frame = tk.Frame(main_frame, bg=BG_GREEN)
        result_outer_frame.pack(pady=10, padx=10, fill="both", expand=True)
        canvas = tk.Canvas(result_outer_frame, bg=BG_GREEN, highlightthickness=0)
        scrollbar = ttk.Scrollbar(result_outer_frame, orient="vertical", command=canvas.yview)
        self.result_frame = tk.Frame(canvas, bg=BG_GREEN)
        self.result_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.result_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def tile_clicked(self, name):
        idx = mj_logic.TILE_INDEX_MAP[name]
        if sum(self.selected_tiles) >= 14: return
        if self.selected_tiles[idx] >= 4: return
        self.selected_tiles[idx] += 1
        self.update_hand_display()

    def remove_tile(self, index):
        if self.selected_tiles[index] > 0:
            self.selected_tiles[index] -= 1
            self.update_hand_display()

    def update_hand_display(self):
        display_list = sorted([i for i, c in enumerate(self.selected_tiles) for _ in range(c)])
        for i in range(14):
            lbl = self.hand_labels[i]
            if i < len(display_list):
                tile_idx = display_list[i]
                img = self.tile_images[mj_logic.INDEX_TILE_MAP[tile_idx]]
                lbl.config(image=img)
                lbl.bind("<Button-1>", lambda e, idx=tile_idx: self.remove_tile(idx))
            else:
                lbl.config(image=self.empty_hand_image); lbl.unbind("<Button-1>")

    def clear_all(self):
        self.selected_tiles = [0] * 34
        self.update_hand_display()
        for widget in self.result_frame.winfo_children(): widget.destroy()

    # ukeire_analyzer_gui.py の UkeireAnalyzerGUI クラス内

    def analyze(self):
        num_tiles = sum(self.selected_tiles)
        # ★★★ ここの条件分岐を修正 ★★★
        if num_tiles not in [13, 14]:
            messagebox.showwarning("入力エラー", "13枚または14枚の手牌を選択してください")
            return
        
        for widget in self.result_frame.winfo_children(): widget.destroy()
        
        try:
            # 13枚の場合は、 analyze_all_discards が内部で14枚にしてくれるわけではないので、
            # シャンテン数と受け入れ牌を直接計算する
            if num_tiles == 13:
                hand13_tuple = tuple(self.selected_tiles)
                shanten = mj_logic.get_hand_shanten(hand13_tuple)
                
                ukeire_tiles = {}
                for j in range(34):
                    if self.selected_tiles[j] < 4:
                        self.selected_tiles[j] += 1
                        # 1枚加えた14枚の手牌でシャンテン数を計算
                        if mj_logic.get_hand_shanten(tuple(self.selected_tiles)) < shanten:
                            ukeire_tiles[j] = 4 - hand13_tuple[j]
                        self.selected_tiles[j] -= 1 # 元に戻す
                
                ukeire_count = sum(ukeire_tiles.values())
                expectation = float('inf') if ukeire_count == 0 else round((shanten + 1) * (70 / ukeire_count), 1)

                # 結果表示用のデータを作成して表示
                result_for_13 = {
                    "discard": -1, # 捨て牌はないので-1
                    "shanten": shanten,
                    "ukeire_count": ukeire_count,
                    "ukeire_tiles": ukeire_tiles,
                    "expectation": expectation
                }
                self.create_result_row(result_for_13)

            # 14枚の場合は、これまで通り何を切るのが最善かを分析
            else: # num_tiles == 14
                results = mj_logic.analyze_all_discards(tuple(self.selected_tiles))
                for row in results: self.create_result_row(row)

        except Exception as e:
            messagebox.showerror("解析エラー", f"解析中にエラーが発生しました。\n{e}")
        # ★★★ 修正ここまで ★★★

    def create_result_row(self, row_data):
        row_frame = tk.Frame(self.result_frame, bg=BG_GREEN)
        row_frame.pack(fill="x", pady=2, padx=5)
        inner_frame = tk.Frame(row_frame, bg="white", bd=2, relief="raised")
        inner_frame.pack(fill="both", expand=True, padx=1, pady=1)
        content_frame = tk.Frame(inner_frame, bg=BG_GREEN, padx=5, pady=5)
        content_frame.pack(fill="both", expand=True)

        # ★★★ ここに条件分岐を追加 ★★★
        # 捨て牌がある場合のみ表示する
        if row_data["discard"] != -1:
            discard_frame = tk.Frame(content_frame, bg=BG_GREEN)
            discard_frame.pack(side="left", padx=10, anchor="n")
            tk.Label(discard_frame, text="捨て牌:", font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack()
            lbl = tk.Label(discard_frame, image=self.tile_images[mj_logic.INDEX_TILE_MAP[row_data["discard"]]], bg=BG_GREEN)
            lbl.pack()

        info_frame = tk.Frame(content_frame, bg=BG_GREEN)
        # ★★★ 捨て牌がない場合は、info_frame の左の余白を調整 ★★★
        info_frame.pack(side="left", padx=(10 if row_data["discard"] == -1 else 20), anchor="n")
        tk.Label(info_frame, text=f'シャンテン数: {row_data["shanten"]}', font=("", 12, "bold"), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")
        tk.Label(info_frame, text=f'受け入れ合計: {row_data["ukeire_count"]}枚', font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")
        tk.Label(info_frame, text=f'アガリ期待巡目: 約{row_data["expectation"]}巡', font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")

        ukeire_frame = tk.Frame(content_frame, bg=BG_GREEN)
        ukeire_frame.pack(side="left", padx=10, anchor="n", fill="x", expand=True)
        tk.Label(ukeire_frame, text="受け入れ牌:", font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")
        ukeire_display = tk.Frame(ukeire_frame, bg=BG_GREEN)
        ukeire_display.pack(anchor="w")
        
        sorted_ukeire = sorted(row_data["ukeire_tiles"].keys())
        for i, tile_idx in enumerate(sorted_ukeire):
            img = self.small_tile_images[mj_logic.INDEX_TILE_MAP[tile_idx]]
            lbl_ukeire = tk.Label(ukeire_display, image=img, bg=BG_GREEN)
            lbl_ukeire.grid(row=i // 14, column=i % 14, padx=1)


if __name__ == "__main__":
    app = UkeireAnalyzerGUI()
    app.mainloop()