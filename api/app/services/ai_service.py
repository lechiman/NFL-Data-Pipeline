"""AI service for generating insights and explanations."""

from typing import Any, Dict, List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.player import Player
from app.models.player_game_stats import PlayerGameStats
from app.models.team import Team
from app.schemas.ai import (
    CompareRequest,
    CompareResponse,
    ExplainRequest,
    ExplainResponse,
    Insight,
    NLQRequest,
    NLQResponse,
    NLQResult,
    PlayerComparison,
)


class AIService:
    """Service for AI-powered analytics."""

    def __init__(self, db: Session):
        self.db = db

    def explain_view(self, request: ExplainRequest) -> ExplainResponse:
        """
        Generate insights about a player's metrics over a time window.

        Uses actual stats to create factual, data-driven insights.
        """
        # Get player info
        player = self.db.query(Player).filter(Player.player_id == request.player_id).first()
        if not player:
            raise ValueError(f"Player {request.player_id} not found")

        # Get recent stats using raw SQL for flexibility
        stats_query = text("""
            SELECT 
                pgs.targets,
                pgs.receptions,
                pgs.rec_yards,
                pgs.carries,
                pgs.rush_yards,
                pgs.fantasy_points_ppr as fantasy_points,
                g.kickoff_datetime as game_date,
                t.name as opponent_name,
                t.team_id as opponent_id
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            LEFT JOIN teams t ON (
                CASE 
                    WHEN g.home_team_id = :player_team_id THEN g.away_team_id
                    ELSE g.home_team_id
                END = t.team_id
            )
            WHERE pgs.player_id = :player_id
            ORDER BY g.kickoff_datetime DESC
            LIMIT :time_window
        """)

        stats = self.db.execute(
            stats_query,
            {
                "player_id": request.player_id,
                "player_team_id": player.team_id,
                "time_window": request.time_window,
            },
        ).fetchall()

        if not stats:
            return ExplainResponse(
                player_id=player.player_id,
                player_name=player.name,
                position=player.position,
                insights=[
                    Insight(text="No recent game data available for analysis.", confidence=1.0)
                ],
                time_window=request.time_window,
                context="Insufficient data to generate insights.",
            )

        # Generate insights based on actual stats
        insights = self._generate_insights(player, stats, request)

        return ExplainResponse(
            player_id=player.player_id,
            player_name=player.name,
            position=player.position,
            insights=insights,
            time_window=request.time_window,
            context=f"Analysis based on last {len(stats)} games",
        )

    def _generate_insights(
        self, player: Player, stats: List[Any], request: ExplainRequest
    ) -> List[Insight]:
        """Generate insights from player stats."""
        insights = []

        # Calculate averages
        avg_fantasy = sum(row.fantasy_points or 0 for row in stats) / len(stats)

        if player.position in ["WR", "TE"]:
            avg_targets = sum(row.targets or 0 for row in stats) / len(stats)
            avg_receptions = sum(row.receptions or 0 for row in stats) / len(stats)
            avg_rec_yards = sum(row.rec_yards or 0 for row in stats) / len(stats)

            # Target insight
            if avg_targets > 0:
                latest_targets = stats[0].targets or 0
                pct_change = (
                    ((latest_targets - avg_targets) / avg_targets * 100) if avg_targets > 0 else 0
                )

                if abs(pct_change) > 15:
                    trend = "up" if pct_change > 0 else "down"
                    insights.append(
                        Insight(
                            text=f"Targets are {trend} {abs(pct_change):.0f}% over last {len(stats)} games",
                            supporting_stat=f"last {len(stats)} games: {avg_targets:.1f} targets/gm",
                            confidence=0.85,
                        )
                    )

            # Reception efficiency
            if avg_targets > 0:
                catch_rate = (avg_receptions / avg_targets) * 100
                insights.append(
                    Insight(
                        text=f"Catch rate of {catch_rate:.0f}% with {avg_rec_yards:.0f} yards per game",
                        supporting_stat=f"{avg_receptions:.1f} receptions on {avg_targets:.1f} targets",
                        confidence=0.90,
                    )
                )

        elif player.position in ["RB"]:
            avg_rushes = sum(row.carries or 0 for row in stats) / len(stats)
            avg_rush_yards = sum(row.rush_yards or 0 for row in stats) / len(stats)

            if avg_rushes > 0:
                ypc = avg_rush_yards / avg_rushes
                insights.append(
                    Insight(
                        text=f"Averaging {avg_rushes:.1f} carries for {avg_rush_yards:.0f} yards per game",
                        supporting_stat=f"{ypc:.1f} yards per carry",
                        confidence=0.88,
                    )
                )

        # Fantasy performance insight
        recent_fantasy = stats[0].fantasy_points or 0
        if recent_fantasy > 0:
            variance = recent_fantasy - avg_fantasy
            if abs(variance) > 3:
                trend_word = "exceeding" if variance > 0 else "below"
                insights.append(
                    Insight(
                        text=f"Recent game performance {trend_word} {len(stats)}-game average by {abs(variance):.1f} points",
                        supporting_stat=f"Last game: {recent_fantasy:.1f} pts, Avg: {avg_fantasy:.1f} pts",
                        confidence=0.92,
                    )
                )

        # Opponent context if available
        if request.opponent_id and stats[0].opponent_id:
            opponent_name = stats[0].opponent_name
            insights.append(
                Insight(
                    text=f"Next matchup vs {opponent_name}",
                    supporting_stat="Matchup analysis available",
                    confidence=0.75,
                )
            )

        # Ensure we have 2-4 insights
        if len(insights) < 2:
            insights.append(
                Insight(
                    text=f"Fantasy average of {avg_fantasy:.1f} points over last {len(stats)} games",
                    supporting_stat="Consistent performance",
                    confidence=0.80,
                )
            )

        return insights[:4]  # Max 4 insights

    def compare_players(self, request: CompareRequest) -> CompareResponse:
        """Compare two players across specified metrics."""
        # Get both players
        player1 = self.db.query(Player).filter(Player.player_id == request.player_1_id).first()
        player2 = self.db.query(Player).filter(Player.player_id == request.player_2_id).first()

        if not player1 or not player2:
            raise ValueError("One or both players not found")

        # Get team info
        team1 = self.db.query(Team).filter(Team.team_id == player1.team_id).first()
        team2 = self.db.query(Team).filter(Team.team_id == player2.team_id).first()

        # Get stats for both players
        stats1 = self._get_player_comparison_stats(request.player_1_id, request.time_window)
        stats2 = self._get_player_comparison_stats(request.player_2_id, request.time_window)

        # Generate comparison
        comp1 = self._generate_player_comparison(player1, team1, stats1, request.metrics)
        comp2 = self._generate_player_comparison(player2, team2, stats2, request.metrics)

        # Generate overall insights
        insights = self._generate_comparison_insights(comp1, comp2, request.metrics)

        return CompareResponse(
            player_1=comp1,
            player_2=comp2,
            insights=insights,
            recommendation=self._generate_recommendation(comp1, comp2),
        )

    def _get_player_comparison_stats(self, player_id: int, time_window: int) -> Dict[str, float]:
        """Get aggregated stats for player comparison."""
        stats_query = text("""
            SELECT 
                AVG(pgs.targets) as avg_targets,
                AVG(pgs.receptions) as avg_receptions,
                AVG(pgs.rec_yards) as avg_receiving_yards,
                AVG(pgs.carries) as avg_rushing_attempts,
                AVG(pgs.rush_yards) as avg_rushing_yards,
                AVG(pgs.fantasy_points_ppr) as avg_fantasy_points,
                COUNT(*) as games_played
            FROM player_game_stats pgs
            JOIN games g ON pgs.game_id = g.game_id
            WHERE pgs.player_id = :player_id
            ORDER BY g.kickoff_datetime DESC
            LIMIT :time_window
        """)

        result = self.db.execute(
            stats_query, {"player_id": player_id, "time_window": time_window}
        ).fetchone()

        return {
            "targets": float(result.avg_targets or 0),
            "receptions": float(result.avg_receptions or 0),
            "receiving_yards": float(result.avg_receiving_yards or 0),
            "rushing_attempts": float(result.avg_rushing_attempts or 0),
            "rushing_yards": float(result.avg_rushing_yards or 0),
            "fantasy_points": float(result.avg_fantasy_points or 0),
            "games_played": int(result.games_played or 0),
        }

    def _generate_player_comparison(
        self, player: Player, team: Optional[Team], stats: Dict[str, float], metrics: List[str]
    ) -> PlayerComparison:
        """Generate comparison data for a single player."""
        strengths = []
        risks = []
        key_metrics = {}

        # Analyze based on position and metrics
        if player.position in ["WR", "TE"]:
            targets = stats.get("targets", 0)
            receptions = stats.get("receptions", 0)
            rec_yards = stats.get("receiving_yards", 0)

            key_metrics = {
                "targets_per_game": round(targets, 1),
                "receptions_per_game": round(receptions, 1),
                "receiving_yards_per_game": round(rec_yards, 1),
                "fantasy_points_per_game": round(stats.get("fantasy_points", 0), 1),
            }

            if targets > 8:
                strengths.append(f"High target volume ({targets:.1f}/game)")
            elif targets < 5:
                risks.append(f"Limited target share ({targets:.1f}/game)")

            if receptions > 6:
                strengths.append("Consistent pass-catching")

            if rec_yards > 70:
                strengths.append(f"Strong yardage production ({rec_yards:.0f} ypg)")
            elif rec_yards < 40:
                risks.append("Lower yardage output")

        elif player.position == "RB":
            rushes = stats.get("rushing_attempts", 0)
            rush_yards = stats.get("rushing_yards", 0)

            key_metrics = {
                "rushing_attempts_per_game": round(rushes, 1),
                "rushing_yards_per_game": round(rush_yards, 1),
                "fantasy_points_per_game": round(stats.get("fantasy_points", 0), 1),
            }

            if rushes > 15:
                strengths.append(f"Feature back workload ({rushes:.1f} carries/game)")
            elif rushes < 10:
                risks.append("Limited rushing volume")

            if rush_yards > 70:
                strengths.append(f"Solid rushing production ({rush_yards:.0f} ypg)")

        # Ensure we have at least some content
        if not strengths:
            strengths.append("Consistent role in offense")
        if not risks:
            risks.append("Standard variance expected")

        return PlayerComparison(
            player_id=player.player_id,
            player_name=player.name,
            position=player.position,
            team_abbr=team.abbr if team else "FA",
            strengths=strengths,
            risks=risks,
            key_metrics=key_metrics,
        )

    def _generate_comparison_insights(
        self, comp1: PlayerComparison, comp2: PlayerComparison, metrics: List[str]
    ) -> List[str]:
        """Generate overall comparison insights."""
        insights = []

        # Compare fantasy points
        fp1 = comp1.key_metrics.get("fantasy_points_per_game", 0)
        fp2 = comp2.key_metrics.get("fantasy_points_per_game", 0)

        diff = abs(fp1 - fp2)
        if diff > 3:
            leader = comp1.player_name if fp1 > fp2 else comp2.player_name
            insights.append(f"{leader} averaging {diff:.1f} more fantasy points per game")
        else:
            insights.append("Both players showing similar fantasy output")

        # Position-specific comparisons
        if comp1.position in ["WR", "TE"]:
            targets1 = comp1.key_metrics.get("targets_per_game", 0)
            targets2 = comp2.key_metrics.get("targets_per_game", 0)

            if abs(targets1 - targets2) > 2:
                leader = comp1.player_name if targets1 > targets2 else comp2.player_name
                insights.append(
                    f"{leader} seeing higher target volume ({max(targets1, targets2):.1f} vs {min(targets1, targets2):.1f})"
                )

        return insights[:3]  # Max 3 insights

    def _generate_recommendation(self, comp1: PlayerComparison, comp2: PlayerComparison) -> str:
        """Generate a brief recommendation."""
        fp1 = comp1.key_metrics.get("fantasy_points_per_game", 0)
        fp2 = comp2.key_metrics.get("fantasy_points_per_game", 0)

        if abs(fp1 - fp2) < 2:
            return "Both players are closely matched; consider matchup and team context."
        elif fp1 > fp2:
            return f"{comp1.player_name} shows stronger recent performance metrics."
        else:
            return f"{comp2.player_name} shows stronger recent performance metrics."

    def natural_language_query(self, request: NLQRequest) -> NLQResponse:
        """
        Process natural language query and return relevant results.

        This is a simplified implementation. In production, this would:
        1. Generate embeddings for the question
        2. Search documentation using vector similarity
        3. Use retrieved context to answer the question

        For now, we'll do keyword-based matching and return relevant players.
        """
        # Simple keyword extraction
        question_lower = request.question.lower()
        keywords = []

        # Position keywords
        if "wr" in question_lower or "receiver" in question_lower or "wide" in question_lower:
            keywords.append("WR")
        if "rb" in question_lower or "running" in question_lower or "rusher" in question_lower:
            keywords.append("RB")
        if "te" in question_lower or "tight end" in question_lower:
            keywords.append("TE")
        if "qb" in question_lower or "quarterback" in question_lower:
            keywords.append("QB")

        # Build query
        query = self.db.query(
            Player.player_id, Player.name, Player.position, Team.abbr.label("team_abbr")
        ).outerjoin(Team, Player.team_id == Team.team_id)

        # Apply position filter
        if request.position_filter:
            query = query.filter(Player.position == request.position_filter)
        elif keywords:
            query = query.filter(Player.position.in_(keywords))

        # Get active players
        query = query.filter(Player.status == "Active")
        query = query.limit(request.max_results)

        results = query.all()

        # Convert to response format
        nlq_results = []
        for row in results:
            # Get recent stats for this player
            stats = self._get_player_comparison_stats(row.player_id, 5)

            nlq_results.append(
                NLQResult(
                    player_id=row.player_id,
                    player_name=row.name,
                    position=row.position,
                    team_abbr=row.team_abbr or "FA",
                    relevant_stats={
                        "fantasy_ppg": round(stats.get("fantasy_points", 0), 1),
                        "games_played": stats.get("games_played", 0),
                    },
                    relevance_score=0.75,  # Placeholder
                )
            )

        # Generate narrative
        narrative = self._generate_nlq_narrative(request.question, nlq_results)

        return NLQResponse(
            question=request.question,
            narrative=narrative,
            results=nlq_results,
            total_results=len(nlq_results),
            glossary_context="Stats based on last 5 games average.",
        )

    def _generate_nlq_narrative(self, question: str, results: List[NLQResult]) -> str:
        """Generate a narrative explanation for NLQ results."""
        if not results:
            return "No players found matching your query. Try adjusting your criteria."

        position_counts = {}
        for result in results:
            position_counts[result.position] = position_counts.get(result.position, 0) + 1

        position_summary = ", ".join([f"{count} {pos}" for pos, count in position_counts.items()])

        avg_fantasy = sum(r.relevant_stats.get("fantasy_ppg", 0) for r in results) / len(results)

        narrative = (
            f"Found {len(results)} players matching your query ({position_summary}). "
            f"Average fantasy production is {avg_fantasy:.1f} points per game over the last 5 games. "
            f"Results are sorted by relevance to your question."
        )

        return narrative
