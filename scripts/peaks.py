"""Render the public GitHub calendar as an alpine relief in a standalone SVG."""
from datetime import date, timedelta
from html.parser import HTMLParser
from math import sqrt
from pathlib import Path
from random import Random
import re
from urllib.request import Request, urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.totals, self.key = {}, {}, None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == 'td' and 'data-date' in values:
            self.cells[values['id']] = date.fromisoformat(values['data-date'])
        elif tag == 'tool-tip':
            self.key = values.get('for')

    def handle_data(self, data):
        if self.key and (match := re.match(r'(No|[0-9,]+) contributions? on ', data.strip())):
            self.totals[self.key] = int(match[1].replace(',', '').replace('No', '0'))

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.key = None

    def days(self):
        items = sorted((day, self.totals[key]) for key, day in self.cells.items())
        if not 364 <= len(items) <= 373 or any(
            b[0] - a[0] != timedelta(days=1) for a, b in zip(items, items[1:])
        ):
            raise ValueError('Public calendar incomplete. Keeping the previous graph.')
        return items


def render(days):
    rng = Random(23)
    start, end = days[0][0], days[-1][0]
    total = sum(n for _, n in days)
    active = sum(n > 0 for _, n in days)
    highest = max(n for _, n in days)
    out = [f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 488" width="1200" height="488" role="img" aria-labelledby="title desc">
<title id="title">Contribution peaks · Goral Chawla</title>
<desc id="desc">{start} to {end}. {total} GitHub contributions on {active} days. Peak {highest} in a day. Each week forms one column and height follows the square root of the daily count.</desc>
<defs>
<linearGradient id="sky" x2="0" y2="1"><stop stop-color="#091827"/><stop offset=".54" stop-color="#34495a"/><stop offset="1" stop-color="#0a1724"/></linearGradient>
<radialGradient id="light"><stop stop-color="#ffce77"/><stop offset=".23" stop-color="#eb8554" stop-opacity=".9"/><stop offset=".73" stop-color="#b85b54" stop-opacity=".35"/><stop offset="1" stop-color="#b85b54" stop-opacity="0"/></radialGradient>
<linearGradient id="rock" x2=".96" y2=".18"><stop stop-color="#17293c"/><stop offset="1" stop-color="#263e52"/></linearGradient>
<linearGradient id="ground" x2="0" y2="1"><stop stop-color="#132636"/><stop offset="1" stop-color="#091723"/></linearGradient>
<clipPath id="frame"><rect width="1200" height="488" rx="24"/></clipPath>
<style>text{{font-family:Arial,sans-serif;fill:#fff6e7}}.month{{font-size:16px;fill:#bed0d8}}.label{{font-size:15px;letter-spacing:2px;fill:#efbd88;font-weight:bold}}.figure{{font-size:31px;font-weight:bold}}
@media (prefers-reduced-motion:no-preference){{.peak{{animation:rise .85s cubic-bezier(.22,.75,.21,1) both}}@keyframes rise{{from{{transform:scaleY(.04)}}to{{transform:scaleY(1)}}}}}}</style>
</defs><g clip-path="url(#frame)">
<rect width="1200" height="488" fill="url(#sky)"/>
<ellipse cx="760" cy="154" rx="510" ry="181" fill="url(#light)"/>
<circle cx="760" cy="154" r="41" fill="#ffda95"/>''']
    add = out.append
    for _ in range(62):
        add(f'<circle cx="{rng.randrange(1200)}" cy="{rng.randrange(145)}" r="{rng.choice([.55,.95,1.25])}" fill="#fff7e6" opacity=".5"/>')
    # Jagged silhouettes use the same seed on each update so only activity moves.
    def ridge(anchors, fill, roughness):
        pts = []
        for (x,y),(xx,yy) in zip(anchors, anchors[1:]):
            for i in range(x,xx,5):
                pts.append(f'{i},{round(y+(yy-y)*(i-x)/(xx-x)+rng.uniform(-roughness,roughness))}')
        add(f'<polygon points="0,488 {" ".join(pts)} 1200,{anchors[-1][1]} 1200,488" fill="{fill}"/>')

    ridge([(0,120),(180,187),(380,113),(505,170),(620,96),(690,155),(735,144),(790,172),(910,97),(1055,128),(1200,67)],'#68505a',4)
    ridge([(0,108),(150,169),(260,136),(330,169),(445,100),(490,119),(560,58),(625,133),(693,155),(748,181),(860,125),(965,51),(1025,97),(1120,32),(1200,94)],'url(#rock)',5)
    for x,y in [(445,100),(560,58),(965,51),(1120,32)]:
        sign = 1 if x<760 else -1
        add(f'<path transform="translate({x} {y}) scale({sign} 1)" fill="#dd9670" d="M0 -2l12 13 9 4 9 18 16 14 -28 -14 -7 -11 2 8 -14 -14 6 2Z"/>')
        add(f'<path transform="translate({x} {y}) scale({sign} 1)" fill="#62748a" d="M0 1l-17 19 -12 6 -27 29 28 -17 19 -20 -2 8Z"/>')
    ridge([(0,155),(115,198),(220,171),(350,225),(450,182),(630,228),(780,165),(895,188),(995,130),(1200,84)],'#172d40',4)
    ridge([(0,171),(165,219),(305,202),(410,246),(570,212),(680,229),(850,185),(1030,182),(1200,141)],'url(#ground)',2)
    for i in range(110):
        x=rng.randrange(1200)
        y=232-0.07*x+int(20*(1-abs(x-530)/530))+rng.randrange(15)
        h=rng.randrange(9,45)
        add(f'<path transform="translate({x} {y}) scale({h/40:.2f})" d="M0 -40L-6 -23H-3L-9 -12H-5L-12 0H12L5 -12H9L3 -23H6Z" fill="#102334"/>')
    add('''<text class="label" x="47" y="45">GITHUB  /  ACTIVITY</text>
<text x="44" y="106" style="font:italic 56px Georgia,serif;letter-spacing:-2px">Contribution peaks</text>''')
    # Oblique projection. Draw rear rows first, then the near faces.
    origin = start-timedelta(days=(start.weekday()+1)%7)
    step = 1025 / ((end-origin).days//7+1)
    months = {}
    for day,count in sorted(days,key=lambda pair:((pair[0].weekday()+1)%7, -pair[0].toordinal())):
        week,row=divmod((day-origin).days,7)
        x=43+week*step+row*11
        y=297-week*1.73+row*12
        if day.day==1:
            months[day]=week
        h=3 if not count else 10+sqrt(count/max(1,highest))*106
        top,front,right=('#385364','#243b4b','#142634') if not count else (
            ('#8bcccb','#428988','#285861') if count<3 else
            ('#ffd090','#cf8051','#784331') if count<10 else
            ('#fff1c8','#ffa75d','#b35c3d'))
        w=step-1.5
        add(f'<g transform="translate({x:.1f} {y:.1f})"><title>{day} · {count}</title>')
        if count:
            add(f'<g class="peak" style="animation-delay:{week*9}ms">')
        add(f'<path fill="{right}" d="M0 0l10 11v{-h:.1f}l-10 -11Z"/>')
        add(f'<path fill="{front}" d="M10 11l{w:.1f} -1.6v{-h:.1f}l-{w:.1f} 1.6Z"/>')
        add(f'<path fill="{top}" d="M0 {-h:.1f}l{w:.1f} -1.6 10 11 -{w:.1f} 1.6Z"/>')
        add('</g></g>' if count else '</g>')
    for day,week in sorted(months.items()):
        add(f'<text class="month" x="{120+week*step:.0f}" y="{408-week*1.73:.0f}" text-anchor="middle">{day:%b}</text>')
    add('<path d="M44 423H1156" stroke="#385061"/>')
    for x,n,label,offset in [(44,total,'CONTRIBUTIONS',16),(395,active,'ACTIVE DAYS',16),(697,highest,'BEST DAY',16)]:
        add(f'<text x="{x}" y="464" class="figure">{n:,}</text><text x="{x+len(f"{n:,}")*18+offset}" y="461" class="label">{label}</text>')
    add(f'<text class="month" x="1156" text-anchor="end" y="461">{start:%b %Y} – {end:%b %Y}</text></g></svg>')
    return '\n'.join(out)+'\n'


if __name__ == '__main__':
    request = Request('https://github.com/users/goralchawla/contributions',
                      headers={'User-Agent':'GoralChawla-Profile','Accept-Language':'en-US'})
    calendar = Calendar()
    with urlopen(request, timeout=25) as response:
        calendar.feed(response.read().decode())
    Path('assets/peaks.svg').write_text(render(calendar.days()), encoding='utf-8')
