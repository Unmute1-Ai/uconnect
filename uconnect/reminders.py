"""Remembers and reminds without asking.
Captures commitments from calls/texts, reminds at the right time
unprompted. One ping, no stacking. User can mute topics."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta

@dataclass
class Commitment:
    text: str
    due: datetime
    topic: str = "general"
    source: str = "call"          # call | text | group
    reminded: bool = False
    done: bool = False

@dataclass
class ReminderEngine:
    lead: timedelta = timedelta(minutes=30)   # remind this long before due
    muted_topics: set[str] = field(default_factory=set)
    _items: list[Commitment] = field(default_factory=list)
    _last_ping_at: datetime | None = None
    min_gap: timedelta = timedelta(minutes=15)  # no stacking

    def capture(self, text: str, due: datetime, topic: str = "general",
                source: str = "call") -> Commitment:
        c = Commitment(text=text.strip(), due=due, topic=topic, source=source)
        if not c.text: raise ValueError("empty commitment")
        self._items.append(c)
        return c

    def mute(self, topic: str) -> None: self.muted_topics.add(topic)
    def unmute(self, topic: str) -> None: self.muted_topics.discard(topic)

    def due_now(self, now: datetime) -> list[Commitment]:
        """Commitments whose reminder moment has arrived, unmuted, not yet pinged."""
        return [c for c in self._items
                if not c.done and not c.reminded
                and c.topic not in self.muted_topics
                and now >= c.due - self.lead]

    def ping(self, now: datetime) -> list[Commitment]:
        """One ping carrying everything due; respects the no-stacking gap.
        Returns [] when suppressed by the gap (items stay pending)."""
        due = self.due_now(now)
        if not due: return []
        if self._last_ping_at and now - self._last_ping_at < self.min_gap:
            return []
        for c in due: c.reminded = True
        self._last_ping_at = now
        return due

    def complete(self, text: str) -> bool:
        for c in self._items:
            if c.text == text and not c.done:
                c.done = True; return True
        return False
