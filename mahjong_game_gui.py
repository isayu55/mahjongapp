# mahjong_game_gui.py の先頭
import tkinter as tk
from tkinter import font, messagebox
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
import random
import mahjong_logic as mj_logic
import mahjong_test_setup as test_setup # ★★★ この行を追加 ★★★
import score_logic as score_logic_module # ★★★ この行を追加 ★★★
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ★★★ ここから下の2行を追加 ★★★
# ログの基本設定: INFOレベル以上のログを、時間とレベル付きで表示
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ★★★ テストモードフラグを追加 ★★★
TEST_MODE = False # Trueにすると固定配牌、Falseにすると通常のランダム配牌

# --- 定数 ---
# ...（以下、変更なし）...

# --- 定数 ---
# プレイヤーの手牌サイズ
HAND_TILE_W, HAND_TILE_H = 45, 68
# CPUの手牌サイズ
CPU_HAND_W, CPU_HAND_H = 32, 50

# 捨て牌のサイズ
DISCARD_TILE_W, DISCARD_TILE_H = 32, 48
DORA_TILE_W, DORA_TILE_H = 30, 45

TILE_BACK_COLOR = "#FFD700"
BG_GREEN = "#0B6121"
TABLE_CENTER_COLOR = "#0A501E"

class GameManager:
    """ゲーム全体の進行を管理するクラス"""
    def __init__(self, gui):
        self.gui = gui
        self.players = ['south', 'west', 'north', 'east']
        self.round_wind = 'east'
        self.cpu_hands_visible = False
        self.reset_game()


    def reset_game(self):
        """ゲームの状態を初期化"""
        if TEST_MODE:
            # テストファイルから固定的な状況を読み込む
            # scenario = test_setup.get_cpu_ron_agari_test_scenario()
            scenario = test_setup.get_agari_test_scenario()
            # scenario = test_setup.get_all_double_meld_test_scenario()
            # scenario = test_setup.get_all_meld_test_scenario()
            # scenario = test_setup.get_daiminkan_test_scenario()
            # scenario = test_setup.get_kakan_test_scenario()
            # scenario = test_setup.get_ankan_test_scenario()
            full_wall = scenario["wall"] # テストシナリオから壁を読み込む
            self.hands = scenario["hands"]
            self.open_melds = scenario["open_melds"]
            self.discards = scenario["discards"]
            for p in self.hands: self.hands[p].sort()
        else:
            full_wall = mj_logic.create_wall()
            self.hands, full_wall = mj_logic.deal_hands(full_wall)
            self.discards = {p: [] for p in self.players}
            self.open_melds = {p: [] for p in self.players}

        # 王牌(14枚)と牌山(122枚)を分離
        self.dead_wall = [full_wall.pop() for _ in range(14)]
        self.wall = full_wall

        # 王牌を役割ごとに分割
        self.rinshan_tiles = self.dead_wall[0:4]          # 嶺上牌 (4枚)
        self.dora_indicators = [self.dead_wall[4]]       # ドラ表示牌 (1枚)
        self.kan_dora_indicators_hidden = self.dead_wall[5:9] # カンドラ表示牌 (裏向き4枚)
        self.ura_dora_indicators = [self.dead_wall[9]]   # 裏ドラ表示牌 (1枚)
        self.kan_ura_dora_indicators_hidden = self.dead_wall[10:14] # カン裏ドラ表示牌 (裏向き4枚)

        # --- 席順とターン順の決定 (この部分は共通) ---
        screen_positions = ['south', 'west', 'north', 'east']
        if TEST_MODE:
            start_player_position = 'south'
        else:
            start_player_position = random.choice(screen_positions)
        
        start_index = screen_positions.index(start_player_position)
        
        winds = ['east', 'south', 'west', 'north']
        self.player_winds = {}
        for i in range(4):
            position = screen_positions[(start_index + i) % 4]
            wind = winds[i]
            self.player_winds[position] = wind

        wind_to_position = {wind: position for position, wind in self.player_winds.items()}
        self.players = [
            wind_to_position['east'],
            wind_to_position['south'],
            wind_to_position['west'],
            wind_to_position['north']
        ]
        self.current_player_index = 0

        # --- 状態の初期化 ---
        self.dora_indicators = [self.wall.pop(0)] # 表向きのドラ表示牌

        # ★★★ ここがバグの原因でした。正しいコードに修正します。★★★
        # 牌山の先頭から4枚を、裏向きのドラ表示牌として正しく取り出す
        self.kan_dora_indicators = [self.wall.pop(0) for _ in range(4)]
        
        self.drawn_tile = None
        self.last_discarded_tile = None
        self.last_discarded_player = None
        self.possible_calls = {}
        self.round_wind = 'east'
        self.discard_origin_index = {}
        self.pending_dora_reveal = False # ★★★ この行を追加 ★★★
        self.possible_agari = {} # ★★★ この行を追加 ★★★

        self.game_state = "initializing"

    def start_game(self):
        """ゲーム開始"""
        self.gui.update_all_displays()
        
        # 1. 親(東家)が最初のツモ（配牌の14枚目）を行う
        dealer = self.get_current_player()
        self.draw_tile(dealer)

        # 2. 親が人間かCPUかで処理を分岐
        if dealer == 'south':
            # 親が人間の場合
            self.game_state = "player_turn"
            self.gui.update_all_displays()
        else:
            # 親がCPUの場合
            self.game_state = "cpu_turn"
            self.gui.update_all_displays()
            self.gui.after(1000, self.cpu_discard)

    def get_current_player(self):
        """現在のプレイヤーを返す"""
        return self.players[self.current_player_index]

    def advance_turn(self):
        """次のプレイヤーにターンを移す（通常のツモ番）"""
        self.last_discarded_tile = None
        self.last_discarded_player = None
        
        self.current_player_index = (self.players.index(self.get_current_player()) + 1) % 4
        current_player = self.get_current_player()
        
        if not self.wall:
            self.game_over("流局"); return

        self.draw_tile(current_player)

        if current_player == 'south':
            self.game_state = "player_turn"
            self.gui.update_all_displays()
        else:
            self.game_state = "cpu_turn"
            self.gui.update_all_displays()
            self.gui.after(1000, self.cpu_discard)

    # mahjong_game_gui.py の GameManager クラス内
    def draw_tile(self, player):
        """指定されたプレイヤーが牌をツモる"""
        if self.wall:
            self.drawn_tile = self.wall.pop(0)
            if player == 'south':
                full_hand = self.hands['south'] + [self.drawn_tile]
                if mj_logic.check_agari(mj_logic.convert_hand_to_counts(full_hand)):
                    # ツモアガリ判定。ここで得点計算に進む。
                    self.possible_agari = {'tsumo': True}
                    self.gui.show_call_buttons(self.possible_calls)
                    return # ターンを一時停止して、ボタン入力を待つ
                self.check_for_self_actions()
            else:
                full_hand = self.hands[player] + [self.drawn_tile]
                if mj_logic.check_agari(mj_logic.convert_hand_to_counts(full_hand)):
                    # CPUがツモアガリ。
                    self.game_over(player, 'tsumo', self.drawn_tile)
                    return
        else:
            self.game_over("流局")

    def _is_yaku_tile(self, tile_index, player_position):
        """
        指定されたプレイヤーにとって、その牌が役牌かどうかを判定する。
        （三元牌、場風、自風をチェック）
        """
        tile_name = mj_logic.tile_to_name(tile_index)

        if tile_name in ['white', 'green', 'red']:
            return True

        round_wind_name = self.round_wind 
        seat_wind_name = self.player_winds[player_position]

        if tile_name == round_wind_name:
            return True
        if tile_name == seat_wind_name:
            return True

        return False

    # mahjong_game_gui.py の GameManager クラス内

    def _check_cpu_calls(self, cpu_player, discarded_tile, discarded_player):
        """指定されたCPUが鳴けるか、鳴くべきかを判断する"""
        hand = self.hands[cpu_player]

        can_daiminkan = hand.count(discarded_tile) >= 3
        can_pon = hand.count(discarded_tile) >= 2
        
        can_chi = False
        chi_options = []
        kamicha_index = (self.players.index(cpu_player) - 1 + 4) % 4
        discarding_player_index = self.players.index(discarded_player)
        
        if discarding_player_index == kamicha_index and discarded_tile < 27:
            n = mj_logic.tile_to_number(discarded_tile)
            s = mj_logic.tile_to_suit(discarded_tile)
            if s != 'z':
                if n >= 3 and mj_logic.number_to_tile(s, n-2) in hand and mj_logic.number_to_tile(s, n-1) in hand:
                    chi_options.append([mj_logic.number_to_tile(s, n-2), mj_logic.number_to_tile(s, n-1)])
                if n >= 2 and n <= 8 and mj_logic.number_to_tile(s, n-1) in hand and mj_logic.number_to_tile(s, n+1) in hand:
                    chi_options.append([mj_logic.number_to_tile(s, n-1), mj_logic.number_to_tile(s, n+1)])
                if n <= 7 and mj_logic.number_to_tile(s, n+1) in hand and mj_logic.number_to_tile(s, n+2) in hand:
                    chi_options.append([mj_logic.number_to_tile(s, n+1), mj_logic.number_to_tile(s, n+2)])
            if chi_options:
                can_chi = True

        if not can_pon and not can_chi and not can_daiminkan: # ★★★ can_daiminkan を条件に追加 ★★★
            return None

        has_yaku_pon = any(
            meld['type'] == 'pon' and self._is_yaku_tile(meld['tiles'][0], cpu_player)
            for meld in self.open_melds[cpu_player]
        )

        if can_daiminkan:
             # とりあえず常にカンするように（より高度な判断は将来的に）
             return {'type': 'daiminkan', 'tile': discarded_tile, 'with': [discarded_tile] * 3}

        if not has_yaku_pon:
            if can_pon and self._is_yaku_tile(discarded_tile, cpu_player):
                # ★★★ ここから修正 ★★★
                # 1回目の役牌ポンの場合でも、シャンテン数が進むかチェックする
                shanten_before = mj_logic.get_hand_shanten(mj_logic.convert_hand_to_counts(hand))
                
                sim_hand = list(hand)
                sim_hand.remove(discarded_tile)
                sim_hand.remove(discarded_tile)
                shanten_after = mj_logic.get_hand_shanten(mj_logic.convert_hand_to_counts(sim_hand))
                
                if shanten_after < shanten_before:
                    return {'type': 'pon', 'tile': discarded_tile, 'with': [discarded_tile, discarded_tile]}
                # ★★★ 修正ここまで ★★★
            return None # 役牌ポン以外は喰いタンの役がない限り鳴かない

        else: # 既に役牌を鳴いている場合
            hand_counts = mj_logic.convert_hand_to_counts(hand)
            shanten_before = mj_logic.get_hand_shanten(hand_counts)
            
            if can_pon:
                sim_hand = list(hand)
                sim_hand.remove(discarded_tile); sim_hand.remove(discarded_tile)
                shanten_after = mj_logic.get_hand_shanten(mj_logic.convert_hand_to_counts(sim_hand))
                if shanten_after < shanten_before:
                    return {'type': 'pon', 'tile': discarded_tile, 'with': [discarded_tile, discarded_tile]}
            
            if can_chi:
                chi_hand_tiles = chi_options[0]
                sim_hand = list(hand)
                sim_hand.remove(chi_hand_tiles[0]); sim_hand.remove(chi_hand_tiles[1])
                shanten_after = mj_logic.get_hand_shanten(mj_logic.convert_hand_to_counts(sim_hand))
                if shanten_after < shanten_before:
                    return {'type': 'chi', 'tile': discarded_tile, 'with': chi_hand_tiles}
        
        return None

    def execute_call(self, call_type):
        """プレイヤーの鳴き(ポン・チー・カン)を実行"""
        self.gui.hide_call_buttons()
        called_tile = self.last_discarded_tile
        from_player = self.last_discarded_player
        
        self.discards[from_player].pop()

        if call_type == 'pon':
            if self.hands['south'].count(called_tile) >= 2:
                self.hands['south'].remove(called_tile)
                self.hands['south'].remove(called_tile)
                new_meld = {'type': 'pon', 'tiles': sorted([called_tile] * 3), 'from': from_player, 'called_tile': called_tile}
                self.open_melds['south'].append(new_meld)
            else: return

        elif call_type == 'chi':
            meld_hand_tiles = self.possible_calls['chi'][0]
            if meld_hand_tiles[0] in self.hands['south'] and meld_hand_tiles[1] in self.hands['south']:
                for t in meld_hand_tiles: self.hands['south'].remove(t)
                
                new_meld = {
                    'type': 'chi', 
                    'tiles': [called_tile] + sorted(meld_hand_tiles), 
                    'from': from_player, 
                    'called_tile': called_tile
                }
                self.open_melds['south'].append(new_meld)
            else: return
        
        elif call_type == 'kan': # 大明槓
            if self.hands['south'].count(called_tile) >= 3:
                for _ in range(3): self.hands['south'].remove(called_tile)
                new_meld = {'type': 'daiminkan', 'tiles': sorted([called_tile] * 4), 'from': from_player, 'called_tile': called_tile}
                self.open_melds['south'].append(new_meld)
                self.draw_rinshan_tile('south')
                self.pending_dora_reveal = True # ★★★ この行を追加 ★★★
            else: return

        self.last_discarded_tile = None
        self.last_discarded_player = None
        self.possible_calls = {}
        self.drawn_tile = None
        
        self.current_player_index = self.players.index('south')
        self.game_state = "player_discard_after_call"
        self.gui.update_all_displays()

    def _execute_cpu_call(self, cpu_player, call_info, discarded_player):
        """CPUの鳴きを実行する"""
        self.discards[discarded_player].pop()
        tile = call_info['tile']
        
        meld_tiles = sorted(call_info['with'] + [tile])
        if call_info['type'] == 'daiminkan':
            new_meld = {'type': 'daiminkan', 'tiles': meld_tiles, 'from': discarded_player, 'called_tile': tile}
            self.open_melds[cpu_player].append(new_meld)
            for t in call_info['with']: self.hands[cpu_player].remove(t)
            self.hands[cpu_player].sort()
            
            self.draw_rinshan_tile(cpu_player) # リンシャン牌をツモる
            self.reveal_new_dora() # 新ドラをめくる
            
            self.current_player_index = self.players.index(cpu_player)
            self.game_state = "cpu_turn_after_call"
            self.gui.update_all_displays()
            self.gui.after(1000, self.cpu_discard_after_call)
            return
        new_meld = {
            'type': call_info['type'], 
            'tiles': meld_tiles, 
            'from': discarded_player,
            'called_tile': tile
        }
        self.open_melds[cpu_player].append(new_meld)

        for t in call_info['with']:
            self.hands[cpu_player].remove(t)
        self.hands[cpu_player].sort()

        self.current_player_index = self.players.index(cpu_player)
        self.game_state = "cpu_turn_after_call"
        
        self.gui.update_all_displays()
        self.gui.after(1000, self.cpu_discard_after_call)

    def cpu_discard_after_call(self):
        """鳴いた後のCPUが手牌から1枚捨てる"""
        player = self.get_current_player()
        hand13 = self.hands[player]
        
        hand14_counts = mj_logic.convert_hand_to_counts(hand13 + [hand13[0]])
        analysis = mj_logic.analyze_all_discards(hand14_counts, "お手本 (標準)")
        
        discarded_tile = random.choice(hand13)
        if analysis:
            for choice in analysis:
                if choice['discard'] in hand13:
                    discarded_tile = choice['discard']
                    break
        
        self.hands[player].remove(discarded_tile)
        self.discards[player].append(discarded_tile)
        
        self.process_discard(discarded_tile, player)

    def process_discard(self, discarded_tile, discarded_player):
        """捨て牌に対する各プレイヤーの応答を処理する"""
        self.last_discarded_tile = discarded_tile
        self.last_discarded_player = discarded_player

        # ロン判定の前に、プレイヤー自身の鳴き・ロンをチェック
        if discarded_player != 'south':
            self.check_for_calls(discarded_tile, discarded_player)
            if self.game_state == "waiting_for_call":
                return
        
        # ロン判定
        for p in self.players:
            if p == discarded_player:
                continue
            
            # 手牌と捨て牌を合わせてアガリ判定
            full_hand = self.hands[p] + [discarded_tile]
            if mj_logic.check_agari(mj_logic.convert_hand_to_counts(full_hand)):
                # ロンアガリ。ここで得点計算に進む。
                self.game_over(p, 'ron', discarded_tile)
                return

            call_info = self._check_cpu_calls(p, discarded_tile, discarded_player)
            if call_info:
                self._execute_cpu_call(p, call_info, discarded_player)
                return

        self.advance_turn()

    # mahjong_game_gui.py の GameManager クラス内

    def player_discard(self, tile_index):
        """プレイヤーが牌を捨てる処理"""
        # ★★★ ここの条件に "waiting_for_call" を追加 ★★★
        if self.game_state not in ["player_turn", "player_discard_after_call", "waiting_for_call"]:
            return
        
        # アガリの権利を放棄し、ボタンを非表示にする
        self.possible_agari = {}
        self.gui.hide_call_buttons()
        
        self.game_state = "processing"

        if tile_index == -1: # ツモ切り
            discarded_tile = self.drawn_tile
            self.drawn_tile = None
            self.hands['south'].sort()
            self.discards['south'].append(discarded_tile)
            self.gui.update_all_displays()
            self.process_discard(discarded_tile, 'south')
        else: # 手出し
            player_s_drawn_tile = self.drawn_tile
            self.drawn_tile = None

            discarded_tile = self.hands['south'][tile_index]
            self.hands['south'][tile_index] = 'gap'
            self.discard_origin_index['south'] = tile_index
            
            self.discards['south'].append(discarded_tile)
            self.gui.update_all_displays()

            self.process_discard(discarded_tile, 'south')
            
            self.gui.after(500, self.cleanup_discard_gap, player_s_drawn_tile)

    # mahjong_game_gui.py の GameManager クラスに記載
    def cleanup_cpu_gap(self, player):
        """CPUの手牌の空白を削除し、ソートする"""
        if 'gap' in self.hands[player]:
            self.hands[player].remove('gap')
        
        self.hands[player].sort()
        if player in self.discard_origin_index:
            del self.discard_origin_index[player]
        
        hand_tiles_names = [mj_logic.tile_to_name(i) for i in self.hands[player]]
        self.gui.update_hand_display(player, hand_tiles_names, None, is_cpu=True)

    # mahjong_game_gui.py の GameManager クラスに記載
    def cleanup_discard_gap(self, drawn_tile):
        """プレイヤーの手牌の空白を、ツモ牌で埋めて整頓する"""
        if 'gap' in self.hands['south']:
            self.hands['south'].remove('gap')
        
        # player_discardで保存しておいたツモ牌を手牌に加える
        if drawn_tile is not None:
             self.hands['south'].append(drawn_tile)
        
        # 手牌をソート
        self.hands['south'].sort()
        
        # どの牌を捨てたかの情報をクリア
        if 'south' in self.discard_origin_index:
            del self.discard_origin_index['south']

        # もしこのターンに大明槓または加槓が行われていたら、ここで新ドラをめくる
        if self.pending_dora_reveal:
            self.reveal_new_dora()
            self.pending_dora_reveal = False # フラグをリセット
        
        # 最終的な手牌の状態で表示を更新
        self.gui.update_hand_display(
            'south', 
            [mj_logic.tile_to_name(i) for i in self.hands['south']], 
            None, 
            is_cpu=False
        )

    # mahjong_game_gui.py の GameManager クラスに記載
    def cpu_discard(self):
        """CPUが牌を捨てる処理"""
        player = self.get_current_player()
        full_hand_list = self.hands[player] + [self.drawn_tile]
        hand_counts_tuple = mj_logic.convert_hand_to_counts(full_hand_list)
        analysis_results = mj_logic.analyze_all_discards(hand_counts_tuple, "お手本 (標準)")
        
        discarded_tile = analysis_results[0]['discard'] if analysis_results else random.choice(full_hand_list)
        
        # ★★★ ここからが新ロジック ★★★
        # ツモ切りか手出しかを判定
        if discarded_tile == self.drawn_tile:
            # ツモ切り：空白表示なし
            self.hands[player].sort()
            self.discards[player].append(discarded_tile)
            self.drawn_tile = None
            self.gui.update_all_displays()
            self.process_discard(discarded_tile, player)
        else:
            # 手出し：空白表示あり
            player_hand = self.hands[player]
            if discarded_tile in player_hand:
                discard_index = player_hand.index(discarded_tile)
                player_hand[discard_index] = 'gap'
                self.discard_origin_index[player] = discard_index

            self.hands[player] = player_hand + [self.drawn_tile]
            self.drawn_tile = None
            self.discards[player].append(discarded_tile)
            
            self.gui.update_all_displays()
            self.gui.after(500, self.cleanup_cpu_gap, player)
            self.process_discard(discarded_tile, player)

    # mahjong_game_gui.py の GameManager クラス内
    # mahjong_game_gui.py の GameManager クラス内

    def check_for_calls(self, discarded_tile, discarded_player):
        """(プレイヤーの)鳴きやロン、大明槓をチェックする。"""
        self.possible_calls = {}
        self.possible_agari = {}
        hand = self.hands['south']
        tile = discarded_tile

        # ロンアガリのチェック
        full_hand = hand + [tile]
        if mj_logic.check_agari(mj_logic.convert_hand_to_counts(full_hand)):
            # ★★★ ここからフリテンのチェックを追加 ★★★
            is_furiten = False
            # 1. まず、現在の手牌(13枚)の待ち牌をすべて取得する
            waiting_tiles = mj_logic.get_waiting_tiles(mj_logic.convert_hand_to_counts(hand))
            
            # 2. 自分の捨て牌セットを作成
            player_discards = set(self.discards['south'])
            
            # 3. 待ち牌の中に、自分の捨て牌に含まれるものがないかチェック
            for waiting_tile in waiting_tiles:
                if waiting_tile in player_discards:
                    is_furiten = True
                    logging.info(f"[フリテン判定] アガリ牌 {mj_logic.tile_to_name(waiting_tile)} が捨て牌にあるため、フリテンです。")
                    break
            
            if not is_furiten:
                self.possible_agari['ron'] = True
            # ★★★ フリテンチェックここまで ★★★

        # 大明槓のチェック
        if hand.count(tile) >= 3:
            self.possible_calls['kan'] = {'type': 'daiminkan', 'tiles': [tile] * 3}
        
        # ポンのチェック
        if hand.count(tile) >= 2:
            self.possible_calls['pon'] = [tile] * 2
        
        # チーのチェック
        kamicha_index = (self.players.index('south') - 1 + 4) % 4
        if self.players.index(discarded_player) == kamicha_index and tile < 27:
            chi_options = []
            n = mj_logic.tile_to_number(tile)
            s = mj_logic.tile_to_suit(tile)
            if s != 'z':
                if n >= 3 and mj_logic.number_to_tile(s, n-2) in hand and mj_logic.number_to_tile(s, n-1) in hand:
                    chi_options.append([mj_logic.number_to_tile(s, n-2), mj_logic.number_to_tile(s, n-1)])
                if n >= 2 and n <= 8 and mj_logic.number_to_tile(s, n-1) in hand and mj_logic.number_to_tile(s, n+1) in hand:
                    chi_options.append([mj_logic.number_to_tile(s, n-1), mj_logic.number_to_tile(s, n+1)])
                if n <= 7 and mj_logic.number_to_tile(s, n+1) in hand and mj_logic.number_to_tile(s, n+2) in hand:
                    chi_options.append([mj_logic.number_to_tile(s, n+1), mj_logic.number_to_tile(s, n+2)])
            if chi_options:
                self.possible_calls['chi'] = chi_options

        if self.possible_calls or self.possible_agari:
            logging.info(f"[ボタン表示] 判定中 (ロン)... Calls: {list(self.possible_calls.keys())}, Agari: {list(self.possible_agari.keys())}")
            self.game_state = "waiting_for_call"
            self.gui.show_call_buttons(self.possible_calls)

    def skip_call(self):
        """鳴きをスキップした際の正しい処理"""
        self.gui.hide_call_buttons()
        self.possible_calls = {}
        self.game_state = "processing"
        
        discarded_tile = self.last_discarded_tile
        discarded_player = self.last_discarded_player

        for p in self.players:
            if p == 'south' or p == discarded_player:
                continue
            
            call_info = self._check_cpu_calls(p, discarded_tile, discarded_player)
            if call_info:
                self._execute_cpu_call(p, call_info, discarded_player)
                return

        self.advance_turn()

    def game_over(self, player, agari_type, winning_tile=None):
        """ゲーム終了処理と得点表示"""
        self.game_state = "game_over"

        # プレイヤーの手牌からアガリ牌を引いた13枚の手牌を準備
        hand_for_score = list(self.hands[player])
        if agari_type == 'tsumo':
            # ツモアガリの場合はツモ牌を手牌から引く
            if winning_tile in hand_for_score:
                hand_for_score.remove(winning_tile)
        
        # 役判定に必要なコンテキスト情報を辞書にまとめる
        context = {
            'tsumo': agari_type == 'tsumo',
            'is_open': len(self.open_melds[player]) > 0,
            'round_wind': self.round_wind,
            'seat_wind': self.player_winds[player],
            'riichi': False, # リーチは未実装のためFalse
            'dora': 0, # ドラは未実装のため0
            'open_melds': self.open_melds[player]
        }
        
        # 得点計算
        score_result = score_logic_module.calculate_score( # ★★★ ここを修正 ★★★
            mj_logic.convert_hand_to_counts(hand_for_score),
            winning_tile,
            context
        )
        
        # 結果メッセージを構築
        if 'error' in score_result:
            message = f"{player} のアガリ！\nしかし、{score_result['error']}"
        else:
            yaku_list_str = ', '.join(score_result['yaku'])
            if 'limit_name' in score_result and score_result['limit_name']:
                message = f"{player} がアガリ！\n{score_result['limit_name']} ({score_result['han']}翻)\n{yaku_list_str}\n合計 {score_result['score_str']}"
            else:
                message = f"{player} がアガリ！\n{score_result['han']}翻 {score_result['fu']}符\n{yaku_list_str}\n合計 {score_result['score_str']}"

        messagebox.showinfo("終局", message)

    # mahjong_game_gui.py の GameManager クラスに3つ追加
    def check_for_self_actions(self):
        """自分のターンでの暗槓・加槓のアクションを確認する"""
        self.possible_calls = {}
        full_hand = self.hands['south'] + ([self.drawn_tile] if self.drawn_tile is not None else [])
        
        # 暗槓のチェック
        counts = {tile: full_hand.count(tile) for tile in set(full_hand)}
        for tile, count in counts.items():
            if count == 4:
                self.possible_calls['kan'] = {'type': 'ankan', 'tile': tile}
                break # 複数の暗槓候補があっても一度に一つだけ

        # 加槓のチェック
        if 'kan' not in self.possible_calls and self.drawn_tile is not None:
            for i, meld in enumerate(self.open_melds['south']):
                if meld['type'] == 'pon' and meld['tiles'][0] == self.drawn_tile:
                    self.possible_calls['kan'] = {'type': 'kakan', 'tile': self.drawn_tile, 'meld_index': i}
                    break
        
        if self.possible_calls or self.possible_agari.get('tsumo'):
            logging.info(f"[ボタン表示] 判定中 (ツモ)... Calls: {list(self.possible_calls.keys())}, Agari: {list(self.possible_agari.keys())}")
            self.game_state = "waiting_for_call"
            self.gui.show_call_buttons(self.possible_calls, is_self_action=True)

    def execute_self_kan(self):
        """プレイヤーの暗槓・加槓を実行"""
        self.gui.hide_call_buttons()
        kan_info = self.possible_calls.get('kan')
        if not kan_info: return

        kan_type = kan_info['type']
        tile = kan_info['tile']

        if kan_type == 'ankan':
            # 手牌から4枚削除
            for _ in range(4):
                if tile == self.drawn_tile: self.drawn_tile = None
                else: self.hands['south'].remove(tile)
            new_meld = {'type': 'ankan', 'tiles': [tile] * 4}
            self.open_melds['south'].append(new_meld)
            self.draw_rinshan_tile('south') # リンシャン牌をツモる
            self.reveal_new_dora() # ★★★ 暗槓はここで即座にドラをめくる ★★★

        elif kan_type == 'kakan':
            meld_index = kan_info['meld_index']
            # ポンしている面子をカカンに更新
            self.open_melds['south'][meld_index]['type'] = 'kakan'
            self.open_melds['south'][meld_index]['tiles'].append(tile)
            # 手牌からツモった牌をなくす
            self.drawn_tile = None
            self.draw_rinshan_tile('south') # リンシャン牌をツモる
            self.pending_dora_reveal = True # ★★★ 加槓はフラグを立てるだけ ★★★

        self.possible_calls = {}
        self.draw_rinshan_tile('south') # リンシャン牌をツモる
        self.reveal_new_dora() # ★★★ この行を追加 ★★★
        self.game_state = "player_discard_after_call"
        self.gui.update_all_displays()

    def draw_rinshan_tile(self, player):
        """カン成立後にリンシャン牌をツモる"""
        # ★★★ ここのロジックを修正 ★★★
        if self.rinshan_tiles:
            rinshan_pai = self.rinshan_tiles.pop(0)
            if player == 'south':
                self.drawn_tile = rinshan_pai
            else:
                self.hands[player].append(rinshan_pai)

    def reveal_new_dora(self):
        """カン成立後に新しいドラ表示牌をめくる"""
        if self.kan_dora_indicators_hidden:
            new_indicator = self.kan_dora_indicators_hidden.pop(0)
            self.dora_indicators.append(new_indicator)

    def execute_agari(self, agari_type):
        """プレイヤーのアガリ(ツモ・ロン)を実行"""
        self.gui.hide_call_buttons()
        # 本来は点数計算などが入るが、ここではゲーム終了処理のみ
        if agari_type == 'tsumo':
            self.game_over('south', 'tsumo', self.drawn_tile)
        elif agari_type == 'ron':
            self.game_over('south', 'ron', self.last_discarded_tile)

class MahjongGameGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("麻雀 対局モード")
        self.geometry("1200x1000")
        self.configure(bg="black")

        self.tile_images = {}
        self.rotated_score_images = {}
        self.show_cpu_hands_var = tk.BooleanVar(value=False)

        self.load_images()
        self.create_widgets()
        
        self.game_manager = GameManager(self)
        self.game_manager.start_game()

    # mahjong_game_gui.py の MahjongGameGUI クラス内

    def load_images(self):
        if not os.path.exists("tiles"):
            os.makedirs("tiles")

        all_tile_names = list(mj_logic.INDEX_TILE_MAP.values())

        for name in all_tile_names + ['back']:
            path = os.path.join("tiles", f"{name}.png")

            if name == 'back':
                cpu_back_img = Image.new("RGB", (CPU_HAND_W, CPU_HAND_H), TILE_BACK_COLOR)
                cpu_back_img_rot_north = cpu_back_img.rotate(180)
                self.tile_images['back_cpu'] = {
                    'hand': ImageTk.PhotoImage(cpu_back_img),
                    'hand_rot_north': ImageTk.PhotoImage(cpu_back_img_rot_north),
                    'hand_rot_east': ImageTk.PhotoImage(cpu_back_img.rotate(-90, expand=True)),
                    'hand_rot_west': ImageTk.PhotoImage(cpu_back_img.rotate(90, expand=True)),
                }
                player_back_img = Image.new("RGB", (HAND_TILE_W, HAND_TILE_H), TILE_BACK_COLOR)
                img = player_back_img
            else:
                img = Image.open(path)

            hand_img = img.resize((HAND_TILE_W, HAND_TILE_H))
            cpu_hand_img = img.resize((CPU_HAND_W, CPU_HAND_H))
            cpu_hand_img_rot_north = cpu_hand_img.rotate(180)
            
            discard_img = img.resize((DISCARD_TILE_W, DISCARD_TILE_H))
            dora_img = img.resize((DORA_TILE_W, DORA_TILE_H)) if name != 'back' else None

            self.tile_images[name] = {
                'hand': ImageTk.PhotoImage(hand_img),
                'hand_rot_north': ImageTk.PhotoImage(hand_img.rotate(180)),
                'hand_rot_east': ImageTk.PhotoImage(hand_img.rotate(-90, expand=True)),
                'hand_rot_west': ImageTk.PhotoImage(hand_img.rotate(90, expand=True)),
                
                'cpu_hand': ImageTk.PhotoImage(cpu_hand_img),
                'cpu_hand_rot_north': ImageTk.PhotoImage(cpu_hand_img_rot_north),
                'cpu_hand_rot_east': ImageTk.PhotoImage(cpu_hand_img.rotate(-90, expand=True)),
                'cpu_hand_rot_west': ImageTk.PhotoImage(cpu_hand_img.rotate(90, expand=True)),

                'discard': ImageTk.PhotoImage(discard_img),
                'discard_rot_east': ImageTk.PhotoImage(discard_img.rotate(-90, expand=True)),
                'discard_rot_west': ImageTk.PhotoImage(discard_img.rotate(90, expand=True)),
                'discard_rot_north': ImageTk.PhotoImage(discard_img.rotate(180)),
            }
            if dora_img:
                self.tile_images[name]['dora'] = ImageTk.PhotoImage(dora_img)

        # ★★★ ここに移動・修正 ★★★
        # 全ての牌画像を読み込んだ後、'back' の辞書にドラ表示用の裏向き牌画像を追加する
        # 'back' の元となる画像（プレイヤーの手牌サイズ）を再度生成
        player_back_img = Image.new("RGB", (HAND_TILE_W, HAND_TILE_H), TILE_BACK_COLOR)
        # それをドラ表示牌のサイズにリサイズ
        back_dora_img = player_back_img.resize((DORA_TILE_W, DORA_TILE_H))
        # 既存の 'back' 辞書に 'dora' キーで画像を追加
        self.tile_images['back']['dora'] = ImageTk.PhotoImage(back_dora_img)
        # ★★★ 修正ここまで ★★★

    def _create_rotated_text_image(self, text, angle, color="white"):
        try:
            font_path = "C:/Windows/Fonts/YuGothB.ttc"
            image_font = ImageFont.truetype(font_path, 15)
        except IOError:
            image_font = ImageFont.load_default()
        temp_image = Image.new('RGBA', (80, 25), (0, 0, 0, 0))
        draw = ImageDraw.Draw(temp_image)
        draw.text((40, 12), text, font=image_font, fill=color, anchor="mm")
        rotated_image = temp_image.rotate(angle, expand=True)
        return ImageTk.PhotoImage(rotated_image)

    # mahjong_game_gui.py の MahjongGameGUI クラス内

    def create_widgets(self):
        """卓やボタンなど、GUIの全部品を作成する"""
        self.table_frame = tk.Frame(self, bg=BG_GREEN, width=1180, height=980)
        self.table_frame.pack(pady=10)

        self.player_areas = {p: self.create_player_area(self.table_frame, p) for p in ['south', 'east', 'west', 'north']}

        top_left_info_frame = tk.Frame(self.table_frame, bg=BG_GREEN)
        top_left_info_frame.place(x=20, y=100)

        self.dora_display_frame = tk.LabelFrame(top_left_info_frame, text="ドラ", bg=BG_GREEN, fg="white", font=("Yu Gothic UI", 14, "bold"))
        self.dora_display_frame.pack(side="left", padx=10, pady=5)
        
        self.counters_label = tk.Label(top_left_info_frame, text="0本場", bg=BG_GREEN, fg="white", font=("Yu Gothic UI", 12))
        self.counters_label.pack(side="left", padx=10, pady=5)

        visibility_check = tk.Checkbutton(
            top_left_info_frame, text="CPUの手牌を見る", variable=self.show_cpu_hands_var,
            command=self.toggle_cpu_visibility, bg=BG_GREEN, fg="white", selectcolor=TABLE_CENTER_COLOR,
            activebackground=BG_GREEN, activeforeground="white", font=("Yu Gothic UI", 11)
        )
        visibility_check.pack(side="left", padx=20)

        self.center_frame = tk.Frame(self.table_frame, bg=TABLE_CENTER_COLOR, width=220, height=220, bd=2, relief="raised")
        self.center_frame.place(relx=0.5, rely=0.5, anchor="center")
        self.center_frame.pack_propagate(False)

        # ★★★ ここから下のブロックを置き換えてください ★★★
        # 中央表示の全ての要素を place() で配置する
        info_font = font.Font(family="Yu Gothic UI", size=18, weight="bold")
        self.round_label = tk.Label(self.center_frame, text="東1局", bg=TABLE_CENTER_COLOR, fg="white", font=info_font)
        self.round_label.place(relx=0.5, rely=0.35, anchor="center") # Y座標を中央寄りに

        wall_count_font = font.Font(family="Yu Gothic UI", size=16)
        self.wall_count_label = tk.Label(self.center_frame, text="残り --枚", bg=TABLE_CENTER_COLOR, fg="white", font=wall_count_font)
        self.wall_count_label.place(relx=0.5, rely=0.65, anchor="center") # Y座標を中央寄りに

        self.score_labels = {p: tk.Label(self.center_frame, bg=TABLE_CENTER_COLOR) for p in ['south', 'east', 'west', 'north']}
        self.score_labels['south'].place(relx=0.5, rely=1.0, anchor="s")
        self.score_labels['east'].place(relx=0.0, rely=0.5, anchor="w")
        self.score_labels['west'].place(relx=1.0, rely=0.5, anchor="e")
        self.score_labels['north'].place(relx=0.5, rely=0.0, anchor="n")
        # ★★★ 置き換えここまで ★★★
        
        self.call_buttons_frame = tk.Frame(self.table_frame, bg=BG_GREEN)
        self.call_buttons_frame.place(relx=0.95, rely=0.85, anchor="se")

    # mahjong_game_gui.py の MahjongGameGUI クラス内

    # mahjong_game_gui.py の MahjongGameGUI クラス内

    def create_player_area(self, parent, position):
        area = {}
        area['hand_frame'] = tk.Frame(parent, bg=BG_GREEN)
        area['meld_frame'] = tk.Frame(parent, bg=BG_GREEN)

        if position in ['south', 'north']:
            discard_w, discard_h = (DISCARD_TILE_W + 2) * 6, (DISCARD_TILE_H + 2) * 4
        else:
            discard_w, discard_h = (DISCARD_TILE_H + 4) * 4, (DISCARD_TILE_W + 2) * 6
            
        area['discard_frame'] = tk.Frame(parent, bg=TABLE_CENTER_COLOR, width=discard_w, height=discard_h)

        center_x, center_y = 590, 490
        table_w, table_h = 1180, 980
        padding = 20

        if position == 'south':
            area['discard_frame'].place(x=center_x, y=center_y + 110 + discard_h / 2, anchor="center")
        
        # ★★★ ここから修正 ★★★
        elif position == 'east': # 上家 (左プレイヤー)
            area['hand_frame'].place(x=padding, y=center_y, anchor="w")
            # 鳴き牌エリアをご指定の「左下」に配置
            area['meld_frame'].place(x=padding, y=table_h - padding, anchor="sw")
            area['discard_frame'].place(x=center_x - 110 - discard_w / 2, y=center_y, anchor="center")

        elif position == 'west': # 下家 (右プレイヤー)
            area['hand_frame'].place(x=table_w - padding, y=center_y, anchor="e")
            # 鳴き牌エリアをご指定の「右上」に配置
            area['meld_frame'].place(x=table_w - padding, y=padding, anchor="ne")
            area['discard_frame'].place(x=center_x + 110 + discard_w / 2, y=center_y, anchor="center")
        # ★★★ 修正ここまで ★★★

        elif position == 'north':
            area['hand_frame'].place(x=center_x, y=60, anchor="center")
            area['meld_frame'].place(x=padding, y=padding, anchor="nw") 
            area['discard_frame'].place(x=center_x, y=center_y - 110 - discard_h / 2, anchor="center")
        return area

    # mahjong_game_gui.py の MahjongGameGUI クラス内

    def update_all_displays(self):
        """全ての表示を更新する"""
        # (前半部分は変更ありません)
        for widget in self.dora_display_frame.winfo_children():
            widget.destroy()
        for indicator_tile in self.game_manager.dora_indicators:
            indicator_name = mj_logic.tile_to_name(indicator_tile)
            if indicator_name in self.tile_images and 'dora' in self.tile_images[indicator_name]:
                dora_img = self.tile_images[indicator_name]['dora']
                lbl = tk.Label(self.dora_display_frame, image=dora_img, bg=BG_GREEN)
                lbl.pack(side="left", padx=2)
        for _ in self.game_manager.kan_dora_indicators_hidden:
            back_img = self.tile_images['back']['dora']
            lbl = tk.Label(self.dora_display_frame, image=back_img, bg=BG_GREEN)
            lbl.pack(side="left", padx=2)

        current_player = self.game_manager.get_current_player()

        for player in self.game_manager.players:
            is_cpu = (player != 'south')
            hand_indices = self.game_manager.hands[player]
            hand_tiles_names = [item if item == 'gap' else mj_logic.tile_to_name(item) for item in hand_indices]
            discards_indices = self.game_manager.discards[player]
            discard_tiles_names = [mj_logic.tile_to_name(i) for i in discards_indices]
            drawn_tile_name = None
            if player == current_player and self.game_manager.drawn_tile is not None:
                drawn_tile_name = mj_logic.tile_to_name(self.game_manager.drawn_tile)
            self.update_hand_display(player, hand_tiles_names, drawn_tile_name, is_cpu)
            self.update_discard_display(player, discard_tiles_names)
            self.update_melds_display(player, self.game_manager.open_melds[player])

        self.update_center_info(
            "東1局",
            {'south': 25000, 'east': 25000, 'west': 25000, 'north': 25000},
            self.game_manager.player_winds,
            current_player,
            len(self.game_manager.wall)
        )
        
        self._update_south_layout()
        
        # ★★★ ここから下のブロックを修正・置き換え ★★★
        # 上家・下家の手牌と鳴き牌の重なりを動的に回避する
        padding = 20
        table_w = 1180
        center_y = 490

        # 上家 (コード上: east / 画面左のプレイヤー)
        # 鳴き牌は左下にあり、上方向に増えるため、手牌を「上」にずらして回避
        east_meld_frame = self.player_areas['east']['meld_frame']
        east_meld_frame.update_idletasks()
        east_meld_height = east_meld_frame.winfo_height()
        east_y_offset = east_meld_height / 2.5 if east_meld_height > 50 else 0
        east_hand_frame = self.player_areas['east']['hand_frame']
        east_hand_frame.place(x=padding, y=center_y - east_y_offset, anchor="w")

        # 下家 (コード上: west / 画面右のプレイヤー)
        # 鳴き牌は右上にあり、下方向に増えるため、手牌を「下」にずらして回避
        west_meld_frame = self.player_areas['west']['meld_frame']
        west_meld_frame.update_idletasks()
        west_meld_height = west_meld_frame.winfo_height()
        west_y_offset = west_meld_height / 2.5 if west_meld_height > 50 else 0
        west_hand_frame = self.player_areas['west']['hand_frame']
        west_hand_frame.place(x=table_w - padding, y=center_y + west_y_offset, anchor="e")
        # ★★★ 修正ここまで ★★★

        

    def update_hand_display(self, position, hand_tiles, drawn_tile_name, is_cpu=False):
        frame = self.player_areas[position]['hand_frame']
        for widget in frame.winfo_children(): widget.destroy()
        
        # ★★★ ここを修正: 西家の表示方向を 'bottom' に修正 ★★★
        if position == 'east':
            side = 'top'
        elif position == 'west':
            side = 'bottom'
        else: # south, north
            side = 'left'
        # ★★★ 修正ここまで ★★★
        is_player_actionable = self.game_manager.game_state in ["player_turn", "player_discard_after_call"]

        if position == 'north' and drawn_tile_name:
            is_hidden = not self.game_manager.cpu_hands_visible
            img_type = 'cpu_hand_rot_north' if not is_hidden else 'hand_rot_north'
            img = self.tile_images[drawn_tile_name if not is_hidden else 'back_cpu'][img_type]
            lbl = tk.Label(frame, image=img, bg=BG_GREEN)
            lbl.pack(side=side, padx=5)

        for i, tile_name in enumerate(hand_tiles):
            if tile_name == 'gap':
                gap_frame = tk.Frame(frame, width=HAND_TILE_W, height=HAND_TILE_H, bg=BG_GREEN)
                gap_frame.pack(side=side, padx=1)
                continue

            if not is_cpu and is_player_actionable:
                img = self.tile_images[tile_name]['hand']
                btn = tk.Button(frame, image=img, bg=BG_GREEN, borderwidth=0, highlightthickness=0,
                                command=lambda i=i: self.game_manager.player_discard(i))
                btn.pack(side=side, padx=1)
            else:
                is_hidden = is_cpu and not self.game_manager.cpu_hands_visible
                
                if is_hidden:
                    img_type = 'hand_rot_north' if position == 'north' else 'hand'
                    if position == 'east': img_type = 'hand_rot_east'
                    elif position == 'west': img_type = 'hand_rot_west'
                    img = self.tile_images['back_cpu'][img_type]
                else:
                    if is_cpu:
                        if position == 'north': img_type = 'cpu_hand_rot_north'
                        elif position == 'east': img_type = 'cpu_hand_rot_east'
                        elif position == 'west': img_type = 'cpu_hand_rot_west'
                        else: img_type = 'cpu_hand'
                    else:
                        img_type = 'hand'
                    img = self.tile_images[tile_name][img_type]

                lbl = tk.Label(frame, image=img, bg=BG_GREEN)
                lbl.pack(side=side, padx=1, pady=1 if position in ['east', 'west'] else 0)

        if drawn_tile_name and position != 'north':
            if not is_cpu:
                img = self.tile_images[drawn_tile_name]['hand']
                if is_player_actionable:
                    btn = tk.Button(frame, image=img, bg=BG_GREEN, borderwidth=0, highlightthickness=0,
                                    command=lambda: self.game_manager.player_discard(-1))
                    btn.pack(side=side, padx=5)
                else:
                    lbl = tk.Label(frame, image=img, bg=BG_GREEN)
                    lbl.pack(side=side, padx=5)
            else:
                is_hidden = not self.game_manager.cpu_hands_visible
                img_type = 'hand_rot_east' if position == 'east' else 'hand_rot_west'
                img = self.tile_images[drawn_tile_name if not is_hidden else 'back_cpu'][img_type]
                lbl = tk.Label(frame, image=img, bg=BG_GREEN)
                lbl.pack(side=side, padx=5, pady=1 if position in ['east', 'west'] else 0)

    def update_discard_display(self, position, discard_tiles):
        frame = self.player_areas[position]['discard_frame']
        for widget in frame.winfo_children(): widget.destroy()

        img_type_map = {
            'south': 'discard',
            'north': 'discard_rot_north',
            'east': 'discard_rot_east',
            'west': 'discard_rot_west'
        }
        img_type = img_type_map[position]
        
        tiles_per_row = 6
        # ★★★ ここの値を修正 ★★★
        # 南家・北家の捨て牌ゾーンの最大行数
        max_rows = 4 # 3から4に変更
        
        pad_x, pad_y = 2, 2

        for i, tile_name in enumerate(discard_tiles):
            img = self.tile_images[tile_name][img_type]
            lbl = tk.Label(frame, image=img, bg=TABLE_CENTER_COLOR)
            
            x, y = 0, 0
            if position == 'south':
                row, col = i // tiles_per_row, i % tiles_per_row
                x = col * (DISCARD_TILE_W + pad_x)
                y = row * (DISCARD_TILE_H + pad_y)
            
            elif position == 'north':
                row, col = i // tiles_per_row, i % tiles_per_row
                # 右から左へ並べる
                x = (tiles_per_row - 1 - col) * (DISCARD_TILE_W + pad_x)
                # ★★★ 修正点：下から上へ並ぶようにY座標の計算を反転 ★★★
                y = (max_rows - 1 - row) * (DISCARD_TILE_H + pad_y)

            elif position == 'east': # 左側のプレイヤー
                row, col = i % tiles_per_row, i // tiles_per_row
                # 上から下、右から左へ
                x = (2 - col) * (DISCARD_TILE_H + pad_y)
                y = row * (DISCARD_TILE_W + pad_x)

            elif position == 'west': # 右側のプレイヤー
                row, col = i % tiles_per_row, i // tiles_per_row
                # 下から上、左から右へ
                x = col * (DISCARD_TILE_H + pad_y)
                y = (tiles_per_row - 1 - row) * (DISCARD_TILE_W + pad_x)

            lbl.place(x=x, y=y)

    def update_melds_display(self, position, melds):
        """鳴いた面子を表示する（全プレイヤーのサイズ・位置調整版）"""
        frame = self.player_areas[position]['meld_frame']
        for widget in frame.winfo_children(): widget.destroy()
        if not melds: return

        is_cpu = (position != 'south')
        img_base_type = 'cpu_hand' if is_cpu else 'hand'
        
        # ★★★ ここから修正 ★★★
        # 各プレイヤーの鳴き牌を並べる方向と間隔を決定
        padx_val, pady_val = 0, 0
        if position == 'south':
            meld_pack_side = 'right'
            padx_val = 5
        elif position == 'east':  # 下家: 上から下へ並べる
            meld_pack_side = 'top'
            pady_val = 5
        elif position == 'west':  # 上家: 下から上へ並べる
            meld_pack_side = 'bottom'
            pady_val = 5
        elif position == 'north':
            meld_pack_side = 'left'
            padx_val = 5
        # ★★★ 修正ここまで ★★★

        players = self.game_manager.players
        my_index = players.index(position)

        for meld in melds:
            is_horizontal = position in ['south', 'north']
            tile_w = CPU_HAND_W if is_cpu else HAND_TILE_W
            tile_h = CPU_HAND_H if is_cpu else HAND_TILE_H
            offset = 60

            # (この部分は変更ありません)
            temp_tiles_info = []
            for i, tile_idx in enumerate(meld['tiles']):
                info = {'idx': tile_idx, 'type': meld['type'], 'rotated': False, 'facedown': False, 'stacked': False}
                if meld['type'] == 'ankan' and (i == 0 or i == 3): info['facedown'] = True
                elif meld['type'] == 'chi' and tile_idx == meld.get('called_tile'): info['rotated'] = True
                elif meld['type'] in ['pon', 'daiminkan', 'kakan']:
                    rotated_idx = 1
                    if (my_index - 1 + 4) % 4 == players.index(meld['from']): rotated_idx = 0
                    elif (my_index + 1) % 4 == players.index(meld['from']): rotated_idx = 2
                    if position == 'north':
                        if (my_index - 1 + 4) % 4 == players.index(meld['from']): rotated_idx = 2
                        elif (my_index + 1) % 4 == players.index(meld['from']): rotated_idx = 0
                    if i == rotated_idx: info['rotated'] = True
                if meld['type'] == 'kakan' and i == 3: info['stacked'] = True
                temp_tiles_info.append(info)

            current_x_calc, current_y_calc, max_h_calc, max_w_calc = 0, 0, 0, 0
            for i, info in enumerate(temp_tiles_info):
                if info['stacked']: continue
                temp_w, temp_h = tile_w, tile_h
                if is_horizontal:
                    current_x_calc += temp_w + 2
                    max_h_calc = max(max_h_calc, temp_h + (offset if info['rotated'] else 0))
                else:
                    current_y_calc += temp_h + 2
                    max_w_calc = max(max_w_calc, temp_w + (offset if info['rotated'] else 0))
            # ★★★ ここの1行を変更 ★★★
            # 変更前:
            # meld_display_width = current_x_calc if is_horizontal else max_w_calc
            # 変更後:
            meld_display_width = (current_x_calc + 25) if is_horizontal else max_w_calc
            # ★★★ 変更ここまで ★★★
            meld_display_height = max_h_calc if is_horizontal else current_y_calc
            meld_frame = tk.Frame(frame, bg=BG_GREEN, width=meld_display_width, height=meld_display_height)
            
            # ★★★ 修正点：上で決めた変数を使って配置 ★★★
            meld_frame.pack(side=meld_pack_side, padx=padx_val, pady=pady_val)
            meld_frame.pack_propagate(False)

            current_pos, rotated_tile_x, rotated_tile_y = 0, -1, -1
            ankan_base_y = (meld_display_height - tile_h) / 2 if meld['type'] == 'ankan' and is_horizontal and meld_display_height > tile_h else 0
            if ankan_base_y < 0: ankan_base_y = 0

            for i, info in enumerate(temp_tiles_info):
                if info['stacked']: continue
                if info['facedown']:
                    img_key = 'back_cpu' if is_cpu else 'back'
                    final_img_type_base = img_base_type.replace('_cpu', '')
                else:
                    img_key = mj_logic.tile_to_name(info['idx'])
                    final_img_type_base = img_base_type
                img_type = final_img_type_base
                if position == 'north':
                    if info['rotated']:
                        img_type = f"{final_img_type_base}_rot_east"
                    else:
                        img_type = f"{final_img_type_base}_rot_north"
                elif position == 'east':
                    if  not info['rotated']:
                        img_type = f"{final_img_type_base}_rot_east"
                elif position == 'south':
                    if info['rotated']:
                        img_type = f"{final_img_type_base}_rot_west"
                elif position == 'west':
                    if info['rotated']:
                        img_type = f"{final_img_type_base}_rot_north"
                    else:
                        img_type = f"{final_img_type_base}_rot_west"
                img = self.tile_images[img_key][img_type]
                lbl = tk.Label(meld_frame, image=img, bg=BG_GREEN)
                
                x, y = 0, 0
                # ★★★ ご要望のあったY座標の配置ロジックを適用 ★★★
                if is_horizontal:
                    x = current_pos
                    if position == 'south': # 自分
                        if meld['type'] == 'ankan':
                            y = ankan_base_y # 暗槓は中央
                        else:
                            y = meld_display_height - img.height() # 鳴き牌は下揃え
                    elif position == 'north': # 対面
                        if info['rotated']:
                            y = 10 # 鳴いてきた牌は上揃え
                        else:
                            y = 10
                # ★★★ 適用ここまで ★★★
                else:
                    y = current_pos
                    if info['rotated']:
                        # ★★★ ここを修正 ★★★
                        # 上家(east)の傾ける牌のX座標を0にして、左端に揃える
                        if position == 'east':
                            x = 0
                        # 下家(west)は少しだけずらす
                        elif position == 'west':
                            x = 20
                        # ★★★ 修正ここまで ★★★
                lbl.place(x=x, y=y)
                if info['rotated']: rotated_tile_x, rotated_tile_y = x, y
                current_pos += img.width() + 2 if is_horizontal else img.height() + 2
            
            stacked_info = next((t for t in temp_tiles_info if t.get('stacked')), None)
            if stacked_info:
                tile_name = mj_logic.tile_to_name(stacked_info['idx'])
                img_key, final_img_type_base = tile_name, img_base_type
                img_type = f"{final_img_type_base}_rot_east" if is_horizontal else final_img_type_base
                stacked_img = self.tile_images[img_key][img_type]
                stacked_lbl = tk.Label(meld_frame, image=stacked_img, bg=BG_GREEN)
                if is_horizontal: stacked_lbl.place(x=rotated_tile_x, y=rotated_tile_y - offset)
                else: stacked_lbl.place(x=rotated_tile_x - offset, y=rotated_tile_y)
            
    # mahjong_game_gui.py の MahjongGameGUI クラス内

    # mahjong_game_gui.py の MahjongGameGUI クラス内

    def update_center_info(self, round_text, scores, player_winds, current_player, wall_count):
        """中央の表示（局、点数、各プレイヤーの風）を更新する"""
        self.round_label.config(text=round_text)
        self.wall_count_label.config(text=f"残り {wall_count}枚")
        score_font = font.Font(family="Yu Gothic UI", size=15, weight="bold")
        
        wind_kanji = {'east': '東', 'south': '南', 'west': '西', 'north': '北'}
        
        is_player_thinking = self.game_manager.game_state in ["player_turn", "player_discard_after_call"]

        for position in ['south', 'east', 'west', 'north']:
            is_current = (position == current_player)
            text_color = "#F9E79F" if is_current else "white"
            wind = wind_kanji[player_winds[position]]
            score_text = f"{wind} {scores[position]}"
            
            if position == 'south':
                bg_color = "#3A8E4E" if is_player_thinking else TABLE_CENTER_COLOR
                # ★★★ ここの text= の部分を修正 ★★★
                self.score_labels['south'].config(
                    text=f"{wind} {scores['south']}", # "\n" (改行) を削除
                    font=score_font, bg=bg_color, fg=text_color, image=''
                )
            elif position == 'east':
                self.rotated_score_images['east'] = self._create_rotated_text_image(score_text, -90, text_color)
                self.score_labels['east'].config(image=self.rotated_score_images['east'], text='', bg=TABLE_CENTER_COLOR)
            elif position == 'west':
                self.rotated_score_images['west'] = self._create_rotated_text_image(score_text, 90, text_color)
                self.score_labels['west'].config(image=self.rotated_score_images['west'], text='', bg=TABLE_CENTER_COLOR)
            elif position == 'north':
                self.rotated_score_images['north'] = self._create_rotated_text_image(score_text, 180, text_color)
                self.score_labels['north'].config(image=self.rotated_score_images['north'], text='', bg=TABLE_CENTER_COLOR)

    # mahjong_game_gui.py の MahjongGameGUI クラス内
    def show_call_buttons(self, possible_calls, is_self_action=False):
        """鳴きやカンのボタンを表示する"""
        self.hide_call_buttons()
        btn_font = ("Yu Gothic UI", 14, "bold")
        
        # ★★★ ここから修正 ★★★
        if is_self_action:
            # 暗槓・加槓の場合はスキップでカンを実行しないだけ
            skip_command = self.hide_call_buttons
        else:
            # 大明槓・ポン・チーの場合はゲームを続行する
            skip_command = self.game_manager.skip_call

        tk.Button(self.call_buttons_frame, text="スキップ", command=skip_command, font=btn_font, width=8).pack(side="right", padx=5, pady=5)
        
        # アガリボタンの表示
        if self.game_manager.possible_agari.get('tsumo'):
            tk.Button(self.call_buttons_frame, text="ツモ", command=lambda: self.game_manager.execute_agari('tsumo'), font=btn_font, width=8, bg="#FFD700").pack(side="right", padx=5, pady=5)
        
        if self.game_manager.possible_agari.get('ron'):
            tk.Button(self.call_buttons_frame, text="ロン", command=lambda: self.game_manager.execute_agari('ron'), font=btn_font, width=8, bg="#FFD700").pack(side="right", padx=5, pady=5)

        if 'kan' in possible_calls:
            kan_type = possible_calls['kan']['type']
            if kan_type in ['ankan', 'kakan']:
                command = self.game_manager.execute_self_kan
            else: # daiminkan
                command = lambda: self.game_manager.execute_call('kan')
            tk.Button(self.call_buttons_frame, text="カン", command=command, font=btn_font, width=8).pack(side="right", padx=5, pady=5)
        
        if 'pon' in possible_calls:
            tk.Button(self.call_buttons_frame, text="ポン", command=lambda: self.game_manager.execute_call('pon'), font=btn_font, width=8).pack(side="right", padx=5, pady=5)
        if 'chi' in possible_calls:
            tk.Button(self.call_buttons_frame, text="チー", command=lambda: self.game_manager.execute_call('chi'), font=btn_font, width=8).pack(side="right", padx=5, pady=5)
        # ★★★ 修正ここまで ★★★
        
        self.call_buttons_frame.lift()

    def hide_call_buttons(self):
        """鳴きボタンを隠す"""
        for widget in self.call_buttons_frame.winfo_children():
            widget.destroy()

    # mahjong_game_gui.py 内

    # mahjong_game_gui.py 内

    def _update_south_layout(self):
        """南家(自分)の手牌と鳴き牌のレイアウトを動的に更新する"""
        hand_frame = self.player_areas['south']['hand_frame']
        meld_frame = self.player_areas['south']['meld_frame']
        
        table_w = 1180
        table_h = 980
        padding = 20

        # ★★★ ここから修正 ★★★
        # 面子(鳴き牌)全体を右端から少しだけ左にずらすオフセット値
        # この値を大きくするほど、表示が左に移動します
        meld_offset_x = 0

        # 基準点を右下(se)に戻し、オフセット分だけ左に配置する
        meld_frame.place(x=table_w - padding - meld_offset_x, y=table_h - 20, anchor="se")
        # ★★★ 修正ここまで ★★★
        
        meld_frame.update_idletasks()
        meld_width = meld_frame.winfo_width()

        # 手牌を、鳴き牌エリアの左側の利用可能なスペースの中央に配置
        available_width = table_w - meld_width - (padding * 2) - meld_offset_x
        center_x_for_hand = (available_width / 2) + padding
        hand_frame.place(x=center_x_for_hand, y=table_h - 20, anchor="s")

    def toggle_cpu_visibility(self):
        """CPUの手牌の表示/非表示を切り替える"""
        is_visible = self.show_cpu_hands_var.get()
        self.game_manager.cpu_hands_visible = is_visible
        self.update_all_displays()

if __name__ == "__main__":
    app = MahjongGameGUI()
    app.mainloop()