import mahjong_logic as mj_logic

# mahjong_test_setup.py に追加

def get_cpu_ron_agari_test_scenario():

    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    # 南家は索子の清一色でテンパイ、アガリ牌は「1s」
    test_hands = {
        'east': [T('2s'), T('3s'), T('4s'), T('5s'), T('6s'), T('7s'), T('2s'), T('3s'), T('4s'), T('8s'), T('8s'), T('2s'), T('3s')],
        'south':  [T('1m'), T('2m'), T('3m'), T('4m'), T('5m'), T('6m'), T('7m'), T('8m'), T('9m'), T('1p'), T('2p'), T('3p'), T('4p')],
        'west':  [T('5p'), T('6p'), T('7p'), T('8p'), T('9p'), T('white'), T('green'), T('red'), T('east'), T('south'), T('west'), T('north'), T('1s')],
        'north': [T('1m'), T('2m'), T('3m'), T('4m'), T('5m'), T('6m'), T('7m'), T('8m'), T('9m'), T('1p'), T('2p'), T('3p'), T('1s')], # ロン用のアガリ牌
    }
    
    # 牌山: 6枚目にツモ用のアガリ牌「1s」をセット
    dora_tile = T('9m')
    kan_dora_tiles = [T('9p'), T('8m'), T('8p'), T('8s')]
    player_draw = T('1s') # ツモ用のアガリ牌
    
    initial_wall_tiles = [dora_tile] + kan_dora_tiles + [player_draw]
    remaining_tiles = [i for i in range(34) if i not in initial_wall_tiles] * 4
    test_wall = initial_wall_tiles + remaining_tiles
    
    test_open_melds = {p: [] for p in ['south', 'east', 'west', 'north']}
    test_discards = {p: [] for p in ['south', 'east', 'west', 'north']}

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }

def get_agari_test_scenario():
    """
    ツモアガリとロンアガリをテストするためのシナリオ。
    南家は清一色(チンイツ)のテンパイ。アガリ牌は「1s」。
    - 親(南家)が自力で「1s」をツモる -> ツモボタンが表示される
    - 対面(北家)が「1s」を捨てる -> ロンボタンが表示される
    """
    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    # 南家は索子の清一色でテンパイ、アガリ牌は「1s」
    test_hands = {
        'south': [T('2s'), T('3s'), T('4s'), T('5s'), T('6s'), T('7s'), T('2s'), T('3s'), T('4s'), T('8s'), T('8s'), T('2s'), T('3s')],
        'east':  [T('1m'), T('2m'), T('3m'), T('4m'), T('5m'), T('6m'), T('7m'), T('8m'), T('9m'), T('1p'), T('2p'), T('3p'), T('4p')],
        'west':  [T('5p'), T('6p'), T('7p'), T('8p'), T('9p'), T('white'), T('green'), T('red'), T('east'), T('south'), T('west'), T('north'), T('1s')],
        'north': [T('1m'), T('2m'), T('3m'), T('4m'), T('5m'), T('6m'), T('7m'), T('8m'), T('9m'), T('1p'), T('2p'), T('3p'), T('1s')], # ロン用のアガリ牌
    }
    
    # 牌山: 6枚目にツモ用のアガリ牌「1s」をセット
    dora_tile = T('9m')
    kan_dora_tiles = [T('9p'), T('8m'), T('8p'), T('8s')]
    player_draw = T('1s') # ツモ用のアガリ牌
    
    initial_wall_tiles = [dora_tile] + kan_dora_tiles + [player_draw]
    remaining_tiles = [i for i in range(34) if i not in initial_wall_tiles] * 4
    test_wall = initial_wall_tiles + remaining_tiles
    
    test_open_melds = {p: [] for p in ['south', 'east', 'west', 'north']}
    test_discards = {p: [] for p in ['south', 'east', 'west', 'north']}

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }

def get_all_double_meld_test_scenario():
    """
    全プレイヤーが2つずつ鳴いている状況をテストするためのシナリオ
    """
    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    # 各プレイヤーの手牌 (2回鳴いたので9枚)
    test_hands = {
        'south': [T('3m'), T('4m'), T('5m'), T('3p'), T('4p'), T('5p'), T('3s'), T('4s'), T('5s')],
        'east':  [T('6m'), T('7m'), T('8m'), T('6p'), T('7p'), T('8p'), T('6s'), T('7s'), T('8s')],
        'west':  [T('9m'), T('9p'), T('9s'), T('east'), T('south'), T('west'), T('north'), T('red'), T('1m')],
        'north': [T('1p'), T('2p'), T('3p'), T('4p'), T('5p'), T('6p'), T('7p'), T('8p'), T('9p')],
    }
    
    # 各プレイヤーが2つずつ鳴いている状態
    test_open_melds = {
        'south': [
            {'type': 'pon', 'tiles': [T('1m'), T('1m'), T('1m')], 'from': 'west', 'called_tile': T('1m')},
            {'type': 'pon', 'tiles': [T('2m'), T('2m'), T('2m')], 'from': 'east', 'called_tile': T('2m')}
        ],
        'east': [
            {'type': 'pon', 'tiles': [T('1s'), T('1s'), T('1s')], 'from': 'south', 'called_tile': T('1s')},
            {'type': 'pon', 'tiles': [T('2s'), T('2s'), T('2s')], 'from': 'north', 'called_tile': T('2s')}
        ],
        'west': [
            {'type': 'pon', 'tiles': [T('white'), T('white'), T('white')], 'from': 'north', 'called_tile': T('white')},
            {'type': 'pon', 'tiles': [T('green'), T('green'), T('green')], 'from': 'south', 'called_tile': T('green')}
        ],
        'north': [
            {'type': 'pon', 'tiles': [T('east'), T('east'), T('east')], 'from': 'west', 'called_tile': T('east')},
            {'type': 'pon', 'tiles': [T('south'), T('south'), T('south')], 'from': 'east', 'called_tile': T('south')}
        ]
    }
    
    test_wall = [T('red')] * 80
    test_discards = {p: [] for p in ['south', 'east', 'west', 'north']}

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }

# mahjong_test_setup.py 内

def get_all_meld_test_scenario():
    """
    全プレイヤーが役牌をポンしている状況をテストするためのシナリオ
    """
    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    # 各プレイヤーの手牌 (鳴いた牌は除外済み)
    test_hands = {
        'south': [T('2m'), T('3m'), T('2p'), T('3p'), T('4p'), T('7s'), T('8s'), T('9s'), T('south'), T('west'), T('north')],
        'east':  [T('1s'), T('2s'), T('3s'), T('4s'), T('5s'), T('6s'), T('7m'), T('8m'), T('9m'), T('south'), T('west')],
        'west':  [T('1p'), T('2p'), T('3p'), T('4p'), T('5p'), T('6p'), T('7p'), T('8p'), T('9p'), T('north'), T('red')],
        'north': [T('1s'), T('2s'), T('3s'), T('4s'), T('5s'), T('6s'), T('7s'), T('8s'), T('9s'), T('east'), T('south')],
    }
    
    # 各プレイヤーの鳴き面子 (他家は役牌のポン)
    test_open_melds = {
        'south': [{'type': 'pon', 'tiles': [T('1m'), T('1m'), T('1m')], 'from': 'west', 'called_tile': T('1m')}],
        'east': [{'type': 'pon', 'tiles': [T('east'), T('east'), T('east')], 'from': 'south', 'called_tile': T('east')}],
        'west': [{'type': 'pon', 'tiles': [T('green'), T('green'), T('green')], 'from': 'north', 'called_tile': T('green')}],
        'north': [{'type': 'pon', 'tiles': [T('white'), T('white'), T('white')], 'from': 'east', 'called_tile': T('white')}]
    }
    
    # ★★★ ここを修正 ★★★
    # 牌山の枚数を十分に多くする (例: 80枚)
    test_wall = [T('red')] * 80
    test_discards = {p: [] for p in ['south', 'east', 'west', 'north']}

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }

def get_ankan_test_scenario():
    """
    暗槓（アンカン）をテストするための固定的な状況を生成する関数。
    """
    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    # 南家(プレイヤー)が配牌で白を4枚持つように設定
    test_hands = {
        'south': [T('1m'), T('2m'), T('3m'), T('4s'), T('5s'), T('6s'), T('7p'), T('8p'), T('9p'), T('white'), T('white'), T('white'), T('white')],
        'east':  [T('1s'), T('2s'), T('3s'), T('4m'), T('5m'), T('6m'), T('green'), T('green'), T('east'), T('east'), T('south'), T('west'), T('north')],
        'west':  [T('9m'), T('9m'), T('9s'), T('9s'), T('9p'), T('9p'), T('1p'), T('1p'), T('red'), T('red'), T('south'), T('west'), T('north')],
        'north': [T('2p'), T('3p'), T('4p'), T('5p'), T('6p'), T('7p'), T('8p'), T('2s'), T('3s'), T('4s'), T('west'), T('west'), T('north')]
    }

    # 牌山：南家が適当な牌(北)をツモり、その後に暗槓のアクションが選択できるように設定
    test_wall = [T('north')] + [i for i in range(34) if i not in [T('white'), T('north')]] * 4

    # 暗槓テストなので、誰も鳴いていない状態からスタート
    test_open_melds = { 'south': [], 'east': [], 'west': [], 'north': [] }

    # ゲーム開始直後なので捨て牌はなし
    test_discards = { 'south': [], 'east': [], 'west': [], 'north': [] }

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }


def get_kakan_test_scenario():
    """
    加槓（カカン）をテストするための固定的な状況を生成する関数。（修正版）
    """
    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    test_hands = {
        'south': [T('1m'), T('2m'), T('3m'), T('4s'), T('5s'), T('6s'), T('7p'), T('8p'), T('9p'), T('red')],
        'east':  [T('1s'), T('2s'), T('3s'), T('4m'), T('5m'), T('6m'), T('white'), T('white'), T('east'), T('east'), T('south'), T('west'), T('north')],
        'west':  [T('9m'), T('9m'), T('9s'), T('9s'), T('9p'), T('9p'), T('1p'), T('1p'), T('green'), T('green'), T('red'), T('red'), T('south')],
        'north': [T('2p'), T('3p'), T('4p'), T('green'), T('6p'), T('7p'), T('8p'), T('2s'), T('3s'), T('4s'), T('west'), T('west'), T('north')]
    }

    # ★★★ ここの牌山の順番を修正してください ★★★
    # 1枚目: ドラ表示牌
    # 2〜5枚目: 裏向きのカンドラ表示牌
    # 6枚目: 南家(親)がツモる牌 ('5p')
    dora_tile = T('1s')
    kan_dora_tiles = [T('2s'), T('3s'), T('4s'), T('6s')] # 適当な牌
    player_draw = T('5p')
    
    initial_wall_tiles = [dora_tile] + kan_dora_tiles + [player_draw]
    remaining_tiles = [i for i in range(34) if i not in initial_wall_tiles] * 4
    
    test_wall = initial_wall_tiles + remaining_tiles


    # 南家は北家から5pをポンしている状態
    test_open_melds = {
        'south': [{'type': 'pon', 'tiles': [T('5p'), T('5p'), T('5p')], 'from': 'north', 'called_tile': T('5p')}],
        'east': [], 'west': [], 'north': []
    }

    # ポンされたので北家の捨て牌は空
    test_discards = {
        'south': [], 'east': [], 'west': [], 'north': []
    }

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }

# mahjong_test_setup.py に追加

def get_daiminkan_test_scenario():
    """
    大明槓（ダイミンカン）をテストするためのシナリオ。
    南家が白を3枚持っており、東家が4枚目の白を捨てる状況を設定する。
    """
    def T(s):
        return mj_logic.TILE_INDEX_MAP.get(s, 0)

    # 南家(自分)の手牌に白を3枚、東家(下家)の手牌に白を1枚セット
    test_hands = {
        'south': [T('1m'), T('2m'), T('3m'), T('4s'), T('5s'), T('6s'), T('white'), T('white'), T('white'), T('east'), T('south'), T('west'), T('north')],
        'east':  [T('1p'), T('2p'), T('3p'), T('4p'), T('5p'), T('6p'), T('7p'), T('8p'), T('9p'), T('1s'), T('2s'), T('3s'), T('white')],
        'west':  [T('4m'), T('5m'), T('6m'), T('7s'), T('8s'), T('9s'), T('red'), T('green'), T('east'), T('south'), T('west'), T('north'), T('1m')],
        'north': [T('4p'), T('5p'), T('6p'), T('7p'), T('8p'), T('9p'), T('red'), T('green'), T('east'), T('south'), T('west'), T('north'), T('1p')]
    }
    
    # 牌山は数ターン進行できるだけの牌があればOK
    dora_tile = T('9m')
    kan_dora_tiles = [T('9p'), T('9s'), T('8m'), T('8p')]
    draw_tiles = [T('8s'), T('7m'), T('7p'), T('7s'), T('6m'), T('5m'), T('4m')]
    
    initial_wall_tiles = [dora_tile] + kan_dora_tiles + draw_tiles
    remaining_tiles = [i for i in range(34) if i not in initial_wall_tiles] * 4
    test_wall = initial_wall_tiles + remaining_tiles
    
    # ゲーム開始時点なので、鳴きや捨て牌は無し
    test_open_melds = {p: [] for p in ['south', 'east', 'west', 'north']}
    test_discards = {p: [] for p in ['south', 'east', 'west', 'north']}

    return {
        "hands": test_hands,
        "wall": test_wall,
        "open_melds": test_open_melds,
        "discards": test_discards
    }