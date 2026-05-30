import logging
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class AlertLevel(str, Enum):
    ATTENTION = "attention"
    WARNING = "warning"
    ALARM = "alarm"


@dataclass
class Alert:
    level: AlertLevel
    title_zh: str
    body_zh: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    source: str = ""


class AlertManager:
    def __init__(self):
        self._recent_alerts: dict[str, Alert] = {}
        self._icon_map = {
            AlertLevel.ATTENTION: "🟡",
            AlertLevel.WARNING: "🟠",
            AlertLevel.ALARM: "🔴",
        }

    def evaluate_enso(self, monthly_nino34: list[float], enso_state: str, confidence: float) -> Optional[Alert]:
        if enso_state == "neutral":
            return None

        recent = monthly_nino34[-3:] if len(monthly_nino34) >= 3 else monthly_nino34
        abs_mean = abs(sum(recent) / len(recent))
        state_name = "厄尔尼诺" if enso_state == "el_nino" else "拉尼娜"

        if abs_mean >= 1.0:
            level = AlertLevel.ALARM
        elif abs_mean >= 0.8:
            level = AlertLevel.WARNING
        elif abs_mean >= 0.5:
            level = AlertLevel.ATTENTION
        else:
            return None

        return Alert(
            level=level,
            title_zh=f"{'Niño ' if enso_state == 'el_nino' else 'Niña '}{state_name}{'警报' if level == AlertLevel.ALARM else '预警' if level == AlertLevel.WARNING else '关注'}",
            body_zh=f"Niño 3.4 指数均值达到 {abs_mean:.1f}°C，已持续 {len(recent)} 个月。置信度 {confidence:.0%}。{state_name}事件可能对太平洋及全球气候产生影响。",
            source="enso_monitor",
        )

    def evaluate_storm(self, storm_name: str, category: str, max_wind_kts: float,
                       landfall_risk: str, landfall_probability: float) -> Optional[Alert]:
        if category in ("TD", "TS") and landfall_risk in ("minimal", "low"):
            return None

        if category in ("C4", "C5") or (landfall_risk == "high" and landfall_probability > 0.5):
            level = AlertLevel.ALARM
        elif category in ("C2", "C3") or landfall_risk == "moderate":
            level = AlertLevel.WARNING
        else:
            level = AlertLevel.ATTENTION

        wind_kmh = max_wind_kts * 1.852
        return Alert(
            level=level,
            title_zh=f"热带气旋{storm_name}（{category}）{'警报' if level == AlertLevel.ALARM else '预警'}",
            body_zh=f"最大风速 {max_wind_kts} 节（{wind_kmh:.0f} km/h），等级 {category}。登陆风险：{landfall_risk}（{landfall_probability:.0%}）。请密切关注路径变化，提前做好防护准备。",
            source="storm_monitor",
        )

    def format_for_display(self, alert: Alert) -> dict:
        return {
            "icon": self._icon_map.get(alert.level, "⚪"),
            "title": alert.title_zh,
            "body": alert.body_zh,
            "level": alert.level.value,
        }

    def should_notify(self, alert: Alert) -> bool:
        key = f"{alert.source}:{alert.level.value}:{alert.title_zh}"
        existing = self._recent_alerts.get(key)
        if existing is not None:
            age = datetime.now() - datetime.fromisoformat(existing.created_at)
            if age.total_seconds() < 6 * 3600:
                return False
        self._recent_alerts[key] = alert
        return True