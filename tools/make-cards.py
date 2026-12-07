#!/usr/bin/env python3
"""Build the two stat cards that sit in the profile README.

github-readme-stats and github-readme-activity-graph are shared public
instances, they rate limit (and one of them started asking for money) so the
images randomly turn into broken icons. The cards are generated here instead
and committed, which means they always load, no third party involved.

Needs the `gh` cli logged in. Run it from the repo root:

    python3 tools/make-cards.py
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import subprocess
import sys

USER = 'ParsaPRF'
ASSETS = pathlib.Path(__file__).resolve().parent.parent / 'assets'

# tokyonight, the same palette the rest of the README widgets use
BG = '#1a1b27'
BORDER = '#2f334d'
TITLE = '#c0caf5'
TEXT = '#a9b1d6'
MUTED = '#565f89'
BLUE = '#7aa2f7'
ACCENT = '#36BCF7'

CONTRIBUTIONS_QUERY = """
{
  viewer {
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def gh(*args: str) -> str:
    out = subprocess.run(['gh', *args], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f'gh {" ".join(args)} failed:\n{out.stderr.strip()}')
    return out.stdout


def collect() -> dict:
    user = json.loads(gh('api', f'/users/{USER}'))
    repos = json.loads(gh('api', f'/users/{USER}/repos?per_page=100&type=owner'))
    graph = json.loads(gh('api', 'graphql', '-f', f'query={CONTRIBUTIONS_QUERY}'))
    contrib = graph['data']['viewer']['contributionsCollection']

    days = []
    for week in contrib['contributionCalendar']['weeks']:
        days.extend(week['contributionDays'])

    counts = [day['contributionCount'] for day in days]

    return {
        'stars': sum(repo.get('stargazers_count', 0) for repo in repos),
        'followers': user['followers'],
        'repos': user['public_repos'],
        'since': user['created_at'][:4],
        'commits': contrib['totalCommitContributions'],
        'contributed_to': contrib['totalRepositoriesWithContributedCommits'],
        'active_days': sum(1 for count in counts if count > 0),
        'best_day': max(counts) if counts else 0,
        'total': contrib['contributionCalendar']['totalContributions'],
        'days': days,
    }


def esc(value: object) -> str:
    return (str(value).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def stat_card(data: dict) -> str:
    rows = [
        ('Total Stars', data['stars']),
        ('Commits · last year', data['commits']),
        ('Contributed to', data['contributed_to']),
        ('Repositories', data['repos']),
        ('Active days', data['active_days']),
        ('Best day', data['best_day']),
        ('Followers', data['followers']),
        ('Member since', data['since']),
    ]

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="200" '
        'viewBox="0 0 500 200" role="img" aria-label="GitHub stats for ' + USER + '">',
        f'<rect x="0.5" y="0.5" width="499" height="199" rx="8" fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="250" y="34" fill="{TITLE}" font-family="Segoe UI,Ubuntu,sans-serif" '
        f'font-size="17" font-weight="600" text-anchor="middle">{esc(USER)}\'s GitHub Stats</text>',
    ]

    for index, (label, value) in enumerate(rows):
        column = index // 4
        row = index % 4
        x = 35 + column * 230
        y = 76 + row * 29
        parts.append(
            f'<text x="{x}" y="{y}" fill="{TEXT}" font-family="Segoe UI,Ubuntu,sans-serif" '
            f'font-size="13">{esc(label)}:</text>'
        )
        parts.append(
            f'<text x="{x + 200}" y="{y}" fill="{TITLE}" font-family="Segoe UI,Ubuntu,sans-serif" '
            f'font-size="13" font-weight="700" text-anchor="end">{esc(value)}</text>'
        )

    stamp = dt.date.today().isoformat()
    parts.append(
        f'<text x="465" y="188" fill="{MUTED}" font-family="Segoe UI,Ubuntu,sans-serif" '
        f'font-size="9" text-anchor="end">updated {stamp}</text>'
    )
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


def activity_card(data: dict) -> str:
    days = data['days']
    width, height = 1000, 240
    left, right, top, bottom = 46, 976, 58, 198
    plot_w = right - left
    plot_h = bottom - top

    counts = [day['contributionCount'] for day in days]
    peak = max(counts) if counts else 0
    peak = max(peak, 1)

    def x_at(index: int) -> float:
        if len(days) <= 1:
            return float(left)
        return left + index * (plot_w / (len(days) - 1))

    def y_at(count: int) -> float:
        return bottom - (count / peak) * plot_h

    points = [(x_at(i), y_at(c)) for i, c in enumerate(counts)]
    line = ' '.join(f'{x:.1f},{y:.1f}' for x, y in points)
    area = f'{left},{bottom} ' + line + f' {right},{bottom}'

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Contribution activity for {USER}">',
        '<defs>',
        f'<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">',
        f'<stop offset="0%" stop-color="{ACCENT}" stop-opacity="0.55"/>',
        f'<stop offset="100%" stop-color="{ACCENT}" stop-opacity="0.02"/>',
        '</linearGradient>',
        '</defs>',
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="8" '
        f'fill="{BG}" stroke="{BORDER}"/>',
        f'<text x="26" y="34" fill="{TITLE}" font-family="Segoe UI,Ubuntu,sans-serif" '
        f'font-size="15" font-weight="600">Contribution Activity</text>',
        f'<text x="{right - 20}" y="34" fill="{TEXT}" font-family="Segoe UI,Ubuntu,sans-serif" '
        f'font-size="12" text-anchor="end">{data["total"]} contributions in the last year</text>',
    ]

    # horizontal grid lines with a value on the left
    for step in range(5):
        value = round(peak * step / 4)
        y = bottom - plot_h * step / 4
        parts.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{right}" y2="{y:.1f}" '
            f'stroke="{BORDER}" stroke-width="1" stroke-dasharray="4 4"/>'
        )
        parts.append(
            f'<text x="{left - 10}" y="{y + 4:.1f}" fill="{MUTED}" '
            f'font-family="Segoe UI,Ubuntu,sans-serif" font-size="10" text-anchor="end">{value}</text>'
        )

    parts.append(f'<polygon points="{area}" fill="url(#fill)"/>')
    parts.append(
        f'<polyline points="{line}" fill="none" stroke="{BLUE}" stroke-width="2" '
        f'stroke-linejoin="round" stroke-linecap="round"/>'
    )

    # a tick whenever the month changes, plus the last day
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
              'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    previous = None
    for index, day in enumerate(days):
        date = dt.date.fromisoformat(day['date'])
        if previous is not None and date.month != previous.month:
            x = x_at(index)
            parts.append(
                f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{bottom}" '
                f'stroke="{BORDER}" stroke-width="1"/>'
            )
            parts.append(
                f'<text x="{x:.1f}" y="{bottom + 20}" fill="{MUTED}" '
                f'font-family="Segoe UI,Ubuntu,sans-serif" font-size="10" '
                f'text-anchor="middle">{months[date.month - 1]}</text>'
            )
        previous = date

    stamp = dt.date.today().isoformat()
    parts.append(
        f'<text x="{right - 20}" y="{height - 14}" fill="{MUTED}" '
        f'font-family="Segoe UI,Ubuntu,sans-serif" font-size="9" text-anchor="end">'
        f'peak {peak}/day · updated {stamp}</text>'
    )
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


def main() -> int:
    data = collect()
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / 'stats.svg').write_text(stat_card(data), encoding='utf-8')
    (ASSETS / 'activity.svg').write_text(activity_card(data), encoding='utf-8')
    print(f'assets/stats.svg    stars={data["stars"]} commits={data["commits"]} '
          f'active_days={data["active_days"]} best_day={data["best_day"]}')
    print(f'assets/activity.svg {len(data["days"])} days, '
          f'{data["total"]} contributions')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
