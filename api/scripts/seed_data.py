"""Seed database with sample data."""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from datetime import datetime, timedelta
from app.db.session import SessionLocal
from app.models import Team, Player, Game


def seed_teams(db):
    """Seed teams data."""
    teams_data = [
        {"team_id": 1, "name": "Kansas City Chiefs", "abbr": "KC", "conference": "AFC", "division": "West"},
        {"team_id": 2, "name": "San Francisco 49ers", "abbr": "SF", "conference": "NFC", "division": "West"},
        {"team_id": 3, "name": "Buffalo Bills", "abbr": "BUF", "conference": "AFC", "division": "East"},
        {"team_id": 4, "name": "Philadelphia Eagles", "abbr": "PHI", "conference": "NFC", "division": "East"},
        {"team_id": 5, "name": "Dallas Cowboys", "abbr": "DAL", "conference": "NFC", "division": "East"},
        {"team_id": 6, "name": "Baltimore Ravens", "abbr": "BAL", "conference": "AFC", "division": "North"},
        {"team_id": 7, "name": "Miami Dolphins", "abbr": "MIA", "conference": "AFC", "division": "East"},
        {"team_id": 8, "name": "Detroit Lions", "abbr": "DET", "conference": "NFC", "division": "North"},
    ]
    
    for team_data in teams_data:
        team = Team(**team_data)
        db.add(team)
    
    db.commit()
    print(f"✅ Seeded {len(teams_data)} teams")


def seed_players(db):
    """Seed players data."""
    players_data = [
        # Chiefs
        {"player_id": 1, "team_id": 1, "position": "QB", "name": "Patrick Mahomes", "age": 28, "height": 75, "weight": 230, "rookie_year": 2017, "status": "Active"},
        {"player_id": 2, "team_id": 1, "position": "TE", "name": "Travis Kelce", "age": 34, "height": 77, "weight": 250, "rookie_year": 2013, "status": "Active"},
        {"player_id": 3, "team_id": 1, "position": "WR", "name": "Rashee Rice", "age": 24, "height": 73, "weight": 204, "rookie_year": 2023, "status": "Active"},
        
        # 49ers
        {"player_id": 4, "team_id": 2, "position": "QB", "name": "Brock Purdy", "age": 24, "height": 73, "weight": 220, "rookie_year": 2022, "status": "Active"},
        {"player_id": 5, "team_id": 2, "position": "RB", "name": "Christian McCaffrey", "age": 27, "height": 71, "weight": 205, "rookie_year": 2017, "status": "Active"},
        {"player_id": 6, "team_id": 2, "position": "WR", "name": "Deebo Samuel", "age": 28, "height": 72, "weight": 215, "rookie_year": 2019, "status": "Active"},
        
        # Bills
        {"player_id": 7, "team_id": 3, "position": "QB", "name": "Josh Allen", "age": 27, "height": 77, "weight": 237, "rookie_year": 2018, "status": "Active"},
        {"player_id": 8, "team_id": 3, "position": "WR", "name": "Stefon Diggs", "age": 30, "height": 72, "weight": 191, "rookie_year": 2015, "status": "Active"},
        
        # Eagles
        {"player_id": 9, "team_id": 4, "position": "QB", "name": "Jalen Hurts", "age": 25, "height": 73, "weight": 223, "rookie_year": 2020, "status": "Active"},
        {"player_id": 10, "team_id": 4, "position": "WR", "name": "AJ Brown", "age": 26, "height": 73, "weight": 226, "rookie_year": 2019, "status": "Active"},
        
        # Cowboys
        {"player_id": 11, "team_id": 5, "position": "QB", "name": "Dak Prescott", "age": 30, "height": 74, "weight": 238, "rookie_year": 2016, "status": "Active"},
        {"player_id": 12, "team_id": 5, "position": "WR", "name": "CeeDee Lamb", "age": 24, "height": 74, "weight": 198, "rookie_year": 2020, "status": "Active"},
    ]
    
    for player_data in players_data:
        player = Player(**player_data)
        db.add(player)
    
    db.commit()
    print(f"✅ Seeded {len(players_data)} players")


def seed_games(db):
    """Seed games data."""
    base_date = datetime(2024, 9, 8, 13, 0, 0)  # Season opener
    
    games_data = [
        {
            "game_id": 1,
            "season": 2024,
            "week": 1,
            "kickoff_datetime": base_date,
            "home_team_id": 1,
            "away_team_id": 3,
            "venue": "GEHA Field at Arrowhead Stadium",
            "weather_json": {"temperature": 75, "condition": "Clear", "wind_speed": 8}
        },
        {
            "game_id": 2,
            "season": 2024,
            "week": 1,
            "kickoff_datetime": base_date + timedelta(hours=3, minutes=25),
            "home_team_id": 2,
            "away_team_id": 4,
            "venue": "Levi's Stadium",
            "weather_json": {"temperature": 72, "condition": "Sunny", "wind_speed": 5}
        },
        {
            "game_id": 3,
            "season": 2024,
            "week": 1,
            "kickoff_datetime": base_date + timedelta(days=1, hours=7, minutes=20),
            "home_team_id": 5,
            "away_team_id": 6,
            "venue": "AT&T Stadium",
            "weather_json": {"temperature": 72, "condition": "Dome", "wind_speed": 0}
        },
    ]
    
    for game_data in games_data:
        game = Game(**game_data)
        db.add(game)
    
    db.commit()
    print(f"✅ Seeded {len(games_data)} games")


def main():
    """Main seeding function."""
    print("🌱 Starting database seeding...")
    
    db = SessionLocal()
    
    try:
        seed_teams(db)
        seed_players(db)
        seed_games(db)
        print("\n✅ Database seeding completed successfully!")
    except Exception as e:
        print(f"\n❌ Error during seeding: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    main()

