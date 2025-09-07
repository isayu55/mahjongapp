from functools import lru_cache

# --- 牌の定数 ---
WIND_EAST, WIND_SOUTH, WIND_WEST, WIND_NORTH = 27, 28, 29, 30
DRAGON_WHITE, DRAGON_GREEN, DRAGON_RED = 31, 32, 33
TERMINALS_AND_HONORS = {0, 8, 9, 17, 18, 26, 27, 28, 29, 30, 31, 32, 33}
GREEN_TILES = {19, 20, 21, 23, 25, 32}

# --- 役判定ロジック ---

def is_terminal_or_honor(tile_index):
    return tile_index >= 27 or tile_index % 9 == 0 or tile_index % 9 == 8

def check_tanyao(full_hand_tuple):
    for i, count in enumerate(full_hand_tuple):
        if count > 0 and is_terminal_or_honor(i): return False
    return True

def check_pinfu(decomposition, context):
    if context.get('is_open'): return False
    if not decomposition: return False
    pair, sequences, wait_type = decomposition.get('pair'), decomposition.get('sequences', []), decomposition.get('wait_type')
    round_wind_map = {'east': WIND_EAST, 'south': WIND_SOUTH}
    seat_wind_map = {'east': WIND_EAST, 'south': WIND_SOUTH, 'west': WIND_WEST, 'north': WIND_NORTH}
    is_yakuhai_pair = (
        pair >= DRAGON_WHITE or
        pair == round_wind_map.get(context.get('round_wind')) or
        pair == seat_wind_map.get(context.get('seat_wind'))
    )
    if pair is None or len(sequences) != 4 or is_yakuhai_pair or wait_type != 'ryanmen': return False
    return True

def check_yakuhai(decomposition, context):
    if not decomposition: return [], 0
    yaku_list, han = [], 0
    round_wind = WIND_EAST if context.get('round_wind') == 'east' else WIND_SOUTH
    seat_wind = {'east': WIND_EAST, 'south': WIND_SOUTH, 'west': WIND_WEST, 'north': WIND_NORTH}[context.get('seat_wind')]
    melds = decomposition.get('koutsus', []) + decomposition.get('kans', []) + [[decomposition['pair']] * 3]
    for meld in melds:
        tile = meld[0]
        if tile == DRAGON_WHITE: yaku_list.append("役牌：白"); han += 1
        if tile == DRAGON_GREEN: yaku_list.append("役牌：發"); han += 1
        if tile == DRAGON_RED: yaku_list.append("役牌：中"); han += 1
        if tile == round_wind: yaku_list.append("役牌：場風"); han += 1
        if tile == seat_wind: yaku_list.append("役牌：自風"); han += 1
    return list(set(yaku_list)), len(set(yaku_list))

def check_iipeikou_or_ryanpeikou(decomposition, context):
    if context.get('is_open'): return [], 0
    if not decomposition: return [], 0
    sequences = decomposition.get('sequences', [])
    if len(sequences) != 4: return [], 0
    sorted_sequences = sorted([tuple(seq) for seq in sequences])
    pairs_of_seqs = 0; i = 0
    while i < 3:
        if sorted_sequences[i] == sorted_sequences[i+1]: pairs_of_seqs += 1; i += 2
        else: i += 1
    if pairs_of_seqs == 2: return ["二盃口"], 3
    if pairs_of_seqs == 1: return ["一盃口"], 1
    return [], 0

def check_sanshoku(decomposition, context):
    yaku_list, han = [], 0
    sequences = decomposition.get('sequences', [])
    if len(sequences) >= 3:
        nums = {}
        for seq in sequences:
            num, suit = seq[0] % 9, seq[0] // 9
            if suit < 3:
                if num not in nums: nums[num] = set()
                nums[num].add(suit)
        for num in nums:
            if len(nums[num]) == 3: yaku_list.append("三色同順"); han += 2 if not context.get('is_open') else 1; break
    koutsus = decomposition.get('koutsus', []) + decomposition.get('kans', [])
    if len(koutsus) >= 3:
        nums = {}
        for koutsu in koutsus:
            num, suit = koutsu[0] % 9, koutsu[0] // 9
            if suit < 3:
                if num not in nums: nums[num] = set()
                nums[num].add(suit)
        for num in nums:
            if len(nums[num]) == 3: yaku_list.append("三色同刻"); han += 2; break
    return yaku_list, han

def check_ittsu(decomposition, context):
    if not decomposition: return False
    sequences = decomposition.get('sequences', [])
    if len(sequences) < 3: return False
    for suit in range(3):
        suit_starts = {s[0] for s in sequences if s[0] // 9 == suit}
        if suit*9+0 in suit_starts and suit*9+3 in suit_starts and suit*9+6 in suit_starts: return True
    return False

def check_chanta_or_junchan(decomposition, context):
    if not decomposition: return [], 0
    all_melds = decomposition.get('sequences', []) + decomposition.get('koutsus', []) + \
                decomposition.get('kans', []) + [[decomposition['pair']] * 2]
    if not all_melds or len(all_melds) < 5: return [], 0
    has_honor = False
    for meld in all_melds:
        if not any(is_terminal_or_honor(tile) for tile in meld): return [], 0
        if any(tile >= 27 for tile in meld): has_honor = True
    if has_honor: return ["混全帯么九"], 2 if not context.get('is_open') else 1
    else: return ["純全帯么九"], 3 if not context.get('is_open') else 2

def check_honitsu_or_chinitsu(full_hand_tuple, context):
    suits_present = set(); has_honors = False
    for i, count in enumerate(full_hand_tuple):
        if count > 0:
            if i >= 27: has_honors = True
            else: suits_present.add(i // 9)
    if len(suits_present) == 1:
        if has_honors: return ["混一色"], 3 if not context.get('is_open') else 2
        else: return ["清一色"], 6 if not context.get('is_open') else 5
    return [], 0

def check_toitoi_or_honroutou(decomposition, full_hand_tuple):
    if not decomposition: return [], 0
    if len(decomposition.get('koutsus', []) + decomposition.get('kans', [])) == 4:
        is_all_term_honor = all(is_terminal_or_honor(i) for i, c in enumerate(full_hand_tuple) if c > 0)
        if is_all_term_honor: return ["混老頭"], 2
        return ["対々和"], 2
    return [], 0

def check_sanankou(decomposition, context):
    if not decomposition: return False
    closed_koutsus = decomposition.get('closed_koutsus', [])
    closed_kans = [k['tiles'] for k in context.get('open_melds', []) if k['type']=='kan' and not k['is_open']]
    total_ankou = closed_koutsus + closed_kans
    
    if len(total_ankou) < 3: return False
    if context.get('tsumo'): return True
    winning_tile = context.get('winning_tile')
    ankou_count = sum(1 for ankou in total_ankou if winning_tile != ankou[0])
    return ankou_count >= 3

def check_kantsu_yaku(context):
    num_kans = len([m for m in context.get('open_melds', []) if m['type']=='kan'])
    if num_kans == 4: return ["四槓子"], 13
    if num_kans == 3: return ["三槓子"], 2
    return [], 0

def check_shousangen(decomposition):
    if not decomposition: return False
    dragons = {DRAGON_WHITE, DRAGON_GREEN, DRAGON_RED}
    pair_tile = decomposition['pair']
    koutsu_tiles = {k[0] for k in decomposition.get('koutsus', []) + decomposition.get('kans', [])}
    if pair_tile in dragons and len(dragons - {pair_tile} - koutsu_tiles) == 0: return True
    return False

def check_chiitoitsu(hand_tuple, context):
    if context.get('is_open'): return False
    return sum(1 for count in hand_tuple if count == 2) == 7 and sum(hand_tuple) == 14

def check_kokushi(hand_tuple, winning_tile):
    if sum(hand_tuple) != 14: return [], 0
    unique_terminals = sum(1 for i in TERMINALS_AND_HONORS if hand_tuple[i] > 0)
    has_pair = any(hand_tuple[i] == 2 for i in TERMINALS_AND_HONORS)
    if has_pair and unique_terminals == 13:
        if hand_tuple[winning_tile] == 2: return ["国士無双十三面待ち"], 26
        return ["国士無双"], 13
    return [], 0
def check_suuankou(decomposition, context):
    if not decomposition: return False
    closed_koutsus = decomposition.get('closed_koutsus', [])
    closed_kans = [k for k in context.get('open_melds', []) if k['type']=='kan' and not k['is_open']]
    if len(closed_koutsus) + len(closed_kans) == 4:
        if decomposition['pair'] == context.get('winning_tile'): return ["四暗刻単騎待ち"], 26
        return ["四暗刻"], 13
    return [], 0
def check_daisangen_or_shousuushii_or_daisuushii(decomposition):
    if not decomposition: return [], 0
    koutsus = {k[0] for k in decomposition.get('koutsus', []) + decomposition.get('kans', [])}
    pair = decomposition['pair']
    yaku_list, han = [], 0
    dragons = {DRAGON_WHITE, DRAGON_GREEN, DRAGON_RED}
    if len(dragons.intersection(koutsus)) == 3: yaku_list.append("大三元"); han += 13
    winds = {WIND_EAST, WIND_SOUTH, WIND_WEST, WIND_NORTH}
    if len(winds.intersection(koutsus)) == 4: yaku_list.append("大四喜"); han += 26
    elif len(winds.intersection(koutsus)) == 3 and pair in winds: yaku_list.append("小四喜"); han += 13
    return yaku_list, han
def check_chuuren(full_hand_tuple, winning_tile):
    counts = [0] * 9; suit = -1
    for i, count in enumerate(full_hand_tuple):
        if count > 0:
            if i >= 27: return [], 0
            current_suit = i // 9
            if suit == -1: suit = current_suit
            elif suit != current_suit: return [], 0
            counts[i % 9] = count
    chuuren_shape = [3, 1, 1, 1, 1, 1, 1, 1, 3]
    extra_tile = -1
    is_valid_shape = True
    for i in range(9):
        if counts[i] < chuuren_shape[i]: is_valid_shape = False; break
        if counts[i] > chuuren_shape[i]:
            if extra_tile != -1 or counts[i] - chuuren_shape[i] > 1: is_valid_shape = False; break
            extra_tile = i
    if is_valid_shape and extra_tile != -1:
        winning_tile_num = winning_tile % 9
        if winning_tile_num == extra_tile: return ["純正九蓮宝燈"], 26
        return ["九蓮宝燈"], 13
    return [], 0
def check_tsuuiisou(full_hand_tuple):
    return all(i >= 27 for i, c in enumerate(full_hand_tuple) if c > 0)
def check_ryuuiisou(full_hand_tuple):
    return all(i in GREEN_TILES for i, c in enumerate(full_hand_tuple) if c > 0)
def check_chinroutou(full_hand_tuple):
    return all(i < 27 and (i % 9 == 0 or i % 9 == 8) for i, c in enumerate(full_hand_tuple) if c > 0)

@lru_cache(maxsize=None)
def find_all_decompositions_recursive(hand_tuple):
    if sum(hand_tuple) == 0: return [([], [])]
    hand = list(hand_tuple); i = next(idx for idx, c in enumerate(hand) if c > 0)
    results = []
    if i < 27 and i % 9 <= 6 and hand[i+1] > 0 and hand[i+2] > 0:
        hand[i] -= 1; hand[i+1] -= 1; hand[i+2] -= 1
        sub_results = find_all_decompositions_recursive(tuple(hand))
        for s, k in sub_results: results.append(([[i, i+1, i+2]] + s, k))
        hand[i] += 1; hand[i+1] += 1; hand[i+2] += 1
    if hand[i] >= 3:
        hand[i] -= 3
        sub_results = find_all_decompositions_recursive(tuple(hand))
        for s, k in sub_results: results.append((s, [[i, i, i]] + k))
        hand[i] += 3
    return results

def calculate_fu(decomposition, winning_tile, context):
    is_open = context.get('is_open')
    if decomposition.get('is_chiitoitsu'): return 25
    if check_pinfu(decomposition, context): return 20 if context.get('tsumo') else 30
    fu = 20
    if context.get('tsumo'): fu += 2
    elif not is_open: fu += 10
    pair_tile = decomposition['pair']
    round_wind = WIND_EAST if context.get('round_wind') == 'east' else WIND_SOUTH
    seat_wind = {'east': WIND_EAST, 'south': WIND_SOUTH, 'west': WIND_WEST, 'north': WIND_NORTH}[context.get('seat_wind')]
    if pair_tile >= DRAGON_WHITE or pair_tile == round_wind or pair_tile == seat_wind: fu += 2
    
    closed_koutsus = decomposition.get('closed_koutsus', [])
    for koutsu in closed_koutsus: fu += 8 if is_terminal_or_honor(koutsu[0]) else 4

    for meld in context.get('open_melds', []):
        if meld['type'] == 'pon':
            fu += 4 if is_terminal_or_honor(meld['tiles'][0]) else 2
        elif meld['type'] == 'kan':
            if meld['is_open']: # 明槓
                fu += 16 if is_terminal_or_honor(meld['tiles'][0]) else 8
            else: # 暗槓
                fu += 32 if is_terminal_or_honor(meld['tiles'][0]) else 16
    
    wait_type = decomposition.get('wait_type')
    if wait_type in ['kanchan', 'penchan', 'tanki']: fu += 2
    if is_open and context.get('tsumo') and fu == 20: return 20
    return ((fu + 9) // 10) * 10

SCORE_TABLE = {
    (1,30):(1000,1500,(300,500),500),(1,40):(1300,2000,(400,700),700),(1,50):(1600,2400,(400,800),800),(1,60):(2000,2900,(500,1000),1000),(1,70):(2300,3400,(600,1200),1200),(1,80):(2600,3900,(700,1300),1300),(1,90):(2900,4400,(800,1500),1500),(1,100):(3200,4800,(800,1600),1600),(1,110):(3600,5300,(900,1800),1800),
    (2,20):(0,0,(400,700),700),(2,25):(1600,2400,(400,800),800),(2,30):(2000,2900,(500,1000),1000),(2,40):(2600,3900,(700,1300),1300),(2,50):(3200,4800,(800,1600),1600),(2,60):(3900,5800,(1000,2000),2000),(2,70):(4500,6800,(1200,2300),2300),(2,80):(5200,7700,(1300,2600),2600),(2,90):(5800,8700,(1500,2900),2900),(2,100):(6400,9600,(1600,3200),3200),(2,110):(7100,10600,(1800,3600),3600),
    (3,20):(0,0,(700,1300),1300),(3,25):(3200,4800,(800,1600),1600),(3,30):(3900,5800,(1000,2000),2000),(3,40):(5200,7700,(1300,2600),2600),(3,50):(6400,9600,(1600,3200),3200),(3,60):(7700,11600,(2000,3900),3900),
    (4,20):(0,0,(1300,2600),2600),(4,25):(6400,9600,(1600,3200),3200),(4,30):(7700,11600,(2000,3900),3900),
    (5,0):(8000,12000,(2000,4000),4000),(6,0):(12000,18000,(3000,6000),6000),(7,0):(12000,18000,(3000,6000),6000),
    (8,0):(16000,24000,(4000,8000),8000),(9,0):(16000,24000,(4000,8000),8000),(10,0):(16000,24000,(4000,8000),8000),
    (11,0):(24000,36000,(6000,12000),12000),(12,0):(24000,36000,(6000,12000),12000),
    (13,0):(32000,48000,(8000,16000),16000),(26,0):(64000,96000,(16000,32000),32000)
}

def _get_decomposition_options(hand_tuple, winning_tile, context):
    hand = list(hand_tuple); possible_decompositions = []
    open_melds = context.get('open_melds', [])
    for i in range(34):
        if hand[i] >= 2:
            hand[i] -= 2; decomps = find_all_decompositions_recursive(tuple(hand)); hand[i] += 2
            for sequences, koutsus in decomps:
                if len(sequences) + len(koutsus) + len(open_melds) != 4: continue
                all_sequences = sequences + [m['tiles'] for m in open_melds if m['type'] == 'chi']
                all_koutsus = koutsus + [m['tiles'] for m in open_melds if m['type'] in ['pon', 'kan']]
                current_decomp = {'pair': i, 'sequences': all_sequences, 'koutsus': all_koutsus, 'closed_koutsus': koutsus, 'kans': [m['tiles'] for m in open_melds if m['type']=='kan']}
                wait_type = 'unknown'; winning_meld_found = False
                for seq in sequences:
                    if winning_tile in seq:
                        if winning_tile == seq[1]: wait_type = 'kanchan'; winning_meld_found = True; break
                        proto_seq = [seq[1], seq[2]] if winning_tile == seq[0] else [seq[0], seq[1]]
                        wait_type = 'penchan' if proto_seq[0] % 9 == 0 or proto_seq[0] % 9 == 7 else 'ryanmen'
                        winning_meld_found = True; break
                if not winning_meld_found:
                    if winning_tile == i: wait_type = 'tanki'
                    for k in koutsus:
                        if winning_tile == k[0]: wait_type = 'shanpon'; break
                current_decomp['wait_type'] = wait_type
                possible_decompositions.append(current_decomp)
    return possible_decompositions

def calculate_score(hand_tuple, winning_tile, context):
    is_open = context.get('is_open'); is_oya = context.get('seat_wind') == 'east'
    full_hand_tuple = list(hand_tuple)
    for meld in context.get('open_melds', []):
        for tile in meld['tiles']: full_hand_tuple[tile] +=1
    full_hand_tuple = tuple(full_hand_tuple)
    
    decompositions = _get_decomposition_options(hand_tuple, winning_tile, context)
    context['winning_tile'] = winning_tile

    yakuman_yaku, yakuman_han = [], 0
    kokushi_yaku, kokushi_han = check_kokushi(full_hand_tuple, winning_tile); yakuman_yaku.extend(kokushi_yaku); yakuman_han += kokushi_han
    chuuren_yaku, chuuren_han = check_chuuren(full_hand_tuple, winning_tile); yakuman_yaku.extend(chuuren_yaku); yakuman_han += chuuren_han
    if decompositions:
        for decomp in decompositions:
            suuankou_yaku, suuankou_han = check_suuankou(decomp, context)
            if suuankou_yaku: yakuman_yaku.extend(suuankou_yaku); yakuman_han += suuankou_han; break
        d_s_d_yaku, d_s_d_han = check_daisangen_or_shousuushii_or_daisuushii(decompositions[0]); yakuman_yaku.extend(d_s_d_yaku); yakuman_han += d_s_d_han
    if check_tsuuiisou(full_hand_tuple): yakuman_yaku.append("字一色"); yakuman_han += 13
    if check_ryuuiisou(full_hand_tuple): yakuman_yaku.append("緑一色"); yakuman_han += 13
    if check_chinroutou(full_hand_tuple): yakuman_yaku.append("清老頭"); yakuman_han += 13
    kantsu_yaku, kantsu_han = check_kantsu_yaku(context); yakuman_yaku.extend(kantsu_yaku); yakuman_han += kantsu_han
    
    yakuman_yaku = sorted(list(set(yakuman_yaku)))
    # 変更点: 役満の複合計算ロジックを修正
    if yakuman_yaku:
        yakuman_count = yakuman_han // 13
        
        # 役満の倍数に応じた名前を生成
        yakuman_multiples = {1: "", 2: "ダブル", 3: "三倍", 4: "四倍", 5: "五倍", 6: "六倍"}
        multiple_str = yakuman_multiples.get(yakuman_count, f"{yakuman_count}倍")
        limit_name = f"{multiple_str}役満".strip()

        # 点数を計算
        if is_oya:
            if context.get('tsumo'):
                score = 16000 * yakuman_count
                final_score = f"{score}点オール"
            else: # Ron
                score = 48000 * yakuman_count
                final_score = f"{score}点"
        else: # 子
            if context.get('tsumo'):
                score_ko = 8000 * yakuman_count
                score_oya = 16000 * yakuman_count
                final_score = f"{score_ko}, {score_oya}点"
            else: # Ron
                score = 32000 * yakuman_count
                final_score = f"{score}点"
        
        return {"yaku": yakuman_yaku, "han": yakuman_han, "fu": 0, "score_str": final_score, "limit_name": limit_name}

    best_score = (-1, -1); best_result = {}
    if check_chiitoitsu(full_hand_tuple, context):
        yaku_list = ["七対子"]; han = 2; fu = 25
        if check_tanyao(full_hand_tuple): yaku_list.append("タンヤオ"); han += 1
        toitoi_honroutou_yaku, toitoi_honroutou_han = check_toitoi_or_honroutou({'koutsus':[], 'kans':[]}, full_hand_tuple)
        if "混老頭" in toitoi_honroutou_yaku: yaku_list.append("混老頭"); han += 2
        best_score = (han, fu); best_result = {"yaku": yaku_list, "han": han, "fu": fu}

    if not decompositions and not best_result: return {"error": "アガリ形ではありません"}

    for decomp in decompositions:
        yaku_list, han = [], 0
        if not is_open:
            if context.get('riichi'): yaku_list.append("リーチ"); han += 1
            if context.get('tsumo'): yaku_list.append("門前清自摸和"); han += 1
        is_tanyao = check_tanyao(full_hand_tuple)
        if is_tanyao: yaku_list.append("タンヤオ"); han += 1
        toitoi_honroutou_yaku, toitoi_honroutou_han = check_toitoi_or_honroutou(decomp, full_hand_tuple); yaku_list.extend(toitoi_honroutou_yaku); han += toitoi_honroutou_han
        if check_sanankou(decomp, context): yaku_list.append("三暗刻"); han += 2
        sanshoku_yaku, sanshoku_han = check_sanshoku(decomp, context); yaku_list.extend(sanshoku_yaku); han += sanshoku_han
        if check_ittsu(decomp, context): yaku_list.append("一気通貫"); han += 2 if not is_open else 1
        chanta_junchan_yaku, chanta_junchan_han = check_chanta_or_junchan(decomp, context); yaku_list.extend(chanta_junchan_yaku); han += chanta_junchan_han
        honitsu_chinitsu_yaku, honitsu_chinitsu_han = check_honitsu_or_chinitsu(full_hand_tuple, context); yaku_list.extend(honitsu_chinitsu_yaku); han += honitsu_chinitsu_han
        if check_pinfu(decomp, context): yaku_list.append("平和"); han += 1
        iipeikou_ryanpeikou_yaku, iipeikou_ryanpeikou_han = check_iipeikou_or_ryanpeikou(decomp, context); yaku_list.extend(iipeikou_ryanpeikou_yaku); han += iipeikou_ryanpeikou_han
        kantsu_yaku, kantsu_han = check_kantsu_yaku(context); yaku_list.extend(kantsu_yaku); han += kantsu_han
        if check_shousangen(decomp): yaku_list.append("小三元"); han += 2
        yakuhai_yaku, yakuhai_han = check_yakuhai(decomp, context); yaku_list.extend(yakuhai_yaku); han += yakuhai_han
        fu = calculate_fu(decomp, winning_tile, context)
        if han > best_score[0] or (han == best_score[0] and fu > best_score[1]):
            best_score = (han, fu); best_result = {"yaku": yaku_list, "han": han, "fu": fu}

    if not best_result: return {"error": "役がありません"}
    final_han, final_fu, final_yaku = best_result['han'], best_result['fu'], best_result['yaku']
    dora_count = context.get('dora', 0)
    if dora_count > 0: final_yaku.append(f"ドラ {dora_count}"); final_han += dora_count
    final_yaku = sorted(list(set(final_yaku)))
    if final_han == 0: return {"error": "役がありません"}

    score_han, score_fu, limit_name = final_han, final_fu, ""
    if final_han >= 13: score_han, score_fu, limit_name = 13, 0, "数え役満"
    elif final_han >= 11: score_han, score_fu, limit_name = 11, 0, "三倍満"
    elif final_han >= 8: score_han, score_fu, limit_name = 8, 0, "倍満"
    elif final_han >= 6: score_han, score_fu, limit_name = 6, 0, "跳満"
    elif final_han == 5 or (final_han==4 and final_fu>=40) or (final_han==3 and final_fu>=70): score_han, score_fu, limit_name = 5, 0, "満貫"
    
    score_key = (score_han, score_fu)
    if score_key not in SCORE_TABLE: return {"error": f"{final_han}飜{final_fu}符の点数が未定義です"}
    scores = SCORE_TABLE[score_key]
    final_score = ""
    if is_oya:
        final_score = f"{scores[3]}オール" if context.get('tsumo') else f"{scores[1]}点"
    else:
        final_score = f"{scores[2][0]}, {scores[2][1]}点" if context.get('tsumo') else f"{scores[0]}点"

    return {"yaku": final_yaku, "han": final_han, "fu": final_fu, "score_str": final_score, "limit_name": limit_name}