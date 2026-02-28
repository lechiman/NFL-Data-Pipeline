"""Mock data provider for testing and development."""
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
import random
from worker.providers.base import BaseProvider


class MockProvider(BaseProvider):
    """
    Mock provider that generates realistic-looking fake data.
    Useful for testing the ETL pipeline without hitting external APIs.
    """
    
    def __init__(self):
        self.teams_data = self._generate_teams()
        self.players_data = self._generate_players()
    
    def _generate_teams(self) -> List[Dict[str, Any]]:
        """Generate mock team data."""
        teams = [
            {"team_id": 1, "name": "Kansas City Chiefs", "abbr": "KC", "conference": "AFC", "division": "West"},
            {"team_id": 2, "name": "San Francisco 49ers", "abbr": "SF", "conference": "NFC", "division": "West"},
            {"team_id": 3, "name": "Buffalo Bills", "abbr": "BUF", "conference": "AFC", "division": "East"},
            {"team_id": 4, "name": "Philadelphia Eagles", "abbr": "PHI", "conference": "NFC", "division": "East"},
            {"team_id": 5, "name": "Dallas Cowboys", "abbr": "DAL", "conference": "NFC", "division": "East"},
            {"team_id": 6, "name": "Baltimore Ravens", "abbr": "BAL", "conference": "AFC", "division": "North"},
            {"team_id": 7, "name": "Miami Dolphins", "abbr": "MIA", "conference": "AFC", "division": "East"},
            {"team_id": 8, "name": "Detroit Lions", "abbr": "DET", "conference": "NFC", "division": "North"},
        ]
        return teams
    
    def _generate_players(self) -> List[Dict[str, Any]]:
        """Generate mock player data."""
        positions = ["QB", "RB", "WR", "TE"]
        names = [
            "Patrick Mahomes", "Josh Allen", "Lamar Jackson", "Jalen Hurts",
            "Christian McCaffrey", "Derrick Henry", "Saquon Barkley", "Nick Chubb",
            "Tyreek Hill", "Stefon Diggs", "Justin Jefferson", "CeeDee Lamb",
            "Travis Kelce", "Mark Andrews", "George Kittle", "T.J. Hockenson",
        ]
        
        players = []
        for i, name in enumerate(names, start=1):
            pos_idx = (i - 1) // 4
            position = positions[pos_idx]
            team_id = ((i - 1) % 8) + 1
            
            players.append({
                "player_id": i,
                "team_id": team_id,
                "position": position,
                "name": name,
                "age": random.randint(23, 32),
                "height": random.randint(69, 77),
                "weight": random.randint(190, 250),
                "rookie_year": random.randint(2015, 2022),
                "status": "Active",
            })
        
        return players
    
    def get_teams(self, season: int) -> List[Dict[str, Any]]:
        """Return mock team data."""
        return self.teams_data
    
    def get_players(self, season: int, team_abbr: Optional[str] = None) -> List[Dict[str, Any]]:
        """Return mock player data."""
        if team_abbr:
            team = next((t for t in self.teams_data if t["abbr"] == team_abbr), None)
            if team:
                return [p for p in self.players_data if p["team_id"] == team["team_id"]]
        return self.players_data
    
    def get_schedule(self, season: int, week: Optional[int] = None) -> List[Dict[str, Any]]:
        """Generate mock schedule data."""
        games = []
        base_date = datetime(season, 9, 7)  # First Sunday in September
        
        weeks = [week] if week else range(1, 19)  # 18 weeks
        
        game_id = 1
        for w in weeks:
            # Generate 16 games per week (32 teams)
            for i in range(8):
                home_team_id = (i * 2) + 1
                away_team_id = (i * 2) + 2
                
                games.append({
                    "game_id": game_id,
                    "season": season,
                    "week": w,
                    "kickoff_datetime": base_date + timedelta(weeks=w-1, days=i % 3),
                    "home_team_id": home_team_id,
                    "away_team_id": away_team_id,
                    "venue": f"Stadium {home_team_id}",
                    "weather_json": {"temperature": random.randint(40, 85), "condition": "Clear"},
                })
                game_id += 1
        
        return games
    
    def get_team_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        game_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Generate mock team game stats."""
        games = self.get_schedule(season, week)
        if game_id:
            games = [g for g in games if g["game_id"] == game_id]
        
        stats = []
        for game in games:
            for team_id in [game["home_team_id"], game["away_team_id"]]:
                stats.append({
                    "game_id": game["game_id"],
                    "team_id": team_id,
                    "points": random.randint(10, 45),
                    "plays": random.randint(50, 80),
                    "pass_attempts": random.randint(25, 45),
                    "rush_attempts": random.randint(20, 35),
                    "yards": random.randint(250, 450),
                    "turnovers": random.randint(0, 3),
                    "pace": random.uniform(25, 35),
                    "pass_rate": random.uniform(0.5, 0.7),
                    "red_zone_trips": random.randint(2, 6),
                })
        
        return stats
    
    def get_player_game_stats(
        self,
        season: int,
        week: Optional[int] = None,
        position: Optional[str] = None,
        player_id: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Generate mock player game stats."""
        games = self.get_schedule(season, week)
        players = self.get_players(season)
        
        if position:
            players = [p for p in players if p["position"] == position]
        if player_id:
            players = [p for p in players if p["player_id"] == player_id]
        
        stats = []
        for game in games:
            for player in players:
                # Generate position-appropriate stats
                stat = {
                    "game_id": game["game_id"],
                    "player_id": player["player_id"],
                    "team_id": player["team_id"],
                    "snap_share": random.uniform(0.5, 1.0),
                }
                
                if player["position"] == "QB":
                    stat.update({
                        "pass_att": random.randint(25, 45),
                        "pass_cmp": random.randint(18, 35),
                        "pass_yards": random.randint(200, 400),
                        "pass_td": random.randint(0, 4),
                        "ints": random.randint(0, 2),
                        "rush_yards": random.randint(0, 50),
                    })
                elif player["position"] == "RB":
                    stat.update({
                        "carries": random.randint(15, 25),
                        "rush_yards": random.randint(50, 150),
                        "rush_td": random.randint(0, 2),
                        "targets": random.randint(3, 8),
                        "receptions": random.randint(2, 6),
                        "rec_yards": random.randint(10, 80),
                    })
                elif player["position"] in ["WR", "TE"]:
                    stat.update({
                        "targets": random.randint(4, 12),
                        "receptions": random.randint(3, 10),
                        "rec_yards": random.randint(40, 150),
                        "rec_td": random.randint(0, 2),
                        "routes": random.randint(20, 40),
                    })
                
                # Fantasy points
                stat["fantasy_points_ppr"] = random.uniform(5.0, 25.0)
                
                stats.append(stat)
        
        return stats
    
    @property
    def provider_name(self) -> str:
        return "Mock Provider"

