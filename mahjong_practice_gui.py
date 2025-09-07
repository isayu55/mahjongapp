import tkinter as tk
from tkinter import messagebox, ttk
from PIL import Image, ImageTk
import os
import random
import mahjong_logic as mj_logic # 計算ロジックをインポート

# --- 定数 ---
TILE_WIDTH, TILE_HEIGHT = 45, 68
DISCARD_WIDTH, DISCARD_HEIGHT = 40, 60
SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT = 30, 45
TILE_FOLDER = "tiles"
BG_GREEN = "#0B6121"
BORDER_YELLOW = "#FFD700"
FG_WHITE = "white"

class MahjongPracticeGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        # ウィンドウタイトルを変更
        self.title("麻雀 牌効率CPU練習モード")
        self.geometry("1200x900")
        self.configure(bg=BORDER_YELLOW)
        self.tile_images, self.discard_images, self.small_tile_images = {}, {}, {}
        self.load_images()
        # cpu_type変数は不要になったため削除
        self.create_widgets()
        self.reset_game_variables()

    def load_images(self):
        try:
            for name in mj_logic.TILE_ORDER:
                path = os.path.join(TILE_FOLDER, f"{name}.png")
                img = Image.open(path)
                self.tile_images[name] = ImageTk.PhotoImage(img.resize((TILE_WIDTH, TILE_HEIGHT)))
                self.discard_images[name] = ImageTk.PhotoImage(img.resize((DISCARD_WIDTH, DISCARD_HEIGHT)))
                self.small_tile_images[name] = ImageTk.PhotoImage(img.resize((SMALL_TILE_WIDTH, SMALL_TILE_HEIGHT)))
            self.empty_hand_image = ImageTk.PhotoImage(Image.new("RGBA", (TILE_WIDTH, TILE_HEIGHT), (0,0,0,0)))
        except Exception as e:
            messagebox.showerror("画像読み込みエラー", f"'{TILE_FOLDER}' フォルダから画像の読み込みに失敗しました。\nエラー: {e}")
            self.destroy()
    
    def create_widgets(self):
        main_frame = tk.Frame(self, bg=BG_GREEN)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)

        # CPUエリア
        cpu_area = tk.Frame(main_frame, bg=BG_GREEN); cpu_area.pack(pady=10, fill="x")
        # CPUの表示名を変更
        self.cpu_status_label = tk.Label(cpu_area, text="牌効率CPU", font=("", 16, "bold"), bg=BG_GREEN, fg=FG_WHITE)
        self.cpu_status_label.pack()
        self.cpu_hand_frame = tk.Frame(cpu_area, bg=BG_GREEN); self.cpu_hand_frame.pack(pady=10)
        self.cpu_hand_labels = [tk.Label(self.cpu_hand_frame, image=self.empty_hand_image, bg=BG_GREEN) for _ in range(14)]
        for i, lbl in enumerate(self.cpu_hand_labels): lbl.pack(side="left", padx=(10 if i == 13 else 0, 1))
        self.cpu_discard_frame = tk.Frame(cpu_area, bg="#0A501E", padx=5, pady=5); self.cpu_discard_frame.pack(pady=5, fill="x", padx=20)

        # 中央コントロールエリア
        center_frame = tk.Frame(main_frame, bg=BG_GREEN); center_frame.pack(pady=10, fill="x")
        self.start_button = tk.Button(center_frame, text="練習開始", font=("", 16), command=self.start_game)
        self.start_button.pack(side="left", padx=20)
        self.status_label = tk.Label(center_frame, text="ボタンを押して開始", font=("", 14), bg=BG_GREEN, fg=FG_WHITE)
        self.status_label.pack(side="left", padx=20)
        
        # CPUタイプ選択のUIを削除
        
        self.wall_label = tk.Label(center_frame, text="山: -", font=("", 14), bg=BG_GREEN, fg=FG_WHITE)
        self.wall_label.pack(side="right", padx=20)
        
        # プレイヤーエリア
        player_area = tk.Frame(main_frame, bg=BG_GREEN); player_area.pack(pady=10, fill="x")
        self.player_status_label = tk.Label(player_area, text="あなた", font=("", 16, "bold"), bg=BG_GREEN, fg=FG_WHITE)
        self.player_status_label.pack()
        self.player_hand_frame = tk.Frame(player_area, bg=BG_GREEN); self.player_hand_frame.pack(pady=10)
        self.player_hand_labels = [tk.Label(self.player_hand_frame, image=self.empty_hand_image, bg=BG_GREEN) for _ in range(14)]
        for i, lbl in enumerate(self.player_hand_labels): lbl.pack(side="left", padx=(10 if i == 13 else 0, 1))
        self.player_discard_frame = tk.Frame(player_area, bg="#0A501E", padx=5, pady=5)
        self.player_discard_frame.pack(pady=5, fill="x", padx=20)
        
    def reset_game_variables(self):
        self.game_state = "stopped"
        self.wall = []
        self.player_hand, self.cpu_hand = [0] * 34, [0] * 34
        self.player_discard_history, self.cpu_discard_history = [], []
        self.turn_count = 0
        self.player_won, self.cpu_won = False, False
        self.drawn_tile_idx, self.cpu_drawn_tile_idx = None, None

    def start_game(self):
        self.reset_game_variables()
        self.game_state = "player_turn"
        self.status_label.config(text="ゲーム中...")
        self.start_button.config(text="リセット")
        
        self.wall = [i for i in range(34) for _ in range(4)]
        random.shuffle(self.wall)
        
        # 変更点: 13枚の同じ初期手牌を生成し、プレイヤーとCPUの両方に配る
        initial_hand_tiles = [self.wall.pop() for _ in range(13)]
        for tile_idx in initial_hand_tiles:
            self.player_hand[tile_idx] += 1
            self.cpu_hand[tile_idx] += 1 # プレイヤーと全く同じ牌を追加

        self.update_status_labels()
        self.update_all_displays(False)
        self.after(500, self.next_turn)

    def next_turn(self):
        if self.game_state == "stopped" or not self.wall:
            self.end_game("流局 (山切れ)"); return

        self.turn_count += 1
        drawn_tile = self.wall.pop()
        
        # 変更点: プレイヤーが引いた牌と同じ牌をCPUの手牌にも加える
        self.drawn_tile_idx = drawn_tile
        self.cpu_drawn_tile_idx = drawn_tile # CPUのツモ牌表示も同期させる
        self.player_hand[drawn_tile] += 1
        self.cpu_hand[drawn_tile] += 1

        if mj_logic.check_agari(tuple(self.player_hand)):
            self.player_won = True
            # CPUも同じ手牌なので、CPUもアガリ状態
            self.cpu_won = True
            self.end_game("ツモアガリ！"); return
            
        self.game_state = "player_turn"
        self.status_label.config(text="あなたの番です。捨てる牌を選んでください。")
        self.update_status_labels()
        self.update_all_displays(True)
        self.wall_label.config(text=f"山: {len(self.wall)}")

    def player_discard(self, tile_idx):
        if self.game_state != "player_turn": return

        hand14_snapshot = tuple(self.player_hand)
        analysis = mj_logic.analyze_all_discards(hand14_snapshot, "お手本 (標準)")
        optimal = False
        if analysis:
            best = analysis[0]
            player_choice_shanten = -1
            for r in analysis:
                if r['discard'] == tile_idx:
                    player_choice_shanten = r['shanten']
                    break
            if player_choice_shanten == best['shanten'] and player_choice_shanten != -1:
                best_ukeire = best['ukeire_count']
                player_ukeire = next((r['ukeire_count'] for r in analysis if r['discard'] == tile_idx), 0)
                if player_ukeire >= best_ukeire: optimal = True
        
        self.player_discard_history.append({'discard': tile_idx, 'hand': hand14_snapshot, 'optimal': optimal})
        self.player_hand[tile_idx] -= 1
        self.drawn_tile_idx = None
        self.update_all_displays(False)
        
        self.game_state = "cpu_turn"
        self.after(500, self.execute_cpu_turn)
        
    def execute_cpu_turn(self):
        if self.game_state != "cpu_turn": return

        # 変更点: CPUが山から牌を引く処理をすべて削除。
        # (手牌はnext_turnメソッドでプレイヤーと同期済みのため)

        # CPUの手牌はすでに14枚なので、そのまま打牌選択ロジックを実行
        cpu_choice = mj_logic.analyze_all_discards(tuple(self.cpu_hand), "お手本 (標準)")
        if cpu_choice:
            discard = cpu_choice[0]['discard']
            self.cpu_discard_history.append({'discard': discard, 'hand': tuple(self.cpu_hand)})
            self.cpu_hand[discard] -= 1 # 捨て牌を反映して13枚に戻す

        # cpu_drawn_tile_idxはnext_turnで設定し、player_discardでクリアされるためここでリセット
        self.cpu_drawn_tile_idx = None
        self.update_status_labels()
        self.update_all_displays(False)
        self.after(1000, self.next_turn)

    def end_game(self, message):
        self.game_state = "stopped"
        self.status_label.config(text=f"結果: {message}")
        self.update_all_displays(False) # 最終形を表示

    def update_status_labels(self):
        player_shanten = mj_logic.get_hand_shanten(tuple(self.player_hand))
        cpu_shanten = mj_logic.get_hand_shanten(tuple(self.cpu_hand))
        self.player_status_label.config(text=f"あなた ({'テンパイ' if player_shanten == 0 else f'{player_shanten}シャンテン'})")
        # CPUのステータス表示名を変更
        self.cpu_status_label.config(text=f"牌効率CPU ({'テンパイ' if cpu_shanten == 0 else f'{cpu_shanten}シャンテン'})")
    
    def update_hand_display(self, labels, hand_counts, enable_click, drawn_tile):
        for lbl in labels:
            lbl.config(image=self.empty_hand_image, cursor="")
            lbl.unbind("<Button-1>")

        hand_list_13, hand_list_1 = [], []
        if drawn_tile is not None:
            temp_hand = list(hand_counts)
            temp_hand[drawn_tile] -= 1
            hand_list_13 = sorted([i for i, c in enumerate(temp_hand) for _ in range(c)])
            hand_list_1 = [drawn_tile]
        else:
            hand_list_13 = sorted([i for i, c in enumerate(hand_counts) for _ in range(c)])

        for i, tile_idx in enumerate(hand_list_13):
            labels[i].config(image=self.tile_images[mj_logic.INDEX_TILE_MAP[tile_idx]])
            if enable_click:
                labels[i].config(cursor="hand2"); labels[i].bind("<Button-1>", lambda e, t=tile_idx: self.player_discard(t))
        
        if hand_list_1:
            labels[13].config(image=self.tile_images[mj_logic.INDEX_TILE_MAP[hand_list_1[0]]])
            if enable_click:
                labels[13].config(cursor="hand2"); labels[13].bind("<Button-1>", lambda e, t=hand_list_1[0]: self.player_discard(t))

    def update_discard_display(self, frame, history, player_name):
        for widget in frame.winfo_children(): widget.destroy()
        for i, record in enumerate(history):
            color, thick = ("#0A501E", 0)
            if player_name == "あなた" and not record.get('optimal', True):
                color, thick = "red", 2
            lbl = tk.Label(frame, image=self.discard_images[mj_logic.INDEX_TILE_MAP[record['discard']]], bg="#0A501E", cursor="hand2",
                           highlightbackground=color, highlightthickness=thick)
            lbl.grid(row=i // 12, column=i % 12, padx=1, pady=1)
            lbl.bind("<Button-1>", lambda e, rec=record, t=i+1, name=player_name: self.show_discard_history(rec, t, name))

    def update_all_displays(self, enable_click):
        self.update_hand_display(self.player_hand_labels, self.player_hand, enable_click, self.drawn_tile_idx)
        self.update_hand_display(self.cpu_hand_labels, self.cpu_hand, False, self.cpu_drawn_tile_idx)
        self.update_discard_display(self.player_discard_frame, self.player_discard_history, "あなた")
        # 捨て牌履歴に渡す名前を変更
        self.update_discard_display(self.cpu_discard_frame, self.cpu_discard_history, "牌効率CPU")

    def show_discard_history(self, record, turn, player_name):
        win = tk.Toplevel(self)
        win.title(f"{player_name} - {turn}巡目 打牌分析")
        win.geometry("900x700")
        win.configure(bg=BG_GREEN)
        
        # ウィンドウを閉じるまで他の操作をできなくする
        win.transient(self)
        win.grab_set()
        
        hand14 = record.get('hand')
        if not hand14: return
        
        # --- 打牌前の手牌表示 (ここは変更なし) ---
        hand_frame = tk.Frame(win, bg=BG_GREEN, pady=10)
        hand_frame.pack(fill="x")
        tk.Label(hand_frame, text="打牌前の手牌:", bg=BG_GREEN, fg=FG_WHITE).pack(side="left", padx=5)
        for tile in sorted([i for i, c in enumerate(hand14) for _ in range(c)]):
            tk.Label(hand_frame, image=self.tile_images[mj_logic.INDEX_TILE_MAP[tile]], bg=BG_GREEN).pack(side="left")

        # ▼▼▼ここからスクロール機能を追加▼▼▼
        # スクロールエリア全体をまとめるコンテナ
        result_outer_frame = tk.Frame(win, bg=BG_GREEN)
        result_outer_frame.pack(pady=10, padx=10, fill="both", expand=True)

        # Canvasウィジェットの作成
        canvas = tk.Canvas(result_outer_frame, bg=BG_GREEN, highlightthickness=0)
        
        # Scrollbarの作成とCanvasへの関連付け
        scrollbar = ttk.Scrollbar(result_outer_frame, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        # スクロールされる実際のコンテンツを配置するフレーム
        scrollable_frame = tk.Frame(canvas, bg=BG_GREEN)

        # scrollable_frameのサイズが変更されたら、Canvasのスクロール領域を更新
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        # Canvas内にscrollable_frameを配置
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")

        # CanvasとScrollbarを配置
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        # ▲▲▲ここまでがスクロール機能の追加部分▲▲▲

        analysis = mj_logic.analyze_all_discards(hand14, "お手本 (標準)")
        for row in analysis:
             # 変更点: 分析結果を`win`ではなく`scrollable_frame`に追加する
             self.create_analysis_row(scrollable_frame, row, row['discard'] == record['discard'])
    
    def create_analysis_row(self, parent, row_data, is_actual_discard):
        row_frame = tk.Frame(parent, bg=BG_GREEN)
        row_frame.pack(fill="x", pady=2, padx=5)
        border_color = BORDER_YELLOW if is_actual_discard else "white"
        inner_frame = tk.Frame(row_frame, bg=border_color, bd=2, relief="raised")
        inner_frame.pack(fill="both", expand=True, padx=1, pady=1)
        content_frame = tk.Frame(inner_frame, bg=BG_GREEN, padx=5, pady=5)
        content_frame.pack(fill="both", expand=True)

        discard_frame = tk.Frame(content_frame, bg=BG_GREEN)
        discard_frame.pack(side="left", padx=10)
        tk.Label(discard_frame, text="打", font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack()
        tk.Label(discard_frame, image=self.tile_images[mj_logic.INDEX_TILE_MAP[row_data["discard"]]], bg=BG_GREEN).pack()

        info_frame = tk.Frame(content_frame, bg=BG_GREEN)
        info_frame.pack(side="left", padx=20)
        shanten = row_data["shanten"]
        tk.Label(info_frame, text=f"向聴数: {'聴牌' if shanten==0 else f'{shanten}向聴'}", font=("", 12, "bold"), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")
        tk.Label(info_frame, text=f"受け入れ: {row_data['ukeire_count']}枚", font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")
        tk.Label(info_frame, text=f"アガリ期待巡目: 約{row_data['expectation']}巡", font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")

        ukeire_frame = tk.Frame(content_frame, bg=BG_GREEN)
        ukeire_frame.pack(side="left", fill="x", expand=True)
        tk.Label(ukeire_frame, text="受け入れ牌:", font=("", 10), bg=BG_GREEN, fg=FG_WHITE).pack(anchor="w")
        ukeire_display = tk.Frame(ukeire_frame, bg=BG_GREEN)
        ukeire_display.pack(anchor="w")
        for i, tile_idx in enumerate(sorted(row_data["ukeire_tiles"].keys())):
            img = self.small_tile_images[mj_logic.INDEX_TILE_MAP[tile_idx]]
            lbl = tk.Label(ukeire_display, image=img, bg=BG_GREEN)
            lbl.grid(row=i // 14, column=i % 14, padx=1)


if __name__ == "__main__":
    app = MahjongPracticeGUI()
    app.mainloop()