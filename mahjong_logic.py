import random
from functools import lru_cache
import pandas as pd

# --- 牌の定数 ---
TILE_ORDER = [f"{i}{s}" for s in "mps" for i in range(1, 10)] + ["east", "south", "west", "north", "white", "green", "red"]
TILE_INDEX_MAP = {name: idx for idx, name in enumerate(TILE_ORDER)}
INDEX_TILE_MAP = {idx: name for idx, name in enumerate(TILE_ORDER)}
TILE_GROUPS = {
    "萬子": [f"{i}m" for i in range(1, 10)],
    "筒子": [f"{i}p" for i in range(1, 10)],
    "索子": [f"{i}s" for i in range(1, 10)],
    "字牌": ["east", "south", "west", "north", "white", "green", "red"]
}

# --- ゲーム設定関数 (対局モード用) ---
def create_wall():
    """136枚の牌山を作成し、シャッフルして返す"""
    wall = list(range(34)) * 4
    random.shuffle(wall)
    return wall

def deal_hands(wall):
    """136枚の牌山から配牌を行う"""
    hands = {'south': [], 'east': [], 'north': [], 'west': []}
    players = ['south', 'east', 'north', 'west']
    for _ in range(13):
        for player in players:
            hands[player].append(wall.pop(0))
    for player in hands:
        hands[player].sort()
    return hands, wall

# --- アガリ判定ロジック (対局・練習モード用) ---
def _is_mentsu(hand):
    """手牌から4つの面子を取り出せるか判定するヘルパー関数"""
    if not any(hand): return True
    i = next(idx for idx, c in enumerate(hand) if c > 0)
    
    if hand[i] >= 3:
        hand[i] -= 3
        if _is_mentsu(hand):
            hand[i] += 3
            return True
        hand[i] += 3

    if i < 27 and i % 9 <= 6 and hand[i+1] > 0 and hand[i+2] > 0:
        hand[i] -= 1; hand[i+1] -= 1; hand[i+2] -= 1
        if _is_mentsu(hand):
            hand[i] += 1; hand[i+1] += 1; hand[i+2] += 1
            return True
        hand[i] += 1; hand[i+1] += 1; hand[i+2] += 1
        
    return False

def check_agari(hand_tuple):
    """手牌がアガリ形か判定する（七対子、国士無双、一般形に対応）"""
    if sum(hand_tuple) != 14:
        return False
    
    # 1. 国士無双の判定
    terminals = {0, 8, 9, 17, 18, 26, 27, 28, 29, 30, 31, 32, 33}
    is_kokushi_candidate = all(hand_tuple[i] >= 1 for i in terminals)
    has_kokushi_pair = sum(1 for i in terminals if hand_tuple[i] == 2) == 1
    non_terminals_count = sum(hand_tuple[i] for i in range(34) if i not in terminals)
    if is_kokushi_candidate and has_kokushi_pair and non_terminals_count == 0:
        return True

    # 2. 七対子の判定
    if sum(1 for c in hand_tuple if c == 2) == 7:
        return True
        
    # 3. 一般形 (4面子1雀頭) の判定
    hand = list(hand_tuple)
    for i in range(34):
        if hand[i] >= 2:
            hand[i] -= 2
            if _is_mentsu(hand):
                return True
            hand[i] += 2
            
    return False

def get_waiting_tiles(hand13_tuple):
    """
    13枚の手牌を受け取り、アガリとなる待ち牌のリストを返す。
    """
    waiting_tiles = []
    hand = list(hand13_tuple)
    
    for i in range(34):
        if hand[i] < 4:
            hand[i] += 1
            if check_agari(tuple(hand)):
                waiting_tiles.append(i)
            hand[i] -= 1
            
    return list(set(waiting_tiles))

# --- 変換・補助関数 (全モード共通) ---
def convert_hand_to_counts(hand_list):
    """数値インデックスの牌リストを、牌種ごとの枚数カウントタプルに変換する"""
    counts = [0] * 34
    for tile_index in hand_list:
        if 0 <= tile_index < 34:
            counts[tile_index] += 1
    return tuple(counts)

def tile_to_name(tile_index):
    """数値を牌の名前に変換する"""
    return INDEX_TILE_MAP.get(tile_index, "unknown")

def tile_to_suit(tile_index):
    """数値から牌の種類（'m', 'p', 's', 'z'）を取得する"""
    if 0 <= tile_index <= 8: return 'm'
    if 9 <= tile_index <= 17: return 'p'
    if 18 <= tile_index <= 26: return 's'
    return 'z'

def tile_to_number(tile_index):
    """数値から牌の数字（1-9）を取得する"""
    suit = tile_to_suit(tile_index)
    if suit == 'm': return tile_index + 1
    if suit == 'p': return tile_index - 9 + 1
    if suit == 's': return tile_index - 18 + 1
    return tile_index - 27 + 1

def number_to_tile(suit, number):
    """種類と数字から、通常の牌の数値を返す（チーの判定用）"""
    if suit == 'm': return number - 1
    if suit == 'p': return (number - 1) + 9
    if suit == 's': return (number - 1) + 18
    return -1

# --- CPU思考・分析ロジック (対局・練習・分析モード用) ---
@lru_cache(maxsize=None)


# mahjong_logic.py 内

def calc_shanten(tiles):
    """手牌のシャンテン数を計算する（標準形、七対子、国士無双を常に考慮）"""
    # ★★★ この一行を追加して、タプルをリストに変換 ★★★
    tiles = list(tiles)
    
    num_tiles = sum(tiles)
    if num_tiles > 14: raise ValueError("手牌は14枚以下")
    def shanten_chitoitsu(t): return 6 - sum(1 for i in range(34) if t[i] >= 2)
    def shanten_kokushi(t):
        terminals = {0, 8, 9, 17, 18, 26, 27, 28, 29, 30, 31, 32, 33}
        unique_terminals = sum(1 for i in terminals if t[i] > 0)
        has_pair = any(t[i] >= 2 for i in terminals)
        return 13 - unique_terminals - (1 if has_pair else 0)
    @lru_cache(maxsize=None)
    def find_blocks(tiles_tuple):
        if not any(tiles_tuple): return 0, 0
        tiles = list(tiles_tuple); i = next(idx for idx, count in enumerate(tiles) if count > 0)
        best_melds, best_taatsus = 0, 0
        # 刻子
        if tiles[i] >= 3:
            tiles[i] -= 3; m, t = find_blocks(tuple(tiles)); best_melds, best_taatsus = m + 1, t; tiles[i] += 3
        # 順子
        if i < 27 and i % 9 <= 6 and tiles[i+1] > 0 and tiles[i+2] > 0:
            tiles[i] -= 1; tiles[i+1] -= 1; tiles[i+2] -= 1; m, t = find_blocks(tuple(tiles))
            if m + 1 > best_melds or (m + 1 == best_melds and t > best_taatsus): best_melds, best_taatsus = m + 1, t
            tiles[i] += 1; tiles[i+1] += 1; tiles[i+2] += 1
        # 対子
        if tiles[i] >= 2:
            tiles[i] -= 2; m, t = find_blocks(tuple(tiles))
            if m > best_melds or (m == best_melds and t + 1 > best_taatsus): best_melds, best_taatsus = m, t + 1
            tiles[i] += 2
        # 辺張・嵌張
        if i < 27 and i % 9 <= 7 and tiles[i+1] > 0:
            tiles[i] -= 1; tiles[i+1] -= 1; m, t = find_blocks(tuple(tiles))
            if m > best_melds or (m == best_melds and t + 1 > best_taatsus): best_melds, best_taatsus = m, t + 1
            tiles[i] += 1; tiles[i+1] += 1
        # 嵌張
        if i < 27 and i % 9 <= 6 and tiles[i+2] > 0:
            tiles[i] -= 1; tiles[i+2] -= 1; m, t = find_blocks(tuple(tiles))
            if m > best_melds or (m == best_melds and t + 1 > best_taatsus): best_melds, best_taatsus = m, t + 1
            tiles[i] += 1; tiles[i+2] += 1
        # 孤立牌
        tiles[i] -= 1; m, t = find_blocks(tuple(tiles))
        if m > best_melds or (m == best_melds and t > best_taatsus): best_melds, best_taatsus = m, t
        tiles[i] += 1
        return best_melds, best_taatsus
        
    def shanten_standard(t):
        min_shanten = 8
        
        # 雀頭を仮定して計算
        for i in range(34):
            if t[i] >= 2:
                t[i] -= 2
                melds, taatsus = find_blocks(tuple(t))
                num_blocks_needed = (sum(t)) // 3
                if melds + taatsus > num_blocks_needed: taatsus = num_blocks_needed - melds
                min_shanten = min(min_shanten, 8 - 2 * melds - taatsus - 1)
                t[i] += 2
        
        # 雀頭がないと仮定して計算
        melds, taatsus = find_blocks(tuple(t))
        num_blocks_needed = (sum(t) + 1) // 3
        if melds + taatsus > num_blocks_needed: taatsus = num_blocks_needed - melds
        min_shanten = min(min_shanten, 8 - 2 * melds - taatsus)
        
        return min_shanten
        
    # ★★★ ここからが修正のポイント ★★★
    # 手牌の枚数によらず、常に3つの形を比較して最小のシャンテン数を返す
    return min(shanten_standard(tiles), shanten_chitoitsu(tiles), shanten_kokushi(tiles))

# mahjong_logic.py 内

def get_hand_shanten(hand_tuple):
    """手牌のシャンテン数を計算する。アガリ形の場合は-1を返す。"""
    num_tiles = sum(hand_tuple)
    
    # ★★★ ここから修正 ★★★
    # アガリ判定 (14枚の時のみ)
    if num_tiles == 14:
        if check_agari(hand_tuple):
            return -1  # アガリ形ならシャンテン数-1を返す
            
    if num_tiles % 3 == 1:
        # 1, 4, 7, 10, 13枚: calc_shantenを直接呼ぶ
        return calc_shanten(hand_tuple)
    elif num_tiles % 3 == 2:
        # 2, 5, 8, 11, 14枚(アガリ形でない場合): 1枚捨てて、残りのシャンテン数の最小値を探す
        min_shanten = 8
        hand = list(hand_tuple)
        for i in [i for i, c in enumerate(hand) if c > 0]:
            hand[i] -= 1
            min_shanten = min(min_shanten, calc_shanten(tuple(hand)))
            hand[i] += 1
        return min_shanten
    
    return 99 # ありえない枚数
    # ★★★ 修正ここまで ★★★

def analyze_all_discards(hand14_tuple, cpu_type="お手本 (標準)"):
    results = []; hand14 = list(hand14_tuple)
    unique_discards = sorted([i for i, c in enumerate(hand14) if c > 0])
    for i in unique_discards:
        hand14[i] -= 1; hand13_tuple = tuple(hand14)
        base_shanten = get_hand_shanten(hand13_tuple)
        ukeire_tiles = {}
        for j in range(34):
            if hand13_tuple[j] < 4:
                hand14[j] += 1
                if get_hand_shanten(tuple(hand14)) < base_shanten:
                    ukeire_tiles[j] = 4 - hand13_tuple[j]
                hand14[j] -= 1
        total_ukeire_count = sum(ukeire_tiles.values())
        expectation = float('inf') if total_ukeire_count == 0 else round((base_shanten + 1) * (70 / total_ukeire_count), 1)
        results.append({"discard": i, "shanten": base_shanten, "ukeire_count": total_ukeire_count, "ukeire_tiles": ukeire_tiles, "expectation": expectation})
        hand14[i] += 1
    df = pd.DataFrame(results)
    if not df.empty:
        df['priority'] = df['discard'].apply(lambda d: 4 if d >= 27 else (3 if d % 9 in [0, 8] else (2 if d % 9 in [1, 7] else (1 if d % 9 in [2, 6] else 0))))
        sort_by, ascending = ['shanten', 'ukeire_count', 'priority'], [True, False, False]
        return df.sort_values(by=sort_by, ascending=ascending).to_dict('records')
    return []
