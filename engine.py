import math
import random
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone

@dataclass
class PaperTrade:
    id: int
    opened_at: float
    expires_at: float
    entry: float
    direction: str
    stake: float
    probability: float
    exit_price: float | None = None
    result: str = "PENDING"
    pnl: float = 0.0

class PaperEngine:
    def __init__(self):
        self.reset()

    def reset(self):
        self.balance = 10000.0
        self.start_balance = 10000.0
        self.stake = 10.0
        self.expiry_seconds = 60
        self.stop_loss_daily = 100.0
        self.max_consecutive_losses = 3
        self.trades = []
        self.closed = []
        self.next_id = 1
        self.peak = self.balance
        self.running = False
        self.last_price = 100.0
        self.price_history = [self.last_price]
        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        self.message = "Aguardando início."

    def tick_price(self):
        # Feed SIMULADO: movimento aleatório com pequeno componente de tendência.
        drift = 0.015 * math.sin(time.time() / 12)
        shock = random.gauss(0, 0.055)
        self.last_price = max(0.01, self.last_price * math.exp((drift + shock) / 100))
        self.price_history.append(self.last_price)
        self.price_history = self.price_history[-300:]
        return self.last_price

    def features(self):
        p = self.price_history
        if len(p) < 30:
            return {"rsi": 50.0, "trend": 0.0, "vol": 0.0}
        changes = [p[i]/p[i-1]-1 for i in range(1, len(p))]
        gains = [max(x,0) for x in changes[-14:]]
        losses = [max(-x,0) for x in changes[-14:]]
        avg_gain = sum(gains)/14
        avg_loss = sum(losses)/14
        rsi = 100 if avg_loss == 0 else 100 - 100/(1 + avg_gain/avg_loss)
        ema9 = sum(p[-9:])/9
        ema21 = sum(p[-21:])/21
        trend = ema9/ema21 - 1
        vol = (sum((x-sum(changes[-20:])/20)**2 for x in changes[-20:])/20)**0.5
        return {"rsi": rsi, "trend": trend, "vol": vol}

    def model_signal(self):
        f = self.features()
        # Modelo demonstrativo: NÃO é ML treinado.
        score = 0.5 + max(-0.18, min(0.18, f["trend"]*40))
        score += max(-0.08, min(0.08, (50-f["rsi"])*0.002))
        score = max(0.05, min(0.95, score))
        if score >= 0.65:
            return "CALL", score, f
        if score <= 0.35:
            return "PUT", 1-score, f
        return "AGUARDAR", max(score, 1-score), f

    def can_trade(self):
        if self.daily_pnl <= -abs(self.stop_loss_daily):
            self.message = "STOP DIÁRIO ATINGIDO."
            return False
        if self.consecutive_losses >= self.max_consecutive_losses:
            self.message = "LIMITE DE PERDAS CONSECUTIVAS ATINGIDO."
            return False
        if any(t.result == "PENDING" for t in self.trades):
            return False
        return True

    def open_trade(self):
        if not self.can_trade():
            return False
        direction, prob, f = self.model_signal()
        if direction == "AGUARDAR":
            self.message = "Sem sinal de qualidade."
            return False
        now = time.time()
        t = PaperTrade(
            id=self.next_id,
            opened_at=now,
            expires_at=now+self.expiry_seconds,
            entry=self.last_price,
            direction=direction,
            stake=self.stake,
            probability=prob
        )
        self.next_id += 1
        self.trades.append(t)
        self.message = f"Sinal {direction} aberto — probabilidade estimada {prob*100:.1f}%."
        return True

    def settle(self):
        for t in self.trades:
            if t.result != "PENDING":
                continue
            if time.time() < t.expires_at:
                continue
            exit_price = self.last_price
            t.exit_price = exit_price
            if t.direction == "CALL":
                win = exit_price > t.entry
            else:
                win = exit_price < t.entry
            t.result = "WIN" if win else "LOSS"
            # Paper payout simples: WIN +80%, LOSS -100%.
            t.pnl = t.stake * 0.80 if win else -t.stake
            self.balance += t.pnl
            self.daily_pnl += t.pnl
            if win:
                self.consecutive_losses = 0
            else:
                self.consecutive_losses += 1
            self.peak = max(self.peak, self.balance)
            self.closed.append(asdict(t))
        self.trades = [t for t in self.trades if t.result == "PENDING"]

    def stats(self):
        wins = sum(x["result"] == "WIN" for x in self.closed)
        losses = sum(x["result"] == "LOSS" for x in self.closed)
        total = wins + losses
        wr = wins/total if total else 0
        drawdown = self.peak - self.balance
        return {
            "trades": total, "wins": wins, "losses": losses,
            "win_rate": wr, "pnl": self.balance-self.start_balance,
            "balance": self.balance, "drawdown": drawdown,
            "consecutive_losses": self.consecutive_losses
        }
