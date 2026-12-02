"""Compact policy comparison figures."""

from pathlib import Path

import matplotlib.pyplot as plt
import seaborn as sns


def save_policy_plot(daily, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    grid = sns.relplot(data=daily, x="day", y="I", hue="policy", col="policy",
                       kind="line", col_wrap=2, facet_kws={"sharey": False},
                       height=3.3, aspect=1.25)
    grid.set_axis_labels("Day", "Currently infectious people")
    grid.set_titles("Policy: {col_name}")
    grid.fig.suptitle("Synthetic SEIR policy comparison", y=1.04)
    grid.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(grid.fig)
