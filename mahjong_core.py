import random

# --- 定数と定義 ---

# TILE_ORDERは牌のソート順や名前の定義として引き続き利用します
TILE_ORDER = [
    '1m', '2m', '3m', '4m', '5m', '6m', '7m', '8m', '9m',
    '1p', '2p', '3p', '4p', '5p', '6p', '7p', '8p', '9p',
    '1s', '2s', '3s', '4s', '5s', '6s', '7s', '8s', '9s',
    'east', 'south', 'west', 'north', 'white', 'green', 'red'
]
# 赤ドラの名前を定義
AKA_DORA_NAMES = {
    4: '5mr',  # 5mのインデックスは4
    13: '5pr', # 5pのインデックスは13
    22: '5sr'  # 5sのインデックスは22
}

# ★追加：ゲーム内部で使う数値と名前を対応させる辞書を作成
# {0: '1m', 1: '2m', ... 33: 'red', 34: '5mr', ...}
INDEX_TO_NAME = {i: name for i, name in enumerate(TILE_ORDER)}
INDEX_TO_NAME[34] = AKA_DORA_NAMES[4]
INDEX_TO_NAME[35] = AKA_DORA_NAMES[13]
INDEX_TO_NAME[36] = AKA_DORA_NAMES[22]

# ★追加：名前から数値へ変換する逆引き辞書
NAME_TO_INDEX = {name: i for i, name in INDEX_TO_NAME.items()}


# --- ★必須★ 変換関数 ---

def tile_to_name(tile_index):
    """数値から牌の名前（文字列）を取得します。"""
    return INDEX_TO_NAME.get(tile_index, 'unknown')

def tile_to_suit(tile_index):
    """数値から牌の種類（'m', 'p', 's', 'z'）を取得します。"""
    if tile_index == 34 or 0 <= tile_index <= 8: return 'm'  # 5mr または 萬子
    if tile_index == 35 or 9 <= tile_index <= 17: return 'p' # 5pr または 筒子
    if tile_index == 36 or 18 <= tile_index <= 26: return 's'# 5sr または 索子
    return 'z'  # 字牌

def tile_to_number(tile_index):
    """数値から牌の数字（1-9）を取得します。"""
    # 赤ドラは5として扱う
    if tile_index in [34, 35, 36]: return 5

    suit = tile_to_suit(tile_index)
    if suit == 'm': return tile_index + 1
    if suit == 'p': return tile_index - 9 + 1
    if suit == 's': return tile_index - 18 + 1
    return tile_index - 27 + 1  # 字牌 (東:1, 南:2...)

def number_to_tile(suit, number):
    """種類と数字から、赤ではない通常の牌の数値を返します（チーの判定用）。"""
    if suit == 'm': return number - 1
    if suit == 'p': return (number - 1) + 9
    if suit == 's': return (number - 1) + 18
    return -1 # 該当なし


# --- ★改造★ ゲームの基本ロジック ---

def create_wall():
    """
    136枚の牌（赤ドラ含む）からなる山を作成し、シャッフルする。
    内部的には数値で管理する。
    """
    # 0から33までの各牌を4枚ずつ用意
    wall = list(range(34)) * 4

    # 通常の5を赤ドラの数値に置き換える
    wall.remove(NAME_TO_INDEX['5m'])
    wall.append(NAME_TO_INDEX['5mr'])

    wall.remove(NAME_TO_INDEX['5p'])
    wall.append(NAME_TO_INDEX['5pr'])

    wall.remove(NAME_TO_INDEX['5s'])
    wall.append(NAME_TO_INDEX['5sr'])

    random.shuffle(wall)
    return wall

def deal_hands(wall):
    """
    山から各プレイヤーに13枚ずつ配牌する。
    """
    hands = {
        'south': [],
        'east': [],
        'north': [],
        'west': []
    }
    players = ['south', 'east', 'north', 'west']

    for _ in range(13):
        for player in players:
            hands[player].append(wall.pop(0))

    # 各手牌を数値の昇順でソートする
    for player in hands:
        hands[player].sort()

    return hands, wall