"""Weather data provider using NOAA Weather.gov API."""

import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple

import requests

logger = logging.getLogger(__name__)


class WeatherProvider:
    """
    Weather data provider using NOAA Weather.gov API.

    Features:
    - Free, no API key required
    - Reliable US government data
    - Hourly forecasts and current conditions
    - Stadium-specific coordinates for all 32 NFL teams

    API Documentation:
    https://www.weather.gov/documentation/services-web-api
    """

    # Stadium coordinates for all 32 NFL teams (latitude, longitude)
    # Format: "TEAM_ABBR": (lat, lon, is_dome)
    STADIUM_DATA = {
        # AFC East
        "BUF": (42.7738, -78.7870, False),  # Highmark Stadium
        "MIA": (25.9580, -80.2389, False),  # Hard Rock Stadium
        "NE": (42.0909, -71.2643, False),  # Gillette Stadium
        "NYJ": (40.8135, -74.0745, False),  # MetLife Stadium
        # AFC North
        "BAL": (39.2780, -76.6227, False),  # M&T Bank Stadium
        "CIN": (39.0954, -84.5160, False),  # Paycor Stadium
        "CLE": (41.5061, -81.6995, False),  # Cleveland Browns Stadium
        "PIT": (40.4468, -80.0158, False),  # Acrisure Stadium
        # AFC South
        "HOU": (29.6847, -95.4107, True),  # NRG Stadium (retractable)
        "IND": (39.7601, -86.1639, True),  # Lucas Oil Stadium (retractable)
        "JAX": (30.3240, -81.6373, False),  # TIAA Bank Field
        "TEN": (36.1665, -86.7713, False),  # Nissan Stadium
        # AFC West
        "DEN": (39.7439, -105.0201, False),  # Empower Field at Mile High
        "KC": (39.0489, -94.4839, False),  # GEHA Field at Arrowhead Stadium
        "LV": (36.0909, -115.1833, True),  # Allegiant Stadium (dome)
        "LAC": (33.8634, -118.3339, False),  # SoFi Stadium (covered but open-air)
        # NFC East
        "DAL": (32.7473, -97.0945, True),  # AT&T Stadium (retractable)
        "NYG": (40.8135, -74.0745, False),  # MetLife Stadium (shared with Jets)
        "PHI": (39.9005, -75.1674, False),  # Lincoln Financial Field
        "WAS": (38.9076, -76.8645, False),  # FedExField
        # NFC North
        "CHI": (41.8623, -87.6167, False),  # Soldier Field
        "DET": (42.3400, -83.0456, True),  # Ford Field (dome)
        "GB": (44.5013, -88.0622, False),  # Lambeau Field
        "MIN": (44.9738, -93.2578, True),  # U.S. Bank Stadium (dome)
        # NFC South
        "ATL": (33.7555, -84.4008, True),  # Mercedes-Benz Stadium (retractable)
        "CAR": (35.2258, -80.8529, False),  # Bank of America Stadium
        "NO": (29.9511, -90.0812, True),  # Caesars Superdome (dome)
        "TB": (27.9759, -82.5033, False),  # Raymond James Stadium
        # NFC West
        "ARI": (33.5276, -112.2626, True),  # State Farm Stadium (retractable)
        "LAR": (33.9535, -118.3386, False),  # SoFi Stadium (shared with Chargers)
        "SF": (37.4032, -121.9696, False),  # Levi's Stadium
        "SEA": (47.5952, -122.3316, False),  # Lumen Field
    }

    def __init__(self, requests_per_minute: int = 30):
        """
        Initialize weather provider.

        Args:
            requests_per_minute: Rate limit (Weather.gov is generous, 30 is safe)
        """
        self.base_url = "https://api.weather.gov"
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "(Sports Analytics Platform, contact@example.com)",  # Required by Weather.gov
                "Accept": "application/json",
            }
        )
        self.request_delay = 60.0 / requests_per_minute
        self.last_request_time = None

        # Cache for grid points to reduce API calls
        self._grid_point_cache: Dict[str, Dict[str, Any]] = {}

    def _rate_limit(self):
        """Enforce rate limiting between requests."""
        if self.last_request_time:
            elapsed = (datetime.now() - self.last_request_time).total_seconds()
            if elapsed < self.request_delay:
                time.sleep(self.request_delay - elapsed)
        self.last_request_time = datetime.now()

    def _fetch(self, url: str, retry_count: int = 3) -> Optional[Dict[str, Any]]:
        """
        Fetch URL and return JSON.

        Args:
            url: URL to fetch
            retry_count: Number of retries on failure

        Returns:
            JSON response as dictionary or None on failure
        """
        self._rate_limit()

        for attempt in range(retry_count):
            try:
                logger.debug(f"Fetching: {url}")
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                return response.json()
            except requests.RequestException as e:
                logger.warning(
                    f"Request failed (attempt {attempt + 1}/{retry_count}): {e}"
                )
                if attempt < retry_count - 1:
                    time.sleep(2**attempt)  # Exponential backoff
                else:
                    logger.error(f"Failed to fetch {url} after {retry_count} attempts")
                    return None

        return None

    def get_stadium_location(
        self, team_abbr: str
    ) -> Optional[Tuple[float, float, bool]]:
        """
        Get stadium coordinates and dome status for a team.

        Args:
            team_abbr: Team abbreviation (e.g., "PHI", "KC")

        Returns:
            Tuple of (latitude, longitude, is_dome) or None if team not found
        """
        return self.STADIUM_DATA.get(team_abbr.upper())

    def _get_grid_point(self, lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """
        Get Weather.gov grid point data for coordinates.

        This is required to get the forecast URL.

        Args:
            lat: Latitude
            lon: Longitude

        Returns:
            Grid point data or None
        """
        cache_key = f"{lat},{lon}"

        # Check cache first
        if cache_key in self._grid_point_cache:
            return self._grid_point_cache[cache_key]

        url = f"{self.base_url}/points/{lat:.4f},{lon:.4f}"
        data = self._fetch(url)

        if data and "properties" in data:
            self._grid_point_cache[cache_key] = data["properties"]
            return data["properties"]

        return None

    def get_weather_for_game(
        self, team_abbr: str, game_time: datetime, home_or_away: str = "home"
    ) -> Dict[str, Any]:
        """
        Get weather forecast for a game.

        Args:
            team_abbr: Team abbreviation (determines stadium location)
            game_time: Game kickoff time
            home_or_away: "home" or "away" (affects which stadium to check)

        Returns:
            Dictionary with weather data
        """
        weather_data = {
            "wind_speed": None,
            "wind_direction": None,
            "temperature": None,
            "precipitation": "unknown",
            "humidity": None,
            "is_dome": False,
            "weather_description": None,
        }

        # Ensure game_time is a datetime object
        if isinstance(game_time, str):
            try:
                game_time = datetime.fromisoformat(game_time.replace("Z", "+00:00"))
            except Exception as e:
                logger.warning(f"Could not parse game_time '{game_time}': {e}")
                return weather_data

        # Get stadium location
        location_data = self.get_stadium_location(team_abbr)
        if not location_data:
            logger.warning(f"No stadium data for team {team_abbr}")
            return weather_data

        lat, lon, is_dome = location_data
        weather_data["is_dome"] = is_dome

        # If it's a dome, no weather impact
        if is_dome:
            logger.info(f"{team_abbr} plays in a dome - no weather data needed")
            weather_data["weather_description"] = "Indoor (dome stadium)"
            weather_data["precipitation"] = "none"
            return weather_data

        # Get grid point for this location
        grid_point = self._get_grid_point(lat, lon)
        if not grid_point:
            logger.warning(f"Could not get grid point for {team_abbr}")
            return weather_data

        # Get hourly forecast
        forecast_hourly_url = grid_point.get("forecastHourly")
        if not forecast_hourly_url:
            logger.warning(f"No forecast URL for {team_abbr}")
            return weather_data

        forecast_data = self._fetch(forecast_hourly_url)
        if not forecast_data or "properties" not in forecast_data:
            logger.warning(f"Could not fetch forecast for {team_abbr}")
            return weather_data

        # Find the forecast period closest to game time
        periods = forecast_data["properties"].get("periods", [])
        closest_period = self._find_closest_period(periods, game_time)

        if not closest_period:
            logger.warning(f"No matching forecast period for game time {game_time}")
            return weather_data

        # Extract weather data from forecast period
        try:
            # Temperature
            temp = closest_period.get("temperature")
            if temp is not None:
                # Convert to Fahrenheit if needed
                temp_unit = closest_period.get("temperatureUnit", "F")
                if temp_unit == "C":
                    temp = int((temp * 9 / 5) + 32)
                weather_data["temperature"] = int(temp)

            # Wind
            wind_speed_str = closest_period.get("windSpeed", "")
            wind_direction = closest_period.get("windDirection", "")

            # Parse wind speed (format: "10 mph" or "5 to 10 mph")
            if wind_speed_str:
                # Take the higher value if range given
                parts = wind_speed_str.lower().replace("mph", "").strip().split("to")
                if len(parts) > 1:
                    wind_speed = int(parts[-1].strip())
                else:
                    try:
                        wind_speed = int(parts[0].strip())
                    except ValueError:
                        wind_speed = None

                weather_data["wind_speed"] = wind_speed
                weather_data["wind_direction"] = wind_direction

            # Short forecast (description)
            short_forecast = closest_period.get("shortForecast", "")
            weather_data["weather_description"] = short_forecast

            # Determine precipitation
            if short_forecast:
                sf_lower = short_forecast.lower()
                if "snow" in sf_lower:
                    weather_data["precipitation"] = "snow"
                elif "rain" in sf_lower or "shower" in sf_lower or "storm" in sf_lower:
                    weather_data["precipitation"] = "rain"
                elif "clear" in sf_lower or "sunny" in sf_lower or "fair" in sf_lower:
                    weather_data["precipitation"] = "none"
                else:
                    weather_data["precipitation"] = "cloudy"

            # Humidity (if available in detailed forecast)
            humidity = closest_period.get("relativeHumidity", {}).get("value")
            if humidity is not None:
                weather_data["humidity"] = int(humidity)

            logger.info(
                f"Weather for {team_abbr}: {weather_data['temperature']}°F, "
                f"Wind {weather_data['wind_speed']}mph {weather_data['wind_direction']}, "
                f"{weather_data['precipitation']}"
            )

        except Exception as e:
            logger.error(f"Error parsing weather data for {team_abbr}: {e}")

        return weather_data

    def _find_closest_period(
        self, periods: list, target_time: datetime
    ) -> Optional[Dict[str, Any]]:
        """
        Find the forecast period closest to target time.

        Args:
            periods: List of forecast periods
            target_time: Target datetime

        Returns:
            Closest period or None
        """
        if not periods:
            return None

        closest_period = None
        min_diff = float("inf")

        for period in periods:
            try:
                start_time_str = period.get("startTime")
                if not start_time_str:
                    continue

                # Parse ISO format datetime
                period_time = datetime.fromisoformat(
                    start_time_str.replace("Z", "+00:00")
                )

                # Ensure target_time is timezone-aware
                if target_time.tzinfo is None:
                    target_time = target_time.replace(tzinfo=timezone.utc)

                # Calculate time difference
                diff = abs((period_time - target_time).total_seconds())

                if diff < min_diff:
                    min_diff = diff
                    closest_period = period

            except Exception as e:
                logger.warning(f"Error parsing period time: {e}")
                continue

        return closest_period

    @property
    def provider_name(self) -> str:
        """Return provider name."""
        return "NOAA Weather.gov"

    @property
    def requires_authentication(self) -> bool:
        """Weather.gov does not require authentication."""
        return False
