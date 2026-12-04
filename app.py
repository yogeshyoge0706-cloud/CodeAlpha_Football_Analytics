
import streamlit as st
import pandas as pd
import json
from pathlib import Path
import plotly.express as px
import plotly.graph_objects as go

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Football Analytics Dashboard",
    page_icon="⚽",
    layout="wide"
)

DATA_DIR = Path("data")


# ==================================================
# PROFESSIONAL DASHBOARD THEME
# ==================================================

st.markdown("""
<style>
    .stApp {
        background-color: #0E1117;
    }

    h1, h2, h3 {
        color: #FFFFFF;
    }

    [data-testid="stMetric"] {
        background-color: #1B2636;
        border: 1px solid #34445A;
        padding: 15px;
        border-radius: 12px;
    }

    [data-testid="stMetricValue"] {
        color: #FFD700;
    }

    .stTabs [data-baseweb="tab"] {
        font-size: 16px;
        font-weight: bold;
    }

    div[data-testid="stDataFrame"] {
        border: 1px solid #34445A;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)


st.title("⚽ Premier League Football Analytics")

st.caption(
    "Professional Football Analytics | "
    "Premier League 2015/16 | StatsBomb Open Data"
)


# ==================================================
# LOAD DATA
# ==================================================

@st.cache_data
def load_json_file(file_path):

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


@st.cache_data
def load_events():

    all_events = []

    event_files = sorted(DATA_DIR.glob("events_*.json"))

    for file_path in event_files:

        events = load_json_file(file_path)

        for event in events:

            player = event.get("player") or {}
            team = event.get("team") or {}

            event_type = (event.get("type") or {}).get("name", "")

            player_name = player.get("name")
            team_name = team.get("name")

            if event_type == "Shot":

                shot = event.get("shot") or {}

                outcome = (
                    shot.get("outcome") or {}
                ).get("name", "Unknown")

                all_events.append({
                    "player": player_name,
                    "team": team_name,
                    "event_type": "Shot",
                    "goal": 1 if outcome == "Goal" else 0,
                    "xG": shot.get("statsbomb_xg") or 0,
                    "assist": 0
                })

            elif event_type == "Pass":

                pass_data = event.get("pass") or {}

                if pass_data.get("goal_assist") and player_name:

                    all_events.append({
                        "player": player_name,
                        "team": team_name,
                        "event_type": "Assist",
                        "goal": 0,
                        "xG": 0,
                        "assist": 1
                    })

    return pd.DataFrame(all_events), len(event_files)


@st.cache_data
def load_shot_locations():

    shot_data = []

    event_files = sorted(DATA_DIR.glob("events_*.json"))

    for file_path in event_files:

        events = load_json_file(file_path)

        for event in events:

            event_type = (event.get("type") or {}).get("name", "")

            if event_type != "Shot":
                continue

            location = event.get("location")

            if not location or len(location) < 2:
                continue

            shot = event.get("shot") or {}
            player = event.get("player") or {}
            team = event.get("team") or {}

            outcome = (
                shot.get("outcome") or {}
            ).get("name", "Unknown")

            shot_data.append({
                "player": player.get("name", "Unknown"),
                "team": team.get("name", "Unknown"),
                "x": location[0],
                "y": location[1],
                "outcome": outcome,
                "xG": shot.get("statsbomb_xg") or 0
            })

    return pd.DataFrame(shot_data)


@st.cache_data
def load_matches():

    return load_json_file(DATA_DIR / "matches.json")


# ==================================================
# CHECK DATA
# ==================================================

if not DATA_DIR.exists():

    st.error("The data folder was not found.")
    st.stop()


df, total_files = load_events()

shot_locations = load_shot_locations()

if df.empty:

    st.error("No event data found. Check your data folder.")
    st.stop()


shots = df[df["event_type"] == "Shot"].copy()


# ==================================================
# PLAYER STATISTICS
# ==================================================

player_stats = (
    df.dropna(subset=["player", "team"])
    .groupby(["player", "team"])
    .agg(
        Goals=("goal", "sum"),
        Assists=("assist", "sum"),
        Shots=("event_type", lambda x: (x == "Shot").sum()),
        xG=("xG", "sum")
    )
    .reset_index()
)


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("⚽ Dashboard Menu")

st.sidebar.markdown("---")

st.sidebar.subheader("📍 Navigation")

dashboard_section = st.sidebar.radio(
    "Go to Section",
    [
        "League Overview",
        "Top Goal Scorers",
        "Top Assist Providers",
        "Team Performance",
        "Passing Network",
        "Player Comparison",
        "Match Analysis",
        "Season Highlights"
    ]
)

st.sidebar.markdown("---")

st.sidebar.write("Competition: Premier League")
st.sidebar.write("Season: 2015/16")
st.sidebar.write(f"Event files: {total_files}")


# ==================================================
# GLOBAL TEAM FILTER
# ==================================================

teams = sorted(player_stats["team"].dropna().unique())

selected_team = st.sidebar.selectbox(
    "Select Team",
    ["All Teams"] + teams
)

if selected_team != "All Teams":

    filtered_stats = player_stats[
        player_stats["team"] == selected_team
    ].copy()

    filtered_shots = shots[
        shots["team"] == selected_team
    ].copy()

    filtered_locations = shot_locations[
        shot_locations["team"] == selected_team
    ].copy()

else:

    filtered_stats = player_stats.copy()
    filtered_shots = shots.copy()
    filtered_locations = shot_locations.copy()


# ==================================================
# LEAGUE OVERVIEW
# ==================================================

if dashboard_section == "League Overview":

    st.header("📊 League Overview")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Shots", len(filtered_shots))

    with col2:
        st.metric(
            "Total Goals",
            int(filtered_shots["goal"].sum())
        )

    with col3:
        st.metric(
            "Total Assists",
            int(filtered_stats["Assists"].sum())
        )

    with col4:
        st.metric(
            "Total Players",
            filtered_stats["player"].nunique()
        )

    st.divider()

    # Player statistics

    st.header("📈 Player Statistics")

    st.dataframe(
        filtered_stats.sort_values(
            "Goals",
            ascending=False
        ),
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    # Expected Goals

    st.header("📉 Expected Goals (xG) Analysis")

    if not filtered_shots.empty:

        fig = px.histogram(
            filtered_shots,
            x="xG",
            nbins=20,
            title="Distribution of Expected Goals",
            labels={"xG": "Expected Goals"},
            color_discrete_sequence=["#00D5FF"]
        )

        fig.update_layout(template="plotly_dark")

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No shot data available.")

    st.divider()

    # Interactive Shot Map

    st.header("🎯 Interactive Football Shot Map")

    if not filtered_locations.empty:

        players = sorted(
            filtered_locations["player"].dropna().unique()
        )

        selected_player = st.selectbox(
            "Choose a Player",
            ["All Players"] + players,
            key="shot_player"
        )

        shot_map_data = filtered_locations.copy()

        if selected_player != "All Players":

            shot_map_data = shot_map_data[
                shot_map_data["player"] == selected_player
            ]

        goals = shot_map_data[
            shot_map_data["outcome"] == "Goal"
        ]

        other_shots = shot_map_data[
            shot_map_data["outcome"] != "Goal"
        ]

        fig = go.Figure()

        # Other shots

        fig.add_trace(go.Scatter(
            x=other_shots["x"],
            y=other_shots["y"],
            mode="markers",
            name="Other Shots",
            marker=dict(
                size=10,
                color="#00D5FF",
                line=dict(color="white", width=1)
            ),
            text=other_shots["player"],
            customdata=other_shots[["xG", "outcome"]],
            hovertemplate=(
                "<b>%{text}</b><br>"
                "xG: %{customdata[0]:.3f}<br>"
                "Outcome: %{customdata[1]}"
                "<extra></extra>"
            )
        ))

        # Goals

        fig.add_trace(go.Scatter(
            x=goals["x"],
            y=goals["y"],
            mode="markers",
            name="Goals",
            marker=dict(
                size=16,
                color="#FFD700",
                symbol="star",
                line=dict(color="white", width=1)
            ),
            text=goals["player"],
            customdata=goals[["xG", "outcome"]],
            hovertemplate=(
                "<b>%{text}</b><br>"
                "xG: %{customdata[0]:.3f}<br>"
                "Outcome: %{customdata[1]}"
                "<extra></extra>"
            )
        ))

        pitch_lines = dict(color="white", width=2)

        # Pitch boundary

        fig.add_shape(
            type="rect",
            x0=0, y0=0, x1=120, y1=80,
            line=pitch_lines
        )

        # Halfway line

        fig.add_shape(
            type="line",
            x0=60, y0=0, x1=60, y1=80,
            line=pitch_lines
        )

        # Centre circle

        fig.add_shape(
            type="circle",
            x0=50, y0=30, x1=70, y1=50,
            line=pitch_lines
        )

        # Penalty areas

        fig.add_shape(
            type="rect",
            x0=0, y0=18, x1=18, y1=62,
            line=pitch_lines
        )

        fig.add_shape(
            type="rect",
            x0=102, y0=18, x1=120, y1=62,
            line=pitch_lines
        )

        # Six-yard boxes

        fig.add_shape(
            type="rect",
            x0=0, y0=30, x1=6, y1=50,
            line=pitch_lines
        )

        fig.add_shape(
            type="rect",
            x0=114, y0=30, x1=120, y1=50,
            line=pitch_lines
        )

        # Penalty spots

        fig.add_trace(go.Scatter(
            x=[12, 108],
            y=[40, 40],
            mode="markers",
            showlegend=False,
            marker=dict(size=5, color="white"),
            hoverinfo="skip"
        ))

        fig.update_layout(
            title="Shot Locations on the Football Pitch",
            xaxis=dict(
                range=[0, 120],
                visible=False,
                showgrid=False,
                zeroline=False
            ),
            yaxis=dict(
                range=[80, 0],
                visible=False,
                showgrid=False,
                zeroline=False,
                scaleanchor="x",
                scaleratio=1
            ),
            plot_bgcolor="#287A45",
            paper_bgcolor="#0E1117",
            font=dict(color="white"),
            height=600,
            margin=dict(l=20, r=20, t=60, b=20),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="center",
                x=0.5
            )
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.markdown(
            "⭐ **Gold stars:** Goals &nbsp;&nbsp; "
            "🔵 **Cyan circles:** Other shots",
            unsafe_allow_html=True
        )

        st.caption(
            "Hover over a marker to view the player, "
            "shot outcome and expected goals."
        )

    else:

        st.warning("No shot location data found.")


# ==================================================
# TOP GOAL SCORERS
# ==================================================

elif dashboard_section == "Top Goal Scorers":

    st.header("🏆 Top Goal Scorers")

    top_scorers = (
        filtered_stats
        .sort_values("Goals", ascending=False)
        .head(10)
    )

    if not top_scorers.empty:

        fig = px.bar(
            top_scorers.sort_values("Goals"),
            x="Goals",
            y="player",
            color="Goals",
            orientation="h",
            title="Top 10 Goal Scorers",
            color_continuous_scale="Viridis"
        )

        fig.update_layout(template="plotly_dark")

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            top_scorers[
                ["player", "team", "Goals", "Shots", "Assists", "xG"]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No player statistics available.")


# ==================================================
# TOP ASSIST PROVIDERS
# ==================================================

elif dashboard_section == "Top Assist Providers":

    st.header("🎯 Top Assist Providers")

    top_assists = (
        filtered_stats
        .sort_values("Assists", ascending=False)
        .head(10)
    )

    if not top_assists.empty:

        fig = px.bar(
            top_assists.sort_values("Assists"),
            x="Assists",
            y="player",
            color="Assists",
            orientation="h",
            title="Top 10 Assist Providers",
            color_continuous_scale="Blues"
        )

        fig.update_layout(template="plotly_dark")

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.dataframe(
            top_assists[
                ["player", "team", "Goals", "Assists", "Shots", "xG"]
            ],
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No assist data available.")


# ==================================================
# TEAM PERFORMANCE ANALYTICS
# ==================================================

elif dashboard_section == "Team Performance":

    st.header("🏟️ Team Performance Analytics")

    @st.cache_data
    def load_team_performance():

        matches = load_matches()

        records = {}

        for match in matches:

            home = match["home_team"]["home_team_name"]
            away = match["away_team"]["away_team_name"]

            home_goals = match["home_score"]
            away_goals = match["away_score"]

            for team in [home, away]:

                if team not in records:

                    records[team] = {
                        "Team": team,
                        "Matches": 0,
                        "Wins": 0,
                        "Draws": 0,
                        "Losses": 0,
                        "Goals Scored": 0,
                        "Goals Conceded": 0,
                        "Points": 0
                    }

            # Home team

            records[home]["Matches"] += 1
            records[home]["Goals Scored"] += home_goals
            records[home]["Goals Conceded"] += away_goals

            # Away team

            records[away]["Matches"] += 1
            records[away]["Goals Scored"] += away_goals
            records[away]["Goals Conceded"] += home_goals

            # Match result

            if home_goals > away_goals:

                records[home]["Wins"] += 1
                records[home]["Points"] += 3

                records[away]["Losses"] += 1

            elif away_goals > home_goals:

                records[away]["Wins"] += 1
                records[away]["Points"] += 3

                records[home]["Losses"] += 1

            else:

                records[home]["Draws"] += 1
                records[away]["Draws"] += 1

                records[home]["Points"] += 1
                records[away]["Points"] += 1

        result = pd.DataFrame(list(records.values()))

        result["Goal Difference"] = (
            result["Goals Scored"] - result["Goals Conceded"]
        )

        return result

    team_df = load_team_performance()

    # League table

    st.subheader("🏆 League Table")

    league_table = team_df.sort_values(
        ["Points", "Goal Difference", "Goals Scored"],
        ascending=False
    ).reset_index(drop=True)

    league_table.index = league_table.index + 1

    st.dataframe(
        league_table,
        use_container_width=True
    )

    # Goals comparison

    st.subheader("⚽ Goals Scored vs Goals Conceded")

    goal_comparison = team_df.melt(
        id_vars="Team",
        value_vars=["Goals Scored", "Goals Conceded"],
        var_name="Goal Type",
        value_name="Goals"
    )

    fig = px.bar(
        goal_comparison,
        x="Team",
        y="Goals",
        color="Goal Type",
        barmode="group",
        title="Team Goal Comparison",
        color_discrete_map={
            "Goals Scored": "#00D5FF",
            "Goals Conceded": "#FF4B4B"
        }
    )

    fig.update_layout(
        template="plotly_dark",
        xaxis_tickangle=-45
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Wins, draws and losses

    st.subheader("📊 Wins, Draws and Losses")

    result_comparison = team_df.melt(
        id_vars="Team",
        value_vars=["Wins", "Draws", "Losses"],
        var_name="Result",
        value_name="Count"
    )

    fig_results = px.bar(
        result_comparison,
        x="Team",
        y="Count",
        color="Result",
        barmode="stack",
        title="Wins, Draws and Losses by Team"
    )

    fig_results.update_layout(
        template="plotly_dark",
        xaxis_tickangle=-45
    )

    st.plotly_chart(
        fig_results,
        use_container_width=True
    )


# ==================================================
# PASSING NETWORK ANALYSIS
# ==================================================

elif dashboard_section == "Passing Network":

    st.header("⚽ Passing Network Analysis")

    matches = load_matches()

    match_options = {}

    for match in matches:

        home = match["home_team"]["home_team_name"]
        away = match["away_team"]["away_team_name"]
        match_id = match["match_id"]

        label = f"{home} vs {away}"

        match_options[label] = match_id

    if not match_options:

        st.warning("No matches available.")

    else:

        selected_match = st.selectbox(
            "Select Match",
            list(match_options.keys()),
            key="passing_match"
        )

        match_id = match_options[selected_match]

        event_file = DATA_DIR / f"events_{match_id}.json"

        events = load_json_file(event_file)

        teams_in_match = sorted({
            (event.get("team") or {}).get("name")
            for event in events
            if (event.get("team") or {}).get("name")
        })

        if not teams_in_match:

            st.warning("No team data available.")

        else:

            selected_team = st.selectbox(
                "Select Team",
                teams_in_match,
                key="passing_team"
            )

            # Collect completed passes

            team_passes = []

            for event in events:

                if (event.get("type") or {}).get("name") != "Pass":
                    continue

                team = (event.get("team") or {}).get("name")

                if team != selected_team:
                    continue

                pass_data = event.get("pass") or {}

                start = event.get("location")
                end = pass_data.get("end_location")

                player = (event.get("player") or {}).get("name")

                recipient = (
                    pass_data.get("recipient") or {}
                ).get("name")

                outcome = pass_data.get("outcome") or {}

                # Only completed passes

                if outcome.get("name") is not None:
                    continue

                if not start or not end:
                    continue

                if not player or not recipient:
                    continue

                team_passes.append({
                    "player": player,
                    "recipient": recipient,
                    "start_x": start[0],
                    "start_y": start[1],
                    "end_x": end[0],
                    "end_y": end[1]
                })

            if team_passes:

                # Calculate player average positions
                # using both pass starts and pass receptions.

                positions = {}

                for pass_event in team_passes:

                    passer = pass_event["player"]
                    receiver = pass_event["recipient"]

                    positions.setdefault(
                        passer, {"x": [], "y": []}
                    )

                    positions.setdefault(
                        receiver, {"x": [], "y": []}
                    )

                    positions[passer]["x"].append(
                        pass_event["start_x"]
                    )

                    positions[passer]["y"].append(
                        pass_event["start_y"]
                    )

                    positions[receiver]["x"].append(
                        pass_event["end_x"]
                    )

                    positions[receiver]["y"].append(
                        pass_event["end_y"]
                    )

                average_positions = {}

                for player, data in positions.items():

                    average_positions[player] = (
                        sum(data["x"]) / len(data["x"]),
                        sum(data["y"]) / len(data["y"])
                    )

                # Count player connections

                connections = {}

                for pass_event in team_passes:

                    passer = pass_event["player"]
                    receiver = pass_event["recipient"]

                    if passer == receiver:
                        continue

                    key = (passer, receiver)

                    connections[key] = (
                        connections.get(key, 0) + 1
                    )

                fig = go.Figure()

                # Pitch background

                fig.update_layout(
                    plot_bgcolor="#237A45",
                    paper_bgcolor="#0E1117"
                )

                pitch_line = dict(
                    color="white",
                    width=2
                )

                # Outer boundary

                fig.add_shape(
                    type="rect",
                    x0=0, y0=0, x1=120, y1=80,
                    line=pitch_line
                )

                # Halfway line

                fig.add_shape(
                    type="line",
                    x0=60, y0=0, x1=60, y1=80,
                    line=pitch_line
                )

                # Centre circle

                fig.add_shape(
                    type="circle",
                    x0=48, y0=28, x1=72, y1=52,
                    line=pitch_line
                )

                # Centre spot

                fig.add_trace(go.Scatter(
                    x=[60],
                    y=[40],
                    mode="markers",
                    marker=dict(size=5, color="white"),
                    showlegend=False,
                    hoverinfo="skip"
                ))

                # Penalty areas

                fig.add_shape(
                    type="rect",
                    x0=0, y0=18, x1=18, y1=62,
                    line=pitch_line
                )

                fig.add_shape(
                    type="rect",
                    x0=102, y0=18, x1=120, y1=62,
                    line=pitch_line
                )

                # Six-yard boxes

                fig.add_shape(
                    type="rect",
                    x0=0, y0=30, x1=6, y1=50,
                    line=pitch_line
                )

                fig.add_shape(
                    type="rect",
                    x0=114, y0=30, x1=120, y1=50,
                    line=pitch_line
                )

                # Penalty spots

                fig.add_trace(go.Scatter(
                    x=[12, 108],
                    y=[40, 40],
                    mode="markers",
                    marker=dict(size=5, color="white"),
                    showlegend=False,
                    hoverinfo="skip"
                ))

                # Penalty arcs

                fig.add_shape(
                    type="path",
                    path="M 18,31 A 12,12 0 0 1 18,49",
                    line=pitch_line
                )

                fig.add_shape(
                    type="path",
                    path="M 102,31 A 12,12 0 0 0 102,49",
                    line=pitch_line
                )

                # Corner arcs

                for path in [
                    "M 0,3 A 3,3 0 0 1 3,0",
                    "M 117,0 A 3,3 0 0 1 120,3",
                    "M 0,77 A 3,3 0 0 0 3,80",
                    "M 117,80 A 3,3 0 0 0 120,77"
                ]:

                    fig.add_shape(
                        type="path",
                        path=path,
                        line=pitch_line
                    )

                # Draw passing connections

                for (passer, receiver), count in connections.items():

                    if (
                        passer not in average_positions
                        or receiver not in average_positions
                    ):
                        continue

                    x1, y1 = average_positions[passer]
                    x2, y2 = average_positions[receiver]

                    fig.add_trace(go.Scatter(
                        x=[x1, x2],
                        y=[y1, y2],
                        mode="lines",
                        line=dict(
                            color="#00D5FF",
                            width=1 + count * 0.3
                        ),
                        opacity=0.6,
                        hovertemplate=(
                            f"{passer} → {receiver}<br>"
                            f"Completed passes: {count}"
                            "<extra></extra>"
                        ),
                        showlegend=False
                    ))

                # Draw players

                player_names = list(average_positions.keys())

                player_x = [
                    average_positions[p][0]
                    for p in player_names
                ]

                player_y = [
                    average_positions[p][1]
                    for p in player_names
                ]

                fig.add_trace(go.Scatter(
                    x=player_x,
                    y=player_y,
                    mode="markers+text",
                    text=player_names,
                    textposition="top center",
                    marker=dict(
                        size=14,
                        color="gold",
                        line=dict(color="white", width=1)
                    ),
                    name="Players",
                    hovertemplate="%{text}<extra></extra>"
                ))

                fig.update_layout(
                    title=f"Passing Network - {selected_team}",
                    xaxis=dict(
                        range=[-2, 122],
                        visible=False,
                        fixedrange=True
                    ),
                    yaxis=dict(
                        range=[82, -2],
                        visible=False,
                        fixedrange=True
                    ),
                    font=dict(color="white"),
                    height=650,
                    margin=dict(l=10, r=10, t=60, b=10)
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.metric(
                    "Completed Passes",
                    len(team_passes)
                )

                st.caption(
                    "Lines represent completed passes between players. "
                    "Line thickness increases with pass frequency."
                )

            else:

                st.warning(
                    "No completed passes with recorded recipients "
                    "are available for this team in this match."
                )


# ==================================================
# PLAYER PERFORMANCE COMPARISON
# ==================================================

elif dashboard_section == "Player Comparison":

    st.header("📊 Player Performance Comparison")

    @st.cache_data
    def load_comparison_stats():

        stats = {}

        event_files = sorted(DATA_DIR.glob("events_*.json"))

        for file_path in event_files:

            events = load_json_file(file_path)

            for event in events:

                player_info = event.get("player") or {}
                player = player_info.get("name")

                team_info = event.get("team") or {}
                team = team_info.get("name")

                if not player or not team:
                    continue

                key = (player, team)

                if key not in stats:

                    stats[key] = {
                        "Player": player,
                        "Team": team,
                        "Goals": 0,
                        "Assists": 0,
                        "Shots": 0,
                        "xG": 0.0,
                        "Total Passes": 0,
                        "Completed Passes": 0
                    }

                event_type = (
                    event.get("type") or {}
                ).get("name")

                if event_type == "Shot":

                    shot = event.get("shot") or {}

                    stats[key]["Shots"] += 1

                    stats[key]["xG"] += (
                        shot.get("statsbomb_xg") or 0
                    )

                    outcome = (
                        shot.get("outcome") or {}
                    ).get("name")

                    if outcome == "Goal":
                        stats[key]["Goals"] += 1

                elif event_type == "Pass":

                    pass_data = event.get("pass") or {}

                    stats[key]["Total Passes"] += 1

                    if pass_data.get("outcome") is None:
                        stats[key]["Completed Passes"] += 1

                    if pass_data.get("goal_assist"):
                        stats[key]["Assists"] += 1

        return pd.DataFrame(list(stats.values()))

    comparison_df = load_comparison_stats()

    if not comparison_df.empty:

        # Identify players using both name and team

        comparison_df["Player Option"] = (
            comparison_df["Player"]
            + " — "
            + comparison_df["Team"]
        )

        player_options = sorted(
            comparison_df["Player Option"].unique()
        )

        if len(player_options) >= 2:

            col1, col2 = st.columns(2)

            with col1:

                player1_option = st.selectbox(
                    "Select First Player",
                    player_options,
                    key="compare_player1"
                )

            with col2:

                player2_option = st.selectbox(
                    "Select Second Player",
                    player_options,
                    index=1,
                    key="compare_player2"
                )

            if player1_option == player2_option:

                st.warning(
                    "Please select two different players."
                )

            else:

                p1 = comparison_df[
                    comparison_df["Player Option"] == player1_option
                ].iloc[0]

                p2 = comparison_df[
                    comparison_df["Player Option"] == player2_option
                ].iloc[0]

                metrics = [
                    "Goals",
                    "Assists",
                    "Shots",
                    "xG",
                    "Total Passes",
                    "Completed Passes"
                ]

                values1 = [
                    float(p1[m]) for m in metrics
                ]

                values2 = [
                    float(p2[m]) for m in metrics
                ]

                # Normalize values

                max_values = [
                    max(values1[i], values2[i], 1)
                    for i in range(len(metrics))
                ]

                normalized1 = [
                    values1[i] / max_values[i] * 100
                    for i in range(len(metrics))
                ]

                normalized2 = [
                    values2[i] / max_values[i] * 100
                    for i in range(len(metrics))
                ]

                fig = go.Figure()

                fig.add_trace(go.Scatterpolar(
                    r=normalized1 + [normalized1[0]],
                    theta=metrics + [metrics[0]],
                    fill="toself",
                    name=p1["Player"]
                ))

                fig.add_trace(go.Scatterpolar(
                    r=normalized2 + [normalized2[0]],
                    theta=metrics + [metrics[0]],
                    fill="toself",
                    name=p2["Player"]
                ))

                fig.update_layout(
                    title="Player Performance Radar Comparison",
                    polar=dict(
                        radialaxis=dict(
                            visible=True,
                            range=[0, 100]
                        )
                    ),
                    template="plotly_dark",
                    height=600
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                # Detailed comparison table

                st.subheader("Detailed Statistics")

                comparison_table = pd.DataFrame({
                    "Metric": metrics,
                    player1_option: values1,
                    player2_option: values2
                })

                st.dataframe(
                    comparison_table,
                    use_container_width=True,
                    hide_index=True
                )

                st.caption(
                    "Radar values are normalized between the two "
                    "selected players. Statistics are aggregated "
                    "across the loaded 2015/16 Premier League matches."
                )

        else:

            st.warning(
                "Not enough players available for comparison."
            )

    else:

        st.warning("No player statistics found.")


# ==================================================
# MATCH ANALYSIS DASHBOARD
# ==================================================

elif dashboard_section == "Match Analysis":

    st.header("⚽ Match Analysis Dashboard")

    match_data = load_matches()

    match_options = {}

    for match in match_data:

        home = match["home_team"]["home_team_name"]
        away = match["away_team"]["away_team_name"]

        score = f"{match['home_score']} - {match['away_score']}"

        label = f"{home} {score} {away}"

        match_options[label] = match["match_id"]

    if not match_options:

        st.warning("No matches available.")

    else:

        selected_match_label = st.selectbox(
            "Choose a Match",
            list(match_options.keys()),
            key="match_analysis_selector"
        )

        selected_match_id = match_options[selected_match_label]

        event_path = DATA_DIR / f"events_{selected_match_id}.json"

        match_events = load_json_file(event_path)

        selected_match_info = next(
            m for m in match_data
            if m["match_id"] == selected_match_id
        )

        home_team = (
            selected_match_info["home_team"]["home_team_name"]
        )

        away_team = (
            selected_match_info["away_team"]["away_team_name"]
        )

        # Initialize statistics

        team_stats = {
            home_team: {
                "Goals": 0,
                "Shots": 0,
                "Passes": 0,
                "Completed Passes": 0,
                "Events": 0
            },
            away_team: {
                "Goals": 0,
                "Shots": 0,
                "Passes": 0,
                "Completed Passes": 0,
                "Events": 0
            }
        }

        goal_timeline = []
        shot_timeline = []

        # Process match events

        for event in match_events:

            event_type = (
                event.get("type") or {}
            ).get("name")

            team = (
                event.get("team") or {}
            ).get("name")

            if team not in team_stats:
                continue

            minute = event.get("minute", 0)

            team_stats[team]["Events"] += 1

            # Own goals

            if event_type == "Own Goal For":

                team_stats[team]["Goals"] += 1

                goal_timeline.append({
                    "Minute": minute,
                    "Team": team,
                    "Event": "Own Goal",
                    "Player": (
                        (event.get("player") or {}).get("name")
                        or "Not recorded"
                    )
                })

            # Shots and normal goals

            if event_type == "Shot":

                team_stats[team]["Shots"] += 1

                shot = event.get("shot") or {}

                outcome = (
                    shot.get("outcome") or {}
                ).get("name")

                if outcome == "Goal":

                    team_stats[team]["Goals"] += 1

                    goal_timeline.append({
                        "Minute": minute,
                        "Team": team,
                        "Event": "Goal",
                        "Player": (
                            (event.get("player") or {}).get("name")
                            or "Not recorded"
                        )
                    })

                else:

                    shot_timeline.append({
                        "Minute": minute,
                        "Team": team,
                        "Event": "Shot"
                    })

            # Passes

            elif event_type == "Pass":

                team_stats[team]["Passes"] += 1

                pass_data = event.get("pass") or {}

                if pass_data.get("outcome") is None:

                    team_stats[team]["Completed Passes"] += 1

        # Official match score

        home_score = selected_match_info["home_score"]
        away_score = selected_match_info["away_score"]

        # Professional scoreboard

        st.subheader("🏆 Full-Time Match Result")

        score_col1, score_col2, score_col3 = st.columns([2, 1, 2])

        with score_col1:

            st.markdown(
                f"<h2 style='text-align:center'>{home_team}</h2>",
                unsafe_allow_html=True
            )

        with score_col2:

            st.markdown(
                f"""
                <div style="text-align:center; background:#202B3C;
                            padding:15px; border-radius:12px;">
                    <h1 style="color:#FFD700;margin:0">
                        {home_score} - {away_score}
                    </h1>
                    <p style="color:white;margin:0">FULL TIME</p>
                </div>
                """,
                unsafe_allow_html=True
            )

        with score_col3:

            st.markdown(
                f"<h2 style='text-align:center'>{away_team}</h2>",
                unsafe_allow_html=True
            )

        st.divider()

        # Goal Scoring Summary

        st.subheader("⚽ Goal Scorers")

        if goal_timeline:

            for goal in sorted(
                goal_timeline,
                key=lambda x: x["Minute"]
            ):

                with st.container(border=True):

                    col1, col2, col3 = st.columns([2, 2, 1])

                    with col1:
                        st.markdown(f"**⚽ {goal['Player']}**")

                    with col2:
                        st.write(goal["Team"])

                    with col3:

                        if goal["Event"] == "Own Goal":

                            st.markdown(
                                f"🔴 **{goal['Minute']}' OG**"
                            )

                        else:

                            st.markdown(
                                f"🟡 **{goal['Minute']}'**"
                            )

        else:

            st.info("No goals recorded in this match.")

        # Home vs Away Comparison

        st.subheader("📊 Home vs Away Statistics")

        comparison_metrics = [
            "Goals",
            "Shots",
            "Passes",
            "Completed Passes"
        ]

        comparison_df = pd.DataFrame({
            "Statistic": comparison_metrics,

            home_team: [
                team_stats[home_team][metric]
                for metric in comparison_metrics
            ],

            away_team: [
                team_stats[away_team][metric]
                for metric in comparison_metrics
            ]
        })

        comparison_chart_df = comparison_df.melt(
            id_vars="Statistic",
            var_name="Team",
            value_name="Value"
        )

        fig_comparison = px.bar(
            comparison_chart_df,
            x="Statistic",
            y="Value",
            color="Team",
            barmode="group",
            text_auto=True,
            title="Team Performance Comparison"
        )

        fig_comparison.update_layout(
            template="plotly_dark",
            xaxis_title="Match Statistics",
            yaxis_title="Value",
            legend_title="Teams"
        )

        st.plotly_chart(
            fig_comparison,
            use_container_width=True
        )

        # Pass Accuracy

        home_passes = team_stats[home_team]["Passes"]
        away_passes = team_stats[away_team]["Passes"]

        home_accuracy = (
            team_stats[home_team]["Completed Passes"]
            / home_passes * 100
            if home_passes else 0
        )

        away_accuracy = (
            team_stats[away_team]["Completed Passes"]
            / away_passes * 100
            if away_passes else 0
        )

        st.subheader("🎯 Pass Accuracy")

        col1, col2 = st.columns(2)

        with col1:

            st.metric(
                f"🏠 {home_team}",
                f"{home_accuracy:.1f}%"
            )

            st.progress(int(home_accuracy))

        with col2:

            st.metric(
                f"✈️ {away_team}",
                f"{away_accuracy:.1f}%"
            )

            st.progress(int(away_accuracy))

        # Recorded Event Share

        st.subheader("📈 Recorded Event Share")

        total_events = (
            team_stats[home_team]["Events"]
            + team_stats[away_team]["Events"]
        )

        if total_events:

            home_share = (
                team_stats[home_team]["Events"]
                / total_events * 100
            )

            away_share = (
                team_stats[away_team]["Events"]
                / total_events * 100
            )

            st.caption(
                "Share of recorded events attributed to each team. "
                "This is not official possession percentage."
            )

            col1, col2 = st.columns(2)

            with col1:

                st.metric(
                    f"🏠 {home_team}",
                    f"{home_share:.1f}%"
                )

            with col2:

                st.metric(
                    f"✈️ {away_team}",
                    f"{away_share:.1f}%"
                )

            event_share_df = pd.DataFrame({
                "Team": [home_team, away_team],
                "Event Share (%)": [home_share, away_share]
            })

            fig_share = px.bar(
                event_share_df,
                x="Team",
                y="Event Share (%)",
                color="Team",
                title="Share of Recorded Match Events",
                text_auto=".1f"
            )

            fig_share.update_layout(template="plotly_dark")

            st.plotly_chart(
                fig_share,
                use_container_width=True
            )

        # Shot Comparison

        st.subheader("🎯 Shot Comparison")

        shot_df = pd.DataFrame({
            "Team": [home_team, away_team],

            "Shots": [
                team_stats[home_team]["Shots"],
                team_stats[away_team]["Shots"]
            ]
        })

        fig_shots = px.bar(
            shot_df,
            x="Team",
            y="Shots",
            color="Team",
            title="Total Shots by Team",
            text_auto=True
        )

        fig_shots.update_layout(template="plotly_dark")

        st.plotly_chart(
            fig_shots,
            use_container_width=True
        )

        # Match Timeline

        st.subheader("⚽ Match Timeline")

        timeline_data = []

        for goal in goal_timeline:

            timeline_data.append({
                "Minute": goal["Minute"],
                "Team": goal["Team"],
                "Event": goal["Event"],
                "Player": goal["Player"]
            })

        for shot in shot_timeline:

            timeline_data.append({
                "Minute": shot["Minute"],
                "Team": shot["Team"],
                "Event": "Shot",
                "Player": "Not recorded"
            })

        if timeline_data:

            timeline_df = pd.DataFrame(timeline_data)

            timeline_df = timeline_df.sort_values("Minute")

            fig_timeline = px.scatter(
                timeline_df,
                x="Minute",
                y="Team",
                color="Event",
                symbol="Event",
                hover_data=[
                    "Player",
                    "Event",
                    "Team",
                    "Minute"
                ],
                title="Match Events Timeline",
                color_discrete_map={
                    "Goal": "#FFD700",
                    "Own Goal": "#FF3333",
                    "Shot": "#00BFFF"
                },
                symbol_map={
                    "Goal": "star",
                    "Own Goal": "star",
                    "Shot": "circle"
                },
                category_orders={
                    "Event": ["Goal", "Own Goal", "Shot"]
                }
            )

            fig_timeline.update_traces(
                marker=dict(
                    size=16,
                    line=dict(width=1, color="white")
                )
            )

            fig_timeline.update_layout(
                template="plotly_dark",
                height=450,
                xaxis_title="Match Minute",
                yaxis_title="Team",
                legend_title="Event Type",
                hovermode="closest",
                xaxis=dict(
                    showgrid=True,
                    gridcolor="rgba(255,255,255,0.15)",
                    range=[0, 100]
                )
            )

            fig_timeline.add_vline(
                x=45,
                line_dash="dash",
                line_color="white",
                opacity=0.5,
                annotation_text="Half Time"
            )

            st.plotly_chart(
                fig_timeline,
                use_container_width=True
            )

            st.caption(
                "⭐ Gold = Goal | 🔴 Red = Own Goal | "
                "🔵 Blue = Other Shot"
            )

        else:

            st.info("No match events available.")

        # Automatic Match Insights

        st.subheader("🧠 Match Insights")

        goal_difference = abs(home_score - away_score)

        if home_score > away_score:

            result_text = f"🏆 {home_team} won the match!"

        elif away_score > home_score:

            result_text = f"🏆 {away_team} won the match!"

        else:

            result_text = "🤝 The match ended in a draw!"

        st.success(result_text)

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Goal Difference",
                goal_difference
            )

        with col2:

            st.metric(
                "Total Goals",
                home_score + away_score
            )

        with col3:

            if home_accuracy > away_accuracy:
                higher_accuracy = home_team

            elif away_accuracy > home_accuracy:
                higher_accuracy = away_team

            else:
                higher_accuracy = "Equal"

            st.metric(
                "Higher Pass Accuracy",
                higher_accuracy
            )

        if (
            team_stats[home_team]["Shots"]
            > team_stats[away_team]["Shots"]
        ):

            st.info(f"🎯 {home_team} recorded more shots.")

        elif (
            team_stats[away_team]["Shots"]
            > team_stats[home_team]["Shots"]
        ):

            st.info(f"🎯 {away_team} recorded more shots.")

        else:

            st.info(
                "🎯 Both teams recorded the same number of shots."
            )


# ==================================================
# SEASON HIGHLIGHTS
# ==================================================

elif dashboard_section == "Season Highlights":

    st.title("⚽ Premier League 2015/16")

    st.subheader("📸 Season Highlights Gallery")

    st.markdown(
        "Relive some memorable moments from the historic season."
    )

    # Leicester City Champions

    st.subheader("🏆 Leicester City – Champions 2015/16")

    st.image(
        "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8c/LCFC_lift_the_Premier_League_Trophy_%2826943755296%29.jpg/1280px-LCFC_lift_the_Premier_League_Trophy_%2826943755296%29.jpg",
        caption="Leicester City lift the Premier League trophy – 7 May 2016",
        use_container_width=True
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.image(
            "https://upload.wikimedia.org/wikipedia/commons/7/70/Jamie_Vardy_08_sierpnia_2015.jpg",
            caption="Jamie Vardy – Leicester vs Sunderland, August 2015",
            use_container_width=True
        )

    with col2:

        st.image(
            "https://commons.wikimedia.org/wiki/Special:FilePath/Leicester_City_v_West_Ham_United_April_2016.jpeg",
            caption="Leicester vs West Ham – 17 April 2016",
            use_container_width=True
        )

    st.divider()

    st.caption(
        "Photo credits: Peter Woodentop, Pioeb and Egghead06 "
        "| Wikimedia Commons | CC BY-SA licences"
    )

    st.success("The unforgettable 2015/16 season!")


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "Football Analytics Dashboard | "
    "Data Source: StatsBomb Open Data | "
    "Premier League 2015/16"
)
