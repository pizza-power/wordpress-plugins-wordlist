"""Render the plugin-count history as a static SVG line chart (standard library only)."""
import math
from datetime import date

TITLE = "Plugins in the WordPress SVN repository"
SUBTITLE = "Total entries in plugins.txt, by day"

WIDTH, HEIGHT = 720, 320
LEFT, RIGHT, TOP, BOTTOM = 44, 80, 56, 32
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# One set of colours per GitHub theme. The background stays transparent;
# "surface" is only the ring that lifts the end dot off the line.
THEMES = {
    "light": {"surface": "#ffffff", "text": "#191919", "muted": "#666666", "grid": "#e7e7e7", "line": "#257de0"},
    "dark": {"surface": "#0d1117", "text": "#efefef", "muted": "#9c9c9c", "grid": "#303030", "line": "#338ced"},
}


def summarize(history):
    """One sentence describing the chart, for alt text."""
    (first_day, first_count), (last_day, last_count) = history[0], history[-1]
    return (
        f"Line chart of total plugins, from {first_count:,} on {first_day} "
        f"to {last_count:,} on {last_day}."
    )


def _y_ticks(lowest, highest, target=4):
    """Round the value range out to clean tick values (steps of 1, 2 or 5 x 10^n)."""
    raw = max(highest - lowest, 1) / target
    magnitude = 10 ** math.floor(math.log10(raw))
    step = next(m * magnitude for m in (1, 2, 5, 10) if raw <= m * magnitude)
    step = max(1, int(step))
    first = lowest // step * step
    last = max(-(-highest // step) * step, first + step)
    return list(range(first, last + 1, step)), step


def _month_ticks(first_day, last_day, plot_width):
    """Month-start ticks, thinned so their labels stay at least ~56px apart."""
    days = max((last_day - first_day).days, 1)
    px_per_month = plot_width / (days / 30.44)
    every = next((k for k in (1, 2, 3, 6, 12, 24, 60, 120) if px_per_month * k >= 56), 120)
    ticks = []
    year, month = first_day.year, first_day.month
    while (year, month) <= (last_day.year, last_day.month):
        tick = date(year, month, 1)
        # Counting months from year 0 keeps every spacing aligned to January.
        if tick >= first_day and (year * 12 + month - 1) % every == 0:
            ticks.append(tick)
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return ticks, every


def render_chart(history, theme="light"):
    """history: list of (ISO date string, count), oldest first. Returns SVG text."""
    c = THEMES[theme]
    points = [(date.fromisoformat(day), count) for day, count in history]
    first_day, last_day = points[0][0], points[-1][0]
    span_days = max((last_day - first_day).days, 1)
    plot_width, plot_height = WIDTH - LEFT - RIGHT, HEIGHT - TOP - BOTTOM
    plot_right, plot_bottom = WIDTH - RIGHT, HEIGHT - BOTTOM

    counts = [count for _, count in points]
    y_ticks, step = _y_ticks(min(counts), max(counts))
    y_low, y_high = y_ticks[0], y_ticks[-1]
    x_ticks, every = _month_ticks(first_day, last_day, plot_width)

    def x(day):
        return LEFT + (day - first_day).days / span_days * plot_width

    def y(value):
        return TOP + (y_high - value) / (y_high - y_low) * plot_height

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'width="{WIDTH}" height="{HEIGHT}" role="img" aria-labelledby="title desc" '
        f'font-family="{FONT}">',
        f'<title id="title">{TITLE}</title>',
        f'<desc id="desc">{summarize(history)}</desc>',
        f'<text x="0" y="18" font-size="15" font-weight="600" fill="{c["text"]}">{TITLE}</text>',
        f'<text x="0" y="38" font-size="12" fill="{c["muted"]}">{SUBTITLE}</text>',
    ]

    # Horizontal gridlines with compact value labels (110K) when ticks are whole thousands.
    for tick in y_ticks:
        line_y = round(y(tick)) + 0.5
        label = f"{tick // 1000:,}K" if step % 1000 == 0 else f"{tick:,}"
        out.append(
            f'<line x1="{LEFT}" x2="{plot_right}" y1="{line_y}" y2="{line_y}" '
            f'stroke="{c["grid"]}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{LEFT - 8}" y="{line_y + 4}" font-size="12" text-anchor="end" '
            f'fill="{c["muted"]}">{label}</text>'
        )

    # Month ticks; the year is spelled out on the first tick and on each January.
    for index, tick in enumerate(x_ticks):
        if every >= 12:
            label = str(tick.year)
        elif index == 0 or tick.month == 1:
            label = f"{MONTHS[tick.month - 1]} {tick.year}"
        else:
            label = MONTHS[tick.month - 1]
        tick_x = round(x(tick)) + 0.5
        out.append(
            f'<line x1="{tick_x}" x2="{tick_x}" y1="{plot_bottom}" y2="{plot_bottom + 5}" '
            f'stroke="{c["grid"]}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{tick_x}" y="{HEIGHT - 9}" font-size="12" text-anchor="middle" '
            f'fill="{c["muted"]}">{label}</text>'
        )

    path = " ".join(f"{x(day):.1f},{y(count):.1f}" for day, count in points)
    out.append(
        f'<polyline points="{path}" fill="none" stroke="{c["line"]}" stroke-width="2" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
    )

    # End dot with the latest value beside it.
    end_x, end_y = x(last_day), y(counts[-1])
    out.append(f'<circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="6" fill="{c["surface"]}"/>')
    out.append(f'<circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="4" fill="{c["line"]}"/>')
    out.append(
        f'<text x="{end_x + 11:.1f}" y="{end_y + 4.5:.1f}" font-size="13" font-weight="600" '
        f'fill="{c["text"]}">{counts[-1]:,}</text>'
    )

    out.append("</svg>")
    return "\n".join(out) + "\n"
