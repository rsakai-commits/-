#!/usr/bin/env python3
"""Texas Hold'em Poker Game - CLI"""

import random
from collections import Counter

SUITS = ["♠", "♥", "♦", "♣"]
RANKS = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
RANK_VALUES = {r: i for i, r in enumerate(RANKS, 2)}

HAND_RANKS = [
    "ハイカード", "ワンペア", "ツーペア", "スリーカード",
    "ストレート", "フラッシュ", "フルハウス", "フォーカード",
    "ストレートフラッシュ", "ロイヤルフラッシュ"
]


class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit
        self.value = RANK_VALUES[rank]

    def __str__(self):
        return f"{self.rank}{self.suit}"

    def __repr__(self):
        return str(self)


class Deck:
    def __init__(self):
        self.cards = [Card(r, s) for s in SUITS for r in RANKS]
        random.shuffle(self.cards)

    def deal(self, n=1):
        dealt = self.cards[:n]
        self.cards = self.cards[n:]
        return dealt


def evaluate_hand(cards):
    """7枚のカードから最強の5枚を選び手役を返す (rank_score, best5)"""
    from itertools import combinations
    best = None
    for combo in combinations(cards, 5):
        score = hand_score(list(combo))
        if best is None or score > best[0]:
            best = (score, list(combo))
    return best


def hand_score(cards):
    """5枚の手役スコアを返す"""
    values = sorted([c.value for c in cards], reverse=True)
    suits = [c.suit for c in cards]
    counts = Counter(values)
    cnt_sorted = sorted(counts.values(), reverse=True)

    is_flush = len(set(suits)) == 1
    is_straight = (len(set(values)) == 5 and values[0] - values[4] == 4)
    # A-2-3-4-5 ストレート
    if set(values) == {14, 2, 3, 4, 5}:
        is_straight = True
        values = [5, 4, 3, 2, 1]

    if is_straight and is_flush:
        if values[0] == 14:
            return (9, values)
        return (8, values)
    if cnt_sorted[0] == 4:
        four = [v for v, c in counts.items() if c == 4][0]
        kicker = [v for v, c in counts.items() if c == 1]
        return (7, [four, four, four, four] + kicker)
    if cnt_sorted == [3, 2]:
        three = [v for v, c in counts.items() if c == 3][0]
        two = [v for v, c in counts.items() if c == 2][0]
        return (6, [three] * 3 + [two] * 2)
    if is_flush:
        return (5, values)
    if is_straight:
        return (4, values)
    if cnt_sorted[0] == 3:
        three = [v for v, c in counts.items() if c == 3][0]
        kickers = sorted([v for v, c in counts.items() if c == 1], reverse=True)
        return (3, [three] * 3 + kickers)
    if cnt_sorted[:2] == [2, 2]:
        pairs = sorted([v for v, c in counts.items() if c == 2], reverse=True)
        kicker = [v for v, c in counts.items() if c == 1]
        return (2, pairs + kicker)
    if cnt_sorted[0] == 2:
        pair = [v for v, c in counts.items() if c == 2][0]
        kickers = sorted([v for v, c in counts.items() if c == 1], reverse=True)
        return (1, [pair, pair] + kickers)
    return (0, values)


def hand_name(score):
    return HAND_RANKS[score[0]]


def display_cards(cards, hidden=False):
    if hidden:
        return "[??] " * len(cards)
    return " ".join(str(c) for c in cards)


class Player:
    def __init__(self, name, chips, is_human=True):
        self.name = name
        self.chips = chips
        self.is_human = is_human
        self.hand = []
        self.bet = 0
        self.folded = False
        self.all_in = False

    def reset(self):
        self.hand = []
        self.bet = 0
        self.folded = False
        self.all_in = False


class PokerGame:
    def __init__(self):
        self.players = [
            Player("あなた", 1000, is_human=True),
            Player("CPU-A", 1000, is_human=False),
            Player("CPU-B", 1000, is_human=False),
        ]
        self.small_blind = 10
        self.big_blind = 20
        self.dealer_idx = 0
        self.pot = 0
        self.community = []
        self.deck = None

    def active_players(self):
        return [p for p in self.players if not p.folded and p.chips > 0]

    def rotate_dealer(self):
        self.dealer_idx = (self.dealer_idx + 1) % len(self.players)

    def post_blinds(self):
        n = len(self.players)
        sb_idx = (self.dealer_idx + 1) % n
        bb_idx = (self.dealer_idx + 2) % n
        sb = self.players[sb_idx]
        bb = self.players[bb_idx]

        sb_amount = min(self.small_blind, sb.chips)
        bb_amount = min(self.big_blind, bb.chips)

        sb.chips -= sb_amount
        sb.bet = sb_amount
        bb.chips -= bb_amount
        bb.bet = bb_amount
        self.pot = sb_amount + bb_amount

        print(f"\n{sb.name} がスモールブラインド ${sb_amount} を投入")
        print(f"{bb.name} がビッグブラインド ${bb_amount} を投入")
        return bb_idx

    def betting_round(self, start_idx, current_bet=0):
        """ベッティングラウンド。全員がコールかフォールドするまで続ける。"""
        n = len(self.players)
        players_to_act = []

        # アクティブなプレイヤーをstart_idxから順番に並べる
        for i in range(n):
            p = self.players[(start_idx + i) % n]
            if not p.folded and not p.all_in:
                players_to_act.append((start_idx + i) % n)

        acted = set()
        idx_ptr = 0

        while True:
            remaining = [i for i in players_to_act if i not in acted or
                         self.players[i].bet < current_bet]
            remaining = [i for i in players_to_act
                         if not self.players[i].folded and not self.players[i].all_in
                         and (i not in acted or self.players[i].bet < current_bet)]
            if not remaining:
                break

            pidx = remaining[idx_ptr % len(remaining)]
            p = self.players[pidx]

            if p.folded or p.all_in:
                idx_ptr += 1
                continue

            call_amount = current_bet - p.bet

            if p.is_human:
                current_bet, acted_flag = self.human_action(p, call_amount, current_bet)
            else:
                current_bet, acted_flag = self.cpu_action(p, call_amount, current_bet)

            acted.add(pidx)

            # 全員がコール済みかチェック
            actives = [q for q in self.players if not q.folded and not q.all_in]
            if all(q.bet == current_bet for q in actives):
                break

            idx_ptr += 1
            if idx_ptr > n * 4:
                break

        return current_bet

    def human_action(self, player, call_amount, current_bet):
        print(f"\n--- {player.name} のターン ---")
        print(f"手札: {display_cards(player.hand)}")
        print(f"コミュニティ: {display_cards(self.community) if self.community else 'なし'}")
        print(f"ポット: ${self.pot} | あなたのチップ: ${player.chips} | 現在のベット: ${current_bet}")

        options = []
        if call_amount == 0:
            options.append("(1) チェック")
        else:
            options.append(f"(1) コール ${call_amount}")
        options.append("(2) レイズ")
        options.append("(3) フォールド")
        print(" | ".join(options))

        while True:
            choice = input("選択 > ").strip()
            if choice == "1":
                if call_amount == 0:
                    print(f"{player.name}: チェック")
                    return current_bet, True
                else:
                    amount = min(call_amount, player.chips)
                    player.chips -= amount
                    player.bet += amount
                    self.pot += amount
                    if player.chips == 0:
                        player.all_in = True
                        print(f"{player.name}: オールイン！")
                    else:
                        print(f"{player.name}: コール ${amount}")
                    return current_bet, True
            elif choice == "2":
                min_raise = current_bet + self.big_blind
                max_raise = player.chips + player.bet
                print(f"レイズ額を入力 (最低: ${min_raise}, 最大: ${max_raise})")
                try:
                    raise_to = int(input("レイズ額 > ").strip())
                    raise_to = max(min_raise, min(raise_to, max_raise))
                    amount = raise_to - player.bet
                    player.chips -= amount
                    player.bet = raise_to
                    self.pot += amount
                    current_bet = raise_to
                    if player.chips == 0:
                        player.all_in = True
                        print(f"{player.name}: オールイン ${raise_to}！")
                    else:
                        print(f"{player.name}: レイズ ${raise_to}")
                    return current_bet, True
                except ValueError:
                    print("数字を入力してください")
            elif choice == "3":
                player.folded = True
                print(f"{player.name}: フォールド")
                return current_bet, True

    def cpu_action(self, player, call_amount, current_bet):
        """シンプルなCPU戦略"""
        import time
        time.sleep(0.5)

        score, _ = evaluate_hand(player.hand + self.community) if self.community else hand_score(player.hand[:2] if len(player.hand) >= 2 else player.hand)
        if not self.community:
            score_val = hand_score(player.hand)[0]
        else:
            score_val = evaluate_hand(player.hand + self.community)[0][0]

        # 強い手はレイズ、普通はコール、弱いときはフォールド
        rand = random.random()

        if score_val >= 3 or (score_val >= 1 and rand < 0.7):
            if call_amount == 0:
                if rand < 0.4:
                    raise_amount = min(current_bet + self.big_blind * 2, player.chips + player.bet)
                    amount = raise_amount - player.bet
                    if amount > 0 and amount <= player.chips:
                        player.chips -= amount
                        player.bet = raise_amount
                        self.pot += amount
                        current_bet = raise_amount
                        print(f"{player.name}: レイズ ${raise_amount}")
                        return current_bet, True
                print(f"{player.name}: チェック")
                return current_bet, True
            else:
                amount = min(call_amount, player.chips)
                player.chips -= amount
                player.bet += amount
                self.pot += amount
                if player.chips == 0:
                    player.all_in = True
                    print(f"{player.name}: オールイン！")
                else:
                    print(f"{player.name}: コール ${amount}")
                return current_bet, True
        else:
            if call_amount == 0:
                print(f"{player.name}: チェック")
                return current_bet, True
            if call_amount <= self.big_blind or rand < 0.3:
                amount = min(call_amount, player.chips)
                player.chips -= amount
                player.bet += amount
                self.pot += amount
                print(f"{player.name}: コール ${amount}")
                return current_bet, True
            else:
                player.folded = True
                print(f"{player.name}: フォールド")
                return current_bet, True

    def showdown(self):
        actives = [p for p in self.players if not p.folded]
        if len(actives) == 1:
            winner = actives[0]
            winner.chips += self.pot
            print(f"\n{winner.name} が勝利！ ${self.pot} を獲得")
            return

        print("\n=== ショーダウン ===")
        best_score = None
        winner = None
        for p in actives:
            all_cards = p.hand + self.community
            score, best5 = evaluate_hand(all_cards)
            print(f"{p.name}: {display_cards(p.hand)} → {hand_name(score)} ({display_cards(best5)})")
            if best_score is None or score > best_score:
                best_score = score
                winner = p

        winner.chips += self.pot
        print(f"\n{winner.name} の勝利！ ${self.pot} を獲得 ({hand_name(best_score)})")

    def play_hand(self):
        print("\n" + "=" * 50)
        self.deck = Deck()
        self.pot = 0
        self.community = []

        for p in self.players:
            if p.chips > 0:
                p.reset()
            else:
                p.folded = True  # チップなしはスキップ

        # ブラインド
        bb_idx = self.post_blinds()
        current_bet = self.big_blind

        # ディール
        for p in self.players:
            if not p.folded:
                p.hand = self.deck.deal(2)

        print("\n手札配布完了")

        # プリフロップ
        print("\n== プリフロップ ==")
        start_idx = (bb_idx + 1) % len(self.players)
        # フォールドしていないプレイヤーのみのstart_idx調整
        while self.players[start_idx].folded:
            start_idx = (start_idx + 1) % len(self.players)

        # ベット同期のためbetをリセット後ブラインド再設定
        current_bet = self.betting_round(start_idx, current_bet)
        self.sync_bets()

        if len(self.active_players()) <= 1:
            self.showdown()
            return

        # フロップ
        self.community += self.deck.deal(3)
        print(f"\n== フロップ ==\nコミュニティ: {display_cards(self.community)}")
        current_bet = 0
        for p in self.players:
            p.bet = 0
        start_idx = (self.dealer_idx + 1) % len(self.players)
        current_bet = self.betting_round(start_idx, 0)
        self.sync_bets()

        if len(self.active_players()) <= 1:
            self.showdown()
            return

        # ターン
        self.community += self.deck.deal(1)
        print(f"\n== ターン ==\nコミュニティ: {display_cards(self.community)}")
        for p in self.players:
            p.bet = 0
        current_bet = self.betting_round(start_idx, 0)
        self.sync_bets()

        if len(self.active_players()) <= 1:
            self.showdown()
            return

        # リバー
        self.community += self.deck.deal(1)
        print(f"\n== リバー ==\nコミュニティ: {display_cards(self.community)}")
        for p in self.players:
            p.bet = 0
        current_bet = self.betting_round(start_idx, 0)
        self.sync_bets()

        self.showdown()

    def sync_bets(self):
        """ベット額をポットに加算してリセット"""
        pass  # ポットは各アクション時に更新済み

    def show_chips(self):
        print("\n--- チップ状況 ---")
        for p in self.players:
            print(f"  {p.name}: ${p.chips}")

    def run(self):
        print("=" * 50)
        print("   テキサスホールデム ポーカー")
        print("=" * 50)
        print(f"プレイヤー: {', '.join(p.name for p in self.players)}")
        print(f"初期チップ: $1000 | ブラインド: ${self.small_blind}/${self.big_blind}")
        input("\nEnterキーでゲーム開始...")

        hand_num = 0
        while True:
            alive = [p for p in self.players if p.chips > 0]
            if len(alive) <= 1:
                if alive:
                    print(f"\n{alive[0].name} の優勝！")
                break

            hand_num += 1
            print(f"\n【ハンド #{hand_num}】")
            self.show_chips()

            self.play_hand()
            self.rotate_dealer()

            self.show_chips()
            cont = input("\n続けますか？ (y/n) > ").strip().lower()
            if cont != "y":
                print("ゲーム終了")
                break

        print("\nお疲れ様でした！")


if __name__ == "__main__":
    game = PokerGame()
    game.run()
