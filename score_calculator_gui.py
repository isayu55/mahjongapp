import tkinter as tk
from tkinter import messagebox, font
from PIL import Image, ImageTk
import os
import mahjong_logic as mj_logic
import score_logic as sc_logic

# --- 定数 ---
TILE_WIDTH, TILE_HEIGHT = 45, 68
TILE_FOLDER = "tiles"
BG_GREEN = "#0B6121"
BORDER_YELLOW = "#FFD700"
FG_WHITE = "white"

class ScoreCalculatorGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("麻雀 点数計算ツール")
        self.geometry("1100x950")
        self.configure(bg=BORDER_YELLOW)
        
        self.open_melds = []
        self.hand_tiles = [0] * 34
        self.selected_hand_indices = set()
        self.winning_tile_idx = -1
        self.winning_tile_value = -1
        self.tile_images = {}
        self.load_images()

        self.is_riichi = tk.BooleanVar()
        self.win_type = tk.StringVar(value="ron")
        self.round_wind = tk.StringVar(value="east")
        self.seat_wind = tk.StringVar(value="east")
        self.dora_count = tk.IntVar(value=0)

        self.create_widgets()
        self.update_all_displays()

    def load_images(self):
        try:
            for name in mj_logic.TILE_ORDER:
                self.tile_images[name] = ImageTk.PhotoImage(Image.open(os.path.join(TILE_FOLDER, f"{name}.png")).resize((TILE_WIDTH, TILE_HEIGHT)))
            self.empty_hand_image = ImageTk.PhotoImage(Image.new("RGBA", (TILE_WIDTH, TILE_HEIGHT)))
        except Exception as e:
            messagebox.showerror("画像読み込みエラー", f"'{TILE_FOLDER}' フォルダから画像の読み込みに失敗しました。")
            self.destroy()

    def create_widgets(self):
        main_frame = tk.Frame(self, bg=BG_GREEN); main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        open_melds_frame = tk.LabelFrame(main_frame, text="鳴き面子 (Open Melds)", bg=BG_GREEN, fg=FG_WHITE, font=("Yu Gothic UI", 11, "bold"))
        open_melds_frame.pack(pady=5)
        self.open_meld_labels_frame = tk.Frame(open_melds_frame, bg=BG_GREEN)
        self.open_meld_labels_frame.pack(padx=5, pady=5)

        hand_display_frame = tk.Frame(main_frame, bg=BG_GREEN)
        hand_display_frame.pack(pady=5)
        instruction_font = font.Font(family="Yu Gothic UI", size=11)
        tk.Label(hand_display_frame, text="手牌: 左クリックで削除 / Ctrl+左クリックで鳴き選択 / 右クリックでアガリ牌選択", bg=BG_GREEN, fg=FG_WHITE, font=instruction_font).pack()
        self.hand_frame = tk.Frame(hand_display_frame, bg=BG_GREEN)
        self.hand_frame.pack(pady=5)
        self.hand_labels = [tk.Label(self.hand_frame, image=self.empty_hand_image, bg=BG_GREEN, relief="flat", borderwidth=2) for _ in range(14)]
        for lbl in self.hand_labels: lbl.pack(side="left", padx=2)
        
        meld_creation_frame = tk.Frame(main_frame, bg=BG_GREEN)
        meld_creation_frame.pack(pady=5)
        tk.Button(meld_creation_frame, text="選択牌でチー作成", command=self.make_chi_from_selection).pack(side="left", padx=5)
        tk.Button(meld_creation_frame, text="選択牌でポン作成", command=self.make_pon_from_selection).pack(side="left", padx=5)
        tk.Button(meld_creation_frame, text="選択牌で明槓作成", command=lambda: self.make_kan_from_selection(is_open=True)).pack(side="left", padx=5)
        tk.Button(meld_creation_frame, text="選択牌で暗槓作成", command=lambda: self.make_kan_from_selection(is_open=False)).pack(side="left", padx=5)

        selector_container = tk.Frame(main_frame, bg=BG_GREEN)
        selector_container.pack(pady=10)
        group_font = font.Font(family="Yu Gothic UI", size=11, weight="bold")
        for group_name, names in mj_logic.TILE_GROUPS.items():
            group_frame = tk.LabelFrame(selector_container, text=group_name, padx=5, pady=5, bg=BG_GREEN, fg=FG_WHITE, font=group_font)
            group_frame.pack(side="left", padx=10, pady=5, anchor='n')
            row1 = tk.Frame(group_frame, bg=BG_GREEN); row1.pack()
            row2 = tk.Frame(group_frame, bg=BG_GREEN); row2.pack()
            items_per_row = 5 if group_name != "字牌" else 4
            for i, name in enumerate(names):
                target_row = row1 if i < items_per_row else row2
                btn = tk.Button(target_row, image=self.tile_images[name], command=lambda n=name: self.tile_clicked(n))
                btn.pack(side="left", padx=1, pady=1)

        options_font = font.Font(family="Yu Gothic UI", size=12)
        options_frame = tk.Frame(main_frame, bg=BG_GREEN, pady=10); options_frame.pack()
        row1 = tk.Frame(options_frame, bg=BG_GREEN); row1.pack(pady=2)
        self.riichi_button = tk.Checkbutton(row1, text="リーチ", variable=self.is_riichi, bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font); self.riichi_button.pack(side="left", padx=10)
        tk.Radiobutton(row1, text="ロン", variable=self.win_type, value="ron", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        tk.Radiobutton(row1, text="ツモ", variable=self.win_type, value="tsumo", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        row2 = tk.Frame(options_frame, bg=BG_GREEN); row2.pack(pady=2)
        tk.Label(row2, text="場風:", bg=BG_GREEN, fg=FG_WHITE, font=options_font).pack(side="left", padx=5)
        tk.Radiobutton(row2, text="東", variable=self.round_wind, value="east", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        tk.Radiobutton(row2, text="南", variable=self.round_wind, value="south", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        row3 = tk.Frame(options_frame, bg=BG_GREEN); row3.pack(pady=2)
        tk.Label(row3, text="自風:", bg=BG_GREEN, fg=FG_WHITE, font=options_font).pack(side="left", padx=5)
        tk.Radiobutton(row3, text="東家(親)", variable=self.seat_wind, value="east", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        tk.Radiobutton(row3, text="南家(子)", variable=self.seat_wind, value="south", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        tk.Radiobutton(row3, text="西家(子)", variable=self.seat_wind, value="west", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        tk.Radiobutton(row3, text="北家(子)", variable=self.seat_wind, value="north", bg=BG_GREEN, fg=FG_WHITE, selectcolor="black", font=options_font).pack(side="left", padx=10)
        row4 = tk.Frame(options_frame, bg=BG_GREEN); row4.pack(pady=2)
        tk.Label(row4, text="ドラの枚数:", bg=BG_GREEN, fg=FG_WHITE, font=options_font).pack(side="left", padx=5)
        tk.Spinbox(row4, from_=0, to=20, width=5, textvariable=self.dora_count, font=options_font).pack(side="left", padx=10)
        btn_frame = tk.Frame(main_frame, bg=BG_GREEN); btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="クリア", font=("", 12), command=self.clear_all).pack(side="left", padx=10)
        tk.Button(btn_frame, text="点数計算", font=("", 12), command=self.calculate).pack(side="left", padx=10)
        self.result_label = tk.Label(main_frame, text="", font=("", 16, "bold"), bg=BG_GREEN, fg=BORDER_YELLOW, justify="center", pady=10)
        self.result_label.pack(pady=10)
    
    def tile_clicked(self, name):
        idx = mj_logic.TILE_INDEX_MAP[name]
        total_tiles = sum(self.hand_tiles)
        for meld in self.open_melds: total_tiles += len(meld['tiles'])
        if total_tiles >= 14 or self.hand_tiles[idx] >= 4: return
        self.hand_tiles[idx] += 1
        self.update_all_displays()
    
    def make_meld_from_selection(self, meld_type, is_open=True):
        display_list = sorted([idx for idx, count in enumerate(self.hand_tiles) for _ in range(count)])
        selected_tiles = [display_list[i] for i in self.selected_hand_indices]
        
        meld_tiles = []; is_valid = False
        if meld_type in ['pon', 'kan']:
            num_tiles = 4 if meld_type == 'kan' else 3
            if len(selected_tiles) == 1 and self.hand_tiles[selected_tiles[0]] >= num_tiles:
                meld_tiles = [selected_tiles[0]] * num_tiles; is_valid = True
            elif len(selected_tiles) == num_tiles and all(t == selected_tiles[0] for t in selected_tiles):
                meld_tiles = selected_tiles; is_valid = True
        elif meld_type == 'chi' and len(selected_tiles) == 3:
            tiles = sorted(selected_tiles)
            if tiles[0] < 27 and tiles[0] // 9 == tiles[2] // 9 and tiles[1] == tiles[0] + 1 and tiles[2] == tiles[1] + 1:
                meld_tiles = tiles; is_valid = True
        
        if is_valid:
            self.open_melds.append({'type': meld_type, 'tiles': meld_tiles, 'is_open': is_open})
            for tile in meld_tiles: self.hand_tiles[tile] -= 1
            if is_open: self.riichi_button.config(state='disabled')
            self.update_all_displays()

    def make_pon_from_selection(self): self.make_meld_from_selection('pon')
    def make_chi_from_selection(self): self.make_meld_from_selection('chi')
    def make_kan_from_selection(self, is_open): self.make_meld_from_selection('kan', is_open)
        
    def toggle_hand_selection(self, label_idx):
        if label_idx in self.selected_hand_indices: self.selected_hand_indices.remove(label_idx)
        else: self.selected_hand_indices.add(label_idx)
        self.update_all_displays(keep_selection=True)

    def select_winning_tile(self, tile_idx, label_idx):
        self.winning_tile_idx = label_idx
        self.winning_tile_value = tile_idx
        self.update_all_displays(keep_selection=True)
    
    def remove_open_meld(self, meld_index):
        if meld_index < len(self.open_melds):
            meld_to_remove = self.open_melds.pop(meld_index)
            for tile in meld_to_remove['tiles']: self.hand_tiles[tile] += 1
            if not self.open_melds: self.riichi_button.config(state='normal')
            self.update_all_displays()

    def remove_tile(self, label_idx):
        display_list = sorted([idx for idx, count in enumerate(self.hand_tiles) for _ in range(count)])
        if label_idx < len(display_list):
            self.hand_tiles[display_list[label_idx]] -= 1
            self.update_all_displays()

    def update_all_displays(self, keep_selection=False):
        if not keep_selection:
            self.winning_tile_idx = -1
            self.selected_hand_indices.clear()
        
        for widget in self.open_meld_labels_frame.winfo_children(): widget.destroy()
        for i, meld in enumerate(self.open_melds):
            meld_frame = tk.Frame(self.open_meld_labels_frame, bg=BG_GREEN); meld_frame.pack(side="left", padx=10)
            for tile_idx in meld['tiles']:
                img = self.tile_images[mj_logic.INDEX_TILE_MAP[tile_idx]]; lbl = tk.Label(meld_frame, image=img, bg=BG_GREEN)
                lbl.pack(side="left")
                lbl.bind("<Button-1>", lambda e, index=i: self.remove_open_meld(index))
        
        display_list = sorted([i for i, c in enumerate(self.hand_tiles) for _ in range(c)])
        for i, lbl in enumerate(self.hand_labels):
            is_selected = i in self.selected_hand_indices
            is_winning = i == self.winning_tile_idx
            bg_color = BORDER_YELLOW if is_winning else "blue" if is_selected else BG_GREEN
            lbl.config(relief="solid" if is_winning else "flat", bg=bg_color)
            lbl.unbind("<Button-1>"); lbl.unbind("<Button-3>"); lbl.unbind("<Control-Button-1>")
            if i < len(display_list):
                tile_idx = display_list[i]
                img = self.tile_images[mj_logic.INDEX_TILE_MAP[tile_idx]]
                lbl.config(image=img)
                lbl.bind("<Button-1>", lambda e, li=i: self.remove_tile(li))
                lbl.bind("<Control-Button-1>", lambda e, li=i: self.toggle_hand_selection(li))
                lbl.bind("<Button-3>", lambda e, ti=tile_idx, li=i: self.select_winning_tile(ti, li))
            else:
                lbl.config(image=self.empty_hand_image)
    
    def clear_all(self):
        self.open_melds = []
        self.hand_tiles = [0] * 34
        self.riichi_button.config(state='normal'); self.is_riichi.set(False)
        self.dora_count.set(0); self.result_label.config(text="")
        self.update_all_displays()

    def calculate(self):
        hand_copy = list(self.hand_tiles)
        total_tiles = sum(hand_copy)
        for meld in self.open_melds: total_tiles += len(meld['tiles'])
        
        if self.winning_tile_idx == -1:
            messagebox.showwarning("入力エラー", "手牌の中からアガリ牌を1枚【右クリック】して選択してください。")
            return
        
        if total_tiles == 13 and self.win_type.get() == "tsumo":
            hand_copy[self.winning_tile_value] += 1
        elif total_tiles != 14:
             messagebox.showwarning("入力エラー", f"牌の合計が14枚になるように入力してください。(現在{total_tiles}枚)")
             return

        context = {
            "riichi": self.is_riichi.get(), "tsumo": self.win_type.get() == "tsumo",
            "round_wind": self.round_wind.get(), "seat_wind": self.seat_wind.get(),
            "dora": self.dora_count.get(), "is_open": len(self.open_melds) > 0, "open_melds": self.open_melds
        }
        result = sc_logic.calculate_score(tuple(hand_copy), self.winning_tile_value, context)
        
        if "error" in result: self.result_label.config(text=f"エラー: {result['error']}")
        else:
            yaku_str = " ".join(result['yaku']); limit_name = result.get("limit_name", "")
            if "役満" in limit_name: score_text = f"{yaku_str}\n{limit_name}\n{result['score_str']}"
            else:
                han_fu_str = f"{result['han']}飜 {result['fu']}符"
                if limit_name: score_text = f"{yaku_str}\n{limit_name} ({han_fu_str})\n{result['score_str']}"
                else: score_text = f"{yaku_str}\n{han_fu_str}\n{result['score_str']}"
            self.result_label.config(text=score_text)

if __name__ == "__main__":
    app = ScoreCalculatorGUI()
    app.mainloop()