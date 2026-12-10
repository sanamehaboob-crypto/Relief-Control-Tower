"""Standalone live weather and deterministic flood-hazard service.

Phase 4 provides:
1. Live Open-Meteo weather retrieval via Python stdlib ``urllib.request``.
2. Structured weather data models distinguishing ``live``,
   ``simulated_fallback``, and ``unavailable`` data.
3. Deterministic rule-based hazard detection (never claiming rainfall alone
   confirms flooding; framing rainfall triggers as potential flood or
   waterlogging risk).
4. In-memory TTL caching of successfully parsed live responses only.

Strictly standalone: uses only Python standard-library modules and does not
connect to ``server.py``, ``agents.py``, ``road_network.py``, or frontend files.
"""

from __future__ import annotations

import copy
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
import json
import math
import socket
import time
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request


OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DEFAULT_TIMEOUT_SECONDS = 3.0
DEFAULT_FORECAST_HOURS = 24
DEFAULT_CACHE_TTL_SECONDS = 300.0

CURRENT_WEATHER_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "rain",
    "weather_code",
    "wind_speed_10m",
)

HOURLY_WEATHER_FIELDS = (
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "rain",
    "precipitation_probability",
    "weather_code",
    "wind_speed_10m",
)

DEFAULT_WEATHER_UNITS: dict[str, str] = {
    "temperature_2m": "°C",
    "relative_humidity_2m": "%",
    "precipitation": "mm",
    "rain": "mm",
    "precipitation_probability": "%",
    "wind_speed_10m": "km/h",
    "weather_code": "WMO code",
}

SEVERITY_ORDER: dict[str, int] = {
    "critical": 4,
    "high": 3,
    "moderate": 2,
    "low": 1,
}

# Conservative WMO weather interpretation codes:
# 55 = dense drizzle, 63/65 = moderate/heavy rain, 67 = heavy freezing rain,
# 75 = heavy snow, 81/82 = moderate/violent rain showers, 85/86 = snow showers,
# 95/96/99 = thunderstorm (with or without hail).
DEFAULT_MODERATE_WEATHER_CODES: frozenset[int] = frozenset({55, 63, 81, 85})
DEFAULT_SEVERE_WEATHER_CODES: frozenset[int] = frozenset({65, 67, 75, 82, 86, 95, 96, 99})


@dataclass(frozen=True)
class HazardThresholds:
    """Configurable conservative thresholds for deterministic weather hazards."""

    moderate_rain_mm_per_hr: float = 7.5
    heavy_rain_mm_per_hr: float = 15.0
    critical_rain_mm_per_hr: float = 35.0
    high_precip_probability_pct: float = 75.0
    critical_precip_probability_pct: float = 90.0
    persistent_rain_hours: int = 3
    persistent_rain_min_mm_per_hr: float = 2.5
    moderate_wind_kmh: float = 35.0
    strong_wind_kmh: float = 50.0
    critical_wind_kmh: float = 75.0
    moderate_weather_codes: frozenset[int] = DEFAULT_MODERATE_WEATHER_CODES
    severe_weather_codes: frozenset[int] = DEFAULT_SEVERE_WEATHER_CODES


def _utc_iso_now() -> str:
    """Return current UTC timestamp in ISO-8601 ``YYYY-MM-DDTHH:MM:SSZ`` format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_valid_number(value: Any) -> bool:
    """Return True if value is a finite int/float (and never a bool)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(float(value))


def _to_float_or_none(value: Any) -> float | None:
    """Convert a JSON value to finite float, returning None if absent or invalid."""
    if value is None or isinstance(value, bool):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _to_int_or_none(value: Any) -> int | None:
    """Convert a JSON value to int (for WMO codes), returning None if invalid."""
    num = _to_float_or_none(value)
    if num is None:
        return None
    return int(round(num))


def validate_coordinates(lat: float, lng: float) -> tuple[float, float]:
    """Validate WGS84 latitude and longitude bounds."""
    if not _is_valid_number(lat) or not _is_valid_number(lng):
        raise ValueError("Latitude and longitude must be finite numeric values.")
    lat_f = float(lat)
    lng_f = float(lng)
    if not (-90.0 <= lat_f <= 90.0):
        raise ValueError(f"Latitude {lat_f} out of valid bounds [-90, 90].")
    if not (-180.0 <= lng_f <= 180.0):
        raise ValueError(f"Longitude {lng_f} out of valid bounds [-180, 180].")
    return lat_f, lng_f


def _validate_request_options(forecast_hours: int, timeout_seconds: float) -> None:
    """Validate forecast horizon and HTTP timeout arguments."""
    if isinstance(forecast_hours, bool) or not isinstance(forecast_hours, int) or forecast_hours < 1 or forecast_hours > 168:
        raise ValueError("forecast_hours must be an integer between 1 and 168.")
    if not _is_valid_number(timeout_seconds) or float(timeout_seconds) <= 0.0:
        raise ValueError("timeout_seconds must be a positive finite number.")


class WeatherCache:
    """Deterministic in-memory TTL cache storing only parsed live responses."""

    def __init__(
        self,
        ttl_seconds: float = DEFAULT_CACHE_TTL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not _is_valid_number(ttl_seconds) or float(ttl_seconds) < 0.0:
            raise ValueError("ttl_seconds must be non-negative and finite.")
        self.ttl_seconds = float(ttl_seconds)
        self._clock = clock
        self._entries: dict[tuple[float, float, int], tuple[float, dict[str, Any]]] = {}

    def _make_key(self, lat: float, lng: float, forecast_hours: int) -> tuple[float, float, int]:
        return (round(lat, 4), round(lng, 4), forecast_hours)

    def get(self, lat: float, lng: float, forecast_hours: int) -> dict[str, Any] | None:
        """Return a deep copy of a valid cached live response, or None if missing/expired."""
        if self.ttl_seconds <= 0.0:
            return None
        key = self._make_key(lat, lng, forecast_hours)
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, payload = entry
        if self._clock() >= expires_at:
            self._entries.pop(key, None)
            return None
        cached_copy = copy.deepcopy(payload)
        cached_copy["cache_hit"] = True
        return cached_copy

    def set_live(self, lat: float, lng: float, forecast_hours: int, report: dict[str, Any]) -> None:
        """Cache a report strictly when it is valid live weather data."""
        if self.ttl_seconds <= 0.0:
            return
        if report.get("source") != "live" or not report.get("data_available"):
            return
        key = self._make_key(lat, lng, forecast_hours)
        expires_at = self._clock() + self.ttl_seconds
        stored = copy.deepcopy(report)
        stored["cache_hit"] = False
        self._entries[key] = (expires_at, stored)

    def clear(self) -> None:
        """Remove all cached weather entries."""
        self._entries.clear()

    def size(self) -> int:
        """Return the number of entries currently held in cache."""
        return len(self._entries)


def build_open_meteo_url(lat: float, lng: float, forecast_hours: int = DEFAULT_FORECAST_HOURS) -> str:
    """Build a parameterized Open-Meteo forecast URL without any API key."""
    forecast_days = max(1, min(7, math.ceil(forecast_hours / 24)))
    params = {
        "latitude": f"{lat:.4f}",
        "longitude": f"{lng:.4f}",
        "current": ",".join(CURRENT_WEATHER_FIELDS),
        "hourly": ",".join(HOURLY_WEATHER_FIELDS),
        "forecast_days": str(forecast_days),
        "timezone": "UTC",
    }
    return f"{OPEN_METEO_FORECAST_URL}?{urllib.parse.urlencode(params)}"


def _fetch_open_meteo_json(
    url: str,
    *,
    timeout_seconds: float,
    opener: Callable[..., Any] | None = None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Perform HTTP GET to Open-Meteo and return ``(parsed_json, error_reason)``."""
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": "ReliefControlTower/1.0"},
        method="GET",
    )
    urlopen_fn = opener if opener is not None else urllib.request.urlopen

    try:
        with urlopen_fn(request, timeout=timeout_seconds) as response:
            status_code = getattr(response, "status", None)
            if status_code is not None and int(status_code) >= 400:
                return None, f"HTTP error {status_code} from Open-Meteo."
            raw_bytes = response.read()
    except urllib.error.HTTPError as exc:
        return None, f"HTTP error {exc.code} from Open-Meteo: {exc.reason}"
    except (TimeoutError, socket.timeout):
        return None, f"Weather request timed out after {timeout_seconds:g}s."
    except urllib.error.URLError as exc:
        reason = getattr(exc, "reason", exc)
        if isinstance(reason, (TimeoutError, socket.timeout)):
            return None, f"Weather request timed out after {timeout_seconds:g}s."
        return None, f"Network error contacting Open-Meteo: {reason}"
    except OSError as exc:
        return None, f"Transport error contacting Open-Meteo: {exc}"

    try:
        text = raw_bytes.decode("utf-8") if isinstance(raw_bytes, (bytes, bytearray)) else str(raw_bytes)
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"Invalid JSON received from Open-Meteo: {exc}"

    if not isinstance(payload, dict):
        return None, "Unexpected Open-Meteo response structure: root JSON value is not an object."
    if payload.get("error"):
        return None, f"Open-Meteo returned an error response: {payload.get('reason', 'unknown error')}"
    return payload, None


def _parse_current_block(raw_current: Any, *, source: str, is_simulated: bool) -> dict[str, Any] | None:
    """Parse Open-Meteo ``current`` block into a normalized observation dict."""
    if not isinstance(raw_current, dict) or not raw_current:
        return None

    parsed = {
        "time": str(raw_current.get("time") or ""),
        "temperature_2m": _to_float_or_none(raw_current.get("temperature_2m")),
        "relative_humidity_2m": _to_float_or_none(raw_current.get("relative_humidity_2m")),
        "precipitation": _to_float_or_none(raw_current.get("precipitation")),
        "rain": _to_float_or_none(raw_current.get("rain")),
        "weather_code": _to_int_or_none(raw_current.get("weather_code")),
        "wind_speed_10m": _to_float_or_none(raw_current.get("wind_speed_10m")),
        "source": source,
        "is_simulated": is_simulated,
    }
    has_metric = any(
        parsed[key] is not None
        for key in (
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "rain",
            "weather_code",
            "wind_speed_10m",
        )
    )
    return parsed if has_metric else None


def _parse_hourly_block(
    raw_hourly: Any,
    *,
    forecast_hours: int,
    source: str,
    is_simulated: bool,
) -> tuple[list[dict[str, Any]], str | None]:
    """Parse Open-Meteo ``hourly`` column arrays into normalized hourly entries."""
    if raw_hourly is None:
        return [], None
    if not isinstance(raw_hourly, dict):
        return [], "Unexpected Open-Meteo hourly structure: expected object."

    times = raw_hourly.get("time")
    if times is None:
        return [], None
    if not isinstance(times, list):
        return [], "Unexpected Open-Meteo hourly.time structure: expected list."

    count = min(len(times), forecast_hours)
    entries: list[dict[str, Any]] = []

    def _column(name: str) -> list[Any]:
        col = raw_hourly.get(name)
        return col if isinstance(col, list) else []

    temp_col = _column("temperature_2m")
    hum_col = _column("relative_humidity_2m")
    prec_col = _column("precipitation")
    rain_col = _column("rain")
    prob_col = _column("precipitation_probability")
    code_col = _column("weather_code")
    wind_col = _column("wind_speed_10m")

    for idx in range(count):
        entries.append(
            {
                "time": str(times[idx]),
                "temperature_2m": _to_float_or_none(temp_col[idx]) if idx < len(temp_col) else None,
                "relative_humidity_2m": _to_float_or_none(hum_col[idx]) if idx < len(hum_col) else None,
                "precipitation": _to_float_or_none(prec_col[idx]) if idx < len(prec_col) else None,
                "rain": _to_float_or_none(rain_col[idx]) if idx < len(rain_col) else None,
                "precipitation_probability": _to_float_or_none(prob_col[idx]) if idx < len(prob_col) else None,
                "weather_code": _to_int_or_none(code_col[idx]) if idx < len(code_col) else None,
                "wind_speed_10m": _to_float_or_none(wind_col[idx]) if idx < len(wind_col) else None,
                "source": source,
                "is_simulated": is_simulated,
            }
        )

    return entries, None


def parse_open_meteo_response(
    payload: dict[str, Any],
    *,
    lat: float,
    lng: float,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
) -> dict[str, Any]:
    """Parse raw Open-Meteo JSON into a normalized ``live`` or ``unavailable`` report."""
    retrieved_at = _utc_iso_now()
    current = _parse_current_block(payload.get("current"), source="live", is_simulated=False)
    hourly, hourly_error = _parse_hourly_block(
        payload.get("hourly"),
        forecast_hours=forecast_hours,
        source="live",
        is_simulated=False,
    )

    if hourly_error:
        return build_unavailable_weather(lat, lng, reason=hourly_error, forecast_hours=forecast_hours)

    if current is None and not hourly:
        return build_unavailable_weather(
            lat,
            lng,
            reason="Open-Meteo response lacked usable current or hourly weather observations.",
            forecast_hours=forecast_hours,
        )

    return {
        "source": "live",
        "provider": "Open-Meteo",
        "live_weather_connected": True,
        "is_simulated": False,
        "data_available": True,
        "cache_hit": False,
        "latitude": _to_float_or_none(payload.get("latitude")) or lat,
        "longitude": _to_float_or_none(payload.get("longitude")) or lng,
        "forecast_hours": forecast_hours,
        "retrieved_at": retrieved_at,
        "units": dict(DEFAULT_WEATHER_UNITS),
        "current": current,
        "hourly": hourly,
        "error": None,
        "fallback_reason": None,
    }


def build_unavailable_weather(
    lat: float,
    lng: float,
    *,
    reason: str,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
) -> dict[str, Any]:
    """Build an explicit ``unavailable`` weather response when live data fails."""
    return {
        "source": "unavailable",
        "provider": "Open-Meteo",
        "live_weather_connected": False,
        "is_simulated": False,
        "data_available": False,
        "cache_hit": False,
        "latitude": lat,
        "longitude": lng,
        "forecast_hours": forecast_hours,
        "retrieved_at": _utc_iso_now(),
        "units": dict(DEFAULT_WEATHER_UNITS),
        "current": None,
        "hourly": [],
        "error": reason,
        "fallback_reason": None,
    }


def build_simulated_fallback_weather(
    lat: float,
    lng: float,
    *,
    failure_reason: str,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
) -> dict[str, Any]:
    """Build a deterministic, clearly labelled ``simulated_fallback`` weather report.

    Does not use randomness or pretend that simulated observations came from an
    external live provider.
    """
    now_dt = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    retrieved_at = _utc_iso_now()

    # Deterministic baseline derived purely from coordinates (no randomness).
    coord_offset = round((abs(lat) % 5.0) * 0.4, 1)
    base_temp = round(27.0 + coord_offset, 1)
    current = {
        "time": now_dt.strftime("%Y-%m-%dT%H:%MZ"),
        "temperature_2m": base_temp,
        "relative_humidity_2m": 78.0,
        "precipitation": 4.2,
        "rain": 4.2,
        "weather_code": 61,
        "wind_speed_10m": 18.0,
        "source": "simulated_fallback",
        "is_simulated": True,
    }

    hourly: list[dict[str, Any]] = []
    for hour_idx in range(forecast_hours):
        entry_dt = now_dt + timedelta(hours=hour_idx)
        # Fixed deterministic pattern for offline demo resilience.
        rain_mm = 4.0 if hour_idx < 3 else 1.5
        hourly.append(
            {
                "time": entry_dt.strftime("%Y-%m-%dT%H:%MZ"),
                "temperature_2m": round(base_temp - (0.2 * (hour_idx % 4)), 1),
                "relative_humidity_2m": 80.0 if rain_mm >= 3.0 else 72.0,
                "precipitation": rain_mm,
                "rain": rain_mm,
                "precipitation_probability": 70.0 if rain_mm >= 3.0 else 35.0,
                "weather_code": 61 if rain_mm >= 3.0 else 3,
                "wind_speed_10m": 19.0,
                "source": "simulated_fallback",
                "is_simulated": True,
            }
        )

    return {
        "source": "simulated_fallback",
        "provider": "Deterministic Offline Fallback (SIMULATED DEMO DATA)",
        "live_weather_connected": False,
        "is_simulated": True,
        "data_available": True,
        "cache_hit": False,
        "latitude": lat,
        "longitude": lng,
        "forecast_hours": forecast_hours,
        "retrieved_at": retrieved_at,
        "units": dict(DEFAULT_WEATHER_UNITS),
        "current": current,
        "hourly": hourly,
        "error": failure_reason,
        "fallback_reason": failure_reason,
    }


def fetch_live_weather(
    lat: float,
    lng: float,
    *,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    cache: WeatherCache | None = None,
    opener: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Fetch live weather from Open-Meteo with validation, timeout, and caching."""
    lat_f, lng_f = validate_coordinates(lat, lng)
    _validate_request_options(forecast_hours, timeout_seconds)

    if cache is not None:
        cached = cache.get(lat_f, lng_f, forecast_hours)
        if cached is not None:
            return cached

    url = build_open_meteo_url(lat_f, lng_f, forecast_hours)
    raw_json, fetch_error = _fetch_open_meteo_json(
        url,
        timeout_seconds=float(timeout_seconds),
        opener=opener,
    )
    if fetch_error is not None or raw_json is None:
        return build_unavailable_weather(
            lat_f,
            lng_f,
            reason=fetch_error or "Unable to retrieve weather data.",
            forecast_hours=forecast_hours,
        )

    report = parse_open_meteo_response(
        raw_json,
        lat=lat_f,
        lng=lng_f,
        forecast_hours=forecast_hours,
    )
    if cache is not None and report.get("source") == "live" and report.get("data_available"):
        cache.set_live(lat_f, lng_f, forecast_hours, report)
    return report


def _extract_rain_value(entry: dict[str, Any]) -> float | None:
    """Return observed rainfall/precipitation mm/h without fabricating missing numbers."""
    rain = entry.get("rain")
    prec = entry.get("precipitation")
    candidates = [val for val in (rain, prec) if _is_valid_number(val)]
    return max(float(val) for val in candidates) if candidates else None


def detect_weather_hazards(
    weather_report: dict[str, Any],
    *,
    thresholds: HazardThresholds | None = None,
) -> dict[str, Any]:
    """Deterministically inspect normalized weather data for potential hazards.

    Rainfall findings are explicitly described as potential flood or
    waterlogging risk, never as confirmed on-ground flooding.
    """
    cfg = thresholds or HazardThresholds()
    source = str(weather_report.get("source") or "unavailable")
    is_simulated = bool(weather_report.get("is_simulated", source == "simulated_fallback"))

    if not weather_report.get("data_available"):
        return {
            "data_available": False,
            "source": source,
            "is_simulated": is_simulated,
            "hazard_count": 0,
            "highest_severity": None,
            "hazards": [],
            "thresholds": asdict(cfg),
            "note": "Weather data unavailable; no hazard observations produced.",
        }

    current = weather_report.get("current") if isinstance(weather_report.get("current"), dict) else None
    hourly = weather_report.get("hourly") if isinstance(weather_report.get("hourly"), list) else []
    observations: list[dict[str, Any]] = []
    if current is not None:
        observations.append(current)
    observations.extend(entry for entry in hourly if isinstance(entry, dict))

    if not observations:
        return {
            "data_available": False,
            "source": source,
            "is_simulated": is_simulated,
            "hazard_count": 0,
            "highest_severity": None,
            "hazards": [],
            "thresholds": asdict(cfg),
            "note": "No weather observations available for hazard analysis.",
        }

    hazards: list[dict[str, Any]] = []

    # 1. Heavy rainfall (current or peak hourly precipitation/rain)
    rain_samples = [r for r in (_extract_rain_value(obs) for obs in observations) if r is not None]
    if rain_samples:
        peak_rain = max(rain_samples)
        rain_severity: str | None = None
        if peak_rain >= cfg.critical_rain_mm_per_hr:
            rain_severity = "critical"
        elif peak_rain >= cfg.heavy_rain_mm_per_hr:
            rain_severity = "high"
        elif peak_rain >= cfg.moderate_rain_mm_per_hr:
            rain_severity = "moderate"
        if rain_severity is not None:
            hazards.append(
                {
                    "hazard_type": "heavy_rainfall_waterlogging_risk",
                    "severity": rain_severity,
                    "explanation": (
                        f"Peak rainfall/precipitation rate of {peak_rain:.1f} mm/h indicates "
                        "potential flood or waterlogging risk along low-lying corridors."
                    ),
                    "measured_values": {"peak_rainfall_mm_per_hr": round(peak_rain, 2), "unit": "mm/h"},
                    "source": source,
                    "is_simulated": is_simulated,
                }
            )

    # 2. High precipitation probability in hourly forecast
    prob_samples = [
        float(entry["precipitation_probability"])
        for entry in hourly
        if isinstance(entry, dict) and _is_valid_number(entry.get("precipitation_probability"))
    ]
    if prob_samples:
        peak_prob = max(prob_samples)
        if peak_prob >= cfg.high_precip_probability_pct:
            prob_severity = "high" if peak_prob >= cfg.critical_precip_probability_pct else "moderate"
            hazards.append(
                {
                    "hazard_type": "high_precipitation_probability",
                    "severity": prob_severity,
                    "explanation": (
                        f"Forecast precipitation probability reaches {peak_prob:.0f}%, signaling "
                        "elevated potential waterlogging or flood-watch conditions."
                    ),
                    "measured_values": {"max_precipitation_probability_pct": round(peak_prob, 1), "unit": "%"},
                    "source": source,
                    "is_simulated": is_simulated,
                }
            )

    # 3. Persistent rainfall over consecutive forecast hours
    max_streak = 0
    current_streak = 0
    for entry in hourly:
        if not isinstance(entry, dict):
            continue
        rain_val = _extract_rain_value(entry)
        if rain_val is not None and rain_val >= cfg.persistent_rain_min_mm_per_hr:
            current_streak += 1
            if current_streak > max_streak:
                max_streak = current_streak
        else:
            current_streak = 0

    if max_streak >= cfg.persistent_rain_hours:
        persist_severity = "high" if max_streak >= cfg.persistent_rain_hours + 3 else "moderate"
        hazards.append(
            {
                "hazard_type": "persistent_rainfall_waterlogging_risk",
                "severity": persist_severity,
                "explanation": (
                    f"Sustained rainfall (>={cfg.persistent_rain_min_mm_per_hr:.1f} mm/h) across "
                    f"{max_streak} consecutive forecast hours indicates potential flood or waterlogging risk."
                ),
                "measured_values": {
                    "consecutive_rain_hours": max_streak,
                    "threshold_mm_per_hr": cfg.persistent_rain_min_mm_per_hr,
                },
                "source": source,
                "is_simulated": is_simulated,
            }
        )

    # 4. Strong wind
    wind_samples = [
        float(obs["wind_speed_10m"])
        for obs in observations
        if _is_valid_number(obs.get("wind_speed_10m"))
    ]
    if wind_samples:
        peak_wind = max(wind_samples)
        wind_severity: str | None = None
        if peak_wind >= cfg.critical_wind_kmh:
            wind_severity = "critical"
        elif peak_wind >= cfg.strong_wind_kmh:
            wind_severity = "high"
        elif peak_wind >= cfg.moderate_wind_kmh:
            wind_severity = "moderate"
        if wind_severity is not None:
            hazards.append(
                {
                    "hazard_type": "strong_wind_risk",
                    "severity": wind_severity,
                    "explanation": (
                        f"Peak wind speed reaches {peak_wind:.1f} km/h, posing transport and "
                        "temporary shelter disruption risks."
                    ),
                    "measured_values": {"peak_wind_speed_kmh": round(peak_wind, 2), "unit": "km/h"},
                    "source": source,
                    "is_simulated": is_simulated,
                }
            )

    # 5. Severe WMO weather codes
    code_samples = sorted(
        {
            int(obs["weather_code"])
            for obs in observations
            if isinstance(obs.get("weather_code"), int) and not isinstance(obs.get("weather_code"), bool)
        }
    )
    severe_hits = [code for code in code_samples if code in cfg.severe_weather_codes]
    moderate_hits = [code for code in code_samples if code in cfg.moderate_weather_codes]
    if severe_hits or moderate_hits:
        triggered = severe_hits if severe_hits else moderate_hits
        code_severity = "critical" if any(c in {95, 96, 99} for c in severe_hits) else (
            "high" if severe_hits else "moderate"
        )
        hazards.append(
            {
                "hazard_type": "severe_weather_code_alert",
                "severity": code_severity,
                "explanation": (
                    f"Weather code(s) {triggered} indicate severe storm or intense precipitation "
                    "activity requiring potential flood or waterlogging precaution."
                ),
                "measured_values": {"weather_codes": triggered, "unit": "WMO code"},
                "source": source,
                "is_simulated": is_simulated,
            }
        )

    hazards.sort(key=lambda item: (-SEVERITY_ORDER.get(item["severity"], 0), item["hazard_type"]))
    highest = hazards[0]["severity"] if hazards else None

    return {
        "data_available": True,
        "source": source,
        "is_simulated": is_simulated,
        "hazard_count": len(hazards),
        "highest_severity": highest,
        "hazards": hazards,
        "thresholds": {
            "moderate_rain_mm_per_hr": cfg.moderate_rain_mm_per_hr,
            "heavy_rain_mm_per_hr": cfg.heavy_rain_mm_per_hr,
            "critical_rain_mm_per_hr": cfg.critical_rain_mm_per_hr,
            "high_precip_probability_pct": cfg.high_precip_probability_pct,
            "critical_precip_probability_pct": cfg.critical_precip_probability_pct,
            "persistent_rain_hours": cfg.persistent_rain_hours,
            "persistent_rain_min_mm_per_hr": cfg.persistent_rain_min_mm_per_hr,
            "moderate_wind_kmh": cfg.moderate_wind_kmh,
            "strong_wind_kmh": cfg.strong_wind_kmh,
            "critical_wind_kmh": cfg.critical_wind_kmh,
        },
        "note": (
            "Simulated fallback observations analyzed; not live weather."
            if is_simulated
            else "Live weather observations analyzed."
        ),
    }


def get_weather_with_fallback(
    lat: float,
    lng: float,
    *,
    forecast_hours: int = DEFAULT_FORECAST_HOURS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
    enable_fallback: bool = True,
    thresholds: HazardThresholds | None = None,
    cache: WeatherCache | None = None,
    opener: Callable[..., Any] | None = None,
) -> dict[str, Any]:
    """Retrieve live weather and detect hazards, falling back safely if enabled."""
    lat_f, lng_f = validate_coordinates(lat, lng)
    _validate_request_options(forecast_hours, timeout_seconds)

    weather = fetch_live_weather(
        lat_f,
        lng_f,
        forecast_hours=forecast_hours,
        timeout_seconds=timeout_seconds,
        cache=cache,
        opener=opener,
    )

    if weather.get("source") != "live" or not weather.get("data_available"):
        failure_reason = str(weather.get("error") or "Live weather retrieval unavailable.")
        if enable_fallback:
            weather = build_simulated_fallback_weather(
                lat_f,
                lng_f,
                failure_reason=failure_reason,
                forecast_hours=forecast_hours,
            )

    hazard_report = detect_weather_hazards(weather, thresholds=thresholds)
    result = dict(weather)
    result["hazard_assessment"] = hazard_report
    return result


class WeatherService:
    """Configurable weather retrieval, caching, fallback, and hazard-detection service."""

    def __init__(
        self,
        *,
        forecast_hours: int = DEFAULT_FORECAST_HOURS,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        cache_ttl_seconds: float = DEFAULT_CACHE_TTL_SECONDS,
        enable_fallback: bool = True,
        thresholds: HazardThresholds | None = None,
        clock: Callable[[], float] = time.monotonic,
        opener: Callable[..., Any] | None = None,
    ) -> None:
        _validate_request_options(forecast_hours, timeout_seconds)
        self.forecast_hours = forecast_hours
        self.timeout_seconds = float(timeout_seconds)
        self.enable_fallback = bool(enable_fallback)
        self.thresholds = thresholds or HazardThresholds()
        self.opener = opener
        self.cache = WeatherCache(ttl_seconds=cache_ttl_seconds, clock=clock)

    def fetch_live(self, lat: float, lng: float) -> dict[str, Any]:
        """Fetch live Open-Meteo weather using this service's cache and timeout."""
        return fetch_live_weather(
            lat,
            lng,
            forecast_hours=self.forecast_hours,
            timeout_seconds=self.timeout_seconds,
            cache=self.cache,
            opener=self.opener,
        )

    def detect_hazards(self, weather_report: dict[str, Any]) -> dict[str, Any]:
        """Evaluate hazards against this service's configured thresholds."""
        return detect_weather_hazards(weather_report, thresholds=self.thresholds)

    def get_weather(self, lat: float, lng: float, *, enable_fallback: bool | None = None) -> dict[str, Any]:
        """Get live or safely labelled fallback weather along with hazard findings."""
        use_fallback = self.enable_fallback if enable_fallback is None else bool(enable_fallback)
        return get_weather_with_fallback(
            lat,
            lng,
            forecast_hours=self.forecast_hours,
            timeout_seconds=self.timeout_seconds,
            enable_fallback=use_fallback,
            thresholds=self.thresholds,
            cache=self.cache,
            opener=self.opener,
        )

    def clear_cache(self) -> None:
        """Clear cached live weather responses."""
        self.cache.clear()
