#!/usr/bin/env python3
"""
Standalone NextGen Stats enrichment script.
Bypasses SQLAlchemy model complexity by using raw SQL.
"""

import os
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

# Add paths
sys.path.insert(0, str(Path(__file__).parent / "worker"))

from providers.nextgen_nfldata_provider import NextGenNFLDataProvider

# Database URL (MySQL) — set via environment variable
DB_URL = os.getenv("DATABASE_URL")
if not DB_URL:
    raise ValueError("DATABASE_URL environment variable is required (e.g. mysql+pymysql://user:pass@host:port/dbname)")


def enrich_season(season: int):
    """Enrich a season with NextGen data using raw SQL."""
    print(f"\n{'=' * 70}")
    print(f"Enriching {season} Season with NextGen Stats")
    print(f"{'=' * 70}\n")

    # Initialize provider
    print("📊 Fetching NextGen data...")
    provider = NextGenNFLDataProvider()
    nextgen_data = provider.get_all_nextgen_data(season, week=None)

    receiving_stats = nextgen_data["receiving"]
    rushing_stats = nextgen_data["rushing"]

    if not receiving_stats and not rushing_stats:
        print(f"❌ No NextGen data available for {season}")
        return 0

    print(
        f"✅ Fetched {len(receiving_stats)} receiving, {len(rushing_stats)} rushing stats\n"
    )

    # Build lookup dictionaries
    receiving_lookup = {
        (stat["player_name"].strip().lower(), stat["team_abbr"].upper()): stat
        for stat in receiving_stats
    }

    rushing_lookup = {
        (stat["player_name"].strip().lower(), stat["team_abbr"].upper()): stat
        for stat in rushing_stats
    }

    # Connect to database
    print("🗄️  Connecting to database...")
    engine = create_engine(DB_URL)
    conn = engine.connect()

    # Get all player_game_stats for this season
    query = text("""
        SELECT 
            pgs.id,
            p.name as player_name,
            t.abbr as team_abbr
        FROM player_game_stats pgs
        JOIN games g ON pgs.game_id = g.game_id
        JOIN players p ON pgs.player_id = p.player_id
        JOIN teams t ON pgs.team_id = t.team_id
        WHERE g.season = :season
    """)

    print(f"🔍 Loading player-game records for {season}...")
    result = conn.execute(query, {"season": season})
    records = result.fetchall()
    print(f"✅ Found {len(records)} player-game records\n")

    enriched_count = 0
    matched_count = 0

    print("⚙️  Processing records...")
    for record_id, player_name, team_abbr in records:
        lookup_key = (player_name.strip().lower(), team_abbr.upper())

        updates = []
        params = []

        # Check receiving stats
        if lookup_key in receiving_lookup:
            rec_data = receiving_lookup[lookup_key]

            if rec_data.get("air_yards"):
                updates.append("air_yards = ?")
                params.append(rec_data["air_yards"])

            if rec_data.get("yards_after_catch"):
                updates.append("yards_after_catch = ?")
                params.append(rec_data["yards_after_catch"])

            matched_count += 1

        # Check rushing stats (we have efficiency but no direct field for it yet)
        if lookup_key in rushing_lookup:
            matched_count += 1

        # Update if we have data
        if updates:
            # Convert to MySQL parameterized query
            update_clauses = ", ".join(updates).replace("?", ":param")
            update_query = text(f"UPDATE player_game_stats SET {update_clauses} WHERE id = :record_id")
            
            # Build params dict
            params_dict = {f"param{i}": params[i] for i in range(len(params))}
            params_dict["record_id"] = record_id
            
            conn.execute(update_query, params_dict)
            enriched_count += 1

        # Progress update every 1000 records
        if (enriched_count + 1) % 1000 == 0:
            print(f"  Processed {enriched_count + 1} records...")

    # Commit changes
    conn.commit()
    conn.close()

    print(f"\n{'=' * 70}")
    print(f"✅ Enrichment Complete!")
    print(f"{'=' * 70}")
    print(f"  Enriched: {enriched_count} player-game records")
    print(f"  Matched: {matched_count} total matches")
    print(f"{'=' * 70}\n")

    return enriched_count


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Enrich with NextGen stats")
    parser.add_argument("--season", type=int, required=True, help="Season to enrich")

    args = parser.parse_args()

    try:
        enriched = enrich_season(args.season)
        print(
            f"🎉 Successfully enriched {enriched} records for {args.season} season!\n"
        )
        return 0
    except Exception as e:
        print(f"\n❌ Error: {e}\n")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
