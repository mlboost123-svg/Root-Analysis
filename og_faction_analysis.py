from pathlib import Path
import pandas as pd
import ast
import seaborn as sns
import math
import matplotlib.pyplot as plt

#import data from matches.csv
matches_path = Path(__file__).with_name("matches.csv")
matches = pd.read_csv(matches_path)

og_factions = {"cats", "birds", "alliance",
                "vb_thief", "vb_tinker", "vb_ranger"}

def only_og_factions(participants_txt):
    partcipants = ast.literal_eval(participants_txt)
    factions = {player["faction"] for player in partcipants}
    return bool(factions) and all(faction in og_factions for 
                                  faction in factions)
og_matches = matches[matches["participants"].apply(only_og_factions)].copy()

participant_rows = []
for participants_text in og_matches["participants"].dropna():
    participant_rows.extend(ast.literal_eval(participants_text))

participant_df = pd.DataFrame(participant_rows)
participant_df["tournament_score"] = pd.to_numeric(
    participant_df["tournament_score"]
)

wins_by_faction = (
    participant_df.groupby("faction")["tournament_score"]
    .sum()
    .sort_values(ascending=False)
)
wins_rounded = wins_by_faction.apply(math.ceil)
win_percentages = wins_rounded / wins_rounded.sum() * 100
vagabond_mask = win_percentages.index.str.startswith("vb_")
win_percentages.loc["Vagabond"] = win_percentages.loc[vagabond_mask].sum()

faction_colors = {
    "cats": "#C99C13",
    "birds": "#1E90FF",
    "alliance": "#32CD32",
    "Vagabond": "#75636C",
    "vb_thief": "#8B0000",
    "vb_tinker": "#FF0051",
    "vb_ranger": "#073207",
}
ax = sns.barplot(x=win_percentages.index, y=win_percentages,
                  hue=win_percentages.index,
                  palette=faction_colors)
ax.set(xlabel="Faction", ylabel="Win Percentage")
plt.show()
